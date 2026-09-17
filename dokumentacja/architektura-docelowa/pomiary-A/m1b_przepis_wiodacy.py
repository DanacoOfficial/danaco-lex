#!/usr/bin/env python3
"""Pomiar M1b: skutek wyboru jednego przepisu wiodacego na dokument.
Wariant A: przepis najczesciej wymieniany w dokumencie (liczba wierszy zrodlowych).
Wariant B: przepis o najmniejszej czestosci dokumentowej w korpusie (najbardziej swoisty).
Mierzy, ile dokumentow dzieli ten sam wektor po wyborze."""
import collections, glob, json, os, subprocess, time
from multiprocessing import Pool

KAT = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania"

def czytaj(plik):
    wynik = []  # (dok, {klucz: wystapien})
    dok = None; licz = None
    p = subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE)
    for linia in p.stdout:
        r = json.loads(linia)
        akt = r.get("akt_skrot"); num = r.get("numer")
        if not akt or not num: continue
        if r["orzeczenie_id"] != dok:
            if dok is not None: wynik.append((dok, licz))
            dok = r["orzeczenie_id"]; licz = collections.Counter()
        licz[(akt, num)] += 1
    if dok is not None: wynik.append((dok, licz))
    p.wait()
    return wynik

def main():
    t0 = time.time()
    pliki = sorted(glob.glob(os.path.join(KAT, "orzeczenie_przepisy.*.jsonl.zst")))
    doki = []
    with Pool(6) as pool:
        for w in pool.imap_unordered(czytaj, pliki):
            doki.extend(w)
    df = collections.Counter()
    for _, licz in doki:
        for k in licz: df[k] += 1
    grupa_a = collections.Counter(); grupa_b = collections.Counter()
    for _, licz in doki:
        a = max(licz.items(), key=lambda kv: (kv[1], -df[kv[0]]))[0]
        b = min(licz, key=lambda k: (df[k], -licz[k]))
        grupa_a[a] += 1; grupa_b[b] += 1
    def opis(g):
        v = sorted(g.values(), reverse=True); n = sum(v)
        return {"kluczy_uzytych": len(g), "max_dok_na_wektor": v[0],
                "kluczy_ponad_10000_dok": sum(1 for x in v if x > 10000),
                "udzial_dok_w_grupach_ponad_1000": round(sum(x for x in v if x > 1000) / n, 4),
                "udzial_dok_w_grupach_do_10": round(sum(x for x in v if x <= 10) / n, 4),
                "top10": [[f"art. {k[1]} {k[0]}", c] for k, c in g.most_common(10)]}
    print(json.dumps({"dokumentow": len(doki), "wariant_A_najczesciej_wymieniany": opis(grupa_a),
                      "wariant_B_najbardziej_swoisty": opis(grupa_b), "czas_s": round(time.time() - t0, 1)},
                     ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
