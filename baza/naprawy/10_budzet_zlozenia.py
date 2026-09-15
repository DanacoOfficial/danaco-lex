#!/usr/bin/env python3
"""Budżet 20 ms na złożenie RAG (rozdz. 13.1–13.2) — licznik cytowań i trzy indeksy.

Złożenie odpowiedzi kosztowało 80–265 ms zamiast rzędu 20 ms. Pomiar
(`EXPLAIN (ANALYZE, BUFFERS)`, nie domysł) wskazał trzy miejsca, i wszystkie
trzy są jednego rodzaju: **przy każdej odsłonie liczone było to, co plan każe
liczyć raz po biegu** (rozdz. 14: „liczniki są policzone raz po biegu, nie przy
odsłonie").

1. `orzeczenia_po_przepisie()` — 163 ms przy `art. 138 KPA`. Porządek rozdz. 13.2
   ma w trzecim kluczu liczbę cytowań, a ta liczyła się złączeniem bocznym po
   `orzecznictwo.cytowanie` dla **każdego** orzeczenia przepisu: 49 764 przebiegi
   agregatu, 152 663 bufory, tylko po to, żeby oddać dwadzieścia wierszy.
   → kolumna `orzecznictwo.orzeczenie.cytowan` (policzona tutaj) + indeks
     `orzeczenie_porzadek_13_2` układający orzeczenia przepisu dokładnie
     w porządku rozdz. 13.2, więc strona schodzi z indeksu bez sortowania.

2. `kolejka_aktu()` — 55–72 ms przy **każdej** odpowiedzi. Zapytanie liczyło
   globalny `count(*)` z `wspolne.kolejka_reczna` (1,69 mln wierszy, pełne
   przejście), bez warunku na akt, choć pole nazywa się „…_w_akcie".
   → indeks `kolejka_przepis_glowny_akt` po ELI aktu z `dane`.

3. `linie()` — 15 ms przy `art. 138 KPA`: 17 839 linii sortowanych w całości,
   żeby oddać dziesięć.
   → indeks `linia_jednostka_porzadek` w porządku miernika linii.

Skrypt jest **idempotentny** i nie rusza żadnego wiersza poza kolumną `cytowan`:
sam `ALTER`, `UPDATE`, `CREATE INDEX`. Żadnego `TRUNCATE` — wolno go puścić na
zapełnionej bazie produkcyjnej.

    /danaco/programy/srodowiska/wiedza/bin/python baza/naprawy/10_budzet_zlozenia.py

Wyjście
  dzienniki/budzet-zlozenia.log
  baza/dane-posrednie/METRYKA-budzet-zlozenia.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "indeksy"))
sys.path.insert(0, str(KORZEN / "baza" / "ladowanie"))
sys.path.insert(0, str(KORZEN))

import polaczenie as pg
from wspolne_89 import dziennik, metryka

# Porządek orzeczeń bierzemy **z kodu usługi**, nie przepisujemy go tutaj:
# indeks ma być tym samym wyrażeniem, co `ORDER BY` w zapytaniu, bo inaczej
# planista go nie użyje. Jedno źródło prawdy, sprawdzane na końcu planem.
from uslugi.zapytania.zlozenie import porzadek_pg_sql, ranga_sql, stan_sql

LOG = "budzet-zlozenia.log"
PROBY_ZAMKA = 6


def _z_ponowieniem(nazwa: str, sql: str, timeout_zamka: str = "15s") -> None:
    """Wykonuje SQL, który potrzebuje zamka; czeka, gdy w drzewie pracuje ktoś inny."""
    for proba in range(1, PROBY_ZAMKA + 1):
        try:
            pg.wykonaj(f"SET lock_timeout = '{timeout_zamka}';\n{sql}")
            return
        except pg.BladBazy as blad:
            if "lock" not in str(blad).lower() or proba == PROBY_ZAMKA:
                raise
            dziennik(LOG, f"[{nazwa}] zamek zajęty (próba {proba}/{PROBY_ZAMKA}) — czekam")
            time.sleep(20)


def kolumna_cytowan() -> None:
    """Dokłada `orzecznictwo.orzeczenie.cytowan`. Metadanowa, bez przepisywania tabeli."""
    if "cytowan" in pg.kolumny("orzecznictwo", "orzeczenie"):
        dziennik(LOG, "[cytowan] kolumna już jest")
        return
    _z_ponowieniem(
        "cytowan",
        "ALTER TABLE orzecznictwo.orzeczenie "
        "ADD COLUMN IF NOT EXISTS cytowan integer NOT NULL DEFAULT 0;",
    )
    dziennik(LOG, "[cytowan] kolumna dołożona")


def wypelnij_cytowan() -> dict:
    """Wpisuje liczbę cytowań z grafu rozdz. 9.1. Aktualizuje tylko wiersze różniące się."""
    start = time.time()
    pg.wykonaj(
        """
        SET maintenance_work_mem = '2GB';
        DROP TABLE IF EXISTS orzecznictwo.cytowan_wsad;
        CREATE UNLOGGED TABLE orzecznictwo.cytowan_wsad AS
        SELECT cytowane_nr AS nr, count(*)::integer AS cytowan
          FROM orzecznictwo.cytowanie GROUP BY 1;
        ALTER TABLE orzecznictwo.cytowan_wsad ADD PRIMARY KEY (nr);
        ANALYZE orzecznictwo.cytowan_wsad;
        """
    )
    cytowanych = pg.liczba("SELECT count(*) FROM orzecznictwo.cytowan_wsad")
    # Dwa kierunki, żeby kolumna była **równa** agregatowi, a nie tylko podobna:
    # co ma cytowania — dostaje liczbę, co ich nie ma — zero.
    pg.wykonaj(
        """
        UPDATE orzecznictwo.orzeczenie o
           SET cytowan = w.cytowan
          FROM orzecznictwo.cytowan_wsad w
         WHERE w.nr = o.nr AND o.cytowan IS DISTINCT FROM w.cytowan;
        """,
        timeout=7200,
    )
    pg.wykonaj(
        """
        UPDATE orzecznictwo.orzeczenie o
           SET cytowan = 0
         WHERE o.cytowan <> 0
           AND NOT EXISTS (SELECT 1 FROM orzecznictwo.cytowan_wsad w WHERE w.nr = o.nr);
        """,
        timeout=7200,
    )
    pg.wykonaj("DROP TABLE IF EXISTS orzecznictwo.cytowan_wsad")
    suma = pg.liczba("SELECT coalesce(sum(cytowan), 0) FROM orzecznictwo.orzeczenie")
    krawedzi = pg.liczba("SELECT count(*) FROM orzecznictwo.cytowanie")
    z_cytowaniami = pg.liczba("SELECT count(*) FROM orzecznictwo.orzeczenie WHERE cytowan > 0")
    dziennik(LOG, f"[cytowan] wypełnione: {z_cytowaniami} orzeczeń z cytowaniami, "
                  f"suma {suma}, krawędzi w grafie {krawedzi} "
                  f"({round(time.time() - start, 1)} s)")
    if suma != krawedzi:
        raise SystemExit(
            f"[cytowan] suma liczników ({suma}) nie równa się liczbie krawędzi "
            f"({krawedzi}) — nie zakładam indeksu na niespójnym liczniku")
    return {"orzeczen_z_cytowaniami": z_cytowaniami, "suma_cytowan": suma,
            "krawedzi_w_grafie": krawedzi, "cytowanych_orzeczen": cytowanych,
            "sekund": round(time.time() - start, 1)}


def indeksy() -> dict:
    """Trzy indeksy pod trzy zapytania złożenia. Nazwy stałe, zakładanie idempotentne."""
    wynik: dict[str, str] = {}

    # 1. Porządek rozdz. 13.2 w całości: przepis → stan tezy → ranga organu →
    #    cytowania malejąco → data malejąco → numer. Strona schodzi z indeksu.
    porzadek = (f"przepis_glowny_id, ({stan_sql('')}), ({ranga_sql('')}), "
                "cytowan DESC, data_orzeczenia DESC, nr")
    start = time.time()
    _z_ponowieniem(
        "orzeczenie_porzadek_13_2",
        "SET maintenance_work_mem = '2GB';\n"
        "CREATE INDEX IF NOT EXISTS orzeczenie_porzadek_13_2\n"
        f"  ON orzecznictwo.orzeczenie ({porzadek})\n"
        "  WHERE przepis_glowny_id IS NOT NULL;",
        timeout_zamka="60s",
    )
    wynik["orzeczenie_porzadek_13_2"] = f"{round(time.time() - start, 1)} s"

    # 2. Licznik kolejki ręcznej na akt — pozycje etapu `przepis-glowny`
    #    wskazują akt w `dane->>'eli'`; bez indeksu liczyło się przejściem
    #    po 1,69 mln wierszy przy każdej odpowiedzi.
    start = time.time()
    _z_ponowieniem(
        "kolejka_przepis_glowny_akt",
        "CREATE INDEX IF NOT EXISTS kolejka_przepis_glowny_akt\n"
        "  ON wspolne.kolejka_reczna ((dane->>'eli'))\n"
        "  WHERE etap = 'przepis-glowny' AND rozstrzygnieto IS NULL;",
        timeout_zamka="60s",
    )
    wynik["kolejka_przepis_glowny_akt"] = f"{round(time.time() - start, 1)} s"

    # 3. Czołówka linii orzeczniczych jednostki (decyzja 45, `LIMIT 10`).
    start = time.time()
    _z_ponowieniem(
        "linia_jednostka_porzadek",
        "CREATE INDEX IF NOT EXISTS linia_jednostka_porzadek\n"
        "  ON pismiennictwo.linia\n"
        "     (jednostka_id, ugruntowana DESC, wiazan_mocnych DESC, orzeczen DESC, nr);",
        timeout_zamka="60s",
    )
    wynik["linia_jednostka_porzadek"] = f"{round(time.time() - start, 1)} s"

    dziennik(LOG, f"[indeksy] {json.dumps(wynik, ensure_ascii=False)}")
    return wynik


def porzadkowanie() -> dict:
    """`VACUUM ANALYZE` po wypełnieniu kolumny — i po to, i po co innego.

    Po pierwsze sprząta miejsce po `UPDATE` 546 tysięcy wierszy. Po drugie —
    ważniejsze dla budżetu — ustawia mapę widoczności, bez której *łączna
    liczba* orzeczeń i linii (`orzeczen_razem`, `linii_razem`) nie zejdzie
    czystym przejściem po indeksie i dokłada odczyty sterty.
    """
    wynik = {}
    for tabela in ("orzecznictwo.orzeczenie", "pismiennictwo.linia",
                   "wspolne.kolejka_reczna"):
        start = time.time()
        pg.wykonaj(f"VACUUM (ANALYZE) {tabela};", timeout=7200)
        wynik[tabela] = f"{round(time.time() - start, 1)} s"
    dziennik(LOG, f"[porządkowanie] {json.dumps(wynik, ensure_ascii=False)}")
    return wynik


def sprawdz_plany() -> dict:
    """Czy planista naprawdę wziął indeksy. Gdy nie — mówimy to wprost, nie milczymy.

    Zapytanie o stronę orzeczeń ma zejść z indeksu **bez węzła sortowania**:
    obecność `Sort` znaczy, że wyrażenie w indeksie rozjechało się z wyrażeniem
    w `ORDER BY` (np. ktoś zmienił `RANGA_ORGANU` w kodzie usługi i nie przełożył
    indeksu). Wynik jest wtedy nadal poprawny, ale budżet 20 ms przepadł.
    """
    jednostka = pg.skalar(
        "SELECT j.id FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id "
        "WHERE a.skrot = 'KPA' AND j.numer_kanon = '138';")
    plan_strony = pg.wykonaj(
        f"""EXPLAIN (ANALYZE, BUFFERS)
            SELECT o.nr, o.sygnatura, o.organ, s.nazwa AS sad,
                   o.data_orzeczenia::text AS data, o.stan_tezy, o.cytowan
              FROM orzecznictwo.orzeczenie o
              LEFT JOIN wspolne.sad s ON s.id = o.sad_id
             WHERE o.przepis_glowny_id = {jednostka}
             ORDER BY {porzadek_pg_sql()}
             LIMIT 20;""")
    plan_kolejki = pg.wykonaj(
        """EXPLAIN (ANALYZE, BUFFERS)
           SELECT count(*) FROM wspolne.kolejka_reczna k
            WHERE k.etap = 'przepis-glowny' AND k.rozstrzygnieto IS NULL
              AND k.dane->>'eli' = 'DU/1964/93';""")
    plan_linii = pg.wykonaj(
        """EXPLAIN (ANALYZE, BUFFERS)
           SELECT l.nr FROM pismiennictwo.linia l
            WHERE l.jednostka_id = 30620
            ORDER BY l.ugruntowana DESC, l.wiazan_mocnych DESC, l.orzeczen DESC, l.nr
            LIMIT 10;""")
    ocena = {
        "strona_orzeczen_bez_sortowania": "Sort" not in plan_strony,
        "strona_orzeczen_z_indeksu": "orzeczenie_porzadek_13_2" in plan_strony,
        "kolejka_z_indeksu": "kolejka_przepis_glowny_akt" in plan_kolejki,
        "linie_bez_sortowania": "Sort" not in plan_linii,
    }
    for nazwa, plan in (("strona orzeczeń", plan_strony), ("kolejka", plan_kolejki),
                        ("linie", plan_linii)):
        czas = [w for w in plan.splitlines() if "Execution Time" in w]
        dziennik(LOG, f"[plan] {nazwa}: {czas[0].strip() if czas else 'bez pomiaru'}")
    if not all(ocena.values()):
        dziennik(LOG, f"[plan] UWAGA — nie wszystko zeszło z indeksu: {ocena}")
    return {"ocena": ocena, "plan_strony": plan_strony.strip().splitlines()}


def main() -> int:
    if not pg.serwer_odpowiada():
        raise SystemExit("PostgreSQL nie odpowiada — nie ma czego poprawiać")
    dziennik(LOG, f"=== budżet złożenia — start {time.strftime('%Y-%m-%d %H:%M:%S')} ===")
    with pg.bieg("budzet-zlozenia", "budzet_zlozenia") as m:
        kolumna_cytowan()
        m["cytowan"] = wypelnij_cytowan()
        m["indeksy"] = indeksy()
        m["porzadkowanie"] = porzadkowanie()
        m["plany"] = sprawdz_plany()
        m["wyjscie"] = m["cytowan"]["orzeczen_z_cytowaniami"]
    metryka("METRYKA-budzet-zlozenia.json", m)
    dziennik(LOG, "=== budżet złożenia — koniec ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
