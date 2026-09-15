#!/usr/bin/env python3
"""Etap 5b: dopasowanie sygnatur klauzul do korpusu po normalizacji kanonicznej.

Naprawia dwie wady etapu 1 (01_analiza_pokrycia.py):
  a) filtr bajtowy `b"XVII" not in bline` wykluczal z korpusu WSZYSTKIE sygnatury
     apelacyjne (VI ACa, VII ACa, VII AGa, XV ACa) - nie mialy szansy trafic;
  b) dopasowanie szlo po `norm`/`tight`, wiec rozbiegal sie rok dwucyfrowy
     vs czterocyfrowy, zera wiodace numeru i brak czlonu wydzialu.

Klucz kanoniczny: (WYDZIAL_RZYMSKI, REPERTORIUM, NUMER_INT, ROK_4CYFRY).
Klucz luzny:      (REPERTORIUM, NUMER_INT, ROK_4CYFRY)  - bez wydzialu, slabszy.

Wejscie:  sygnatury-unikalne.jsonl, korpus-repertoria.jsonl
Wyjscie:  dopasowania-v3.jsonl  (nowe trafienia ponad korpus-trafienia.jsonl)
          dopasowania-v3-podsumowanie.json
Nic nie nadpisuje poza wlasnymi plikami.
"""
import json
import re
from collections import Counter, defaultdict

BAZA = "/danaco/projekty/danaco-lex"
WYJ = f"{BAZA}/katalogowanie/pobieranie-sokik"

# "SYGN. AKT XVII AmC 1234/09", "XVII AmC1049/16", "ACa 392/12", "XVII 110/03"
SMIECI = re.compile(r"^(SYGN?\.?\s*(AKT[AU]?)?\.?\s*|SYG\s+)", re.I)
PAT = re.compile(
    r"^(?:([IVXL]{1,6})\s*)?"          # wydzial rzymski (opcjonalny)
    r"(AM[CAETK]|AC[AZ]|AG[AZ])?"      # repertorium (opcjonalne)
    r"\s*(\d{1,6})\s*/\s*(\d{2,4})\s*$"
)


def rok4(r):
    r = int(r)
    if r >= 1000:
        return r
    if r <= 30:
        return 2000 + r
    return 1900 + r


def kanon(s):
    """-> (wydzial, repertorium, numer, rok) albo None."""
    if not s:
        return None
    t = re.sub(r"\s+", " ", s.upper()).strip()
    t = SMIECI.sub("", t).strip()
    t = t.replace("–", "/").replace("—", "/")
    m = PAT.match(t)
    if not m:
        return None
    wydz, rep, num, rok = m.groups()
    return (wydz or "", rep or "", int(num), rok4(rok))


def main():
    # 1. strona klauzul
    klauz = {}
    for l in open(f"{WYJ}/sygnatury-unikalne.jsonl", encoding="utf-8"):
        r = json.loads(l)
        kand = [r["sygn_sokik_norm"]] + list(r.get("sygn_sokik_raw") or [])
        k = None
        for c in kand:
            k = kanon(c)
            if k:
                break
        r["_kanon"] = k
        klauz[r["sygn_sokik_norm"]] = r
    bez_kanonu = [n for n, r in klauz.items() if not r["_kanon"]]

    idx_scisly = defaultdict(list)
    idx_luzny = defaultdict(list)
    for n, r in klauz.items():
        k = r["_kanon"]
        if not k:
            continue
        idx_scisly[k].append(n)
        idx_luzny[(k[1], k[2], k[3])].append(n)

    # 2. strona korpusu
    traf_scisle = defaultdict(list)
    traf_luzne = defaultdict(list)
    n_korp = 0
    for l in open(f"{WYJ}/korpus-repertoria.jsonl", encoding="utf-8"):
        d = json.loads(l)
        n_korp += 1
        widz = set()
        for pole in ("sygnatura_norm", "sygnatura", "sygnatura_z_naglowka"):
            k = kanon(d.get(pole))
            if k and k not in widz:
                widz.add(k)
        for k in widz:
            if k in idx_scisly:
                for n in idx_scisly[k]:
                    traf_scisle[n].append(d)
            lk = (k[1], k[2], k[3])
            if lk in idx_luzny:
                for n in idx_luzny[lk]:
                    traf_luzne[n].append(d)

    # 3. co jest nowe wobec starego pokrycia
    stat = Counter()
    nowe = []
    for n, r in klauz.items():
        stare = bool(r.get("w_korpusie"))
        s = traf_scisle.get(n) or []
        lz = [d for d in traf_luzne.get(n, []) if d not in s]
        if stare:
            stat["bylo_w_korpusie"] += 1
            if s:
                stat["bylo_i_nadal_scisle"] += 1
            continue
        if s:
            stat["NOWE_scisle"] += 1
            nowe.append((n, r, s, "scisle"))
        elif lz:
            stat["NOWE_luzne_bez_wydzialu"] += 1
            nowe.append((n, r, lz, "luzne-bez-wydzialu"))
        else:
            stat["nadal_brak"] += 1

    # rozbicie nowych wg repertorium
    wg_rep = Counter()
    wg_rep_klauzul = Counter()
    for n, r, ds, tryb in nowe:
        rep = r["_kanon"][1] if r["_kanon"] else "?"
        wg_rep[f"{rep}/{tryb}"] += 1
        wg_rep_klauzul[f"{rep}/{tryb}"] += r["n_klauzul"]

    with open(f"{WYJ}/dopasowania-v3.jsonl", "w", encoding="utf-8") as f:
        for n, r, ds, tryb in sorted(nowe):
            kk = r["_kanon"]
            f.write(json.dumps({
                "sygn_sokik_norm": n,
                "sygn_sokik_raw": r.get("sygn_sokik_raw"),
                "kanon": {"wydzial": kk[0], "repertorium": kk[1],
                          "numer": kk[2], "rok": kk[3]} if kk else None,
                "tryb_dopasowania": tryb,
                "n_klauzul": r["n_klauzul"],
                "details_id": r.get("details_id"),
                "data_wyroku_klauzula": r.get("data_wyroku"),
                "sad_klauzula": r.get("sad"),
                "korpus": [{
                    "danaco_id": d["danaco_id"],
                    "sygnatura": d["sygnatura"],
                    "organ": d["organ"],
                    "sad": d["sad"],
                    "wydzial": d.get("wydzial"),
                    "data_wyroku": d["data_wyroku"],
                    "rodzaj": d["rodzaj"],
                    "znakow_tresci": d["znakow_tresci"],
                    "plik": d["plik"],
                    "duplikat_do": d.get("duplikat_do"),
                } for d in ds],
                "zgodnosc_daty": any(
                    (dk or "")[:10] == (d.get("data_wyroku") or "")[:10]
                    for dk in (r.get("data_wyroku") or []) for d in ds) or False,
            }, ensure_ascii=False) + "\n")

    pods = {
        "korpus_wierszy_z_repertorium": n_korp,
        "sygnatur_klauzul": len(klauz),
        "sygnatur_bez_rozbioru_kanonicznego": len(bez_kanonu),
        "przyklady_bez_rozbioru": sorted(bez_kanonu)[:20],
        "statystyka": dict(stat),
        "nowe_wg_repertorium_sygnatury": dict(wg_rep.most_common()),
        "nowe_wg_repertorium_klauzule": dict(wg_rep_klauzul.most_common()),
        "nowych_sygnatur_razem": len(nowe),
        "nowych_klauzul_razem": sum(r["n_klauzul"] for _, r, _, _ in nowe),
    }
    with open(f"{WYJ}/dopasowania-v3-podsumowanie.json", "w", encoding="utf-8") as f:
        json.dump(pods, f, ensure_ascii=False, indent=1)
    print(json.dumps(pods, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
