#!/usr/bin/env python3
"""Zestawienie wynikow autotez sciagnietych z poda: statusy, dlugosci, flagi, proby.

Uzycie: python podsumuj_wyniki.py <katalog z plikami tezy-NNNN-RR.jsonl>
"""
import collections
import glob
import json
import os
import statistics
import sys


def main():
    katalog = sys.argv[1]
    pliki = sorted(f for f in glob.glob(os.path.join(katalog, "tezy-*.jsonl")) if "-test" not in f)
    statusy, flagi, proby, organy = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    dlugosci, akty, jednostki = [], collections.Counter(), collections.Counter()
    for p in pliki:
        for w in open(p, encoding="utf-8").read().split("\n"):
            if not w:
                continue
            r = json.loads(w)
            statusy[r["status"]] += 1
            proby[r["proby"]] += 1
            organy[r["organ"]] += 1
            for f in r.get("flagi") or []:
                flagi[f] += 1
            if r["status"] == "gotowa":
                dlugosci.append(r.get("liczba_znakow_tezy") or 0)
                akty[(r.get("akt_prawny") or "")[:70]] += 1
                jednostki[r.get("jednostka_redakcyjna") or ""] += 1
    razem = sum(statusy.values())
    wynik = {
        "plikow": len(pliki), "tez": razem, "statusy": dict(statusy), "proby": dict(proby), "organy": dict(organy),
        "flagi": dict(flagi.most_common()),
        "dlugosc": {"mediana": statistics.median(dlugosci), "min": min(dlugosci), "max": max(dlugosci),
                    "w_limicie_500_1100": sum(500 <= d <= 1100 for d in dlugosci),
                    "ponizej_500": sum(d < 500 for d in dlugosci), "powyzej_1100": sum(d > 1100 for d in dlugosci)} if dlugosci else {},
        "akty_top": akty.most_common(10), "jednostki_top": jednostki.most_common(10),
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
