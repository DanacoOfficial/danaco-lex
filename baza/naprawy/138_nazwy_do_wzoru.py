#!/usr/bin/env python3
"""Nazwa pliku wraca do wzoru gałęzi: odcisk treści zamiast przyrostka `-2`.

Dawne biegi, natrafiając na zajętą nazwę, dokładały licznik (`…_2020-03-10-2.txt`).
Umowa biblioteki mówi inaczej: przy zbiegu nazw rozstrzyga **odcisk treści**
(`…_2020-03-10_1a2b3c4d.txt`), bo licznik nie mówi nic o dokumencie i wyczerpuje się
przy setkach pozycji. Ten bieg przemianowuje takie pliki.

Rusza wyłącznie pliki **bez numeru DanacoLex** — plik, który baza zna pod nazwą,
zostaje nietknięty (`kontrola/pliki_orzeczen.py` porównuje nazwy z bazą).

    python-lex baza/naprawy/138_nazwy_do_wzoru.py --na-sucho
    python-lex baza/naprawy/138_nazwy_do_wzoru.py --wykonaj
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
WYKAZ = miejsca.roboczy("biblioteka") / "UMOWA-BIBLIOTEKI.tsv"
REJESTR = miejsca.roboczy("biblioteka") / "NAZWY-DO-WZORU-20260921.tsv"
# `<cokolwiek>_<data>-<licznik>.txt` — licznik przyklejony do daty dywizem.
W_LICZNIK = re.compile(r"^(?P<trzon>.+_\d{4}-\d{2}-\d{2})-(?P<licznik>\d{1,3})\.txt$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--wykaz", type=Path, default=WYKAZ)
    arg = a.parse_args()

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with arg.wykaz.open(encoding="utf-8") as wejscie, REJESTR.open("w", encoding="utf-8") as rej:
        next(wejscie)
        rej.write("plik\tnazwa_docelowa\n")
        for wiersz in wejscie:
            czesci = wiersz.rstrip("\n").split("\t")
            if len(czesci) < 2 or czesci[1] != "nazwa-poza-wzorem":
                continue
            sciezka = BIBLIOTEKA / czesci[0]
            if not sciezka.is_file():
                liczby["pliku-nie-ma"] += 1
                continue
            m = W_LICZNIK.match(sciezka.name)
            if not m:
                liczby["nie-licznik"] += 1
                continue
            tresc = sciezka.read_bytes()
            odcisk = hashlib.blake2b(tresc[:2000], digest_size=4).hexdigest()
            cel = sciezka.with_name(f"{m.group('trzon')}_{odcisk}.txt")
            if cel.exists():
                liczby["nazwa-zajeta"] += 1
                continue
            liczby["przemianowany"] += 1
            rej.write(f"{czesci[0]}\t{cel.name}\n")
            if arg.wykonaj:
                os.replace(sciezka, cel)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:20} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
