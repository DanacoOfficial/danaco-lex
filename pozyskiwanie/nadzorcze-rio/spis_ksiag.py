#!/usr/bin/env python3
"""Odtworzenie spisu `_ksiegi/NNNN.pozycje` z wykazu wojewodztwa.

Pobieracz dopisywal pozycje do spisu tylko wtedy, gdy sam sciagal ksiege.
Pozycja zgloszona pozniej, gdy ksiega juz lezala na dysku, konczyla sie stanem
`juz` i do spisu nie trafiala — rozcinanie jej nie widzialo. Spis nie jest
dziennikiem pobierania, tylko wykazem zawartosci ksiegi, wiec budujemy go
z `_wykaz.json`: kazda pozycja o danym `JournalNumber` nalezy do tej ksiegi.

    python3 pozyskiwanie/nadzorcze-rio/spis_ksiag.py
"""
from __future__ import annotations

import collections
import glob
import json
import os

ZRODLA = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne"


def main() -> None:
    spisane = ksiag = 0
    for dzial in ("nadzorcze", "rio"):
        for wykaz in sorted(glob.glob(os.path.join(ZRODLA, dzial, "*", "_wykaz.json"))):
            katalog = os.path.dirname(wykaz)
            zawartosc = collections.defaultdict(set)
            for p in json.load(open(wykaz, encoding="utf-8")).get("pozycje", []):
                rok, poz, ksiega = p.get("Year"), p.get("Position"), p.get("JournalNumber") or 0
                if rok and poz and ksiega:
                    zawartosc[(int(rok), int(ksiega))].add(int(poz))
            for (rok, ksiega), pozycje in zawartosc.items():
                kat = os.path.join(katalog, str(rok), "_ksiegi")
                if not os.path.exists(os.path.join(kat, f"{ksiega:04d}.txt")):
                    continue
                spis = os.path.join(kat, f"{ksiega:04d}.pozycje")
                stare = set()
                if os.path.exists(spis):
                    stare = {int(x) for x in open(spis).read().split() if x.isdigit()}
                pelne = sorted(stare | pozycje)
                with open(spis + ".tmp", "w") as f:
                    f.write("".join(f"{x}\n" for x in pelne))
                os.replace(spis + ".tmp", spis)
                ksiag += 1
                spisane += len(pelne) - len(stare)
    print(f"ksiag: {ksiag}   pozycji dopisanych: {spisane}")


if __name__ == "__main__":
    main()
