#!/usr/bin/env python3
"""Podgląd losowych par z wybranej warstwy: metryka i fragmenty obu tekstów (tylko odczyt)."""
import json, random, sys, os
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_dup import KATALOG_ORZ, wiersze_zst
import normalizacja as N
P, warunek, ile = sys.argv[1], sys.argv[2], int(sys.argv[3])
dl = int(sys.argv[4]) if len(sys.argv) > 4 else 700
rnd = random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 7)
war = eval("lambda p: " + warunek)
pula = []
n = 0
for w in open(f"{P}/pary.jsonl", "rb"):
    p = json.loads(w)
    if war(p):
        n += 1
        if len(pula) < ile:
            pula.append(p)
        else:
            k = rnd.randrange(n)
            if k < ile:
                pula[k] = p
print("w warstwie:", n)
ids = {x for p in pula for x in (p["a"], p["b"])}
rek = {}
for w in open(f"{P}/rekordy.jsonl", "rb"):
    r = json.loads(w)
    if r["id"] in ids:
        rek[r["id"]] = r
pl = defaultdict(set)
for r in rek.values():
    pl[r["plik"]].add(r["nr"])
tek = {}
for plik, nry in pl.items():
    for nr, w in enumerate(wiersze_zst(f"{KATALOG_ORZ}/{plik}")):
        if nr in nry:
            d = json.loads(w); tek[d["danaco_id"]] = d["tekst"] or ""
for p in pula:
    print("=" * 100)
    print({k: p[k] for k in ("a", "b", "tor", "tresc", "j", "sprz", "znaczniki", "na", "nb", "cyfry_roznica")})
    for x in (p["a"], p["b"]):
        r = rek[x]
        print(f"--- {x} {r['zrodlo']} {r['plik']} syg={r['syg']} nagl={r['syg_nagl']} data={r['data']} od={r['od']} sad={r['sad']} rodzaj={r['rodzaj_surowy']} zn={r['zn']}")
        k, _, _ = N.wydziel_korpus(tek[x])
        print(repr(tek[x][:dl]))
