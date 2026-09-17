"""Pomiar: udział cytowań wskazujących orzeczenie o dacie późniejszej niż orzeczenie cytujące.

Wejście: powiazania/orzeczenia_ranga.*.jsonl.zst (id -> data_wyroku, ranga),
         powiazania/orzeczenie_cytuje.*.jsonl.zst
Wyjście: wyniki/08_kierunek_czasu_cytowan.json
"""
import json, glob, subprocess, os, time
from collections import Counter
W = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki")
t0 = time.time()

def wiersze(wzor):
    for plik in sorted(glob.glob(wzor)):
        p = subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE, bufsize=1 << 20)
        for l in p.stdout:
            yield json.loads(l)
        p.wait()

data = {}
ranga = Counter()
for d in wiersze(f"{W}/orzeczenia_ranga.*.jsonl.zst"):
    data[d["id"]] = d.get("data_wyroku")
    ranga[d.get("ranga")] += 1
wynik = {"orzeczen_z_data": sum(1 for v in data.values() if v), "rozklad_rangi": {str(k): v for k, v in ranga.items()}}
spr = pozniej = rowna = brak = petla = 0
roznica_lat = Counter()
for d in wiersze(f"{W}/orzeczenie_cytuje.*.jsonl.zst"):
    c = d.get("cel_id")
    if c is None:
        continue
    if c == d["zrodlo_id"]:
        petla += 1
        continue
    a, b = data.get(d["zrodlo_id"]), data.get(c)
    if not a or not b:
        brak += 1
        continue
    spr += 1
    if b > a:
        pozniej += 1
        roznica_lat[min(int(b[:4]) - int(a[:4]), 10)] += 1
    elif b == a:
        rowna += 1
wynik.update({"krawedzi_sprawdzonych": spr, "cel_pozniejszy_niz_zrodlo": pozniej,
              "udzial_cel_pozniejszy": round(pozniej / spr, 4), "cel_z_ta_sama_data": rowna,
              "krawedzi_bez_daty": brak, "cytowanie_samego_siebie": petla,
              "roznica_lat_przy_celu_pozniejszym": {str(k): v for k, v in sorted(roznica_lat.items())},
              "czas_s": round(time.time() - t0, 1)})
json.dump(wynik, open(os.path.join(OUT, "08_kierunek_czasu_cytowan.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
