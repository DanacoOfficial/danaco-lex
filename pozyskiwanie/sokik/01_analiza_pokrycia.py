#!/usr/bin/env python3
"""Etap 1: unikalne sygnatury SOKiK z klauzul + pokrycie w korpusie orzeczen.

Wejscie:
  - zrodla/90-poza-baza/klauzule/klauzule_niedozwolone.0001.jsonl.zst  (7463 klauzul)
  - zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl              (korpus, ~2,87 mln)
Wyjscie (katalogowanie/pobieranie-sokik/):
  - sygnatury-unikalne.jsonl   po jednej unikalnej sygn_sokik_norm z metadanymi klauzul
  - korpus-trafienia.jsonl     wiersze korpusu dopasowane po sygnaturze SOKiK
  - do-pobrania.jsonl          sygnatury bez pokrycia w korpusie -> do pobrania z Portalu/UOKiK
  - pokrycie-korpus.json       podsumowanie liczbowe

Nic nie kasuje, korpus czyta strumieniowo (nice), filtr wstepny 'XVII' redukuje parsowanie.
"""
import io
import json
import os
import re
import subprocess
import sys

BAZA = "/danaco/projekty/danaco-lex"
KLAUZULE = f"{BAZA}/zrodla/90-poza-baza/klauzule/klauzule_niedozwolone.0001.jsonl.zst"
KORPUS = f"{BAZA}/zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl"
WYJ = f"{BAZA}/katalogowanie/pobieranie-sokik"


def norm(s):
    if not s:
        return ""
    return re.sub(r"\s+", " ", s.upper()).strip()


def tight(s):
    return norm(s).replace(" ", "")


def czytaj_klauzule():
    """Zwraca: mapa norm -> rekord agregujacy klauzule o tej sygnaturze."""
    p = subprocess.Popen(["zstd", "-dc", KLAUZULE], stdout=subprocess.PIPE)
    mapa = {}
    n_klauzul = 0
    for raw in io.TextIOWrapper(p.stdout, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        d = json.loads(raw)
        n_klauzul += 1
        sn = d.get("sygn_sokik_norm") or ""
        nk = norm(sn)
        if not nk:
            nk = norm(d.get("sygn_sokik") or "")
        if not nk:
            continue
        r = mapa.get(nk)
        if r is None:
            r = {
                "sygn_sokik_norm": nk,
                "sygn_sokik_tight": tight(nk),
                "sygn_sokik_raw": set(),
                "data_wyroku": set(),
                "sad": set(),
                "details_id": set(),
                "klauzula_ids": [],
                "n_klauzul": 0,
            }
            mapa[nk] = r
        if d.get("sygn_sokik"):
            r["sygn_sokik_raw"].add(d["sygn_sokik"])
        if d.get("data_wyroku"):
            r["data_wyroku"].add(d["data_wyroku"])
        if d.get("sad"):
            r["sad"].add(d["sad"])
        if d.get("details_id") is not None:
            r["details_id"].add(d["details_id"])
        r["klauzula_ids"].append(d.get("id"))
        r["n_klauzul"] += 1
    p.wait()
    return mapa, n_klauzul


def main():
    os.makedirs(WYJ, exist_ok=True)
    mapa, n_klauzul = czytaj_klauzule()
    print(f"klauzul wczytanych: {n_klauzul}")
    print(f"unikalnych sygn_sokik_norm: {len(mapa)}")

    # rozklad prefiksow (pierwsze dwa tokeny)
    pref = {}
    for nk in mapa:
        t = " ".join(nk.split()[:2])
        pref[t] = pref.get(t, 0) + 1
    print("rozklad prefiksow (top 12):")
    for k, v in sorted(pref.items(), key=lambda x: -x[1])[:12]:
        print(f"   {k:20s} {v}")

    # indeksy do dopasowania
    po_norm = {nk: r for nk, r in mapa.items()}
    po_tight = {}
    for nk, r in mapa.items():
        po_tight.setdefault(r["sygn_sokik_tight"], []).append(nk)

    # strumieniowy przebieg korpusu; filtr wstepny "XVII"
    trafienia = {}          # nk -> lista wierszy korpusu
    n_sparsowane = 0
    n_linii = 0
    with open(KORPUS, "rb") as f, open(f"{WYJ}/korpus-trafienia.jsonl", "w", encoding="utf-8") as out:
        for bline in f:
            n_linii += 1
            if b"XVII" not in bline:
                continue
            try:
                d = json.loads(bline)
            except Exception:
                continue
            n_sparsowane += 1
            sygn = d.get("sygnatura_norm") or d.get("sygnatura") or ""
            nk = norm(sygn)
            trafil = None
            if nk in po_norm:
                trafil = nk
            else:
                tk = tight(sygn)
                kand = po_tight.get(tk)
                if kand:
                    trafil = kand[0]
            if trafil is None:
                continue
            wiersz = {
                "sygn_sokik_norm": trafil,
                "danaco_id": d.get("danaco_id"),
                "sygnatura": d.get("sygnatura"),
                "sygnatura_norm": d.get("sygnatura_norm"),
                "organ": d.get("organ"),
                "sad": d.get("sad"),
                "wydzial": d.get("wydzial"),
                "data_wyroku": d.get("data_wyroku"),
                "rodzaj": d.get("rodzaj"),
                "ma_teze": d.get("ma_teze"),
                "znakow_tresci": d.get("znakow_tresci"),
                "plik": d.get("plik"),
                "duplikat_do": d.get("duplikat_do"),
                "zrodlo_pozycji": d.get("zrodlo_pozycji"),
            }
            trafienia.setdefault(trafil, []).append(wiersz)
            out.write(json.dumps(wiersz, ensure_ascii=False) + "\n")

    print(f"linii korpusu: {n_linii}  sparsowanych (po filtrze XVII): {n_sparsowane}")
    print(f"unikalnych sygnatur SOKiK z pokryciem w korpusie: {len(trafienia)}")

    # zapis unikalnych sygnatur + do-pobrania
    n_pokryte = 0
    with open(f"{WYJ}/sygnatury-unikalne.jsonl", "w", encoding="utf-8") as us, \
         open(f"{WYJ}/do-pobrania.jsonl", "w", encoding="utf-8") as dp:
        for nk, r in sorted(mapa.items()):
            tr = trafienia.get(nk, [])
            # klasyfikacja pokrycia: czy jest wiersz SOKiK (organ SO/SA z sygn XVII AmC)
            ma_pokrycie = len(tr) > 0
            rek = {
                "sygn_sokik_norm": nk,
                "sygn_sokik_raw": sorted(r["sygn_sokik_raw"]),
                "data_wyroku": sorted(r["data_wyroku"]),
                "sad": sorted(r["sad"]),
                "details_id": sorted(r["details_id"]),
                "n_klauzul": r["n_klauzul"],
                "w_korpusie": ma_pokrycie,
                "korpus_danaco_id": [w["danaco_id"] for w in tr],
                "korpus_organy": sorted({w["organ"] for w in tr if w["organ"]}),
            }
            us.write(json.dumps(rek, ensure_ascii=False) + "\n")
            if ma_pokrycie:
                n_pokryte += 1
            else:
                dp.write(json.dumps({
                    "sygn_sokik_norm": nk,
                    "sygn_sokik_raw": sorted(r["sygn_sokik_raw"]),
                    "data_wyroku": sorted(r["data_wyroku"]),
                    "sad": sorted(r["sad"]),
                    "details_id": sorted(r["details_id"]),
                    "n_klauzul": r["n_klauzul"],
                }, ensure_ascii=False) + "\n")

    n_brak = len(mapa) - n_pokryte
    podsum = {
        "klauzul": n_klauzul,
        "sygnatur_unikalnych": len(mapa),
        "w_korpusie": n_pokryte,
        "poza_korpusem_do_pobrania": n_brak,
        "pokrycie_procent": round(100.0 * n_pokryte / max(len(mapa), 1), 1),
        "korpus_linii": n_linii,
        "korpus_sparsowanych": n_sparsowane,
        "rozklad_prefiksow": pref,
    }
    with open(f"{WYJ}/pokrycie-korpus.json", "w", encoding="utf-8") as f:
        json.dump(podsum, f, ensure_ascii=False, indent=1)
    print(json.dumps(podsum, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
