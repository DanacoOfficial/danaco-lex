#!/usr/bin/env python3
"""Porównanie jakości biegów: stary prompt (0xxx) vs poprawiony (5xxx/9xxx).

Miary bez czytania orzeczenia: odsetek BRAK_PODSTAWY, szablon (identyczna teza
≥20×), skrót aktu w jednostce, oraz zgodność gałęzi po sygnaturze — sprawa karna
(sygn. Ka/K/AKa/KK/KKS/KZS/Ko/Kp/Kz...) nie powinna dostać aktu cywilnego (k.c./k.p.c.).
"""
import collections
import glob
import json
import os
import re

KARNA = re.compile(r"\b([AS]?K[ao]?|KK|KKS|KZS|KZ|KO|KSK|WK|WA|WZ|Wa|Ko|Kp|Kz|Ka|Ks)\s+\d")
CYWILNA_AKT = re.compile(r"k\.?p\.?c\.?|kodeks (?:cywilny|post[eę]powania cywilnego)", re.I)
KARNA_AKT = re.compile(r"k\.?[kp]\.?k?\.?|kodeks (?:karny|post[eę]powania karnego|wykrocze)", re.I)


def grupa(nazwa):
    n = int(re.search(r"tezy-(\d+)-", nazwa).group(1))
    return "stary(0xxx)" if n < 5000 else "poprawiony(5xxx/9xxx)"


def main():
    pliki = [p for p in glob.glob("wyniki/tezy-*.jsonl") if not p.endswith("-test.jsonl")]
    # licznik szablonów per grupa
    tezy = {"stary(0xxx)": collections.Counter(), "poprawiony(5xxx/9xxx)": collections.Counter()}
    for p in pliki:
        g = grupa(p)
        for w in open(p, encoding="utf-8"):
            if w.strip():
                t = json.loads(w).get("teza")
                if isinstance(t, str) and t.strip():
                    tezy[g][t.strip()] += 1
    stat = {}
    for p in pliki:
        g = grupa(p)
        s = stat.setdefault(g, collections.Counter())
        for w in open(p, encoding="utf-8"):
            if not w.strip():
                continue
            r = json.loads(w)
            s["rekordow"] += 1
            if r.get("status") == "BRAK_PODSTAWY":
                s["brak_podstawy"] += 1
            teza = r.get("teza")
            if not isinstance(teza, str) or not teza.strip():
                s["bez_tezy"] += 1
                continue
            if tezy[g].get(teza.strip(), 0) >= 20:
                s["szablon"] += 1
            jedn = r.get("jednostka_redakcyjna") or ""
            if re.search(r"k\.?[pc]\.?[ck]?\.?|k\.?k\.?", jedn, re.I):
                s["skrot_w_jednostce"] += 1
            syg = r.get("sygnatura") or ""
            akt = r.get("akt_prawny") or ""
            if KARNA.search(syg):
                s["karne_sprawy"] += 1
                if CYWILNA_AKT.search(akt) and not KARNA_AKT.search(akt):
                    s["karne_z_aktem_cywilnym"] += 1
    for g, s in sorted(stat.items()):
        rek = s["rekordow"] or 1
        kar = s["karne_sprawy"] or 1
        print(f"\n=== {g} — {s['rekordow']} rekordów ===")
        print(f"  BRAK_PODSTAWY:        {s['brak_podstawy']:6d} ({100*s['brak_podstawy']/rek:.1f}%)")
        print(f"  teza szablonowa ≥20×: {s['szablon']:6d} ({100*s['szablon']/rek:.1f}%)")
        print(f"  skrót aktu w jedn.:   {s['skrot_w_jednostce']:6d} ({100*s['skrot_w_jednostce']/rek:.1f}%)")
        print(f"  sprawy karne:         {s['karne_sprawy']:6d}")
        print(f"  KARNA z aktem CYWIL.: {s['karne_z_aktem_cywilnym']:6d} ({100*s['karne_z_aktem_cywilnym']/kar:.1f}% spraw karnych) ← kluczowy błąd")


if __name__ == "__main__":
    main()
