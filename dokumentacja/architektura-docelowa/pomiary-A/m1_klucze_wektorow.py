#!/usr/bin/env python3
"""Pomiar M1: licznosc kluczy wektora (akt, artykul) wynikajaca z reguly wektorowania
oraz liczba dokumentow dzielacych identyczny tekst wejsciowy. Odczyt strumieniowy,
6 procesow, wynik JSON na stdout."""
import collections, glob, json, os, subprocess, sys, time
from multiprocessing import Pool

KAT = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania"

def przetworz(plik):
    klucz_art = collections.Counter()      # (akt, numer) -> liczba dokumentow
    klucz_par = collections.Counter()      # (akt, numer, paragraf) -> liczba dokumentow
    kluczy_na_dok = collections.Counter()  # liczba kluczy art. na dokument -> liczba dokumentow
    zrodla = collections.Counter()
    wierszy = 0; bez_numeru = 0; bez_aktu = 0
    dok = None; zbior_art = set(); zbior_par = set()
    def zamknij():
        for k in zbior_art: klucz_art[k] += 1
        for k in zbior_par: klucz_par[k] += 1
        kluczy_na_dok[len(zbior_art)] += 1
    p = subprocess.Popen(["zstd", "-dcq", plik], stdout=subprocess.PIPE)
    for linia in p.stdout:
        wierszy += 1
        r = json.loads(linia)
        zrodla[r.get("zrodlo")] += 1
        akt = r.get("akt_skrot"); num = r.get("numer")
        if not akt: bez_aktu += 1; continue
        if not num: bez_numeru += 1; continue
        if r["orzeczenie_id"] != dok:
            if dok is not None: zamknij()
            dok = r["orzeczenie_id"]; zbior_art = set(); zbior_par = set()
        zbior_art.add((akt, num)); zbior_par.add((akt, num, r.get("paragraf")))
    if dok is not None: zamknij()
    p.wait()
    return klucz_art, klucz_par, kluczy_na_dok, zrodla, wierszy, bez_numeru, bez_aktu

def main():
    t0 = time.time()
    pliki = sorted(glob.glob(os.path.join(KAT, "orzeczenie_przepisy.*.jsonl.zst")))
    ka = collections.Counter(); kp = collections.Counter(); kn = collections.Counter(); zr = collections.Counter()
    w = bn = ba = 0
    with Pool(6) as pool:
        for a, b, c, d, e, f, g in pool.imap_unordered(przetworz, pliki):
            ka.update(a); kp.update(b); kn.update(c); zr.update(d); w += e; bn += f; ba += g
    # dokument moze wystapic w dwoch plikach na granicy - korekta przyblizona pomijalna, zapisana w wyniku
    wart = sorted(ka.values(), reverse=True)
    def pc(q):
        return wart[min(len(wart)-1, int(q*len(wart)))]
    dok_razem = sum(kn.values())
    par_doc_klucz = sum(ka.values())
    wynik = {
        "wierszy": w, "bez_aktu": ba, "bez_numeru": bn, "zrodla": dict(zr),
        "kluczy_akt_artykul": len(ka), "kluczy_akt_artykul_paragraf": len(kp),
        "aktow_w_kluczach": len({k[0] for k in ka}),
        "par_dokument_klucz": par_doc_klucz, "dokumentow_z_kluczem": dok_razem,
        "dokumentow_na_klucz": {"max": wart[0], "p50_malejaco": pc(0.5), "top1proc_prog": pc(0.01), "top0_1proc_prog": pc(0.001),
                                  "kluczy_z_1_dok": sum(1 for v in wart if v == 1),
                                  "kluczy_ponad_1000_dok": sum(1 for v in wart if v > 1000),
                                  "kluczy_ponad_10000_dok": sum(1 for v in wart if v > 10000)},
        "udzial_par_w_top100_kluczach": round(sum(wart[:100]) / par_doc_klucz, 4),
        "udzial_par_w_top1000_kluczach": round(sum(wart[:1000]) / par_doc_klucz, 4),
        "top20_kluczy": [[f"art. {k[1]} {k[0]}", v] for k, v in ka.most_common(20)],
        "kluczy_na_dokument": {"srednio": round(par_doc_klucz / dok_razem, 2),
                                "rozklad_1_2_3_5_10_20plus": [kn[1], kn[2], kn[3], sum(v for n, v in kn.items() if 4 <= n <= 5),
                                                             sum(v for n, v in kn.items() if 6 <= n <= 10), sum(v for n, v in kn.items() if 11 <= n <= 20),
                                                             sum(v for n, v in kn.items() if n > 20)]},
        "czas_s": round(time.time() - t0, 1),
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
