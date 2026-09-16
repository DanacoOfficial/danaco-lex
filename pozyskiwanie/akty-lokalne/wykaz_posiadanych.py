#!/usr/bin/env python3
"""Wykaz kluczy aktow obecnych w skladzie glownym, do wyslania na VPS.

Bieg na VPS-ie nie widzi skladu glownego i bez tego wykazu pobiera po raz drugi to,
co juz mamy. Postac wiersza: <wojewodztwo>/<rok>/<klucz>.
"""
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "DzUrzWoj"
CEL = KORZEN / "dzienniki" / "prawo-miejscowe-posiadane.txt"


def main() -> int:
    wybrane = sys.argv[1:]
    n = 0
    with CEL.open("w", encoding="utf-8") as f:
        for kat_woj in sorted(SKLAD.iterdir()):
            if not kat_woj.is_dir() or (wybrane and kat_woj.name not in wybrane):
                continue
            przedrostek = f"DzUrzWoj-{kat_woj.name}_"
            for kat_rok in sorted(x for x in kat_woj.iterdir() if x.is_dir()):
                for plik in kat_rok.glob("*.txt"):
                    klucz = plik.stem.replace(przedrostek + kat_rok.name + "_", "")
                    f.write(f"{kat_woj.name}/{kat_rok.name}/{klucz}\n")
                    n += 1
    print(f"{CEL}: {n} kluczy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
