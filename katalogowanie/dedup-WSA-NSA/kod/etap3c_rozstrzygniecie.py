#!/usr/bin/env python3
"""Etap 3c — ponowne rozstrzygnięcie par po zaostrzeniu kryterium (bez ponownego pomiaru).

Użycie: etap3c_rozstrzygniecie.py <katalog_przebiegu>

Pomiary par (podobieństwo, zawieranie, odczyty dat i sygnatur) nie zależą od reguł
rozstrzygnięcia, więc po zaostrzeniu wystarczy przeliczyć decyzję tą samą funkcją
`definicja.rozstrzygnij`, której używa etap 3. Plik pierwotny zostaje jako
`pary-v1.jsonl` — do wglądu, co zaostrzenie zmieniło.
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from definicja import rozstrzygnij  # noqa: E402

P = sys.argv[1]
os.replace(f"{P}/pary.jsonl", f"{P}/pary-v1.jsonl")
licz = Counter()
with open(f"{P}/pary.jsonl", "w", encoding="utf-8") as wy:
    for w in open(f"{P}/pary-v1.jsonl", "rb"):
        p = json.loads(w)
        przed = p["duplikat"]
        rozstrzygnij(p)
        if przed != p["duplikat"]:
            licz[f"zmiana|{przed}->{p['duplikat']}|{p['tresc']}|{'+'.join(p['sprz'])}"] += 1
        licz[f"tor{p['tor']}|duplikat={p['duplikat']}|{p['tresc']}"] += 1
        wy.write(json.dumps(p, ensure_ascii=False) + "\n")
with open(f"{P}/etap3c-podsumowanie.json", "w", encoding="utf-8") as f:
    json.dump(dict(sorted(licz.items())), f, ensure_ascii=False, indent=1)
print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False, indent=1))
