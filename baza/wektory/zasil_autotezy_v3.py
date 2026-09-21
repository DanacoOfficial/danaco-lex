#!/usr/bin/env python3
"""Dosypka punktów autotez do kolekcji `lex_tezy_v3`.

Kolekcja stoi i nie jest zakładana na nowo — dosypka wysyła wyłącznie punkty
o identyfikatorach `autoteza.nr`, rozłącznych z numerami tez, więc istniejące
147 003 punkty pozostają nietknięte. Powtórzony bieg nadpisuje własne punkty
tą samą treścią (upsert po identyfikatorze), nie mnoży ich.

    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/zasil_autotezy_v3.py --wykonaj
    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/zasil_autotezy_v3.py --usun-dosypke
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests

TU = Path(__file__).resolve().parent
sys.path.insert(0, str(TU))

from zasil_qdrant import QDRANT, zasil  # noqa: E402

KOLEKCJA = "lex_tezy_v3"
W = TU.parents[1] / "zrodla_biblioteka" / "wyciag" / "wektory"
ETYKIETY = W / "etykiety-autotezy3-v2.jsonl"
WEKTORY = W / "wektory-autotezy3-v2.f32"


def numery() -> list[int]:
    return [json.loads(w)["nr"] for w in ETYKIETY.open(encoding="utf-8") if w.strip()]


def stan() -> int:
    odp = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=30).json()
    return odp["result"]["points_count"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--usun-dosypke", action="store_true",
                    help="cofnięcie: kasuje z kolekcji punkty o numerach autotez")
    a = ap.parse_args()

    if a.usun_dosypke:
        nry = numery()
        odp = requests.post(f"{QDRANT}/collections/{KOLEKCJA}/points/delete?wait=true",
                            json={"points": nry}, timeout=600)
        if odp.status_code != 200:
            sys.exit(f"Qdrant odmówił kasowania: {odp.status_code} {odp.text[:200]}")
        print(json.dumps({"skasowanych_numerow": len(nry), "punkty_po": stan()}))
        return 0

    przed = stan()
    print(f"{KOLEKCJA}: punktów przed dosypką {przed}", flush=True)
    if not a.wykonaj:
        print(json.dumps({"etykiet": len(numery()),
                          "wektorow_bajtow": WEKTORY.stat().st_size,
                          "punkty_przed": przed, "sucho": True}))
        return 0
    wyslane = zasil(KOLEKCJA, ETYKIETY, WEKTORY)
    print(json.dumps({"wyslanych": wyslane, "punkty_przed": przed,
                      "punkty_po": stan()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
