#!/usr/bin/env python-lex
"""Gałęzie prawa v3 — zatwierdzenie słownika i wczytanie przypisań (decyzja 46).

CO ROZSTRZYGA DECYZJA 46 (`dokumentacja/DECYZJE-OPERATORA.md`)
--------------------------------------------------------------
Słownik gałęzi v3 (`zrodla/orzecznictwo/pomocnicze/slownik-galezi-v3.json`)
jest **zatwierdzony** na podstawie warunkowego upoważnienia Operatora:
pokrycie luki 84,13 %, kolizji 0, trafność na próbie wyłączonej z nauki 0,99998.
Taksonomia v2 kontroli nie przeszła i zatwierdzona nie jest — z niej pochodzą
wyłącznie nazwy dziesięciu gałęzi, których v3 używa.

Skrypt robi dwie rzeczy, w jednej transakcji:

1. **Zatwierdza dziesięć gałęzi** — `wspolne.galaz.zatwierdzony = true`,
   pole źródłowe i metryka słownika wskazują decyzję 46 oraz słownik v3.
   To zdejmuje warunek publikacji C6 z `baza/walidacja/walidacja_budowy.py`.

2. **Wczytuje przypisania gałęzi** z
   `zrodla/orzecznictwo/pomocnicze/orzeczenia-galezie-v3.jsonl`
   (381 782 rekordy luki, z czego 321 211 z przypisaniem) do
   `orzecznictwo.orzeczenie.galaz`, złączeniem po `danaco_id = orzeczenie.nr`.
   Należało to do rozdz. 6–7 i nie zostało wykonane.

   * `zrodlo_przypisania` i `pewnosc` idą do `galaz_zrodlo` jako
     `<zrodlo_przypisania>/<pewnosc>` — jedna konwencja zapisu w całej
     kolumnie, ta sama, którą ma już wczytany materiał v3 i którą wykaz v4
     wnosi przez `orzeczenia_wykaz.py` (`zrodlo_przypisania_galezi` →
     `galaz_zrodlo`),
   * **gałęzie już ustalone nie są nadpisywane** — warunek `galaz IS NULL`.
     Rekordy bez `galaz_wiodaca` (60 571) nie są wczytywane wcale; zostają
     z `galaz_zrodlo = 'brak-przypisania'`.

Skrypt jest idempotentny: powtórzony bieg niczego nie zmienia, bo wszystkie
trafione wiersze mają już gałąź.

Uruchomienie:
    python-lex baza/ladowanie/orzeczenia_galezie_v3.py
    python-lex baza/ladowanie/orzeczenia_galezie_v3.py --na-sucho
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[2]
PRZYPISANIA = REPO / "zrodla_biblioteka/orzecznictwo/pomocnicze/orzeczenia-galezie-v3.jsonl"
SLOWNIK = REPO / "zrodla_biblioteka/orzecznictwo/pomocnicze/slownik-galezi-v3.json"

DSN_DOMYSLNY = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
ETAP = "galezie-v3"
SKRYPT = "baza/ladowanie/orzeczenia_galezie_v3.py"

# Pole źródłowe gałęzi ma nieść podstawę zatwierdzenia — wymóg zadania.
ZRODLO_SLOWNIKA = (
    "decyzja 46 · zrodla/orzecznictwo/pomocnicze/slownik-galezi-v3.json"
)


def czytaj_przypisania():
    """(danaco_id, galaz, zrodlo) dla rekordów, które mają gałąź wiodącą.

    `zrodlo` niesie obie wartości ze źródła: regułę przypisania i pewność,
    zapisane jako `<zrodlo_przypisania>/<pewnosc>`.
    """
    with PRZYPISANIA.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            galaz = r.get("galaz_wiodaca")
            if not galaz:
                continue
            zrodlo = r.get("zrodlo_przypisania") or "slownik-galezi-v3"
            pewnosc = r.get("pewnosc")
            yield (int(r["danaco_id"]), galaz,
                   f"{zrodlo}/{pewnosc}" if pewnosc else zrodlo)


def skalar(kur, sql: str, *a):
    kur.execute(sql, *a)
    return kur.fetchone()[0]


def main() -> int:
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--dsn", default=os.environ.get("LEX_DSN", DSN_DOMYSLNY))
    arg.add_argument("--na-sucho", action="store_true")
    a = arg.parse_args()

    for p in (PRZYPISANIA, SLOWNIK):
        if not p.is_file() or p.stat().st_size == 0:
            raise SystemExit(f"ODMOWA STARTU — brak {p}")

    slownik = json.loads(SLOWNIK.read_text(encoding="utf-8"))
    metryka: dict[str, object] = {
        "etap": ETAP,
        "skrypt": SKRYPT,
        "start": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "na_sucho": a.na_sucho,
        "slownik_wersja": slownik.get("wersja"),
        "podstawa": "decyzja 46 (dokumentacja/DECYZJE-OPERATORA.md)",
    }

    with psycopg.connect(a.dsn, autocommit=False) as pol:
        with pol.cursor() as kur:
            kur.execute("SET lock_timeout = '30s'")
            kur.execute("SET statement_timeout = '60min'")
            kur.execute("SELECT wspolne.bieg_start(%s, %s)", (ETAP, SKRYPT))
            bieg = kur.fetchone()[0]

            # --- 1. słownik gałęzi: zatwierdzenie ---------------------------
            przed_niezatw = skalar(
                kur, "SELECT count(*) FROM wspolne.galaz WHERE NOT zatwierdzony")
            kur.execute(
                """UPDATE wspolne.galaz
                      SET zatwierdzony = true, zrodlo = %s, wersja = %s
                    WHERE NOT zatwierdzony
                       OR zrodlo IS DISTINCT FROM %s""",
                (ZRODLO_SLOWNIKA, str(slownik.get("wersja") or "3.0.0"),
                 ZRODLO_SLOWNIKA))
            zatwierdzonych = kur.rowcount
            kur.execute(
                """COMMENT ON COLUMN wspolne.galaz.zatwierdzony IS
                   'Zatwierdzone decyzją 46 z 15.09.2026 na podstawie słownika '
                   'gałęzi v3: pokrycie luki 84,13 %, kolizji 0, trafność na '
                   'próbie wyłączonej z nauki 0,99998. Nazwy gałęzi pochodzą '
                   'z taksonomii v2, która sama zatwierdzona nie jest.'""")
            kur.execute(
                """UPDATE wspolne.slownik_meta
                      SET plik = %s, wersja = %s,
                          uwagi = jsonb_build_object(
                            'zatwierdzony', true,
                            'podstawa', 'decyzja 46 z 15.09.2026',
                            'nazwy_galezi_z', 'taksonomia-galezi-v2.json (sama niezatwierdzona)')
                    WHERE slownik = 'galaz'""",
                ("zrodla_biblioteka/orzecznictwo/pomocnicze/slownik-galezi-v3.json",
                 str(slownik.get("wersja") or "3.0.0")))
            metryka["galezie"] = {
                "niezatwierdzonych_przed": przed_niezatw,
                "wierszy_zaktualizowanych": zatwierdzonych,
                "niezatwierdzonych_po": skalar(
                    kur,
                    "SELECT count(*) FROM wspolne.galaz WHERE NOT zatwierdzony"),
            }
            print(f"gałęzie: niezatwierdzonych {przed_niezatw} -> "
                  f"{metryka['galezie']['niezatwierdzonych_po']}", flush=True)

            # --- 2. przypisania gałęzi do orzeczeń ---------------------------
            kur.execute(
                """COMMENT ON COLUMN orzecznictwo.orzeczenie.galaz_zrodlo IS
                   'Skąd wzięła się gałąź. Materiał ze słownika v3 zapisuje '
                   'regułę i pewność razem: `<zrodlo_przypisania>/<pewnosc>`, '
                   'np. `rodzina+kod:powszechne/CA/wysoka`. Wartości zastane '
                   'z wykazu v4: organ, kod-repertorium, przedrostek, '
                   'brak-przypisania. Decyzja 46.'""")

            kur.execute("""
                CREATE TEMP TABLE galezie_v3 (
                  danaco_id bigint PRIMARY KEY,
                  galaz     text NOT NULL,
                  zrodlo    text
                ) ON COMMIT DROP""")
            wczytanych = 0
            with kur.copy("COPY galezie_v3 (danaco_id, galaz, zrodlo) "
                          "FROM STDIN") as kopia:
                for wiersz in czytaj_przypisania():
                    kopia.write_row(wiersz)
                    wczytanych += 1
            kur.execute("ANALYZE galezie_v3")
            metryka["przypisan_w_pliku"] = wczytanych
            print(f"przypisań w pliku: {wczytanych}", flush=True)

            # Gałąź spoza słownika przerwałaby bieg na więzie obcym — lepiej
            # powiedzieć to wprost, zanim ruszy UPDATE na 2,9 mln wierszy.
            obce = skalar(kur, """
                SELECT count(DISTINCT g.galaz) FROM galezie_v3 g
                 WHERE NOT EXISTS (SELECT 1 FROM wspolne.galaz x WHERE x.kod = g.galaz)
            """)
            if obce:
                raise SystemExit(f"ODMOWA — {obce} kodów gałęzi spoza wspolne.galaz")

            przed = skalar(kur, "SELECT count(galaz) FROM orzecznictwo.orzeczenie")
            razem = skalar(kur, "SELECT count(*) FROM orzecznictwo.orzeczenie")
            poza_baza = skalar(kur, """
                SELECT count(*) FROM galezie_v3 g
                 WHERE NOT EXISTS (SELECT 1 FROM orzecznictwo.orzeczenie o
                                    WHERE o.nr = g.danaco_id)""")
            juz_z_galezia = skalar(kur, """
                SELECT count(*) FROM galezie_v3 g
                  JOIN orzecznictwo.orzeczenie o ON o.nr = g.danaco_id
                 WHERE o.galaz IS NOT NULL""")
            metryka["przypisan_poza_baza"] = poza_baza
            metryka["przypisan_na_juz_ustalonych"] = juz_z_galezia

            if a.na_sucho:
                metryka["przed"] = {"razem": razem, "z_galezia": przed,
                                    "bez_galezi": razem - przed}
                kur.execute("SELECT wspolne.bieg_koniec(%s, 'ok', %s, 0, 0, %s)",
                            (bieg, wczytanych,
                             json.dumps({"tryb": "na-sucho"}, ensure_ascii=False)))
                pol.rollback()
                metryka["wynik"] = "na-sucho — nic nie zapisano"
                print(json.dumps(metryka, ensure_ascii=False, indent=1))
                return 0

            kur.execute("""
                UPDATE orzecznictwo.orzeczenie o
                   SET galaz = g.galaz,
                       galaz_zrodlo = g.zrodlo
                  FROM galezie_v3 g
                 WHERE o.nr = g.danaco_id
                   AND o.galaz IS NULL""")
            nadanych = kur.rowcount
            po = skalar(kur, "SELECT count(galaz) FROM orzecznictwo.orzeczenie")
            razem_po = skalar(kur, "SELECT count(*) FROM orzecznictwo.orzeczenie")
            metryka["przed"] = {"razem": razem, "z_galezia": przed,
                                "bez_galezi": razem - przed}
            metryka["nadanych"] = nadanych
            metryka["po"] = {
                "razem": razem_po, "z_galezia": po, "bez_galezi": razem_po - po,
                "pokrycie": round(po / razem_po, 5) if razem_po else None,
            }
            if po - przed != nadanych:
                raise SystemExit(
                    f"ODMOWA — przyrost gałęzi {po - przed} ≠ {nadanych} "
                    "zaktualizowanych wierszy; transakcja wycofana")

            kur.execute("""
                SELECT CASE WHEN galaz_zrodlo LIKE '%%/wysoka'  THEN 'wysoka'
                            WHEN galaz_zrodlo LIKE '%%/srednia' THEN 'srednia'
                            ELSE '(bez pewności — materiał zastany)' END,
                       count(*)
                  FROM orzecznictwo.orzeczenie GROUP BY 1 ORDER BY 2 DESC""")
            metryka["wg_pewnosci"] = {w[0]: w[1] for w in kur.fetchall()}
            kur.execute("""
                SELECT coalesce(galaz, '(brak)'), count(*)
                  FROM orzecznictwo.orzeczenie GROUP BY 1 ORDER BY 2 DESC""")
            metryka["wg_galezi"] = {w[0]: w[1] for w in kur.fetchall()}

            kur.execute("SELECT wspolne.bieg_koniec(%s, 'ok', %s, %s, %s, %s)",
                        (bieg, wczytanych, nadanych, poza_baza,
                         json.dumps({
                             "podstawa": "decyzja 46",
                             "zrodlo": str(PRZYPISANIA.relative_to(REPO)),
                             "galezie_zatwierdzone": zatwierdzonych,
                             "pokrycie_po": metryka["po"]["pokrycie"],
                         }, ensure_ascii=False)))
        pol.commit()

    metryka["koniec"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    metryka["wynik"] = "ok"
    print(json.dumps(metryka, ensure_ascii=False, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
