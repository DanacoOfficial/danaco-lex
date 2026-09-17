"""Pomiar grafu cytowań między orzeczeniami: rozmiar, rozstrzygalność celu, rozkład stopni, czas PageRank.

Wejście: zrodla/03-orzecznictwo/powiazania/orzeczenie_cytuje.*.jsonl.zst (6,4 mln wierszy)
Wyjście: wyniki/04_graf_cytowan.json
"""
import os
os.environ["OMP_NUM_THREADS"] = "6"
import json, glob, subprocess, time
from collections import Counter
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki")
t0 = time.time()
wynik = {}
zr, cel, wag = [], [], []
bez_celu = 0
sygn_bez_celu = Counter()
pewnosc = Counter()
for plik in sorted(glob.glob(f"{W}/powiazania/orzeczenie_cytuje.*.jsonl.zst")):
    p = subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE, bufsize=1 << 20)
    for l in p.stdout:
        d = json.loads(l)
        pewnosc[d.get("pewnosc")] += 1
        if d.get("cel_id") is None:
            bez_celu += 1
            sygn_bez_celu[d.get("sygnatura_cel")] += 1
            continue
        zr.append(d["zrodlo_id"]); cel.append(d["cel_id"]); wag.append(d.get("wystapien") or 1)
    p.wait()
wynik["krawedzi"] = len(zr) + bez_celu
wynik["krawedzi_z_rozstrzygnietym_celem"] = len(zr)
wynik["krawedzi_bez_celu_w_bazie"] = bez_celu
wynik["roznych_sygnatur_bez_celu"] = len(sygn_bez_celu)
wynik["pewnosc_rozklad"] = {str(k): v for k, v in pewnosc.most_common()}
wynik["czas_wczytania_s"] = round(time.time() - t0, 1)

zr = np.array(zr, dtype=np.int64); cel = np.array(cel, dtype=np.int64); wag = np.array(wag, dtype=np.float32)
wezly = np.unique(np.concatenate([zr, cel]))
zi = np.searchsorted(wezly, zr); ci = np.searchsorted(wezly, cel)
n = wezly.size
wynik["wezlow_w_grafie"] = int(n)
A = sp.csr_matrix((wag, (zi, ci)), shape=(n, n))
A.sum_duplicates()
wynik["krawedzi_po_scaleniu_par"] = int(A.nnz)
indeg = np.asarray((A > 0).sum(axis=0)).ravel()
outdeg = np.asarray((A > 0).sum(axis=1)).ravel()
cytowane = indeg[indeg > 0]
wynik["orzeczen_cytowanych"] = int(cytowane.size)
wynik["orzeczen_cytujacych"] = int((outdeg > 0).sum())
wynik["stopien_wejsciowy_percentyle"] = {str(p): float(np.percentile(cytowane, p)) for p in (50, 90, 99, 99.9)}
wynik["stopien_wejsciowy_max"] = int(cytowane.max())
wynik["cytowanych_ponad"] = {str(t): int((cytowane > t).sum()) for t in (1, 10, 100, 1000)}
top = np.argsort(-indeg)[:15]
wynik["najczesciej_cytowane_id"] = [[int(wezly[i]), int(indeg[i])] for i in top]

t = time.time()
ncomp, etyk = connected_components(A, directed=True, connection="weak")
rozm = np.bincount(etyk)
wynik["skladowe_slabe"] = int(ncomp)
wynik["najwieksza_skladowa_udzial"] = round(float(rozm.max() / n), 4)
wynik["czas_skladowych_s"] = round(time.time() - t, 2)

t = time.time()
out = np.asarray(A.sum(axis=1)).ravel()
out[out == 0] = 1
M = sp.diags(1 / out) @ A
MT = M.T.tocsr()
pr = np.full(n, 1 / n)
d = 0.85
wiszace = np.asarray(A.sum(axis=1)).ravel() == 0
for it in range(100):
    nowe = d * (MT @ pr) + (d * pr[wiszace].sum() + 1 - d) / n
    delta = np.abs(nowe - pr).sum()
    pr = nowe
    if delta < 1e-9:
        break
wynik["pagerank_iteracji"] = it + 1
wynik["pagerank_czas_s"] = round(time.time() - t, 2)
top = np.argsort(-pr)[:15]
wynik["pagerank_top_id"] = [[int(wezly[i]), float(pr[i]), int(indeg[i])] for i in top]
from scipy.stats import spearmanr
wynik["spearman_pagerank_vs_stopien_wejsciowy_cytowanych"] = round(float(spearmanr(pr[indeg > 0], indeg[indeg > 0]).statistic), 4)
# współcytowanie w obrębie 1000 najczęściej cytowanych: gęstość macierzy A^T A
t = time.time()
topk = np.argsort(-indeg)[:1000]
B = (A[:, topk] > 0).astype(np.float32)
C = (B.T @ B).tocoo()
wynik["wspolcytowanie_top1000_par_niezerowych"] = int((C.row != C.col).sum())
wynik["wspolcytowanie_top1000_czas_s"] = round(time.time() - t, 2)
wynik["czas_s"] = round(time.time() - t0, 1)
json.dump(wynik, open(os.path.join(OUT, "04_graf_cytowan.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
