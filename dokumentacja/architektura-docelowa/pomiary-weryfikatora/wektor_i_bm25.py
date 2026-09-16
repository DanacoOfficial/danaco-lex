"""Weryfikacja twierdzeń A i B o torze wektorowym zgodnym z pkt 6 i o torze BM25.

Sprawdza:
  - przeciek tytułu redakcyjnego do treści artykułu (A pisze „BM25 po treści artykułu (bez tytułu)”,
      skrypt m2 A indeksuje pole `tekst` bez usuwania nagłówka)
  - BM25 w metodzie A (SQLite FTS5, rdzeń 6 znaków) z nagłówkiem w treści i po jego usunięciu
  - wektor zgodny z regułą na zapytaniach opisowych (A: 1,0–1,25 % @10, B: 0,6 % @10) —
      dwa zapisy tekstu wejściowego (A: adres Dz.U. + tytuł przedmiotowy; B: ELI + tytuł urzędowy)
  - opóźnienie wektora zapytania i przepustowość kodowania (A: 64,9 ms, 40,0/s; B: 60,5 ms, 35,7/s)

Model: BGE-M3 z /danaco/programy/modele/embedder, 6 wątków. Wynik: wyniki/wektor_i_bm25.json
"""
import os
os.environ["OMP_NUM_THREADS"] = "6"
os.environ["MKL_NUM_THREADS"] = "6"
import json
import random
import re
import sqlite3
import statistics
import subprocess
import time
from collections import Counter

import numpy as np
import torch
torch.set_num_threads(6)
from sentence_transformers import SentenceTransformer

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki", "wektor_i_bm25.json")
T0 = time.time()
# skrót: (ELI, adres publikacyjny, tytuł urzędowy, tytuł przedmiotowy) — wartości przepisane ze skryptów A (m2) i B (03)
AKTY = {
    "KC": ("DU/1964/93", "Dz.U. 1964 nr 16 poz. 93", "Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny", "Kodeks cywilny"),
    "KPC": ("DU/1964/296", "Dz.U. 1964 nr 43 poz. 296", "Ustawa z dnia 17 listopada 1964 r. - Kodeks postępowania cywilnego", "Kodeks postępowania cywilnego"),
    "KK": ("DU/1997/553", "Dz.U. 1997 nr 88 poz. 553", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny", "Kodeks karny"),
    "KPK": ("DU/1997/555", "Dz.U. 1997 nr 89 poz. 555", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks postępowania karnego", "Kodeks postępowania karnego"),
    "KKW": ("DU/1997/557", "Dz.U. 1997 nr 90 poz. 557", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny wykonawczy", "Kodeks karny wykonawczy"),
    "KPA": ("DU/1960/168", "Dz.U. 1960 nr 30 poz. 168", "Ustawa z dnia 14 czerwca 1960 r. Kodeks postępowania administracyjnego", "Kodeks postępowania administracyjnego"),
    "KP": ("DU/1974/141", "Dz.U. 1974 nr 24 poz. 141", "Ustawa z dnia 26 czerwca 1974 r. Kodeks pracy", "Kodeks pracy"),
    "KSH": ("DU/2000/1037", "Dz.U. 2000 nr 94 poz. 1037", "Ustawa z dnia 15 września 2000 r. Kodeks spółek handlowych", "Kodeks spółek handlowych"),
    "PPSA": ("DU/2002/1270", "Dz.U. 2002 nr 153 poz. 1270", "Ustawa z dnia 30 sierpnia 2002 r. Prawo o postępowaniu przed sądami administracyjnymi", "Prawo o postępowaniu przed sądami administracyjnymi"),
    "UPTU": ("DU/2004/535", "Dz.U. 2004 nr 54 poz. 535", "Ustawa z dnia 11 marca 2004 r. o podatku od towarów i usług", "o podatku od towarów i usług"),
    "PZP": ("DU/2019/2019", "Dz.U. 2019 poz. 2019", "Ustawa z dnia 11 września 2019 r. - Prawo zamówień publicznych", "Prawo zamówień publicznych"),
    "UGN": ("DU/1997/741", "Dz.U. 1997 nr 115 poz. 741", "Ustawa z dnia 21 sierpnia 1997 r. o gospodarce nieruchomościami", "o gospodarce nieruchomościami"),
    "UPDOF": ("DU/1991/350", "Dz.U. 1991 nr 80 poz. 350", "Ustawa z dnia 26 lipca 1991 r. o podatku dochodowym od osób fizycznych", "o podatku dochodowym od osób fizycznych"),
}
ZESTAW_A = [k for k in AKTY if k != "KKW"]
ZESTAW_B = ["KC", "KPC", "KK", "KPK", "KKW", "KPA"]
wynik = {"model": "BGE-M3", "watki": 6}

art = []
for i in range(1, 6):
    out = subprocess.run(["zstd", "-dcq", f"{W}/artykuly/artykuly.000{i}.jsonl.zst"], capture_output=True).stdout
    for l in out.splitlines():
        d = json.loads(l)
        if d["akt_skrot"] in AKTY:
            art.append(d)


def bez_naglowka(tekst, tytul):
    """Usuwa oznaczenie artykułu i nagłówek redakcyjny z początku treści (jak skrypt B 03)."""
    t = re.sub(r"^\s*(Art\.|§)\s*\S+\.\s*", "", tekst or "", count=1).lstrip()
    for forma in ("[" + tytul + "]", tytul):
        if tytul and t.startswith(forma):
            return t[len(forma):].lstrip(" .\n")
    return tekst or ""


# zestaw A: filtr skryptu m2 (tytuł obecny, nieuchylony, oznaczenie niepuste, jeden wiersz na (akt, artykuł))
zbA, seen = [], set()
for d in art:
    if d["akt_skrot"] in ZESTAW_A and d.get("tytul") and not d.get("uchylony"):
        ozn = re.sub(r"^Art\.\s*", "", d["oznaczenie"] or "").strip()
        if not ozn or d["tekst"].strip().startswith("(uchylony)"):
            continue
        k = (d["akt_skrot"], ozn)
        if k not in seen:
            seen.add(k)
            zbA.append({"akt": d["akt_skrot"], "art": ozn, "tytul": d["tytul"], "tekst": d["tekst"],
                        "tekst_bez": bez_naglowka(d["tekst"], d["tytul"])})
wynik["zestaw_A_artykulow"] = len(zbA)
wynik["przeciek_naglowka_do_tresci"] = {
    "tytul_zawarty_w_tekscie": round(sum(x["tytul"].lower() in x["tekst"].lower() for x in zbA) / len(zbA), 4),
    "naglowek_usuniety_z_poczatku": round(sum(x["tekst_bez"] != x["tekst"] for x in zbA) / len(zbA), 4)}


def rdzen(t):
    return [w[:6] for w in re.findall(r"[a-ząćęłńóśźż]+", t.lower()) if len(w) > 2]


def bm25_fts(zbior, pole, zapytania):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE t USING fts5(tresc)")
    db.executemany("INSERT INTO t(rowid, tresc) VALUES (?, ?)", [(i, " ".join(rdzen(x[pole]))) for i, x in enumerate(zbior)])
    h1 = h10 = 0
    n = 0
    for i in zapytania:
        slowa = sorted(set(rdzen(zbior[i]["tytul"])))
        if not slowa:
            continue
        n += 1
        q = " OR ".join('"' + s + '"*' for s in slowa)
        rows = [r[0] for r in db.execute("SELECT rowid FROM t WHERE t MATCH ? ORDER BY bm25(t) LIMIT 10", (q,))]
        h1 += bool(rows) and rows[0] == i
        h10 += i in rows
    return {"zapytan": n, "hit@1": round(h1 / n, 4), "hit@10": round(h10 / n, 4)}


random.seed(20260914)
wszystkie_A = list(range(len(zbA)))
wynik["bm25_metoda_A_zestaw_A_wszystkie_tytuly"] = {
    "tekst_z_naglowkiem_jak_w_m2": bm25_fts(zbA, "tekst", wszystkie_A),
    "tekst_bez_naglowka": bm25_fts(zbA, "tekst_bez", wszystkie_A)}
print(round(time.time() - T0, 1), wynik["przeciek_naglowka_do_tresci"], wynik["bm25_metoda_A_zestaw_A_wszystkie_tytuly"], flush=True)

# zestaw B: wszystkie bieżące artykuły sześciu kodeksów (jak skrypt B 03)
zbB = []
for d in art:
    if d["akt_skrot"] in ZESTAW_B:
        tyt = (d.get("tytul") or "").strip()
        zbB.append({"akt": d["akt_skrot"], "numer": d["numer"], "tytul": tyt,
                    "tekst": d["tekst"] or "", "tekst_bez": bez_naglowka(d["tekst"], tyt),
                    "uchylony": bool(d.get("uchylony")) or (d["tekst"] or "").strip().lower().startswith("(uchylony")})
wynik["zestaw_B_artykulow"] = len(zbB)
cnt = Counter(x["tytul"].lower() for x in zbB if x["tytul"])
kand = [i for i, x in enumerate(zbB) if x["tytul"] and not x["uchylony"] and cnt[x["tytul"].lower()] == 1
        and len(x["tytul"]) >= 8 and "uchyl" not in x["tytul"].lower()]
zapB = random.sample(kand, min(800, len(kand)))
wynik["bm25_metoda_A_zestaw_B_800"] = {
    "tekst_z_naglowkiem": bm25_fts(zbB, "tekst", zapB),
    "tekst_bez_naglowka": bm25_fts(zbB, "tekst_bez", zapB)}
print(round(time.time() - T0, 1), wynik["bm25_metoda_A_zestaw_B_800"], flush=True)

model = SentenceTransformer("/danaco/programy/modele/embedder", device="cpu")


def koduj(teksty, bs=32):
    t = time.time()
    e = model.encode(teksty, batch_size=bs, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    return e.astype(np.float32), time.time() - t


def ocen(E, Q, cele, akty_idx):
    S = Q @ E.T
    h1 = h10 = a1 = 0
    for qi, c in enumerate(cele):
        top = np.argsort(-S[qi])[:10]
        h1 += int(top[0]) == c
        h10 += c in top.tolist()
        a1 += akty_idx[int(top[0])] == akty_idx[c]
    n = len(cele)
    return {"zapytan": n, "hit@1": round(h1 / n, 4), "hit@10": round(h10 / n, 4), "akt@1": round(a1 / n, 4),
            "losowo@10": round(10 / E.shape[0], 4)}


akty_B = [x["akt"] for x in zbB]
wej_B_urz = [f"art. {x['numer']} | {AKTY[x['akt']][0]} | {AKTY[x['akt']][2][:100]}" for x in zbB]
wej_B_prz = [f"art. {x['numer']} | {AKTY[x['akt']][1]} | {AKTY[x['akt']][3]}" for x in zbB]
E_urz, t_urz = koduj(wej_B_urz)
E_prz, t_prz = koduj(wej_B_prz)
Q_B, _ = koduj([zbB[i]["tytul"] for i in zapB])
wynik["przepustowosc_kodowania_tekstow_na_s"] = {"wariant_urzedowy_ELI": round(len(wej_B_urz) / t_urz, 1),
                                                     "wariant_przedmiotowy_DzU": round(len(wej_B_prz) / t_prz, 1)}
wynik["wektor_zestaw_B_800_zapytan"] = {
    "wariant_B_ELI_tytul_urzedowy": ocen(E_urz, Q_B, zapB, akty_B),
    "wariant_A_DzU_tytul_przedmiotowy": ocen(E_prz, Q_B, zapB, akty_B)}
print(round(time.time() - T0, 1), wynik["wektor_zestaw_B_800_zapytan"], flush=True)

akty_A = [x["akt"] for x in zbA]
wej_A_prz = [f"art. {x['art']} | {AKTY[x['akt']][1]} | {AKTY[x['akt']][3]}" for x in zbA]
E_A, _ = koduj(wej_A_prz)
zapA = random.sample(wszystkie_A, 800)
Q_A, _ = koduj([zbA[i]["tytul"] for i in zapA])
wynik["wektor_zestaw_A_800_zapytan_wariant_przedmiotowy"] = ocen(E_A, Q_A, zapA, akty_A)

czasy = []
for s in random.sample(wej_B_urz, 50):
    t = time.perf_counter()
    model.encode([s], normalize_embeddings=True)
    czasy.append((time.perf_counter() - t) * 1000)
czasy = sorted(czasy[10:])
wynik["wektor_zapytania_ms"] = {"mediana": round(statistics.median(czasy), 1), "p90": round(czasy[int(0.9 * len(czasy))], 1)}
wynik["czas_s"] = round(time.time() - T0, 1)
with open(OUT, "w") as f:
    json.dump(wynik, f, ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
