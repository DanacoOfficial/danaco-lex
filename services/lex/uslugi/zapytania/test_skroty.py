#!/usr/bin/env python3
"""Sprawdzian warstwy rdzeni w `skroty.py` — zapytanie w przypadku zależnym.

Rozbiór podaje słownikowi frazę tak, jak napisał ją prawnik: „art. 1 ustawy
o Policji", „art. 32 Konstytucji RP". Przed warstwą rdzeni żadna z tych postaci
nie rozwiązywała się do aktu i zapytanie adresowane spadało na tor wektorowy.

Uruchomienie:

    /danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 uslugi/zapytania/test_skroty.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi.zapytania import skroty

# Fraza z zapytania → oczekiwane ELI. Imienniki celowo w zestawie: „ordynacji
# podatkowej" ma prowadzić do aktu z 1997 r., nie do uchylonego z 1934 r.
ROZWIAZUJA = {
    "ustawy o Policji": "DU/1990/179",
    "ustawa o Policji": "DU/1990/179",
    "Konstytucji RP": "DU/1997/483",
    "Konstytucja RP": "DU/1997/483",
    "kodeksu cywilnego": "DU/1964/93",
    "kodeksu postępowania cywilnego": "DU/1964/296",
    "kodeksu karnego": "DU/1997/553",
    "kodeksu karnego wykonawczego": "DU/1997/557",
    "ordynacji podatkowej": "DU/1997/926",
    "prawa bankowego": "DU/1997/939",
    "prawa budowlanego": "DU/1994/414",
    "prawa o ruchu drogowym": "DU/1997/602",
    "ustawy o podatkach i opłatach lokalnych": "DU/1991/31",
    "ustawy o ochronie konkurencji i konsumentów": "DU/2007/331",
}

# Postaci kodowe — warstwa rdzeni nie ma prawa ich zepsuć.
BEZ_ZMIAN = {
    "kc": "DU/1964/93",
    "kpc": "DU/1964/296",
    "kk": "DU/1997/553",
    "ppsa": "DU/2002/1270",
    "kkw": "DU/1997/557",
    "OP": "DU/1997/926",
}


def main() -> int:
    bledy = []
    for zestaw, nazwa in ((ROZWIAZUJA, "przypadek zależny"), (BEZ_ZMIAN, "postać kodowa")):
        for fraza, oczekiwane in zestaw.items():
            wynik = skroty.rozwiaz(fraza)
            otrzymane = wynik.eli if wynik else None
            if otrzymane != oczekiwane:
                bledy.append(f"{nazwa}: {fraza!r} → {otrzymane} zamiast {oczekiwane}")

    # Skrót spoza korpusu ma być nazwany wprost, a nie rozwiązany na siłę.
    rodo = skroty.rozwiaz("RODO")
    if not rodo or rodo.droga != "poza-korpusem":
        bledy.append(f"RODO → {rodo}, oczekiwano drogi „poza-korpusem”")

    prob = len(ROZWIAZUJA) + len(BEZ_ZMIAN) + 1
    for b in bledy:
        print(f"BŁĄD  {b}")
    print(f"prób: {prob} · błędów: {len(bledy)}")
    return 1 if bledy else 0


if __name__ == "__main__":
    raise SystemExit(main())
