#!/usr/bin/env python3
"""Akty, które muszą mieć jednostki redakcyjne, a w treści ich nie oznaczają.

Ustawa, rozporządzenie, dekret, kodeks i konstytucja dzielą się na artykuły albo
paragrafy; publikator zawsze je oznacza. Część plików biblioteki powstała ze zrzutu
strony wydawcy, który oznaczeń nie oddał: jest tekst kolejnych jednostek, nie ma
numerów. Podział bywa wtedy zapisany wyłącznie w drzewie nawigacji strony
(`var tree = [ … ]`) dołożonym na końcu pliku — i to jedyny ślad, po którym da się
numery odtworzyć.

Kontrola liczy i wypisuje wykaz; niczego nie zmienia. Wynik idzie do katalogu
biegów (`baza/miejsca.py`), bo wykazy nie leżą w repozytorium.

    python-lex kontrola/akty_bez_oznaczen.py            # całość
    python-lex kontrola/akty_bez_oznaczen.py --galaz dziennik-ustaw
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

AKTY = KORZEN / "zrodla_biblioteka" / "akty"
WYKAZ = miejsca.roboczy("biblioteka") / "AKTY-BEZ-OZNACZEN.tsv"

TYP = re.compile(r"^Typ:\s*(.+)$", re.MULTILINE)
MUSI = re.compile(r"ustaw|rozporz|dekret|kodeks|konstytucj", re.IGNORECASE)
OZNACZENIE = re.compile(r"^\s*(Art\.|Artykuł|§)\s*\d", re.MULTILINE)
DRZEWO = re.compile(r"var\s+tree\s*=\s*\[")


def zbadaj(katalog: str) -> tuple[dict[str, int], list[str]]:
    liczby = {"musi-miec-jednostki": 0, "bez-oznaczen": 0, "bez-oznaczen-z-drzewem": 0,
              "inny-rodzaj": 0}
    wiersze: list[str] = []
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".txt"):
            continue
        sciezka = os.path.join(katalog, nazwa)
        try:
            with open(sciezka, encoding="utf-8", errors="replace") as plik:
                tekst = plik.read()
        except OSError:
            continue
        typ = TYP.search(tekst[:2000])
        if not (typ and MUSI.search(typ.group(1))):
            liczby["inny-rodzaj"] += 1
            continue
        liczby["musi-miec-jednostki"] += 1
        i = tekst.find("Treść:")
        tresc = tekst[i + 6:] if i >= 0 else tekst
        drzewo = DRZEWO.search(tresc)
        korpus = tresc[:drzewo.start()] if drzewo else tresc
        if OZNACZENIE.search(korpus):
            continue
        liczby["bez-oznaczen"] += 1
        if drzewo:
            liczby["bez-oznaczen-z-drzewem"] += 1
        wiersze.append(f"{sciezka}\t{typ.group(1).strip()}\t"
                       f"{'drzewo' if drzewo else ''}\t{len(korpus)}")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--galaz", action="append", help="publikator (domyślnie wszystkie)")
    a.add_argument("--procesy", type=int, default=6)
    a.add_argument("--wykaz", type=Path, default=WYKAZ)
    arg = a.parse_args()

    galezie = arg.galaz or sorted(p.name for p in AKTY.iterdir() if p.is_dir())
    katalogi = [k for galaz in galezie for k, _p, nazwy in os.walk(AKTY / galaz)
                if any(n.endswith(".txt") for n in nazwy)]
    print(f"katalogów: {len(katalogi)}", flush=True)

    suma: dict[str, int] = {}
    arg.wykaz.parent.mkdir(parents=True, exist_ok=True)
    with arg.wykaz.open("w", encoding="utf-8") as out:
        out.write("plik\ttyp\tdrzewo\tznakow_tresci\n")
        with ProcessPoolExecutor(max_workers=arg.procesy) as pula:
            for i, (liczby, wiersze) in enumerate(pula.map(zbadaj, katalogi, chunksize=8), 1):
                for klucz, wartosc in liczby.items():
                    suma[klucz] = suma.get(klucz, 0) + wartosc
                out.writelines(w + "\n" for w in wiersze)
                if i % 2000 == 0:
                    print(f"  {i}/{len(katalogi)}; bez oznaczeń {suma.get('bez-oznaczen', 0)}",
                          flush=True)

    for klucz in sorted(suma):
        print(f"{klucz:24} {suma[klucz]}")
    print(f"wykaz: {arg.wykaz}")
    return 1 if suma.get("bez-oznaczen") else 0


if __name__ == "__main__":
    raise SystemExit(main())
