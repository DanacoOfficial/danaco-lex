#!/usr/bin/env python3
"""Zestawienie trzech liczb dla kazdej galezi skladu: pliki, wiersze, rejestr.

Reguła obszaru mówi: sprawdzianem jest zestawienie liczb, nie brak komunikatu
o błędzie. Ten skrypt liczy je wszystkie naraz, żeby rozjazd dowolnej gałęzi
był widoczny jednym spojrzeniem.

Uwaga dla aktów centralnych: identyfikatorem jest ELI wydawcy, nie para
(rok, pozycja) — w rocznikach sprzed 1950 pozycje numerowano w obrebie numeru
dziennika, wiec para jest niejednoznaczna. Opisane w ADRES-POZYCJI-PRZED-1950.md.

    python-lex kontrola/zgodnosc_galezi.py
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import psycopg

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla_biblioteka" / "akty"
_spec_n = importlib.util.spec_from_file_location("nazwy", KORZEN / "baza" / "nazwy_galezi.py")
nazwy = importlib.util.module_from_spec(_spec_n)
_spec_n.loader.exec_module(nazwy)
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")

GALEZIE = [
    ("Dz.U. i M.P.", ["DzU", "MP"],
     "select count(*) from akty.akt",
     "select count(*) from wspolne.indeks where rodzaj='akt'"),
    ("Prawo miejscowe", ["DzUrzWoj"],
     "select count(*) from prawo_miejscowe_budowa.akt_miejscowy",
     "select count(*) from wspolne.indeks where rodzaj='akt_miejscowy'"),
    ("Prawo UE", ["DzUrzUE"],
     "select count(*) from prawo_ue_budowa.akt_ue",
     "select count(*) from wspolne.indeks where rodzaj='akt_ue'"),
    ("Dzienniki resortowe", ["DzUrzMin", "DzUrzCentr"],
     "select count(*) from dzienniki_resortowe_budowa.akt_resortowy",
     "select count(*) from wspolne.indeks where rodzaj='akt_resortowy'"),
    ("Samorządy zawodowe", ["SamorzadZaw"],
     "select count(*) from samorzady_budowa.akt",
     "select count(*) from wspolne.indeks where rodzaj='akt_samorzadu'"),
]


def main() -> int:
    with psycopg.connect(DSN) as pol:
        print(f"{'gałąź':<22}{'pliki':>12}{'baza':>12}{'rejestr':>12}   stan")
        print("-" * 72)
        for nazwa, katalogi, sql_baza, sql_rejestr in GALEZIE:
            # Skrót publikatora zostaje w nazwie pliku; katalog nosi pełną nazwę.
            sciezki = [SKLAD / nazwy.katalog(k) for k in katalogi]
            pliki = sum(sum(1 for _ in s.rglob("*.txt")) for s in sciezki if s.is_dir())
            with pol.cursor() as kur:
                kur.execute(sql_baza)
                baza = kur.fetchone()[0]
                kur.execute(sql_rejestr)
                rejestr = kur.fetchone()[0]
            zgodne = (pliki == baza == rejestr)
            stan = "zgodne" if zgodne else f"rozjazd {max(pliki,baza,rejestr)-min(pliki,baza,rejestr)}"
            print(f"{nazwa:<22}{pliki:>12,}{baza:>12,}{rejestr:>12,}   {stan}".replace(",", " "))
    return 0


if __name__ == "__main__":
    sys.exit(main())
