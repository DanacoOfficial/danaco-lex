#!/usr/bin/env python3
"""Pomiar M2: co rozroznia wektor zbudowany wylacznie z (numer artykulu, numer aktu,
tytul aktu <=100 znakow). BGE-M3, 6 watkow. Dwanascie aktow, wszystkie artykuly.
Q1 - warianty zapisu adresu przepisu; Q2 - zapytanie opisowe (tytul redakcyjny artykulu).
Obok: tor leksykalny BM25 (SQLite FTS5, obciecie wyrazow do 6 znakow) nad trescia artykulu."""
import json, os, random, re, sqlite3, subprocess, glob, time, statistics
os.environ["OMP_NUM_THREADS"] = "6"
import numpy as np, torch
torch.set_num_threads(6)
from sentence_transformers import SentenceTransformer

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
AKTY = {  # skrot: (eli, adres publikacyjny, tytul urzedowy, tytul bez czlonu "Ustawa z dnia", forma przypadku zaleznego)
 "KC":   ("DU/1964/93",  "Dz.U. 1964 nr 16 poz. 93",  "Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny", "Kodeks cywilny", "kodeksu cywilnego", "k.c."),
 "KPC":  ("DU/1964/296", "Dz.U. 1964 nr 43 poz. 296", "Ustawa z dnia 17 listopada 1964 r. - Kodeks postępowania cywilnego", "Kodeks postępowania cywilnego", "kodeksu postępowania cywilnego", "k.p.c."),
 "KK":   ("DU/1997/553", "Dz.U. 1997 nr 88 poz. 553", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny", "Kodeks karny", "kodeksu karnego", "k.k."),
 "KPK":  ("DU/1997/555", "Dz.U. 1997 nr 89 poz. 555", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks postępowania karnego", "Kodeks postępowania karnego", "kodeksu postępowania karnego", "k.p.k."),
 "KPA":  ("DU/1960/168", "Dz.U. 1960 nr 30 poz. 168", "Ustawa z dnia 14 czerwca 1960 r. Kodeks postępowania administracyjnego", "Kodeks postępowania administracyjnego", "kodeksu postępowania administracyjnego", "k.p.a."),
 "KP":   ("DU/1974/141", "Dz.U. 1974 nr 24 poz. 141", "Ustawa z dnia 26 czerwca 1974 r. Kodeks pracy", "Kodeks pracy", "kodeksu pracy", "k.p."),
 "KSH":  ("DU/2000/1037","Dz.U. 2000 nr 94 poz. 1037", "Ustawa z dnia 15 września 2000 r. Kodeks spółek handlowych", "Kodeks spółek handlowych", "kodeksu spółek handlowych", "k.s.h."),
 "PPSA": ("DU/2002/1270","Dz.U. 2002 nr 153 poz. 1270", "Ustawa z dnia 30 sierpnia 2002 r. Prawo o postępowaniu przed sądami administracyjnymi", "Prawo o postępowaniu przed sądami administracyjnymi", "prawa o postępowaniu przed sądami administracyjnymi", "p.p.s.a."),
 "UPTU": ("DU/2004/535", "Dz.U. 2004 nr 54 poz. 535", "Ustawa z dnia 11 marca 2004 r. o podatku od towarów i usług", "o podatku od towarów i usług", "ustawy o podatku od towarów i usług", "u.p.t.u."),
 "PZP":  ("DU/2019/2019","Dz.U. 2019 poz. 2019", "Ustawa z dnia 11 września 2019 r. - Prawo zamówień publicznych", "Prawo zamówień publicznych", "prawa zamówień publicznych", "p.z.p."),
 "UGN":  ("DU/1997/741", "Dz.U. 1997 nr 115 poz. 741", "Ustawa z dnia 21 sierpnia 1997 r. o gospodarce nieruchomościami", "o gospodarce nieruchomościami", "ustawy o gospodarce nieruchomościami", "u.g.n."),
 "UPDOF":("DU/1991/350", "Dz.U. 1991 nr 80 poz. 350", "Ustawa z dnia 26 lipca 1991 r. o podatku dochodowym od osób fizycznych", "o podatku dochodowym od osób fizycznych", "ustawy o podatku dochodowym od osób fizycznych", "u.p.d.o.f."),
}

def wczytaj():
    jedn = []
    for f in sorted(glob.glob(W + "/artykuly/artykuly.000*.jsonl.zst")):
        p = subprocess.Popen(["zstd", "-dcq", f], stdout=subprocess.PIPE)
        for l in p.stdout:
            r = json.loads(l)
            if r["akt_skrot"] in AKTY and r.get("tytul") and not r.get("uchylony"):
                ozn = re.sub(r"^Art\.\s*", "", r["oznaczenie"] or "").strip()
                if not ozn or r["tekst"].strip().startswith("(uchylony)"):
                    continue
                jedn.append({"akt": r["akt_skrot"], "art": ozn, "tytul": r["tytul"], "tekst": r["tekst"]})
    # jeden wiersz na (akt, artykul)
    seen = set(); out = []
    for j in jedn:
        k = (j["akt"], j["art"])
        if k not in seen:
            seen.add(k); out.append(j)
    return out

def rdzen(t):
    return [w[:6] for w in re.findall(r"[a-ząćęłńóśźż]+", t.lower()) if len(w) > 2]

def main():
    t0 = time.time(); random.seed(20260914)
    jedn = wczytaj()
    model = SentenceTransformer("/danaco/programy/modele/embedder", device="cpu")
    def emb(teksty):
        return model.encode(teksty, batch_size=64, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    wynik = {"artykulow": len(jedn), "aktow": len(AKTY)}
    klucze = {}
    for nazwa, idx_tyt in (("F1_tytul_urzedowy", 2), ("F2_tytul_przedmiotowy", 3)):
        teksty = [f"art. {j['art']} | {AKTY[j['akt']][1]} | {AKTY[j['akt']][idx_tyt]}" for j in jedn]
        ts = time.time(); klucze[nazwa] = emb(teksty); dt = time.time() - ts
        wynik[nazwa] = {"przyklad": teksty[0], "dlugosc_srednia_znakow": round(statistics.mean(len(t) for t in teksty), 1),
                        "tekstow_na_s_6_watkow": round(len(teksty) / dt, 1)}
    akty_lista = [j["akt"] for j in jedn]
    # podobienstwa miedzy kluczami
    for nazwa, E in klucze.items():
        idx_wg_aktu = {}
        for i, a in enumerate(akty_lista): idx_wg_aktu.setdefault(a, []).append(i)
        sasiad, ten_akt, inny_akt_ten_numer, inny_akt = [], [], [], []
        po_numerze = {}
        for i, j in enumerate(jedn): po_numerze.setdefault(j["art"], []).append(i)
        for a, idx in idx_wg_aktu.items():
            for x, y in zip(idx, idx[1:]): sasiad.append(float(E[x] @ E[y]))
            for _ in range(300):
                x, y = random.sample(idx, 2); ten_akt.append(float(E[x] @ E[y]))
        for num, idx in po_numerze.items():
            if len(idx) > 1:
                for x, y in zip(idx, idx[1:]): inny_akt_ten_numer.append(float(E[x] @ E[y]))
        for _ in range(3000):
            x, y = random.sample(range(len(jedn)), 2)
            if akty_lista[x] != akty_lista[y]: inny_akt.append(float(E[x] @ E[y]))
        f = lambda v: {"n": len(v), "mediana": round(statistics.median(v), 4), "p05": round(sorted(v)[int(0.05*len(v))], 4), "p95": round(sorted(v)[int(0.95*len(v))], 4)}
        wynik[nazwa]["cos_sasiednie_artykuly_tego_aktu"] = f(sasiad)
        wynik[nazwa]["cos_losowe_artykuly_tego_aktu"] = f(ten_akt)
        wynik[nazwa]["cos_ten_numer_inny_akt"] = f(inny_akt_ten_numer)
        wynik[nazwa]["cos_losowe_rozne_akty"] = f(inny_akt)
    # Q1: warianty zapisu adresu
    proba = random.sample(range(len(jedn)), 300)
    warianty = {"skrot_kropkowy": lambda j: f"art. {j['art']} {AKTY[j['akt']][5]}",
                "nazwa_w_dopelniaczu": lambda j: f"art. {j['art']} {AKTY[j['akt']][4]}",
                "sam_numer_i_skrot": lambda j: f"{j['art']} {j['akt']}"}
    for nazwa, E in klucze.items():
        q1 = {}
        for wn, fn in warianty.items():
            Q = emb([fn(jedn[i]) for i in proba]); S = Q @ E.T
            top = np.argsort(-S, axis=1)[:, :10]
            q1[wn] = {"trafienie@1": round(float(np.mean([top[r, 0] == i for r, i in enumerate(proba)])), 3),
                      "trafienie@10": round(float(np.mean([i in top[r] for r, i in enumerate(proba)])), 3),
                      "akt_trafiony@1": round(float(np.mean([akty_lista[top[r, 0]] == akty_lista[i] for r, i in enumerate(proba)])), 3)}
        wynik[nazwa]["Q1_warianty_zapisu_300"] = q1
    # Q2: zapytanie opisowe = tytul redakcyjny artykulu
    proba2 = random.sample(range(len(jedn)), 400)
    zap = [jedn[i]["tytul"] for i in proba2]
    ts = time.time(); Q = emb(zap); dt_q = (time.time() - ts) / len(zap)
    for nazwa, E in klucze.items():
        S = Q @ E.T; top = np.argsort(-S, axis=1)[:, :10]
        # akt: najwyzsze podobienstwo w obrebie aktu
        akty_u = sorted(AKTY); maska = {a: np.array([x == a for x in akty_lista]) for a in akty_u}
        akt_top = [max(akty_u, key=lambda a: S[r][maska[a]].max()) for r in range(len(proba2))]
        wynik[nazwa]["Q2_opisowe_400"] = {
            "artykul@1": round(float(np.mean([top[r, 0] == i for r, i in enumerate(proba2)])), 4),
            "artykul@10": round(float(np.mean([i in top[r] for r, i in enumerate(proba2)])), 4),
            "akt@1_przez_najblizszy_klucz": round(float(np.mean([akt_top[r] == akty_lista[i] for r, i in enumerate(proba2)])), 4),
            "losowy_artykul@10_odniesienie": round(10 / len(jedn), 4),
            "losowy_akt@1_odniesienie": round(1 / len(AKTY), 4)}
    # pojedyncze zapytanie - opoznienie wektora zapytania (6 watkow, partia 1)
    lat = []
    for t in zap[:60]:
        ts = time.time(); model.encode([t], normalize_embeddings=True); lat.append((time.time() - ts) * 1000)
    wynik["opoznienie_wektora_zapytania_ms_6_watkow"] = {"mediana": round(statistics.median(lat[10:]), 1), "p90": round(sorted(lat[10:])[int(0.9*50)], 1)}
    # tor leksykalny BM25 nad trescia artykulu (bez tytulu redakcyjnego)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE t USING fts5(tresc)")
    db.executemany("INSERT INTO t(rowid, tresc) VALUES (?, ?)", [(i, " ".join(rdzen(j["tekst"]))) for i, j in enumerate(jedn)])
    h1 = h10 = ha = 0; lat_l = []
    for r, i in enumerate(proba2):
        slowa = sorted(set(rdzen(jedn[i]["tytul"])))
        if not slowa: continue
        q = " OR ".join('"' + s + '"*' for s in slowa)
        ts = time.time()
        rows = [x[0] for x in db.execute("SELECT rowid FROM t WHERE t MATCH ? ORDER BY bm25(t) LIMIT 10", (q,))]
        lat_l.append((time.time() - ts) * 1000)
        h1 += bool(rows) and rows[0] == i; h10 += i in rows; ha += bool(rows) and akty_lista[rows[0]] == akty_lista[i]
    wynik["Q2_tor_leksykalny_bm25_tresc_400"] = {"artykul@1": round(h1 / 400, 4), "artykul@10": round(h10 / 400, 4),
                                                "akt@1": round(ha / 400, 4), "mediana_ms": round(statistics.median(lat_l), 2)}
    wynik["czas_s"] = round(time.time() - t0, 1)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
