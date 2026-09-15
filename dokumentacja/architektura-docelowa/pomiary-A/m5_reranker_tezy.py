#!/usr/bin/env python3
"""Pomiar M5: koszt porzadkowania wtornego (bge-reranker-v2-m3) dla kandydatow o dlugosci
tezy, 6 watkow CPU. Tezy z tezy-zebrane.jsonl (pierwsze 5000 wierszy, pochodzenie portal)."""
import json, os, statistics, time
os.environ["OMP_NUM_THREADS"] = "6"
import torch
torch.set_num_threads(6)
from sentence_transformers import CrossEncoder
tezy = []
with open("/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/tezy-zebrane.jsonl", encoding="utf-8") as f:
    for i, l in enumerate(f):
        if i >= 5000: break
        r = json.loads(l)
        if r["pochodzenie"] == "portal-orzeczen" and len(r["teza"]) >= 150:
            tezy.append(r["teza"])
dl = [len(t) for t in tezy]
m = CrossEncoder("/danaco/programy/modele/reranker", device="cpu", max_length=512)
zap = "wynagrodzenie pośrednika w obrocie nieruchomościami przy klauzuli wyłączności"
wynik = {"tez_w_probie": len(tezy), "dlugosc_tezy_mediana_znakow": statistics.median(dl)}
m.predict([(zap, tezy[0])])
for k in (10, 30, 50):
    czasy = []
    for powt in range(3):
        par = [(zap, t) for t in tezy[powt * k: powt * k + k]]
        ts = time.time(); m.predict(par, batch_size=k); czasy.append(time.time() - ts)
    wynik[f"kandydatow_{k}_s"] = round(statistics.median(czasy), 2)
    wynik[f"kandydatow_{k}_ms_na_kandydata"] = round(statistics.median(czasy) * 1000 / k, 1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
