#!/usr/bin/env python3
"""Kontrola orzeczenia-wykaz-v4.jsonl: wiersze, zrodla, unikalnosc danaco_id, zakres nowych id."""
import json, sys
from collections import Counter
P = sys.argv[1]; zr = Counter(); org = Counter(); ids = set(); dubl = 0; brak = 0; n = 0; mx = 0; nowe = Counter()
for l in open(P, encoding="utf-8"):
    if not l.strip(): continue
    n += 1; r = json.loads(l)
    zr[r.get("zrodlo_pozycji") or "stara-baza"] += 1; org[r.get("organ")] += 1
    d = r.get("danaco_id")
    if d is None: brak += 1; continue
    if d in ids: dubl += 1
    ids.add(d); mx = max(mx, d)
    if d >= 170_020_554: nowe[r.get("zrodlo_pozycji")] += 1
print(json.dumps({"wierszy": n, "unikalnych_danaco_id": len(ids), "duplikaty_id": dubl, "bez_id": brak, "max_danaco_id": mx,
                  "per_zrodlo": dict(zr.most_common()), "nowe_id_per_zrodlo": dict(nowe.most_common()),
                  "top_organy": dict(org.most_common(12))}, ensure_ascii=False, indent=1))
