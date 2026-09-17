#!/usr/bin/env python3
"""Paczka korekcyjna: 1 229 orzeczen z bledem galezi. paczki_autotez.py czyta wykaz jako TSV
(csv.DictReader, tab) — buduje TSV z wierszy v4 (pola skalarne jako kolumny, zlozone jako JSON)."""
import csv, json, subprocess, sys
K = "katalogowanie/autotezy/paczka-korekcyjna-galezi"
ids = {json.loads(l)["danaco_id"] for l in open("katalogowanie/autotezy/weryfikacja-paczki/blad-galezi-do-ekstrakcji.jsonl", encoding="utf-8") if l.strip()}
wiersze = []
for l in open("zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl", encoding="utf-8"):
    if l.strip():
        r = json.loads(l)
        if r.get("danaco_id") in ids: wiersze.append(r)
kol = sorted({k for r in wiersze for k in r})
with open(f"{K}/wykaz-1229.tsv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=kol, delimiter="\t", extrasaction="ignore")
    w.writeheader()
    for r in wiersze:
        w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else ("" if v is None else v)) for k, v in r.items()})
print("mini-wykaz TSV:", len(wiersze), "z", len(ids), "id; kolumn:", len(kol), flush=True)
r = subprocess.run([sys.executable, "katalogowanie/paczki_autotez.py", f"{K}/wykaz-1229.tsv", f"{K}/paczki"], capture_output=True, text=True)
print("paczki_autotez rc", r.returncode); print(r.stdout[-1500:]); print(r.stderr[-1500:])
