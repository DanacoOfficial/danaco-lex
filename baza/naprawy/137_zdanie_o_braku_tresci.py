#!/usr/bin/env python3
"""Zdanie o braku treści mówi prawdę: teza albo sama metryczka.

Naprawa 135 wstawiła w pliki z pustą sekcją `Treść:` zdanie „Treści nie ma u źródła —
źródłem tej pozycji jest teza." To zdanie jest prawdziwe dla plików tezowych, a w 1 137
plikach tezy nie ma wcale: baza zna tę pozycję wyłącznie z metryczki (sygnatura, sąd,
data). Tam zdanie brzmi inaczej i nie powołuje się na tezę, której nie ma.

    python-lex baza/naprawy/137_zdanie_o_braku_tresci.py --na-sucho
    python-lex baza/naprawy/137_zdanie_o_braku_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import re
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
WYKAZ = miejsca.roboczy("biblioteka") / "UMOWA-DOCIAGNIETA-20260921.tsv"
REJESTR = miejsca.roboczy("biblioteka") / "ZDANIE-O-BRAKU-TRESCI-20260921.tsv"
Z_TEZA = "Treści nie ma u źródła — źródłem tej pozycji jest teza."
BEZ_TEZY = "Treści nie ma u źródła — baza zna tę pozycję wyłącznie z metryczki."


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--wykaz", type=Path, default=WYKAZ)
    arg = a.parse_args()

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with arg.wykaz.open(encoding="utf-8") as wejscie, REJESTR.open("w", encoding="utf-8") as rej:
        next(wejscie)
        rej.write("plik\tzdanie\n")
        for wiersz in wejscie:
            czesci = wiersz.rstrip("\n").split("\t")
            if len(czesci) < 2 or czesci[1] != "jawny-brak-tresci":
                continue
            sciezka = BIBLIOTEKA / czesci[0]
            if not sciezka.is_file():
                liczby["pliku-nie-ma"] += 1
                continue
            tekst = sciezka.read_text(encoding="utf-8", errors="replace")
            if Z_TEZA not in tekst:
                liczby["bez-zdania-135"] += 1
                continue
            if re.search(r"^Teza:", tekst, re.MULTILINE):
                liczby["zdanie-prawdziwe-teza-jest"] += 1
                continue
            liczby["poprawione-na-bez-tezy"] += 1
            rej.write(f"{czesci[0]}\tbez-tezy\n")
            if arg.wykonaj:
                sciezka.write_text(tekst.replace(Z_TEZA, BEZ_TEZY), encoding="utf-8")

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:30} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
