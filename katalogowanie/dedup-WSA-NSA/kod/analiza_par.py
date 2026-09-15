#!/usr/bin/env python3
"""Rozkłady par po etapie 3 — do decyzji o progach i warstwach próby (tylko odczyt)."""
import json, sys
from collections import Counter
P = sys.argv[1]
c = Counter()
jbin = Counter()
for w in open(f"{P}/pary.jsonl", "rb"):
    p = json.loads(w)
    t = p["tresc"]
    if t is None:
        continue
    sp = "+".join(sorted(p["sprz"])) or "brak"
    c[f"tor{p['tor']}|{t}|sprz={sp}|dup={p['duplikat']}"] += 1
    if p["duplikat"]:
        c[f"DUP|organy={p['oa']}-{p['ob']}"] += 1
        c[f"DUP|kanaly={'-'.join(sorted([p['za'], p['zb']]))}"] += 1
        if "data-z-naglowka-rozna" in p["znaczniki"]:
            c[f"DUP|data-z-naglowka-rozna|{t}"] += 1
        if t == "podobienstwo-0.95":
            jbin[f"{min(p['j'], 0.9999):.2f}"] += 1
        c[f"DUP|cyfry_roznica>0|{t}|{p.get('cyfry_roznica', 0) > 0}"] += 1
        c[f"DUP|kadlubek_w_parze|{min(p['zna'], p['znb']) < 500}"] += 1
    elif sp == "sygnatura-wlasna-rozna":
        c[f"TYLKO_SYG|tor{p['tor']}|{t}|kanaly={'-'.join(sorted([p['za'], p['zb']]))}"] += 1
        c[f"TYLKO_SYG|n<1000|{min(p['na'], p['nb']) < 1000}"] += 1
for k, v in sorted(c.items()):
    print(v, k)
print("J podobienstwo duplikatow:", sorted(jbin.items()))
