"""Pomiar: co wektor z ok. 150 znaków (numer artykułu, numer aktu, tytuł aktu) potrafi rozróżnić.

Materiał: bieżące brzmienia artykułów sześciu kodeksów z wyciągu (KC, KPC, KK, KPK, KKW, KPA).
Zapytania:
  Z1 - nagłówki artykułów z wyciągu (redakcyjne, 2-10 wyrazów) -> artykuł, do którego należą
  Z2 - nagłówki komentarzy (tytul_artykulu) -> (kodeks, numer_artykulu)
Warianty indeksu:
  V  - wektor zgodny z regułą: "art. {numer} | {ELI} | {tytuł aktu}" (wymóg z pkt 6 zlecenia)
  T  - kontrfaktyczny wektor treści artykułu (bez nagłówka); wyłącznie jako miara utraty, nie projekt
  L  - BM25 po treści artykułu (bez nagłówka), obcinanie wyrazów do 6 znaków; krok "przed wektorem"
Model: BGE-M3 z /danaco/programy/modele/embedder, 6 wątków.
Wyjście: wyniki/03_rozroznialnosc_wektora.json
"""
import os
os.environ["OMP_NUM_THREADS"] = "6"
os.environ["MKL_NUM_THREADS"] = "6"
import json, re, subprocess, time, random, statistics
from collections import defaultdict, Counter
import numpy as np
import torch
torch.set_num_threads(6)
from sentence_transformers import SentenceTransformer

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki")
os.makedirs(OUT, exist_ok=True)
AKTY = {"KC": ("DU/1964/93", "Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny"),
        "KPC": ("DU/1964/296", "Ustawa z dnia 17 listopada 1964 r. - Kodeks postępowania cywilnego"),
        "KK": ("DU/1997/553", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny"),
        "KPK": ("DU/1997/555", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks postępowania karnego"),
        "KKW": ("DU/1997/557", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny wykonawczy"),
        "KPA": ("DU/1960/168", "Ustawa z dnia 14 czerwca 1960 r. Kodeks postępowania administracyjnego")}
T0 = time.time()
wynik = {"model": "BGE-M3", "watki": 6}

def wiersze(p):
    return subprocess.run(["zstd", "-dcq", p], capture_output=True).stdout.splitlines()

art = []
for i in range(1, 6):
    for l in wiersze(f"{W}/artykuly/artykuly.000{i}.jsonl.zst"):
        d = json.loads(l)
        if d["akt_skrot"] in AKTY:
            art.append(d)
naglowek_usun = re.compile(r"^\s*(Art\.|§)\s*\S+\.\s*", re.I)
dok = []
for d in art:
    tyt = (d.get("tytul") or "").strip()
    tekst = naglowek_usun.sub("", d["tekst"] or "", count=1).lstrip()
    for forma in (tyt, "[" + tyt + "]"):
        if tyt and tekst.startswith(forma):
            tekst = tekst[len(forma):].lstrip(" .\n")
    eli, tytul_aktu = AKTY[d["akt_skrot"]]
    wej = f"art. {d['numer']} | {eli} | {tytul_aktu[:100]}"
    dok.append({"akt": d["akt_skrot"], "numer": d["numer"], "tytul": tyt, "tekst": tekst.strip(),
                "uchylony": bool(d.get("uchylony")) or tekst.strip().lower().startswith("(uchylony")
                , "wejscie": wej})
wynik["artykulow"] = len(dok)
wynik["dlugosc_wejscia_wektora_znaki"] = {
    "mediana": statistics.median(len(x["wejscie"]) for x in dok), "max": max(len(x["wejscie"]) for x in dok)}
kl = Counter((x["akt"], x["numer"]) for x in dok)
wynik["kolizje_klucza_akt_numer"] = sum(1 for v in kl.values() if v > 1)
wej_c = Counter(x["wejscie"] for x in dok)
wynik["identyczne_teksty_wejscia_dla_roznych_artykulow"] = sum(v for v in wej_c.values() if v > 1)

# zapytania Z1: nagłówki artykułów nieuchylonych, niepowtarzalne w obrębie zbioru
cnt_tyt = Counter(x["tytul"].lower() for x in dok if x["tytul"])
z1 = [(x["tytul"], i) for i, x in enumerate(dok)
      if x["tytul"] and not x["uchylony"] and cnt_tyt[x["tytul"].lower()] == 1
      and len(x["tytul"]) >= 8 and "uchyl" not in x["tytul"].lower()]
random.seed(20260914)
z1 = random.sample(z1, min(1500, len(z1)))
# zapytania Z2: nagłówki komentarzy -> (kodeks, numer)
idx_klucz = defaultdict(list)
for i, x in enumerate(dok):
    idx_klucz[(x["akt"], x["numer"])].append(i)
z2 = []
widziane = set()
for l in wiersze(f"{W}/pismiennictwo/komentarze.0001.jsonl.zst"):
    k = json.loads(l)
    t = (k.get("tytul_artykulu") or "").strip()
    t = re.sub(r"^\([a-z]{1,2}\)\s*", "", t)
    t = re.sub(r"^\[|\]$", "", t)
    if k["kodeks"] in AKTY and k.get("numer_artykulu") and len(t) >= 8 and "bez przypisania" not in t:
        cel = idx_klucz.get((k["kodeks"], k["numer_artykulu"]))
        if cel and (t.lower(), cel[0]) not in widziane:
            widziane.add((t.lower(), cel[0]))
            z2.append((t, cel))
wynik["zapytan_Z1"] = len(z1)
wynik["zapytan_Z2"] = len(z2)

model = SentenceTransformer("/danaco/programy/modele/embedder", device="cpu")
model.max_seq_length = 512

def koduj(teksty, bs=32):
    t = time.time()
    e = model.encode(teksty, batch_size=bs, normalize_embeddings=True, convert_to_numpy=True,
                     show_progress_bar=False)
    return e.astype(np.float32), time.time() - t

EV, tv = koduj([x["wejscie"] for x in dok])
wynik["kodowanie_V_tekstow_na_s"] = round(len(dok) / tv, 1)
EZ1, _ = koduj([q for q, _ in z1])
EZ2, _ = koduj([q for q, _ in z2])

# kontrfaktyczny T - próbka artykułów objętych zapytaniami plus losowe tło, cap 1000 znaków
EQ_T_ids = sorted(set([i for _, i in z1] + [c for _, cs in z2 for c in cs]))
EQ_T_ids = sorted(set(EQ_T_ids) | set(random.sample(range(len(dok)), min(len(dok), 2500))))
ET_part, tt = koduj([(dok[i]["tekst"] or " ")[:1000] for i in EQ_T_ids], bs=16)
wynik["kodowanie_T_tekstow_na_s"] = round(len(EQ_T_ids) / tt, 1)
wynik["artykulow_w_indeksie_T"] = len(EQ_T_ids)

# opóźnienie wektora pojedynczego zapytania
probki = [x["wejscie"] for x in random.sample(dok, 40)]
czasy = []
for s in probki:
    t = time.perf_counter(); model.encode([s], normalize_embeddings=True); czasy.append((time.perf_counter() - t) * 1000)
czasy.sort()
wynik["wektor_zapytania_150_znakow_ms"] = {"mediana": round(czasy[len(czasy)//2], 1), "p90": round(czasy[int(len(czasy)*0.9)], 1)}

def ocen(E_idx, ids_idx, EQ, zlote, nazwa, k=10):
    S = EQ @ E_idx.T
    trafy1 = trafy10 = rr = akt1 = 0
    rangi = []
    for qi, cel in enumerate(zlote):
        cel = set(cel if isinstance(cel, list) else [cel])
        porz = np.argsort(-S[qi])
        lista = [ids_idx[j] for j in porz]
        poz = next(r for r, j in enumerate(lista) if j in cel) if any(j in cel for j in ids_idx) else None
        if poz is None:
            continue
        rangi.append(poz + 1)
        trafy1 += poz == 0
        trafy10 += poz < k
        rr += 1 / (poz + 1)
        akt1 += dok[lista[0]]["akt"] == dok[next(iter(cel))]["akt"]
    n = len(rangi)
    return {"zapytan": n, "hit@1": round(trafy1 / n, 4), "hit@10": round(trafy10 / n, 4),
            "MRR": round(rr / n, 4), "mediana_rangi": statistics.median(rangi),
            "akt_trafiony_na_pozycji_1": round(akt1 / n, 4), "kandydatow": len(ids_idx)}

wszystkie = list(range(len(dok)))
wynik["V_Z1"] = ocen(EV, wszystkie, EZ1, [c for _, c in z1], "V_Z1")
wynik["V_Z2"] = ocen(EV, wszystkie, EZ2, [c for _, c in z2], "V_Z2")
EV_T = EV[EQ_T_ids]
wynik["V_Z1_na_zbiorze_T"] = ocen(EV_T, EQ_T_ids, EZ1, [c for _, c in z1], "V_Z1T")
wynik["T_Z1"] = ocen(ET_part, EQ_T_ids, EZ1, [c for _, c in z1], "T_Z1")
wynik["V_Z2_na_zbiorze_T"] = ocen(EV_T, EQ_T_ids, EZ2, [c for _, c in z2], "V_Z2T")
wynik["T_Z2"] = ocen(ET_part, EQ_T_ids, EZ2, [c for _, c in z2], "T_Z2")

# losowy punkt odniesienia: artykuł właściwego aktu wskazany losowo
na_akt = Counter(x["akt"] for x in dok)
wynik["los_hit10_w_obrebie_aktu_srednio"] = round(statistics.mean(10 / na_akt[dok[c]["akt"]] for _, c in z1), 4)

# L - BM25 po treści, rdzeń = 6 pierwszych znaków wyrazu
def rdzenie(s):
    return [w[:6] for w in re.findall(r"[a-ząćęłńóśźż0-9]+", s.lower()) if len(w) > 2]
df = Counter()
tf = []
for x in dok:
    c = Counter(rdzenie(x["tekst"]))
    tf.append(c)
    df.update(c.keys())
N = len(dok)
avgdl = statistics.mean(sum(c.values()) or 1 for c in tf)
idf = {t: np.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
post = defaultdict(list)
for i, c in enumerate(tf):
    dl = sum(c.values()) or 1
    for t, f in c.items():
        post[t].append((i, f * 2.2 / (f + 1.2 * (0.25 + 0.75 * dl / avgdl))))

def bm25(q):
    s = np.zeros(N, dtype=np.float32)
    for t in set(rdzenie(q)):
        for i, w in post.get(t, ()):
            s[i] += idf[t] * w
    return s

def ocen_l(zapytania, k=10):
    t = time.time()
    trafy10 = trafy1 = rr = 0
    rangi = []
    for q, cel in zapytania:
        cel = set(cel if isinstance(cel, list) else [cel])
        s = bm25(q)
        porz = np.argsort(-s)
        poz = next(r for r, j in enumerate(porz) if j in cel)
        rangi.append(poz + 1); trafy1 += poz == 0; trafy10 += poz < k; rr += 1 / (poz + 1)
    n = len(rangi)
    return {"zapytan": n, "hit@1": round(trafy1 / n, 4), "hit@10": round(trafy10 / n, 4),
            "MRR": round(rr / n, 4), "mediana_rangi": statistics.median(rangi),
            "ms_na_zapytanie": round((time.time() - t) * 1000 / n, 2)}
wynik["L_Z1"] = ocen_l(z1)
wynik["L_Z2"] = ocen_l(z2)

# L -> V: kandydaci BM25 zamienieni na tekst wejściowy reguły i rozstrzygnięci wektorem zapytania
# (sprawdza, czy wektor po kroku leksykalnym nie psuje porządku: fuzja rang RRF)
def ocen_lv(zapytania, EQ, k=10, glebia=50):
    trafy10 = rr = 0
    for qi, (q, cel) in enumerate(zapytania):
        cel = set(cel if isinstance(cel, list) else [cel])
        s = bm25(q)
        kand = np.argsort(-s)[:glebia]
        sv = EV[kand] @ EQ[qi]
        rv = np.argsort(np.argsort(-sv))
        rrf = [1 / (60 + r) + 1 / (60 + int(rv[r])) for r in range(len(kand))]
        porz = [int(kand[j]) for j in np.argsort(-np.array(rrf))]
        poz = next((r for r, j in enumerate(porz) if j in cel), None)
        if poz is not None:
            trafy10 += poz < k; rr += 1 / (poz + 1)
    n = len(zapytania)
    return {"zapytan": n, "hit@10": round(trafy10 / n, 4), "MRR": round(rr / n, 4)}
wynik["L_V_RRF_Z1"] = ocen_lv(z1, EZ1)
wynik["L_V_RRF_Z2"] = ocen_lv(z2, EZ2)

# podobieństwo kosinusowe wektorów V: ten sam akt, sąsiedni numer vs inne akty
kc = [i for i, x in enumerate(dok) if x["akt"] == "KC"][:400]
kk = [i for i, x in enumerate(dok) if x["akt"] == "KK"][:400]
S_in = EV[kc] @ EV[kc].T
S_out = EV[kc] @ EV[kk].T
wynik["kosinus_V_ten_sam_akt_rozne_artykuly_mediana"] = round(float(np.median(S_in[np.triu_indices(len(kc), 1)])), 4)
wynik["kosinus_V_rozne_akty_mediana"] = round(float(np.median(S_out)), 4)
wynik["kosinus_zapytanie_Z1_do_wlasciwego_V_mediana"] = round(float(np.median([EZ1[q] @ EV[c] for q, (_, c) in enumerate(z1)])), 4)

# 4. przeszukanie siłowe: 100 tys. i 1 mln wektorów 1024 float32, 6 wątków
for n in (100_000, 1_000_000):
    X = torch.randn(n, 1024, dtype=torch.float32)
    X = torch.nn.functional.normalize(X, dim=1)
    q = X[:1].clone()
    cz = []
    for _ in range(20):
        t = time.perf_counter(); torch.topk(X @ q[0], 100); cz.append((time.perf_counter() - t) * 1000)
    cz.sort()
    wynik[f"przeszukanie_silowe_{n}_ms_mediana"] = round(cz[10], 2)
    del X
wynik["czas_s"] = round(time.time() - T0, 1)
with open(os.path.join(OUT, "03_rozroznialnosc_wektora.json"), "w") as f:
    json.dump(wynik, f, ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
