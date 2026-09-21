#!/usr/bin/env python3
"""Odcisk treści w nazwie nie może udawać numeru DanacoLex.

Nazwa pliku orzeczenia kończy się numerem DanacoLex (`…_2015-11-16_1095132.txt`).
Przy zbiegu nazw w to samo miejsce wchodzi odcisk treści zapisany szesnastkowo — a taki
odcisk bywa złożony wyłącznie z cyfr (`…_2013-02-01_90267158.txt`) i wtedy kontrola
`kontrola/pliki_orzeczen.py` czyta go jako numer, którego baza nie zna. Po naprawach 138
i 139 takich nazw zrobiło się 778.

Ten bieg poprzedza taki odcisk znacznikiem `odc-`, więc nazwa znów mówi prawdę:
`…_2013-02-01_odc-90267158.txt`. Rusza **wyłącznie** pliki, w których liczba z nazwy
**jest** odciskiem treści — sprawdzonym, nie domyślonym: osiem znaków i zgodność z
`blake2b` pierwszych dwóch tysięcy znaków. Numer DanacoLex w nazwie zostaje nietknięty,
nawet gdy metryczka nazywa go inaczej (`Identyfikator Danaco`, `Danaco ID`) albo nie ma
go wcale — próba z 21.09.2026 pokazała, że 297 z 300 takich liczb to numery, nie odciski.

    python-lex baza/naprawy/140_odcisk_nie_udaje_numeru.py --na-sucho
    python-lex baza/naprawy/140_odcisk_nie_udaje_numeru.py --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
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
# Odcisk to dokładnie osiem znaków szesnastkowych; liczba dłuższa nigdy nie jest odciskiem.
W_LICZBA = re.compile(
    r"^(?P<trzon>.+_(?:\d{4}-\d{2}-\d{2}|bez-daty))_(?P<liczba>\d{8})\.txt$")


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
                    bajty = sciezka.read_bytes()
                    odciski = {
                        hashlib.blake2b(bajty[:2000], digest_size=4).hexdigest(),
                        hashlib.blake2b(
                            bajty.decode("utf-8", "replace")[:2000].encode("utf-8"),
                            digest_size=4).hexdigest(),
                    }
                    if m.group("liczba") not in odciski:
                        # Liczba nie jest odciskiem — to numer DanacoLex. Zostaje.
                        liczby["numer-nie-odcisk"] += 1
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
