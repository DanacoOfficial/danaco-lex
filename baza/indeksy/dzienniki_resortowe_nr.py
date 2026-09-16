#!/usr/bin/env python3
"""Nadanie numerów DanacoLex aktom z dzienników resortowych.

Numer bierzemy z `wspolne.danacolex_nr_seq` i wpisujemy do `wspolne.indeks`
pod rodzajem `akt_resortowy`. Adres trwały ma postać
`/dzienniki-resortowe/<skrot>/<rok>/<pozycja>` — jest wyprowadzony z adresu
publikacyjnego wydawcy, nie z nazwy pliku.

Zapisy addytywne: numerowane są wyłącznie akty wskazanego biegu, które numeru
jeszcze nie mają. Cofnięcie biegu usuwa je razem z aktami.

Użycie:
    dzienniki_resortowe_nr.py --bieg dzienniki-resortowe-2026-09-16
    dzienniki_resortowe_nr.py --bieg … --sprawdz
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ladowanie"))
import wspolne as wsp                                               # noqa: E402

SCHEMAT = "dzienniki_resortowe_budowa"
PARTIA = 500


def nadaj(bieg: str) -> int:
    nadane = 0
    with psycopg.connect(os.environ.get("DANACO_LEX_DSN", "dbname=lex")) as polaczenie:
        while True:
            with polaczenie.cursor() as kur:
                kur.execute(
                    f"""SELECT a.id, p.skrot, a.rok, a.pozycja
                          FROM {SCHEMAT}.akt_resortowy a
                          JOIN {SCHEMAT}.publikator p ON p.id = a.publikator_id
                         WHERE a.bieg = %s AND a.danacolex_nr IS NULL
                         ORDER BY p.skrot, a.rok, a.pozycja
                         LIMIT %s""",
                    (bieg, PARTIA),
                )
                partia = kur.fetchall()
                if not partia:
                    break
                for akt_id, skrot, rok, pozycja in partia:
                    kur.execute("SELECT nextval('wspolne.danacolex_nr_seq')")
                    nr = kur.fetchone()[0]
                    kur.execute(
                        "INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela,"
                        " klucz, adres_trwaly)"
                        " VALUES (%s, 'akt_resortowy', %s, 'akt_resortowy', %s, %s)",
                        (nr, SCHEMAT, akt_id, f"/dzienniki-resortowe/{skrot}/{rok}/{pozycja}"),
                    )
                    kur.execute(
                        f"UPDATE {SCHEMAT}.akt_resortowy SET danacolex_nr = %s WHERE id = %s",
                        (str(nr), akt_id),
                    )
                    nadane += 1
            polaczenie.commit()
            print(f"nadane: {nadane}", flush=True)
    return nadane


def sprawdz(bieg: str) -> int:
    with psycopg.connect(os.environ.get("DANACO_LEX_DSN", "dbname=lex")) as polaczenie, polaczenie.cursor() as kur:
        kur.execute(
            f"SELECT count(*), count(danacolex_nr) FROM {SCHEMAT}.akt_resortowy WHERE bieg = %s",
            (bieg,),
        )
        aktow, z_numerem = kur.fetchone()
        kur.execute(
            "SELECT count(*) FROM wspolne.indeks i"
            f" JOIN {SCHEMAT}.akt_resortowy a ON a.id = i.klucz"
            " WHERE i.rodzaj = 'akt_resortowy' AND a.bieg = %s",
            (bieg,),
        )
        w_indeksie = kur.fetchone()[0]
        # Sama rownosc trzech liczb nie mowi, ktory stan zaszedl. Akt bez numeru to
        # KOLEJKA - ladowacz jeszcze pracuje i nic zlego sie nie dzieje. Akt
        # z numerem i bez wiersza rejestru to UBYTEK: adres trwaly zajal inny wiersz,
        # a ON CONFLICT DO NOTHING to przemilczal. Pomylenie tych dwoch stanow
        # kosztowalo dwie pomylki w jednym dniu.
        stan = wsp.rozjazd_numerowania(kur, SCHEMAT, "akt_resortowy",
                                       "akt_resortowy", "danacolex_nr")
    print(f"akty: {aktow}, z numerem: {z_numerem}, w rejestrze: {w_indeksie}")
    print(wsp.opisz_rozjazd(stan, SCHEMAT), flush=True)
    return 1 if stan["ubytek"] else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bieg", required=True)
    parser.add_argument("--sprawdz", action="store_true")
    args = parser.parse_args()
    if args.sprawdz:
        return sprawdz(args.bieg)
    nadaj(args.bieg)
    return sprawdz(args.bieg)


if __name__ == "__main__":
    sys.exit(main())
