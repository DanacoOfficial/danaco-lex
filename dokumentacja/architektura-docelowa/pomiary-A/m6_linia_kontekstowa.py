#!/usr/bin/env python3
"""Pomiar M6: autorytet orzeczenia liczony w kontekscie przepisu (podgraf cytowan orzeczen
powolujacych dany artykul) wobec autorytetu globalnego. Trzy przepisy kontrolne."""
import glob, json, subprocess, collections, time
import numpy as np
from multiprocessing import Pool
KAT = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania"
PRZEPISY = [("KC", "415"), ("KK", "286"), ("UPTU", "86")]

def czytaj_przep(plik):
    out = collections.defaultdict(set)
    for l in subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE).stdout:
        r = json.loads(l)
        k = (r.get("akt_skrot"), r.get("numer"))
        if k in PRZEPISY: out[k].add(r["orzeczenie_id"])
    return out

def czytaj_cyt(plik):
    s = []; d = []; syg = {}
    for l in subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE).stdout:
        r = json.loads(l)
        if r.get("cel_id") is None: continue
        s.append(r["zrodlo_id"]); d.append(r["cel_id"]); syg[r["cel_id"]] = r["sygnatura_cel"]
    return np.array(s, np.int64), np.array(d, np.int64), syg

def main():
    t0 = time.time()
    with Pool(6) as p:
        przep = p.map(czytaj_przep, sorted(glob.glob(KAT + "/orzeczenie_przepisy.*.jsonl.zst")))
        cyt = p.map(czytaj_cyt, sorted(glob.glob(KAT + "/orzeczenie_cytuje.*.jsonl.zst")))
    zb = collections.defaultdict(set)
    for x in przep:
        for k, v in x.items(): zb[k] |= v
    src = np.concatenate([c[0] for c in cyt]); dst = np.concatenate([c[1] for c in cyt])
    syg = {}
    for c in cyt: syg.update(c[2])
    N = int(max(src.max(), dst.max())) + 1
    indeg_glob = np.bincount(dst, minlength=N)
    glob_rank = np.argsort(-indeg_glob)
    pozycja_glob = np.empty(N, np.int64); pozycja_glob[glob_rank] = np.arange(N)
    wynik = {}
    for k in PRZEPISY:
        maska = np.zeros(N, bool); ids = np.fromiter(zb[k], np.int64); maska[ids[ids < N]] = True
        # krawedz w kontekscie: zrodlo powoluje przepis (cel moze go nie powolywac w metryce)
        m = maska[src]
        s, d = src[m], dst[m]
        indeg = np.bincount(d, minlength=N)
        top = np.argsort(-indeg)[:8]
        # personalizowany PageRank: skok do orzeczen powolujacych przepis
        v = maska / maska.sum()
        outdeg = np.bincount(s, minlength=N).astype(float)
        pr = v.copy()
        for _ in range(50):
            w = np.bincount(d, weights=pr[s] / outdeg[s], minlength=N)
            pr = 0.15 * v + 0.85 * (w + pr[outdeg == 0].sum() * v)
        top_pr = np.argsort(-pr)[:8]
        wynik[f"art. {k[1]} {k[0]}"] = {
            "orzeczen_powolujacych": int(maska.sum()), "krawedzi_w_kontekscie": int(m.sum()),
            "top_wg_cytowan_w_kontekscie": [[syg.get(int(x)), int(indeg[x]), int(indeg_glob[x]), int(pozycja_glob[x]) + 1] for x in top],
            "top_wg_ppr": [[syg.get(int(x)), round(float(pr[x]) * 1e4, 2), bool(maska[x])] for x in top_pr]}
    wynik["legenda"] = "cytowan: [sygnatura, cytowan w kontekscie przepisu, cytowan globalnie, miejsce w rankingu globalnym]; ppr: [sygnatura, PPR x 1e4, czy sam powoluje przepis]"
    wynik["czas_s"] = round(time.time() - t0, 1)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
