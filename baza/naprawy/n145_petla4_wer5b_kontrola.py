"""Kontrola po n145_petla4_wer5b.py — wyłącznie odczyt z dysku (biblioteka, MANIFEST.tsv, POMINIETE.tsv).

Dla każdego pliku zakresu WER5b: czy treść jest ciągłym fragmentem oryginału (najwcześniejsza kopia z MANIFEST) przy
tej samej metryczce; czy w treści stoi cudzy początek pozycji (±10); co stoi przed własnym początkiem; stan każdego
wiersza oryginału spoza zachowanej treści wobec plików ±10 na dysku (dokladnie/slowa/metryczka/szpalty/wariant/brak)
oraz surowa miara weryfikatora WER5 (ciąg słów w samej treści: 0-1 jest, 2 wariant, 3 brak). To samo dla plików
zmienionych przez n145 w oknie ±10 wokół plików przyciętych w tym biegu. Wynik: petla-4-wer5b/KONTROLA.json.
"""
import collections
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n145_petla4_wer5b as b  # noqa: E402

n = b.n
KAT = b.KAT


def job(arg):
    kat, items, zm = arg
    fl = b.pliki_katalogu(kat)
    nrs = {q: b.nr(open(p, encoding="utf-8").read(800)) for q, p in fl.items()}
    potrzebne = sorted({x for p, _ in items for q in [int(re.search(r"_(\d+)\.txt$", p).group(1))]
                        for x in range(q - b.OKNO, q + b.OKNO + 1) if x in fl})
    tr, pe, wt = {}, {}, {}
    for x in potrzebne:
        t = open(fl[x], encoding="utf-8").read()
        c = n.podziel(t)[1] if n.podziel(t) else t
        tr[x], pe[x], wt[x] = b.H(c), b.H(t), b.w5.T(c)
    out = []
    for p, rola in items:
        q = int(re.search(r"_(\d+)\.txt$", p).group(1))
        cur = open(fl[q], encoding="utf-8").read()
        org = open(zm[p][0], encoding="utf-8").read() if zm.get(p) else cur
        mo, to = n.podziel(org)
        mc, tc = n.podziel(cur)
        rz = b.zakres_w_oryginale(to, tc)
        w = to.split("\n")
        r = {"p": p, "rola": rola, "metr_ok": mo == mc, "ciagly": rz is not None,
             "ogon_ok": cur.endswith("\n") and not cur.endswith("\n\n")}
        stc = n.starty(tc)
        own = sorted({i for i, k in stc if k == q})
        r["own"] = len(own)
        r["obce_w_tresci"] = sorted({k for i, k in stc if k != q and 0 < abs(k - q) <= b.OKNO})
        pierwsza = min(x for x, y in nrs.items() if y == nrs[q]) if nrs[q] is not None else None
        r["pierwsza"] = pierwsza == q
        wl = tc.split("\n")
        r["przed_poczatkiem"] = len([x for x in wl[:own[0]] if x.strip()]) if len(own) == 1 else None
        okn = [x for x in range(q - b.OKNO, q + b.OKNO + 1) if x in fl]
        stany = collections.Counter()
        surowa = collections.Counter()
        braki = []
        if rz:
            for i in list(range(0, rz[0])) + list(range(rz[1], len(w))):
                if not w[i].strip():
                    continue
                stn, gdzie = b.status(w[i], okn, tr, pe, wt)
                stany[stn] += 1
                lv = b.check_line(w[i], [tr[x] for x in okn])
                surowa[lv] += 1
                if stn not in ("dokladnie", "slowa"):
                    braki.append((i, stn, gdzie, lv, w[i].strip()[:120]))
        r["stany"], r["surowa"], r["niedokladne"] = dict(stany), dict(surowa), braki
        out.append(r)
    return out


def main():
    zak = b.zakres()
    zm = b.wczytaj_manifest()
    pom = collections.defaultdict(list)
    for w in open(KAT + "/POMINIETE.tsv", encoding="utf-8"):
        c = w.rstrip("\n").split("\t")
        if len(c) > 1:
            pom[c[1].removeprefix("akty/")].append(c[0])
    # pliki zmienione przez n145 w oknie ±10 wokół plików przyciętych w tym biegu (ich wycięte wiersze mogły stać tylko tu)
    ciete = set()
    for w in open(KAT + "/MANIFEST.tsv", encoding="utf-8"):
        c = w.rstrip("\n").split("\t")
        if len(c) >= 4 and c[0] == "zmiana" and "poprawka WER5b" in c[3] and "prefiks-to-tresc" in c[3]:
            ciete.add(c[1].removeprefix("akty/"))
    sasiedzi = set()
    for p in ciete:
        kat = os.path.dirname(p)
        q = int(re.search(r"_(\d+)\.txt$", p).group(1))
        for x, sc in b.pliki_katalogu(kat).items():
            rel = f"{kat}/{os.path.basename(sc)}"
            if abs(x - q) <= b.OKNO and rel in zm and rel not in zak:
                sasiedzi.add(rel)
    grupy = collections.defaultdict(list)
    for p in zak:
        grupy[os.path.dirname(p)].append((p, "zakres"))
    for p in sasiedzi:
        grupy[os.path.dirname(p)].append((p, "sasiad-ciecia"))
    res = []
    with ProcessPoolExecutor(10) as ex:
        for o in ex.map(job, [(k, v, {p: zm[p] for p, _ in v if p in zm}) for k, v in sorted(grupy.items())]):
            res += o
    L = collections.Counter()
    for r in res:
        pre = r["rola"] + ":"
        L[pre + "pliki"] += 1
        L[pre + "metryczka-inna"] += not r["metr_ok"]
        L[pre + "nieciagly"] += not r["ciagly"]
        L[pre + "ogon-zly"] += not r["ogon_ok"]
        L[pre + "bez-jednoznacznego-poczatku"] += r["own"] != 1
        L[pre + "cudzy-poczatek-w-tresci"] += bool(r["obce_w_tresci"])
        if r["przed_poczatkiem"]:
            k = "pierwsza-pozycja" if r["pierwsza"] else "inna-pozycja"
            L[pre + "tekst-przed-poczatkiem:" + k] += 1
            L[pre + "tekst-przed-poczatkiem-bez-wpisu-w-POMINIETE"] += not pom.get(r["p"])
        if r["obce_w_tresci"]:
            L[pre + "cudzy-poczatek-bez-wpisu-w-POMINIETE"] += not pom.get(r["p"])
        for s, c in r["stany"].items():
            L[pre + "wyciete:" + s] += c
        for s, c in r["surowa"].items():
            L[pre + f"wyciete-miara-weryfikatora-lvl{s}"] += c
    json.dump({"licz": L, "res": res}, open(KAT + "/petla-4-wer5b/KONTROLA.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print(json.dumps(dict(sorted(L.items())), ensure_ascii=False, indent=1))
    for r in res:
        if r["obce_w_tresci"]:
            print("CUDZY-POCZATEK", r["p"], r["obce_w_tresci"], "POMINIETE:", pom.get(r["p"]), sep="\t")
        for x in r["niedokladne"]:
            if x[1] == "brak":
                print("BRAK", r["p"], *x, sep="\t")


if __name__ == "__main__":
    main()
