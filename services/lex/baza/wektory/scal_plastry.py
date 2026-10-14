#!/usr/bin/env python3
"""Sklejenie plastrów wektorów w jeden plik `.f32`.

`licz_wektory_onnx.py` z czwartym argumentem `N/i` liczy plaster i-ty do
własnego pliku. Ten skrypt skleja plastry po kolei i sprawdza, czy razem dają
dokładnie tyle wektorów, ile jest etykiet — plaster niedokończony albo policzony
przy innym podziale zostałby inaczej sklejony po cichu w zły sposób.

    /danaco-server/danaco-projects/danaco-lex/lex-zapytania/srodowisko/bin/python3 baza/wektory/scal_plastry.py tezy 3
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

W = Path(__file__).resolve().parents[1] / "zrodla_biblioteka" / "wyciag" / "wektory"
WYMIAR = 1024


def main() -> int:
    zbior = sys.argv[1]
    ile = int(sys.argv[2])
    etykiet = sum(1 for l in (W / f"etykiety-{zbior}-v2.jsonl").open(encoding="utf-8")
                  if l.strip())
    krok = -(-etykiet // ile)

    plastry = []
    for i in range(ile):
        p = W / f"wektory-{zbior}-v2-p{i}z{ile}.f32"
        if not p.exists():
            sys.exit(f"brak plastra {p.name}")
        mam = p.stat().st_size // (WYMIAR * 4)
        chce = min(krok, etykiet - i * krok)
        if mam != chce:
            sys.exit(f"{p.name}: wektorów {mam}, a plaster ma mieć {chce} — bieg nieskończony")
        plastry.append(p)

    cel = W / f"wektory-{zbior}-v2.f32"
    with cel.open("wb") as wy:
        for p in plastry:
            with p.open("rb") as we:
                while (kawalek := we.read(1 << 24)):
                    wy.write(kawalek)
    razem = cel.stat().st_size // (WYMIAR * 4)
    print(json.dumps({"zbior": zbior, "plastrow": ile, "etykiet": etykiet,
                      "wektorow": razem, "zgodne": razem == etykiet},
                     ensure_ascii=False))
    return 0 if razem == etykiet else 1


if __name__ == "__main__":
    raise SystemExit(main())
