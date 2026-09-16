"""Weryfikacja twierdzeń A i B: liczebność kluczy wektora, orzeczenia bez wektora, graf cytowań.

Tylko odczyt z zrodla/wyciag/. Najwyżej 6 procesów. Wynik: wyniki/klucze_i_graf.json

Sprawdza:
  - różne klucze (akt, numer) w 17,4 mln powiązań: z numerem (A: 45 205) i łącznie z kluczami bez numeru
  - klucze użyte w populacji unikalnych orzeczeń z treścią (B: 45 987) — z numerem i bez
  - orzeczenia populacji bez żadnego powiązania (B: 20,9 %) i bez powiązania z numerem artykułu
      (brak tekstu wejściowego zgodnego z pkt 6)
  - klucze powiązań, których (akt, numer) nie ma w jednostkach wyciągu
  - krawędzie z cel_id (A, B: 4 928 528)
  - zgodność sygnatura_cel z sygnaturą rekordu: cel_id jako id pliku treści oraz cel_id jako danaco_id
  - cele, których sygnatura należy do >= 2 rekordów (Ustalenia: 31 %)
  - cele będące duplikatami według wykazu (Ustalenia: 10,7 %)
  - rekordy o id większym niż największe id w grafie (Ustalenia: id > 3 173 080 bez krawędzi)
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from multiprocessing import Pool

import numpy as np

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki", "klucze_i_graf.json")
T0 = time.time()

RE_ID = re.compile(rb'^\{"id": "?(\d+)')
RE_SYG = re.compile(rb'"sygnatura": "((?:[^"\\]|\\.)*)"')
RE_DAN = re.compile(rb'"danaco_id": "?(\d+)')


def strumien(sciezka):
    p = subprocess.Popen(["zstd", "-dcq", sciezka], stdout=subprocess.PIPE, bufsize=1 << 20)
    for linia in p.stdout:
        yield linia
    p.wait()


def norm_syg(s):
    return re.sub(r"\s+", " ", s.upper()).strip()


def czytaj_tresc(zadanie):
    organ, plik = zadanie
    ids, dans, sygs = [], [], []
    for l in strumien(plik):
        m = RE_ID.match(l)
        if not m:
            continue
        s = RE_SYG.search(l, 0, 4000)
        k = l.rfind(b'"danaco_id": ')
        d = RE_DAN.match(l, k) if k >= 0 else None
        ids.append(int(m.group(1)))
        dans.append(int(d.group(1)) if d else -1)
        try:
            sygs.append(norm_syg(json.loads(b'"' + s.group(1) + b'"')) if s else "")
        except ValueError:
            sygs.append("")
    return organ, np.array(ids, np.int64), np.array(dans, np.int64), sygs


def log(*a):
    print(round(time.time() - T0, 1), *a, file=sys.stderr, flush=True)


# 1. mapa id -> danaco_id, organ, sygnatura (pliki treści)
organy = sorted(os.listdir(os.path.join(W, "orzeczenia")))
zadania = [(o, p) for o in organy for p in sorted(glob.glob(os.path.join(W, "orzeczenia", o, "*.jsonl.zst")))]
with Pool(6) as pool:
    czesci = pool.map(czytaj_tresc, zadania, chunksize=1)
wynik = {"pliki_tresci": len(zadania)}
max_id = max(int(c[1].max()) for c in czesci if c[1].size)
N = max_id + 1
DAN = np.full(N, -1, np.int64)
ORG = np.full(N, -1, np.int16)
SYG = [""] * N
for organ, ids, dans, sygs in czesci:
    DAN[ids] = dans
    ORG[ids] = organy.index(organ)
    for i, s in zip(ids.tolist(), sygs):
        SYG[i] = s
del czesci
obecne = ORG >= 0
wynik["rekordow_w_plikach_tresci"] = int(obecne.sum())
wynik["max_id_w_plikach_tresci"] = max_id
log("mapa", wynik["rekordow_w_plikach_tresci"])

# 2. wykaz: duplikaty po danaco_id
wykaz_stat_przed = os.stat(os.path.join(W, "orzeczenia-wykaz.jsonl"))
RE_W_DAN = re.compile(rb'"danaco_id": (\d+)')
RE_W_DUP = re.compile(rb'"duplikat_do": (null|\d+)')
dup_dan = set()
wierszy_wykazu = 0
with open(os.path.join(W, "orzeczenia-wykaz.jsonl"), "rb") as f:
    for l in f:
        wierszy_wykazu += 1
        m = RE_W_DAN.search(l, 0, 200)
        d = RE_W_DUP.search(l)
        if m and d and d.group(1) != b"null":
            dup_dan.add(int(m.group(1)))
wykaz_stat_po = os.stat(os.path.join(W, "orzeczenia-wykaz.jsonl"))
wynik["wykaz"] = {"wierszy": wierszy_wykazu, "duplikatow": len(dup_dan),
                  "plik_zmienil_sie_w_trakcie": wykaz_stat_przed.st_mtime != wykaz_stat_po.st_mtime,
                  "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(wykaz_stat_po.st_mtime))}
dup_arr = np.fromiter(dup_dan, np.int64)
JEST_DUP = np.isin(DAN, dup_arr) & (DAN >= 0)
org_interp = organy.index("interpretacja")
POP = obecne & (ORG != org_interp) & ~JEST_DUP
wynik["populacja_unikalnych_z_trescia"] = int(POP.sum())
log("wykaz", wynik["wykaz"], "populacja", wynik["populacja_unikalnych_z_trescia"])

# 3. jednostki wyciągu: (akt_skrot, numer)
jednostki = set()
jednostek = 0
for p in sorted(glob.glob(os.path.join(W, "artykuly", "artykuly.000*.jsonl.zst"))):
    for l in strumien(p):
        d = json.loads(l)
        jednostek += 1
        jednostki.add((d["akt_skrot"], (d.get("numer") or "").strip()))
wynik["jednostki_wyciagu"] = {"jednostek": jednostek, "kluczy_akt_numer": len(jednostki)}
log("jednostki", wynik["jednostki_wyciagu"])


def czytaj_powiazania(plik):
    klucze_wszystkie = Counter()
    klucze_pop = Counter()
    dok_pop_dowolne = set()
    dok_pop_z_numerem = set()
    powiazan_pop = powiazan_pop_z_numerem = powiazan_pop_klucz_w_jednostkach = 0
    for l in strumien(plik):
        d = json.loads(l)
        oid = d["orzeczenie_id"]
        akt = d.get("akt_skrot") or ""
        num = (d.get("numer") or "").strip()
        klucze_wszystkie[(akt, num)] += 1
        if oid < N and POP[oid]:
            powiazan_pop += 1
            klucze_pop[(akt, num)] += 1
            dok_pop_dowolne.add(oid)
            if akt and num:
                powiazan_pop_z_numerem += 1
                dok_pop_z_numerem.add(oid)
                if (akt, num) in jednostki:
                    powiazan_pop_klucz_w_jednostkach += 1
    return (klucze_wszystkie, klucze_pop, np.fromiter(dok_pop_dowolne, np.int64),
            np.fromiter(dok_pop_z_numerem, np.int64), powiazan_pop, powiazan_pop_z_numerem,
            powiazan_pop_klucz_w_jednostkach)


with Pool(6) as pool:
    wyn = pool.map(czytaj_powiazania, sorted(glob.glob(os.path.join(W, "powiazania", "orzeczenie_przepisy.*.jsonl.zst"))))
kw, kp = Counter(), Counter()
dd, dn = [], []
pp = ppn = ppj = 0
for a, b, c, e, f, g, h in wyn:
    kw.update(a); kp.update(b); dd.append(c); dn.append(e); pp += f; ppn += g; ppj += h
dok_dowolne = np.unique(np.concatenate(dd)).size
dok_z_numerem = np.unique(np.concatenate(dn)).size
pop = wynik["populacja_unikalnych_z_trescia"]
klucze_pop_z_numerem = [k for k in kp if k[0] and k[1]]
wynik["klucze_w_calych_powiazaniach"] = {
    "powiazan": int(sum(kw.values())),
    "kluczy_z_aktem_i_numerem": sum(1 for k in kw if k[0] and k[1]),
    "kluczy_lacznie_z_pustym_aktem_lub_numerem": len(kw)}
wynik["klucze_w_populacji"] = {
    "kluczy_lacznie_jak_B": len(kp),
    "kluczy_z_aktem_i_numerem": len(klucze_pop_z_numerem),
    "kluczy_bez_numeru_albo_bez_aktu": len(kp) - len(klucze_pop_z_numerem),
    "kluczy_z_numerem_obecnych_w_jednostkach_wyciagu": sum(1 for k in klucze_pop_z_numerem if k in jednostki)}
wynik["orzeczenia_bez_wektora"] = {
    "populacja": pop,
    "z_dowolnym_powiazaniem": int(dok_dowolne),
    "bez_powiazania": pop - int(dok_dowolne), "bez_powiazania_udzial": round((pop - dok_dowolne) / pop, 4),
    "z_powiazaniem_z_numerem_artykulu": int(dok_z_numerem),
    "bez_tekstu_wejsciowego_zgodnego_z_pkt6": pop - int(dok_z_numerem),
    "bez_tekstu_wejsciowego_udzial": round((pop - dok_z_numerem) / pop, 4)}
wynik["powiazania_populacji_wobec_jednostek"] = {
    "powiazan_w_populacji": pp, "z_aktem_i_numerem": ppn,
    "klucz_obecny_w_jednostkach_wyciagu": ppj, "udzial_obecnych": round(ppj / ppn, 4)}
log("powiazania", wynik["klucze_w_populacji"], wynik["orzeczenia_bez_wektora"])
del kw, kp, dd, dn, wyn


def czytaj_cytowania(plik):
    zr, ce, sy = [], [], []
    bez = 0
    for l in strumien(plik):
        d = json.loads(l)
        if d.get("cel_id") is None:
            bez += 1
            continue
        zr.append(d["zrodlo_id"]); ce.append(d["cel_id"]); sy.append(norm_syg(d.get("sygnatura_cel") or ""))
    return np.array(zr, np.int64), np.array(ce, np.int64), sy, bez


with Pool(6) as pool:
    cz = pool.map(czytaj_cytowania, sorted(glob.glob(os.path.join(W, "powiazania", "orzeczenie_cytuje.*.jsonl.zst"))))
ZR = np.concatenate([c[0] for c in cz]); CE = np.concatenate([c[1] for c in cz])
SC = [s for c in cz for s in c[2]]
bez_celu = sum(c[3] for c in cz)
del cz
n_kr = int(CE.size)
wynik["krawedzie"] = {"wszystkich": n_kr + bez_celu, "z_cel_id": n_kr, "bez_cel_id": bez_celu}

# sygnatura krawędzi wobec sygnatury rekordu
zgodne_id = 0
sprawdzone_id = 0
for c, s in zip(CE.tolist(), SC):
    if c < N and SYG[c]:
        sprawdzone_id += 1
        zgodne_id += SYG[c] == s
dan2id = {}
for i in np.flatnonzero(DAN >= 0).tolist():
    dan2id[int(DAN[i])] = i
zgodne_dan = sprawdzone_dan = 0
for c, s in zip(CE.tolist(), SC):
    i = dan2id.get(c)
    if i is not None and SYG[i]:
        sprawdzone_dan += 1
        zgodne_dan += SYG[i] == s
wynik["zgodnosc_sygnatury_celu"] = {
    "cel_id_jako_id_pliku_tresci": {"sprawdzone": sprawdzone_id, "zgodne": zgodne_id,
                                    "udzial_zgodnych": round(zgodne_id / max(1, sprawdzone_id), 4)},
    "cel_id_jako_danaco_id": {"sprawdzone": sprawdzone_dan, "zgodne": zgodne_dan,
                              "udzial_zgodnych": round(zgodne_dan / max(1, sprawdzone_dan), 4)}}
log("zgodnosc", wynik["zgodnosc_sygnatury_celu"])

# sygnatura celu należąca do >= 2 rekordów (wszystkie rekordy bez interpretacji; oraz sama populacja)
licz_wszystkie = Counter(SYG[i] for i in np.flatnonzero(obecne & (ORG != org_interp)).tolist() if SYG[i])
licz_pop = Counter(SYG[i] for i in np.flatnonzero(POP).tolist() if SYG[i])
cele = np.unique(CE)
cele_ok = [c for c in cele.tolist() if c < N and SYG[c]]
wiel_wsz = sum(1 for c in cele_ok if licz_wszystkie[SYG[c]] >= 2)
wiel_pop = sum(1 for c in cele_ok if licz_pop[SYG[c]] >= 2)
kr_wiel_wsz = sum(1 for c in CE.tolist() if c < N and SYG[c] and licz_wszystkie[SYG[c]] >= 2)
wynik["sygnatura_celu_wieloznaczna"] = {
    "celow_roznych": int(cele.size), "celow_z_sygnatura": len(cele_ok),
    "celow_sygnatura_w_co_najmniej_2_rekordach_wszystkie": wiel_wsz,
    "udzial_celow_wszystkie": round(wiel_wsz / len(cele_ok), 4),
    "celow_sygnatura_w_co_najmniej_2_rekordach_bez_duplikatow": wiel_pop,
    "udzial_celow_bez_duplikatow": round(wiel_pop / len(cele_ok), 4),
    "krawedzi_do_celu_wieloznacznego_wszystkie": kr_wiel_wsz,
    "udzial_krawedzi": round(kr_wiel_wsz / n_kr, 4)}
log("wieloznacznosc", wynik["sygnatura_celu_wieloznaczna"])

# cele i źródła będące duplikatami według wykazu
cele_in = cele[cele < N]
dup_cele = int(JEST_DUP[cele_in].sum())
kr_dup_cel = int(JEST_DUP[CE[CE < N]].sum())
kr_dup_zr = int(JEST_DUP[ZR[ZR < N]].sum())
wynik["duplikaty_w_grafie"] = {
    "celow_duplikatow": dup_cele, "udzial_celow": round(dup_cele / cele.size, 4),
    "krawedzi_do_duplikatu": kr_dup_cel, "udzial_krawedzi_do_duplikatu": round(kr_dup_cel / n_kr, 4),
    "krawedzi_z_duplikatu": kr_dup_zr, "udzial_krawedzi_z_duplikatu": round(kr_dup_zr / n_kr, 4)}

# rekordy spoza zasięgu grafu
max_graf = int(max(ZR.max(), CE.max()))
wynik["zasieg_grafu"] = {
    "max_id_w_grafie": max_graf,
    "rekordow_tresci_o_id_wiekszym": int(obecne[max_graf + 1:].sum()),
    "w_tym_organy": dict(Counter(organy[o] for o in ORG[max_graf + 1:][obecne[max_graf + 1:]].tolist()))}
wynik["czas_s"] = round(time.time() - T0, 1)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    json.dump(wynik, f, ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
