#!/usr/bin/env python3
"""Pomiar M4: graf cytowan miedzy orzeczeniami (6,4 mln wierszy) jako podstawa linii
orzeczniczych - rozwiazywalnosc krawedzi, kierunek w czasie, rozklad stopnia wejsciowego,
czas policzenia wagi autorytetu (PageRank, iteracja potegowa numpy, 1 watek)."""
import glob, json, os, subprocess, time, collections
os.environ["OMP_NUM_THREADS"] = "6"
import numpy as np
from multiprocessing import Pool
KAT = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania"

def czytaj_cyt(plik):
    src = []; dst = []; wyst = []; nier = 0; wiersze = 0; zr = collections.Counter()
    p = subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE)
    for l in p.stdout:
        r = json.loads(l); wiersze += 1; zr[r.get("zrodlo")] += 1
        if r.get("cel_id") is None: nier += 1; continue
        src.append(r["zrodlo_id"]); dst.append(r["cel_id"]); wyst.append(r.get("wystapien") or 1)
    p.wait()
    return np.array(src, np.int64), np.array(dst, np.int64), np.array(wyst, np.int32), nier, wiersze, zr

def czytaj_date(plik):
    ids = []; dni = []; zle = 0
    p = subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE)
    for l in p.stdout:
        r = json.loads(l); d = r.get("data_wyroku")
        if d and len(d) == 10 and d[:4].isdigit():
            try:
                dni.append(int(np.datetime64(d, "D").astype(np.int64))); ids.append(r["id"])
            except ValueError:
                zle += 1
    p.wait()
    return np.array(ids, np.int64), np.array(dni, np.int64), zle

def main():
    t0 = time.time()
    with Pool(6) as pool:
        cz = pool.map(czytaj_cyt, sorted(glob.glob(KAT + "/orzeczenie_cytuje.*.jsonl.zst")))
        dz = pool.map(czytaj_date, sorted(glob.glob(KAT + "/orzeczenia_ranga.*.jsonl.zst")))
    src = np.concatenate([c[0] for c in cz]); dst = np.concatenate([c[1] for c in cz]); wyst = np.concatenate([c[2] for c in cz])
    nier = sum(c[3] for c in cz); wiersze = sum(c[4] for c in cz); zr = collections.Counter()
    for c in cz: zr.update(c[5])
    t_wczyt = time.time() - t0
    N = int(max(src.max(), dst.max())) + 1
    petle = int(np.sum(src == dst))
    m = src != dst; src, dst, wyst = src[m], dst[m], wyst[m]
    para = src * N + dst; unik = np.unique(para).size
    indeg = np.bincount(dst, minlength=N); outdeg = np.bincount(src, minlength=N)
    cytowane = indeg[indeg > 0]; cytujace = int(np.sum(outdeg > 0))
    # daty
    ids = np.concatenate([d[0] for d in dz]); dni = np.concatenate([d[1] for d in dz])
    data = np.full(N, np.iinfo(np.int64).min, np.int64); ok = ids < N; data[ids[ok]] = dni[ok]
    zn = (data[src] != np.iinfo(np.int64).min) & (data[dst] != np.iinfo(np.int64).min)
    roz = data[src][zn] - data[dst][zn]
    # PageRank wazony liczba wystapien
    t1 = time.time()
    w = wyst.astype(np.float64); wy = np.bincount(src, weights=w, minlength=N)
    wn = w / wy[src]
    pr = np.full(N, 1.0 / N); d = 0.85; it = 0
    wiszace = wy == 0
    for it in range(1, 101):
        nowy = np.bincount(dst, weights=pr[src] * wn, minlength=N) * d
        nowy += (1 - d) / N + d * pr[wiszace].sum() / N
        delta = np.abs(nowy - pr).sum(); pr = nowy
        if delta < 1e-9: break
    t_pr = time.time() - t1
    top = np.argsort(-pr)[:10]
    wynik = {
        "wierszy": wiersze, "zrodla": dict(zr), "krawedzi_z_rozwiazanym_celem": int(src.size + petle),
        "krawedzi_nierozwiazanych_cel_null": nier, "udzial_nierozwiazanych": round(nier / wiersze, 4),
        "petli_wlasnych": petle, "par_unikalnych": int(unik),
        "orzeczen_cytowanych": int(cytowane.size), "orzeczen_cytujacych": cytujace,
        "stopien_wejsciowy": {"max": int(cytowane.max()), "p50": int(np.percentile(cytowane, 50)), "p90": int(np.percentile(cytowane, 90)),
                              "p99": int(np.percentile(cytowane, 99)), "cytowanych_co_najmniej_10": int(np.sum(cytowane >= 10)),
                              "cytowanych_co_najmniej_100": int(np.sum(cytowane >= 100))},
        "kierunek_czasu": {"krawedzi_z_obiema_datami": int(zn.sum()),
                           "cytowanie_w_przyszlosc_udzial": round(float(np.mean(roz < 0)), 4),
                           "cytowanie_w_przyszlosc_ponad_365_dni": int(np.sum(roz < -365)),
                           "ta_sama_data": int(np.sum(roz == 0))},
        "pagerank": {"wezlow": N, "krawedzi": int(src.size), "iteracji": it, "czas_s": round(t_pr, 2),
                     "top10_id": [int(x) for x in top]},
        "dat_niemozliwych_w_kalendarzu": sum(d[2] for d in dz), "czas_wczytania_s": round(t_wczyt, 1), "czas_s": round(time.time() - t0, 1)}
    print(json.dumps(wynik, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
