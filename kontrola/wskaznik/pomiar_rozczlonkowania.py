"""Porównanie: etykieta łączona (produkcja) vs wektor treści rozczłonkowany ≤150 i ≤110."""
import json, sys, collections
sys.path.insert(0, "/danaco/projekty/danaco-lex")
import requests
from uslugi import wspolne
from uslugi.zapytania import tory, rrf
K = "/danaco/projekty/danaco-lex/kontrola/wskaznik/"
pt = tory.TorPelnotekstowy(); tw = tory.TorWektorowy()
IDX = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
nn = lambda x: (x or "").replace("^", "").translate(IDX).lower()

def szukaj(v, kolekcja, nazwa, n=20):
    body = {"vector": {"name": nazwa, "vector": v} if nazwa else v, "limit": n, "with_payload": True}
    wyn = requests.post(f"{wspolne.QDRANT}/collections/{kolekcja}/points/search", json=body, timeout=60).json()["result"]
    return [tory.Trafienie(p["id"], p["payload"].get("etykieta") or p["payload"].get("etykieta150", ""), "wektorowy",
                           p["score"], eli=p["payload"].get("eli"), oznaczenie=p["payload"].get("oznaczenie"),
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
def remis(lista, eli, numer):
    """ile pozycji dzieli wynik ten sam wynik wektora (etykieta identyczna jak wzorca)"""
    return None

wynik = collections.defaultdict(lambda: collections.defaultdict(list))
for zestaw, lista in zestawy.items():
    for q, eli, numer in lista:
        v = tw._zaladuj().encode([q], normalize_embeddings=True)[0].tolist()
        try: ft = pt.szukaj(q, 20)
        except Exception: ft = []
        warianty = {
            "łączona (produkcja)": szukaj(v, "lex_przepisy", None),
            "treść ≤150": szukaj(v, "lex_przepisy_rozczl", "tresc150"),
            "treść ≤110": szukaj(v, "lex_przepisy_rozczl", "tresc110"),
        }
        for nazwa, lst in warianty.items():
            wynik[zestaw][nazwa + " · sam wektor"].append((poz(lst[:10], eli, numer), any(t.eli == eli for t in lst[:5])))
            zl = [z.trafienie for z in rrf.zloz({"pełnotekstowy": ft, "wektorowy": lst}, limit=10)]
            wynik[zestaw][nazwa + " · wektor+pełnotekstowy"].append((poz(zl, eli, numer), any(t.eli == eli for t in zl[:5])))
out = {}
for z, k in wynik.items():
    out[z] = {}
    for nazwa, rows in k.items():
        n = len(rows)
        f = lambda m: round(sum(1 for p, _ in rows if p and p <= m) / n, 3)
        out[z][nazwa] = {"@1": f(1), "@5": f(5), "@10": f(10), "akt@5": round(sum(a for _, a in rows) / n, 3)}
print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open(K + "ROZCZLONKOWANIE-20260915.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
