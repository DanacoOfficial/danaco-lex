#!/usr/bin/env python3
"""Rozdz. 9.1 — przesłanka krawędzi w bazie i miara wpływu na krawędziach rankingowych.

Etap ``graf`` (``wstaw_89.py graf``) ładuje ``orzecznictwo.cytowanie`` bez
przesłanki: tablica niesie ``zrodlo`` i ``pewnosc``, więc reguły „do miar
wpływu wchodzą wyłącznie krawędzie o przesłankach ``data-pelna``, ``rodzaj``,
``jedyny-wyrok-lub-uchwala``" nie dało się na bazie ani wymusić, ani sprawdzić
(WALIDACJA-BAZY.md, pozycja czerwona rozdz. 9.1).

Ten etap dokłada dwie kolumny i wypełnia je ze źródła, **nie ruszając wierszy**
— żadnego ``TRUNCATE``, sam ``ALTER`` i ``UPDATE``. Można go puścić na
zapełnionej tablicy produkcyjnej.

Co zapisuje
-----------
``przeslanka``   pełna przesłanka rozstrzygnięcia krawędzi ze źródła v3
                 (człony sklejone ``+``, kolejność = siła filtru). Dla krawędzi
                 ``surowe`` pusta: cel był jednoznaczny, nie było czego
                 rozstrzygać.
``do_rankingu``  czy krawędź wchodzi do miar wpływu.

Kto wchodzi do rankingu
-----------------------
* ``graf-v3`` — **tylko** gdy przesłanka wiodąca (pierwszy człon) należy do
  ``data-pelna``, ``rodzaj``, ``jedyny-wyrok-lub-uchwala``. To jest reguła
  z ``METRYKA-graf-v3.json`` (pole ``zalecenie``): na próbce 300 krawędzi te
  trzy warstwy mają precyzję ok. 78 %, a ``organ``, ``miasto-sadu``, ``rok``,
  ``ten-sam-sad-co-cytujacy`` i ``najblizsza-wczesniejsza-data`` — poniżej
  połowy. Warunek jest wymuszony więzem ``cytowanie_do_rankingu_chk``.
* ``surowe`` — tak. To krawędzie grafu v2 **jednoznaczne**: sygnatura
  wskazywała jeden cel i nie było kandydatów do rozstrzygania. Przesłanka ich
  nie dotyczy, bo przesłanka jest wynikiem kaskady filtrów po kandydatach.
  Próbka precyzji 300 z v3 mierzyła wyłącznie krawędzie niejednoznaczne
  (wejście: 261 059 z ``sposob_rozwiazania == niejednoznaczny``) i nic
  o krawędziach jednoznacznych nie orzeka. Decyzja 44 liczy linie orzecznicze
  z pełnego grafu (4 365 942 krawędzie, 552 351 orzeczeń cytowanych), a
  decyzja 45 traktuje siłę przesłanki jako **jeden ze składników miernika**
  wiązania, nie jako bramkę na całym grafie.

Skutek: zbiór rankingowy to „krawędzie o precyzji, której nic nie podważa" —
jednoznaczne v2 plus mocne v3 — a nie same mocne v3. Liczby obu odczytów
podaje metryka, żeby różnica była widoczna, a nie domniemana.

Wyjście
  baza/dane-posrednie/graf-wplyw-rankingowy.tsv   orzeczenie_nr, cytowan_rankingowych
  baza/dane-posrednie/METRYKA-graf-przeslanka.json
"""

from __future__ import annotations

import datetime
import json
import sys
from datetime import timezone as _strefa
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "indeksy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import polaczenie as pg
from wspolne_89 import ROBOCZE, WYCIAG, czytaj_zst, dziennik, metryka

GRAF_V3 = WYCIAG / "naprawa" / "graf-cytowan-v3" / "krawedzie-v3-rozstrzygniecia.jsonl.zst"

# Osiem przesłanek, jakie zna kaskada filtrów v3 (METRYKA-graf-v3.json,
# pole `reguly`). Więz na kolumnie nie wpuszcza niczego spoza tej listy.
PRZESLANKI_ZNANE = [
    "data-pelna",
    "miasto-sadu",
    "organ",
    "rodzaj",
    "rok",
    "jedyny-wyrok-lub-uchwala",
    "ten-sam-sad-co-cytujacy",
    "najblizsza-wczesniejsza-data",
]
PRZESLANKI_UZYTECZNE = ["data-pelna", "rodzaj", "jedyny-wyrok-lub-uchwala"]

WSAD = "orzecznictwo.cytowanie_przeslanka_wsad"


def _tablica_sql(wartosci: list[str]) -> str:
    return "ARRAY[" + ", ".join(f"'{w}'" for w in wartosci) + "]::text[]"


def kolumny() -> None:
    """Dokłada `przeslanka` i `do_rankingu`. Idempotentne, bez ruszania wierszy."""
    pg.wykonaj(
        """
        ALTER TABLE orzecznictwo.cytowanie
            ADD COLUMN IF NOT EXISTS przeslanka  text    NOT NULL DEFAULT '',
            ADD COLUMN IF NOT EXISTS do_rankingu boolean NOT NULL DEFAULT false;
        """
    )
    dziennik("graf-przeslanka.log", "[przeslanka] kolumny na miejscu")


def wsad_ze_zrodla() -> int:
    """Wypisuje ze źródła v3 trójki (cytujące, cytowane, przesłanka) i ładuje do wsadu."""
    plik = ROBOCZE / "cytowanie-przeslanka.tsv"
    wierszy = 0
    with open(plik, "w", encoding="utf-8") as wyj:
        for wiersz in czytaj_zst(GRAF_V3):
            if not wiersz.strip():
                continue
            rek = json.loads(wiersz)
            cel = rek.get("cel_danaco_id")
            if cel is None:
                continue  # nierozstrzygnięte — do tablicy nigdy nie weszły
            zrodlo = rek.get("zrodlo_kanoniczny_danaco_id") or rek.get("zrodlo_danaco_id")
            if zrodlo is None or zrodlo == cel:
                continue
            przeslanka = (rek.get("przeslanka") or "").strip()
            if not przeslanka:
                continue
            wyj.write(f"{zrodlo}\t{cel}\t{przeslanka}\n")
            wierszy += 1

    pg.wykonaj(
        f"""
        DROP TABLE IF EXISTS {WSAD};
        CREATE UNLOGGED TABLE {WSAD} (
            cytujace_nr bigint NOT NULL,
            cytowane_nr bigint NOT NULL,
            przeslanka  text   NOT NULL
        );
        """
    )
    pg.wykonaj(
        f"\\copy {WSAD} (cytujace_nr, cytowane_nr, przeslanka) FROM '{plik}' "
        f"WITH (FORMAT csv, DELIMITER E'\\t', QUOTE E'\\b', NULL '')"
    )
    # Źródło bywa niejednoznaczne na parze (ta sama para rozstrzygnięta dwa
    # razy z różnych wystąpień) — do złączenia zostaje jedna, najsilniejsza:
    # najkrótsza przesłanka wiodąca wygrywa tylko przy równej sile, więc
    # porządkujemy po tym, czy wiodąca jest użyteczna, a potem po długości.
    pg.wykonaj(
        f"""
        CREATE TABLE {WSAD}_1 AS
        SELECT DISTINCT ON (cytujace_nr, cytowane_nr) cytujace_nr, cytowane_nr, przeslanka
        FROM {WSAD}
        ORDER BY cytujace_nr, cytowane_nr,
                 (split_part(przeslanka, '+', 1) = ANY ({_tablica_sql(PRZESLANKI_UZYTECZNE)})) DESC,
                 length(przeslanka) DESC;
        DROP TABLE {WSAD};
        ALTER TABLE {WSAD}_1 RENAME TO cytowanie_przeslanka_wsad;
        ALTER TABLE {WSAD} ADD PRIMARY KEY (cytujace_nr, cytowane_nr);
        """
    )
    unikalnych = pg.liczba(f"SELECT count(*) FROM {WSAD}")
    dziennik(
        "graf-przeslanka.log",
        f"[przeslanka] wsad ze źródła: {wierszy} wierszy, {unikalnych} par unikalnych",
    )
    return unikalnych


def wypelnij() -> dict:
    """Wpisuje przesłankę krawędziom `graf-v3` i ustawia `do_rankingu`."""
    pg.wykonaj(
        f"""
        UPDATE orzecznictwo.cytowanie c
           SET przeslanka = w.przeslanka
          FROM {WSAD} w
         WHERE c.cytujace_nr = w.cytujace_nr
           AND c.cytowane_nr = w.cytowane_nr
           AND c.zrodlo = 'graf-v3'
           AND c.przeslanka IS DISTINCT FROM w.przeslanka;
        """
    )
    # Krawędzie `surowe` przesłanki nie mają i mieć nie mogą — cel był
    # jednoznaczny. Gdyby złączenie coś im wpisało, byłby to błąd.
    pg.wykonaj(
        "UPDATE orzecznictwo.cytowanie SET przeslanka = '' "
        "WHERE zrodlo = 'surowe' AND przeslanka <> ''"
    )
    pg.wykonaj(
        f"""
        UPDATE orzecznictwo.cytowanie
           SET do_rankingu = CASE
                 WHEN zrodlo = 'surowe' THEN true
                 ELSE split_part(przeslanka, '+', 1)
                      = ANY ({_tablica_sql(PRZESLANKI_UZYTECZNE)})
               END
         WHERE do_rankingu IS DISTINCT FROM CASE
                 WHEN zrodlo = 'surowe' THEN true
                 ELSE split_part(przeslanka, '+', 1)
                      = ANY ({_tablica_sql(PRZESLANKI_UZYTECZNE)})
               END;
        """
    )
    stan = pg.wiersze(
        """
        SELECT zrodlo,
               count(*)                                    AS krawedzi,
               count(*) FILTER (WHERE przeslanka <> '')     AS z_przeslanka,
               count(*) FILTER (WHERE do_rankingu)          AS rankingowych
          FROM orzecznictwo.cytowanie GROUP BY 1 ORDER BY 1
        """
    )
    dziennik("graf-przeslanka.log", f"[przeslanka] {stan}")
    return {w["zrodlo"]: {k: int(v) for k, v in w.items() if k != "zrodlo"} for w in stan}


def wiezy() -> None:
    """Wymusza regułę na bazie — od teraz nie da się jej złamać wstawieniem."""
    pg.wykonaj(
        f"""
        ALTER TABLE orzecznictwo.cytowanie
            DROP CONSTRAINT IF EXISTS cytowanie_przeslanka_chk,
            DROP CONSTRAINT IF EXISTS cytowanie_przeslanka_zrodlo_chk,
            DROP CONSTRAINT IF EXISTS cytowanie_do_rankingu_chk;

        -- 1. Każdy człon przesłanki musi być jedną z ośmiu znanych kaskadzie v3.
        ALTER TABLE orzecznictwo.cytowanie
            ADD CONSTRAINT cytowanie_przeslanka_chk CHECK (
                przeslanka = ''
                OR string_to_array(przeslanka, '+') <@ {_tablica_sql(PRZESLANKI_ZNANE)}
            );

        -- 2. Przesłankę niesie wyłącznie krawędź rozstrzygana kontekstem (v3);
        --    krawędź surowa miała cel jednoznaczny, więc przesłanki nie ma.
        ALTER TABLE orzecznictwo.cytowanie
            ADD CONSTRAINT cytowanie_przeslanka_zrodlo_chk CHECK (
                (przeslanka <> '') = (zrodlo = 'graf-v3')
            );

        -- 3. Reguła miar wpływu: krawędź v3 wchodzi do rankingu wtedy i tylko
        --    wtedy, gdy jej przesłanka wiodąca jest jedną z trzech o precyzji
        --    ~78 % (METRYKA-graf-v3.json, pole `zalecenie`).
        ALTER TABLE orzecznictwo.cytowanie
            ADD CONSTRAINT cytowanie_do_rankingu_chk CHECK (
                zrodlo <> 'graf-v3'
                OR do_rankingu = (split_part(przeslanka, '+', 1)
                                  = ANY ({_tablica_sql(PRZESLANKI_UZYTECZNE)}))
            );
        """
    )
    pg.wykonaj(
        "CREATE INDEX IF NOT EXISTS cytowanie_ranking_idx "
        "ON orzecznictwo.cytowanie (cytowane_nr) WHERE do_rankingu"
    )
    dziennik("graf-przeslanka.log", "[przeslanka] więzy i indeks rankingowy założone")


def wplyw() -> dict:
    """Miara wpływu na krawędziach rankingowych; czołówka przed i po."""
    plik = ROBOCZE / "graf-wplyw-rankingowy.tsv"
    pg.wykonaj(
        f"\\copy (SELECT cytowane_nr, count(*) FROM orzecznictwo.cytowanie "
        f"WHERE do_rankingu GROUP BY 1 ORDER BY 2 DESC, 1) TO '{plik}' "
        f"WITH (FORMAT csv, DELIMITER E'\\t', HEADER false)"
    )

    def czolowka(warunek: str, ile: int = 15) -> list[dict]:
        return [
            {"sygnatura": w["sygnatura"], "organ": w["organ"],
             "data": w["data_orzeczenia"], "cytowan": int(w["cytowan"])}
            for w in pg.wiersze(
                f"""SELECT o.sygnatura, o.organ, o.data_orzeczenia, count(*) AS cytowan
                      FROM orzecznictwo.cytowanie c
                      JOIN orzecznictwo.orzeczenie o ON o.nr = c.cytowane_nr
                     WHERE {warunek}
                     GROUP BY 1, 2, 3 ORDER BY 4 DESC, 1 LIMIT {ile}"""
            )
        ]

    def celow(warunek: str) -> int:
        return pg.liczba(
            f"SELECT count(DISTINCT cytowane_nr) FROM orzecznictwo.cytowanie WHERE {warunek}"
        )

    tylko_v3 = "c.do_rankingu AND c.zrodlo = 'graf-v3'"
    wynik = {
        "przed_pelny_graf": {
            "krawedzi": pg.liczba("SELECT count(*) FROM orzecznictwo.cytowanie"),
            "celow": celow("true"),
            "czolowka": czolowka("true"),
        },
        "po_rankingowe": {
            "krawedzi": pg.liczba(
                "SELECT count(*) FROM orzecznictwo.cytowanie WHERE do_rankingu"),
            "celow": celow("do_rankingu"),
            "czolowka": czolowka("c.do_rankingu"),
        },
        "odczyt_doslowny_same_mocne_v3": {
            "krawedzi": pg.liczba(
                "SELECT count(*) FROM orzecznictwo.cytowanie "
                "WHERE do_rankingu AND zrodlo = 'graf-v3'"),
            "celow": celow("do_rankingu AND zrodlo = 'graf-v3'"),
            "czolowka": czolowka(tylko_v3),
        },
    }
    wynik["wyjscie"] = {"wplyw_rankingowy": str(plik)}
    return wynik


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    if not pg.istnieje_tabela("orzecznictwo", "cytowanie"):
        raise SystemExit("orzecznictwo.cytowanie nie istnieje — najpierw etap `graf`")
    przed = pg.liczba("SELECT count(*) FROM orzecznictwo.cytowanie")

    kolumny()
    par_wsadu = wsad_ze_zrodla()
    stan = wypelnij()
    wiezy()
    miary = wplyw()

    po = pg.liczba("SELECT count(*) FROM orzecznictwo.cytowanie")
    if po != przed:
        raise SystemExit(f"liczba krawędzi zmieniła się {przed} → {po} — to nie powinno zajść")
    pg.wykonaj(f"DROP TABLE IF EXISTS {WSAD}")

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9.1",
        "krawedzi_w_tabeli": po,
        "par_w_zrodle_v3": par_wsadu,
        "wg_zrodla": stan,
        "przeslanki_uzyteczne": PRZESLANKI_UZYTECZNE,
        "wplyw": miary,
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-graf-przeslanka.json", dane)
    print(json.dumps(dane, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
