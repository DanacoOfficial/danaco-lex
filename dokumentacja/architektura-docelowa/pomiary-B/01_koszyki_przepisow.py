"""Pomiar skutku reguły wektorowania: ile orzeczeń dzieli ten sam tekst wejściowy wektora.

Wejście (tylko odczyt):
  zrodla/03-orzecznictwo/korpus/<organ>/*.jsonl.zst   - mapa id -> danaco_id, organ
  zrodla/03-orzecznictwo/korpus-wykaz.jsonl           - duplikaty (duplikat_do)
  zrodla/03-orzecznictwo/powiazania/orzeczenie_przepisy.*.jsonl.zst - 17,4 mln powiązań
Wyjście: wyniki/01_koszyki_przepisow.json
"""
import json, os, re, subprocess, sys, time, glob, hashlib
from collections import Counter, defaultdict
import numpy as np

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki")
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
wynik = {}

def strumien(sciezka):
    p = subprocess.Popen(["zstd", "-dcq", sciezka], stdout=subprocess.PIPE, bufsize=1 << 20)
    for linia in p.stdout:
        yield linia
    p.wait()

# 1. mapa id -> (danaco_id, organ) z plików treści; odczyt bez pełnego parsowania JSON
re_id = re.compile(rb'^\{"id": "?(\d+)')
re_dan = re.compile(rb'"danaco_id": "?(\d+)')
organy = sorted(os.listdir(os.path.join(W, "orzeczenia")))
id2dan = {}
id2org = {}
for oi, org in enumerate(organy):
    for plik in sorted(glob.glob(os.path.join(W, "orzeczenia", org, "*.jsonl.zst"))):
        for l in strumien(plik):
            m = re_id.match(l)
            if not m:
                continue
            k = l.rfind(b'"danaco_id": ')
            d = re_dan.match(l, k) if k >= 0 else None
            i = int(m.group(1))
            id2dan[i] = int(d.group(1)) if d else -1
            id2org[i] = oi
wynik["orzeczen_w_plikach_tresci"] = len(id2dan)
wynik["organy"] = organy
print("mapa", len(id2dan), round(time.time() - t0, 1), file=sys.stderr)

# 2. duplikaty z wykazu
duplikat = set()
galaz = {}
with open(os.path.join(W, "orzeczenia-wykaz.jsonl"), "rb") as f:
    for l in f:
        d = json.loads(l)
        if d.get("duplikat_do") is not None:
            duplikat.add(d["danaco_id"])
        galaz[d["danaco_id"]] = d.get("galaz")
wynik["duplikatow_w_wykazie"] = len(duplikat)

org_interp = organy.index("interpretacja")
populacja = {i for i, dn in id2dan.items() if id2org[i] != org_interp and dn not in duplikat}
wynik["populacja_orzeczen_unikalnych_z_trescia"] = len(populacja)
print("populacja", len(populacja), round(time.time() - t0, 1), file=sys.stderr)

# 3. powiązania: klucz przepisu = (akt_skrot, numer); numer pusty = przepis na poziomie aktu
klucze = {}
pary_k = []
pary_o = []
zrodla = Counter()
bez_numeru = 0
bez_aktu = 0
nieznane_id = 0
for plik in sorted(glob.glob(os.path.join(W, "powiazania", "orzeczenie_przepisy.*.jsonl.zst"))):
    for l in strumien(plik):
        d = json.loads(l)
        oid = d["orzeczenie_id"]
        if oid not in id2dan:
            nieznane_id += 1
        akt = d.get("akt_skrot")
        num = d.get("numer")
        if not akt:
            bez_aktu += 1
        if not num:
            bez_numeru += 1
        k = (akt or "", (num or "").strip())
        ki = klucze.get(k)
        if ki is None:
            ki = len(klucze)
            klucze[k] = ki
        pary_k.append(ki)
        pary_o.append(oid)
        zrodla[d.get("zrodlo")] += 1
pk = np.array(pary_k, dtype=np.int64)
po = np.array(pary_o, dtype=np.int64)
del pary_k, pary_o
wynik["powiazan"] = int(pk.size)
wynik["powiazan_bez_aktu"] = bez_aktu
wynik["powiazan_bez_numeru_przepisu"] = bez_numeru
wynik["powiazan_z_id_spoza_plikow_tresci"] = nieznane_id
wynik["kluczy_przepisu_akt_numer"] = len(klucze)
wynik["kluczy_z_numerem"] = sum(1 for (a, n) in klucze if a and n)
print("powiazania", pk.size, round(time.time() - t0, 1), file=sys.stderr)

# ograniczenie do populacji unikalnych orzeczeń, pary unikalne (przepis, orzeczenie)
pop_arr = np.fromiter(populacja, dtype=np.int64)
maska = np.isin(po, pop_arr)
pk, po = pk[maska], po[maska]
MN = int(po.max()) + 1
pary = np.unique(pk * MN + po)
pk_u = pary // MN
po_u = pary % MN
wynik["par_przepis_orzeczenie_unikalnych_w_populacji"] = int(pary.size)

rozmiar = np.bincount(pk_u, minlength=len(klucze))
uzyte = rozmiar[rozmiar > 0]
wynik["kluczy_uzytych_w_populacji"] = int(uzyte.size)
pc = [50, 75, 90, 95, 99, 99.9]
wynik["orzeczen_na_przepis_percentyle"] = {str(p): float(np.percentile(uzyte, p)) for p in pc}
wynik["orzeczen_na_przepis_max"] = int(uzyte.max())
progi = [1, 10, 100, 1000, 10000, 100000]
wynik["przepisow_z_liczba_orzeczen_ponad"] = {str(t): int((uzyte > t).sum()) for t in progi}
roz_pary = rozmiar[pk_u]
wynik["udzial_par_w_koszykach_ponad"] = {str(t): round(float((roz_pary > t).mean()), 4) for t in progi}

odwr = {v: k for k, v in klucze.items()}
top = np.argsort(-rozmiar)[:25]
wynik["najwieksze_koszyki"] = [[odwr[int(i)][0], odwr[int(i)][1], int(rozmiar[i])] for i in top]

# 4. po stronie orzeczenia: najmniejszy koszyk wśród jego przepisów i identyczny zbiór przepisów
kolej = np.lexsort((pk_u, po_u))
po_s, pk_s = po_u[kolej], pk_u[kolej]
granice = np.flatnonzero(np.diff(po_s)) + 1
starty = np.concatenate(([0], granice))
konce = np.concatenate((granice, [po_s.size]))
min_koszyk = np.minimum.reduceat(rozmiar[pk_s], starty)
l_przepisow = konce - starty
orz_z_powiazaniem = int(starty.size)
wynik["orzeczen_populacji_z_co_najmniej_jednym_przepisem"] = orz_z_powiazaniem
wynik["orzeczen_populacji_bez_przepisu"] = len(populacja) - orz_z_powiazaniem
wynik["przepisow_na_orzeczenie_percentyle"] = {str(p): float(np.percentile(l_przepisow, p)) for p in pc}
wynik["udzial_orzeczen_ktorych_najrzadszy_przepis_ma_ponad"] = {
    str(t): round(float((min_koszyk > t).mean()), 4) for t in progi}

sygnatury = Counter()
for s, e in zip(starty.tolist(), konce.tolist()):
    sygnatury[hash(tuple(pk_s[s:e].tolist()))] += 1
grupy = np.array(list(sygnatury.values()))
w_grupie = np.repeat(grupy, grupy)
wynik["orzeczen_z_unikalnym_zbiorem_przepisow"] = int((grupy == 1).sum())
wynik["udzial_orzeczen_dzielacych_identyczny_zbior_przepisow_z_ponad"] = {
    str(t): round(float((w_grupie > t).mean()), 4) for t in [1, 10, 100, 1000]}
wynik["najwieksza_grupa_identycznego_zbioru"] = int(grupy.max())

# 5. pokrycie powiązaniami wg organu
org_pop = Counter(id2org[i] for i in populacja)
org_pow = Counter(id2org[int(o)] for o in po_s[starty])
wynik["pokrycie_wg_organu"] = {
    organy[o]: {"orzeczen": org_pop[o], "z_przepisem": org_pow.get(o, 0),
                "udzial": round(org_pow.get(o, 0) / org_pop[o], 4) if org_pop[o] else None}
    for o in sorted(org_pop)}
wynik["zrodla_powiazan"] = dict(zrodla)
wynik["czas_s"] = round(time.time() - t0, 1)
with open(os.path.join(OUT, "01_koszyki_przepisow.json"), "w") as f:
    json.dump(wynik, f, ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
