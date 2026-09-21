#!/usr/bin/env python3
"""Odcisk treści w nazwie nie może udawać numeru DanacoLex.

Nazwa pliku orzeczenia kończy się numerem DanacoLex (`…_2015-11-16_1095132.txt`).
Przy zbiegu nazw w to samo miejsce wchodzi odcisk treści zapisany szesnastkowo — a taki
odcisk bywa złożony wyłącznie z cyfr (`…_2013-02-01_90267158.txt`) i wtedy kontrola
`kontrola/pliki_orzeczen.py` czyta go jako numer, którego baza nie zna. Po naprawach 138
i 139 takich nazw zrobiło się 778.

Ten bieg poprzedza taki odcisk znacznikiem `odc-`, więc nazwa znów mówi prawdę:
`…_2013-02-01_odc-90267158.txt`. Rusza wyłącznie pliki, których metryczka **nie ma**
numeru DanacoLex albo ma inny niż liczba w nazwie — pliku, który baza zna pod nazwą,
nie tyka.

    python-lex baza/naprawy/140_odcisk_nie_udaje_numeru.py --na-sucho
    python-lex baza/naprawy/140_odcisk_nie_udaje_numeru.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALEZIE = ("orzeczenia", "interpretacje-podatkowe")
REJESTR = miejsca.roboczy("biblioteka") / "ODCISK-NIE-UDAJE-NUMERU-20260921.tsv"
# `<cokolwiek>_<data>_<same cyfry>.txt` — liczba na końcu nazwy.
W_LICZBA = re.compile(
    r"^(?P<trzon>.+_(?:\d{4}-\d{2}-\d{2}|bez-daty))_(?P<liczba>\d{6,20})\.txt$")
W_NUMER = re.compile(r"^DanacoLex:\s*(\d*)\s*$", re.MULTILINE)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rej:
        rej.write("plik\tnazwa_docelowa\n")
        for galaz in GALEZIE:
            for korzen, _kat, nazwy in os.walk(BIBLIOTEKA / galaz):
                for nazwa in sorted(nazwy):
                    m = W_LICZBA.match(nazwa)
                    if not m:
                        continue
                    sciezka = Path(korzen) / nazwa
                    with sciezka.open(encoding="utf-8", errors="replace") as plik:
                        naglowek = plik.read(2000)
                    numer = W_NUMER.search(naglowek)
                    if numer and numer.group(1) == m.group("liczba"):
                        liczby["numer-zgodny-z-metryczka"] += 1
                        continue
                    if numer and numer.group(1):
                        liczby["numer-inny-niz-w-nazwie"] += 1
                        continue
                    cel = sciezka.with_name(f"{m.group('trzon')}_odc-{m.group('liczba')}.txt")
                    if cel.exists():
                        liczby["nazwa-zajeta"] += 1
                        continue
                    liczby["przemianowany"] += 1
                    rej.write(f"{sciezka.relative_to(BIBLIOTEKA)}\t{cel.name}\n")
                    if arg.wykonaj:
                        os.replace(sciezka, cel)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:28} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
