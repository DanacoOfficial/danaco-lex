"""Pomiar kolekcji lex_przepisy_trzy: wektor tytułu sam i ważony z wektorem nazwy aktu."""
import json, sys, collections
sys.path.insert(0, "/danaco/projekty/danaco-lex")
import numpy as np, requests
from uslugi import wspolne
from uslugi.zapytania import tory, rrf
K = "/danaco/projekty/danaco-lex/kontrola/wskaznik/"
pt = tory.TorPelnotekstowy(); tw = tory.TorWektorowy()
IDX = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
nn = lambda x: (x or "").replace("^", "").translate(IDX).lower()

def traf(p, score):
    l = p["payload"]
    return tory.Trafienie(p["id"], l.get("tytul") or l.get("etykieta", ""), "wektorowy", score, eli=l.get("eli"),
                          oznaczenie=l.get("oznaczenie"), numer_kanon=tory.numer_z_oznaczenia(l.get("oznaczenie")))

def szukaj_trzy(v, lam, n=20, pula=150):
    wyn = requests.post(f"{wspolne.QDRANT}/collections/lex_przepisy_trzy/points/search",
                        json={"vector": {"name": "tytul", "vector": v}, "limit": pula, "with_payload": True,
                              "with_vector": ["akt"]}, timeout=60).json()["result"]
    q = np.array(v, dtype=np.float32)
    ocena = [(p["score"] + lam * float(np.dot(q, np.array(p["vector"]["akt"], dtype=np.float32))), p) for p in wyn]
    ocena.sort(key=lambda x: -x[0])
    return [traf(p, s) for s, p in ocena[:n]]

def szukaj_prod(v, n=20):
    wyn = requests.post(f"{wspolne.QDRANT}/collections/lex_przepisy/points/search",
                        json={"vector": v, "limit": n, "with_payload": True}, timeout=60).json()["result"]
    return [tory.Trafienie(p["id"], p["payload"].get("etykieta", ""), "wektorowy", p["score"], eli=p["payload"].get("eli"),
                           oznaczenie=p["payload"].get("oznaczenie"),
                           numer_kanon=tory.numer_z_oznaczenia(p["payload"].get("oznaczenie"))) for p in wyn]

zestawy = collections.defaultdict(list)
for r in map(json.loads, open(K + "zapytania-D.jsonl", encoding="utf-8")):
    for w in ("bliskie", "opisowe"):
        zestawy["D-" + w].append((r[w], r["eli"], r["numer"]))
for l in open(K + "szczegoly-20260915T111829Z.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["zestaw"] == "C": zestawy["C"].append((r["zapytanie"], r["eli"], r["numer"]))

def poz(lista, eli, numer):
    for i, t in enumerate(lista, 1):
        if t.eli == eli and nn(t.numer_kanon) == nn(numer): return i

wynik = collections.defaultdict(lambda: collections.defaultdict(list))
for zestaw, lista in zestawy.items():
    for q, eli, numer in lista:
        v = tw._zaladuj().encode([q], normalize_embeddings=True)[0].tolist()
        try: ft = pt.szukaj(q, 20)
        except Exception: ft = []
        warianty = {"łączona (produkcja)": szukaj_prod(v), "sam tytuł": szukaj_trzy(v, 0.0),
                    "tytuł + 0,25 aktu": szukaj_trzy(v, 0.25), "tytuł + 0,5 aktu": szukaj_trzy(v, 0.5),
                    "tytuł + 1,0 aktu": szukaj_trzy(v, 1.0)}
        for nazwa, lst in warianty.items():
            wynik[zestaw][nazwa + " · sam wektor"].append(poz(lst[:10], eli, numer))
            zl = [z.trafienie for z in rrf.zloz({"pełnotekstowy": ft, "wektorowy": lst}, limit=10)]
            wynik[zestaw][nazwa + " · wektor+pełnotekstowy"].append(poz(zl, eli, numer))
out = {}
for z, k in wynik.items():
    out[z] = {n: {m: round(sum(1 for p in rows if p and p <= int(m[1:])) / len(rows), 3) for m in ("@1", "@5", "@10")}
              for n, rows in k.items()}
print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open(K + "TRZY-WEKTORY-20260915.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
