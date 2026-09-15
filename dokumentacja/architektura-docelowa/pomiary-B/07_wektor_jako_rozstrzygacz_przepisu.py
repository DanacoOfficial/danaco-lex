"""Pomiar: czy wektor zgodny z regułą rozstrzyga nieformalny zapis odwołania do przepisu.

Indeks: teksty wejściowe "art. {numer} | {ELI} | {tytuł aktu}" dla 5 740 artykułów sześciu kodeksów.
Zapytania: odwołania zapisane tak, jak piszą je prawnicy i jak formułuje je model językowy:
  skrót kropkowy ("art. 415 k.c."), nazwa w dopełniaczu ("art. 415 kodeksu cywilnego"),
  zapis minimalny ("415 KC"). Próba 800 artykułów nieuchylonych.
Porównanie: rozbiór regułowy (wyrażenie regularne + tablica oznaczeń aktu).
Wyjście: wyniki/07_wektor_jako_rozstrzygacz_przepisu.json
"""
import os
os.environ["OMP_NUM_THREADS"] = "6"
import json, re, subprocess, random, time
from collections import Counter
import numpy as np
import torch
torch.set_num_threads(6)
from sentence_transformers import SentenceTransformer

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki")
AKTY = {"KC": ("DU/1964/93", "Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny", "k.c.", "kodeksu cywilnego"),
        "KPC": ("DU/1964/296", "Ustawa z dnia 17 listopada 1964 r. - Kodeks postępowania cywilnego", "k.p.c.", "kodeksu postępowania cywilnego"),
        "KK": ("DU/1997/553", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny", "k.k.", "kodeksu karnego"),
        "KPK": ("DU/1997/555", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks postępowania karnego", "k.p.k.", "kodeksu postępowania karnego"),
        "KKW": ("DU/1997/557", "Ustawa z dnia 6 czerwca 1997 r. - Kodeks karny wykonawczy", "k.k.w.", "kodeksu karnego wykonawczego"),
        "KPA": ("DU/1960/168", "Ustawa z dnia 14 czerwca 1960 r. Kodeks postępowania administracyjnego", "k.p.a.", "kodeksu postępowania administracyjnego")}
t0 = time.time()
dok = []
for i in range(1, 6):
    for l in subprocess.run(["zstd", "-dcq", f"{W}/artykuly/artykuly.000{i}.jsonl.zst"], capture_output=True).stdout.splitlines():
        d = json.loads(l)
        if d["akt_skrot"] in AKTY:
            m = re.match(r"^\s*(?:art\.|§)\s*([0-9]+[a-z]*[¹²³⁴⁵⁶⁷⁸⁹⁰]*)", d.get("oznaczenie") or "", re.I)
            wyswietl = m.group(1) if m else d["numer"]
            dok.append((d["akt_skrot"], d["numer"], wyswietl, (d["tekst"] or "").lower().startswith("(uchylony")))
model = SentenceTransformer("/danaco/programy/modele/embedder", device="cpu")
wej = [f"art. {w} | {AKTY[a][0]} | {AKTY[a][1][:100]}" for a, n, w, _ in dok]
E = model.encode(wej, batch_size=32, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
random.seed(20260914)
proba = random.sample([i for i, x in enumerate(dok) if not x[3]], 800)
warianty = {
    "skrot_kropkowy": lambda a, w: f"art. {w} {AKTY[a][2]}",
    "nazwa_w_dopelniaczu": lambda a, w: f"art. {w} {AKTY[a][3]}",
    "zapis_minimalny": lambda a, w: f"{w} {a}",
}
klucz = [(a, w) for a, n, w, _ in dok]
wynik = {"artykulow_w_indeksie": len(dok), "proba": len(proba)}
for nazwa, f in warianty.items():
    zap = [f(dok[i][0], dok[i][2]) for i in proba]
    Q = model.encode(zap, batch_size=64, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
    S = Q @ E.T
    h1 = h5 = zly_akt = zly_numer_ten_akt = 0
    for qi, i in enumerate(proba):
        porz = np.argsort(-S[qi])[:5]
        cel = {j for j, k in enumerate(klucz) if k == klucz[i]}
        h1 += int(porz[0]) in cel
        h5 += any(int(j) in cel for j in porz)
        if int(porz[0]) not in cel:
            if dok[int(porz[0])][0] != dok[i][0]:
                zly_akt += 1
            else:
                zly_numer_ten_akt += 1
    wynik[nazwa] = {"hit@1": round(h1 / len(proba), 4), "hit@5": round(h5 / len(proba), 4),
                    "blad_inny_akt": zly_akt, "blad_inny_numer_tego_aktu": zly_numer_ten_akt}
# rozbiór regułowy: skrót z tablicy oznaczeń + numer
tab = {}
for a, v in AKTY.items():
    tab[v[2]] = a; tab[a.lower()] = a; tab[v[3]] = a
re_odw = re.compile(r"^(?:art\.\s*)?([0-9]+[a-z]*[¹²³⁴⁵⁶⁷⁸⁹⁰]*)\s+(.+)$", re.I)
for nazwa, f in warianty.items():
    ok = 0
    for i in proba:
        m = re_odw.match(f(dok[i][0], dok[i][2]))
        if m and tab.get(m.group(2).strip().lower()) == dok[i][0] and m.group(1) == dok[i][2]:
            ok += 1
    wynik[nazwa]["rozbior_regulowy_hit@1"] = round(ok / len(proba), 4)
wynik["czas_s"] = round(time.time() - t0, 1)
json.dump(wynik, open(os.path.join(OUT, "07_wektor_jako_rozstrzygacz_przepisu.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
