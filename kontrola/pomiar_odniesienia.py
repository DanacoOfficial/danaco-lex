#!/usr/bin/env python3
"""Pomiar wyszukiwania na zbiorze odniesienia.

Dwie miary, obie na numerach DanacoLex:
  trafienie@10  — czy oczekiwana jednostka jest w pierwszej dziesiątce,
  czystość      — jaka część wyników pochodzi z aktu tego samego działu prawa.

Dział prawa wyniku ustalamy po akcie: zbiór odniesienia zna przypisanie ELI →
dział, więc wynik spoza tego wykazu liczy się jako obcy. To jest miara wprost z
warunku Operatora: pytanie z prawa karnego nie ma prawa zwracać przepisu cywilnego.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
ZBIOR = KORZEN / "kontrola" / "zapytania-odniesienia.tsv"
WYNIK = KORZEN / "kontrola" / "pomiar-odniesienia.json"
USLUGA = "http://127.0.0.1:8713/zapytanie"
LIMIT = 10
R_NR = re.compile(r"(\d+)")


def pytaj(tekst: str) -> list[dict]:
    dane = json.dumps({"tekst": tekst, "limit": LIMIT, "zlozenie": False}).encode()
    zad = urllib.request.Request(USLUGA, data=dane,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(zad, timeout=120) as odp:
        return json.loads(odp.read()).get("wyniki", [])


def main() -> int:
    wiersze = list(csv.DictReader(ZBIOR.open(encoding="utf-8"), delimiter="\t"))
    eli_dzial = {w["eli"]: w["dzial"] for w in wiersze}
    trafione = 0
    pozycje: list[int] = []
    obce = 0
    wynikow = 0
    po_dziale: dict[str, list[int]] = defaultdict(list)
    bledy: list[str] = []
    for i, w in enumerate(wiersze, 1):
        try:
            wyniki = pytaj(w["pytanie"])
        except Exception as blad:
            bledy.append(f"{w['jednostka_nr']}: {type(blad).__name__}: {blad}")
            continue
        oczek = w["jednostka_nr"]
        miejsce = None
        for poz, r in enumerate(wyniki, 1):
            nr = R_NR.search(r.get("nr") or "")
            if nr and str(int(nr.group(1))) == oczek:
                miejsce = poz
                break
            wynikow += 1
            if eli_dzial.get(r.get("eli"), w["dzial"]) != w["dzial"]:
                obce += 1
        if miejsce:
            trafione += 1
            pozycje.append(miejsce)
            po_dziale[w["dzial"]].append(1)
        else:
            po_dziale[w["dzial"]].append(0)
        if i % 25 == 0:
            print(f"{i}/{len(wiersze)} · trafień {trafione}", flush=True)
    wynik = {
        "zapytan": len(wiersze),
        "trafienie_10": round(trafione / max(1, len(wiersze)), 4),
        "srednie_miejsce_trafienia": round(sum(pozycje) / max(1, len(pozycje)), 2),
        "udzial_wynikow_z_obcego_dzialu": round(obce / max(1, wynikow), 4),
        "wedle_dzialu": {d: round(sum(v) / len(v), 3) for d, v in sorted(po_dziale.items())},
        "bledy": bledy[:20],
    }
    WYNIK.write_text(json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
