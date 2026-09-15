#!/usr/bin/env python3
"""Korekta mechaniczna bledu galezi w autotezach — TYLKO gdzie tekst orzeczenia zakotwicza poprawke.
A) art. 233 §1 k.p.c. w sprawie karnej -> art. 7 k.p.k. (swobodna ocena dowodow), gdy tekst powoluje art. 7 k.p.k.
   albo wprost zasade swobodnej oceny dowodow.  B) inny przepis cywilny w sprawie karnej powolany w tekscie ->
   roszczenie cywilne w procesie karnym, nie blad (odblokowanie).  C) przepis karny w sprawie cywilnej — analogicznie.
Niezakotwiczone zostaja wstrzymane. Oba egzemplarze kompletu aktualizowane identycznie; kopie hardlink .przed-korekta-galezi."""
import json, os, re, subprocess, sys
W = "katalogowanie/autotezy/korekta-galezi"
teksty = {}
for l in open(f"{W}/teksty.jsonl", encoding="utf-8"):
    if l.strip():
        r = json.loads(l); teksty[r["danaco_id"]] = r.get("tekst") or ""
print("tekstow:", len(teksty), flush=True)
blad = {}
for l in open("katalogowanie/autotezy/weryfikacja-paczki/blad-galezi-do-ekstrakcji.jsonl", encoding="utf-8"):
    if l.strip():
        r = json.loads(l); blad[r["danaco_id"]] = r
KPK = "ustawa z dnia 6 czerwca 1997 r. – Kodeks postępowania karnego"
RX_ART7 = re.compile(r"art\.?\s*7\b(?!\d)[^\n]{0,60}?(?:k\.?\s?p\.?\s?k\b|kpk\b)", re.I)
RX_SWOB = re.compile(r"swobodn\w*\s+ocen\w*\s+dowod", re.I)
CYW = r"(?:k\.?\s?c\b|k\.?\s?p\.?\s?c\b|kodeks\w*\s+cywiln|post[eę]powania\s+cywiln)"
KAR = r"(?:k\.?\s?k\b|k\.?\s?p\.?\s?k\b|kpk\b|kodeks\w*\s+karn|post[eę]powania\s+karn)"
def nr(j):
    m = re.match(r"art\.?\s*(\d+[a-z]?)", j or "", re.I); return m.group(1) if m else None
stat = {"A_233_do_art7_skorygowane": 0, "A_233_niezakotwiczone": 0, "B_cywilny_w_karnej_zakotwiczony_odblokowany": 0,
        "B_niezakotwiczony": 0, "C_karny_w_cywilnej_zakotwiczony_odblokowany": 0, "C_niezakotwiczony": 0, "bez_tekstu": 0}
przyklady = []
def popraw(r):
    d = r.get("danaco_id"); b = blad.get(d)
    if not b: return r, False
    t = teksty.get(d)
    f = [x for x in (r.get("flagi") or []) if not x.startswith("blad-galezi") and x != "niezakotwiczona-art-7-kpk"]
    r.pop("korekta_galezi", None)
    if not t:
        stat["bez_tekstu"] += 1; f.append("blad-galezi:" + b["powod"]); r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = True; return r, True
    j = (r.get("jednostka_redakcyjna") or "").strip()
    if b["powod"] == "karna_z_cywilnym" and re.match(r"art\.?\s*233\s*§\s*1", j, re.I):
        if RX_ART7.search(t) or RX_SWOB.search(t):
            zak = "art. 7 k.p.k. w tekscie" if RX_ART7.search(t) else "zasada swobodnej oceny dowodow w tekscie"
            r["korekta_galezi"] = {"bylo": {"akt_prawny": r.get("akt_prawny"), "jednostka_redakcyjna": j}, "rodzaj": "233-kpc->7-kpk", "zakotwiczenie": zak}
            r["akt_prawny"] = KPK; r["jednostka_redakcyjna"] = "art. 7"
            tz = r.get("teza") or ""; tz2 = re.sub(r"k\.\s?p\.\s?c\.", "k.p.k.", re.sub(r"art\.\s*233\s*§\s*1", "art. 7", tz))
            if tz2 != tz: r["korekta_galezi"]["teza_zmieniona"] = True; r["teza"] = tz2; r["liczba_znakow_tezy"] = len(tz2)
            f.append("skorygowana-mechanicznie:233-kpc->7-kpk"); r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = False
            stat["A_233_do_art7_skorygowane"] += 1
            if len(przyklady) < 3: przyklady.append({"danaco_id": d, "sygnatura": r.get("sygnatura"), "zakotwiczenie": zak})
            return r, True
        f += ["blad-galezi:karna_z_cywilnym", "niezakotwiczona-art-7-kpk"]; r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = True; stat["A_233_niezakotwiczone"] += 1; return r, True
    n = nr(j)
    if b["powod"] == "karna_z_cywilnym":
        if n and re.search(r"art\.?\s*" + re.escape(n) + r"\b[^\n]{0,60}?" + CYW, t, re.I):
            f.append("galaz-mieszana:roszczenie-cywilne-w-postepowaniu-karnym"); r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = False
            r["korekta_galezi"] = {"rodzaj": "odblokowanie", "zakotwiczenie": f"art. {n} + kodeks cywilny w tekscie"}; stat["B_cywilny_w_karnej_zakotwiczony_odblokowany"] += 1; return r, True
        f.append("blad-galezi:karna_z_cywilnym"); r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = True; stat["B_niezakotwiczony"] += 1; return r, True
    if b["powod"] == "cywilna_z_karnym":
        if n and re.search(r"art\.?\s*" + re.escape(n) + r"\b[^\n]{0,60}?" + KAR, t, re.I):
            f.append("galaz-mieszana:przepis-karny-w-sprawie-cywilnej"); r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = False
            r["korekta_galezi"] = {"rodzaj": "odblokowanie", "zakotwiczenie": f"art. {n} + kodeks karny w tekscie"}; stat["C_karny_w_cywilnej_zakotwiczony_odblokowany"] += 1; return r, True
        f.append("blad-galezi:cywilna_z_karnym"); r["flagi"] = sorted(set(f)); r["do_ponownej_ekstrakcji"] = True; stat["C_niezakotwiczony"] += 1; return r, True
    return r, False
src = "katalogowanie/autotezy/komplet-do-odbioru/komplet-autotez.jsonl"
cele = [src, "zrodla/wyciag/naprawa/autotezy-komplet-20260915.jsonl"]
for c in cele:
    k = c + ".przed-korekta-galezi"
    if not os.path.exists(k): os.link(c, k)
wiersze = []
for l in open(src, encoding="utf-8"):
    if not l.strip(): continue
    r = json.loads(l); r, zm = popraw(r); wiersze.append(json.dumps(r, ensure_ascii=False) if zm else l.rstrip("\n"))
for c in cele:
    with open(c + ".part", "w", encoding="utf-8") as w: w.write("\n".join(wiersze) + "\n")
    os.replace(c + ".part", c)
wstrz = sum(1 for x in wiersze if '"do_ponownej_ekstrakcji": true' in x)
json.dump({"stat": stat, "rekordow": len(wiersze), "wstrzymane_po_korekcie": wstrz, "przyklady": przyklady}, open(f"{W}/METRYKA-korekta-galezi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"stat": stat, "rekordow": len(wiersze), "wstrzymane_po_korekcie": wstrz, "przyklady": przyklady}, ensure_ascii=False, indent=1), flush=True)
r = subprocess.run([sys.executable, "katalogowanie/buduj_baze.py"], capture_output=True, text=True); print(r.stdout[-700:]); print("buduj rc", r.returncode)
