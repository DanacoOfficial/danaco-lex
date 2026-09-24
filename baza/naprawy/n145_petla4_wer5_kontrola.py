"""Kontrola poprawki WER5 pętli 4 (tylko odczyt): miarą weryfikatora WER5 liczy tekst, który zniknął z biblioteki,
i pliki, w których nadal zaczyna się inna pozycja.

Obszar: wszystkie pliki z WER4-P1-tekst-sasiada-watpliwy.tsv (3 417). Dla każdego: oryginał (kopia sprzed pętli 4
albo dysk) wobec postaci końcowej; każdy wycięty odcinek wiersza (szpalty ≥3 spacje) szukany w postaci końcowej
plików ±10 (z samym plikiem): ciąg wyrazów dokładnie / w dwóch-trzech częściach / wyrazy przedzielone dowolnymi
znakami / ten sam ciąg liter w układzie szpaltowym (jak weryfikacja_p5, p5d, p5e). Odcinek bez miejsca: „wariant OCR”,
gdy ≥0,8 jego wyrazów albo liter stoi w którymś pliku ±10, inaczej „brak”.
--plan <plan.json>: postać końcowa z planu na sucho (bez zapisu), inaczej: dysk.
Użycie: python-lex n145_petla4_wer5_kontrola.py [--plan plik.json] [--wykaz plik.tsv]
"""
import collections
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n145_ciecie_dzu_mp as n  # noqa: E402
import n145_petla4_wer5 as p5  # noqa: E402

KAT = n.KAT
AKTY = n.AKTY


def oryginaly():
    zm = p5.wczytaj_manifest()
    out = {}
    for p, lst in zm.items():
        kopie = [b for b, info in lst if info.startswith("petla-4") and "/petla-4/akty/" in b]
        if kopie:
            out[p] = kopie[0]
    return out


def job(arg):
    katalog, zak, org_map, plan = arg
    pliki = {}
    for e in os.scandir(os.path.join(AKTY, katalog)):
        m = re.match(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$", e.name)
        if m:
            pliki[int(m.group(3))] = e.path
    koncowe = {}

    def tekst(q):
        if q not in koncowe:
            if q not in pliki:
                koncowe[q] = None
            else:
                rel = f"{katalog}/{os.path.basename(pliki[q])}"
                if rel in plan:
                    a, b = plan[rel]
                    w = p5.tresc_wiersze(open(org_map.get(rel, pliki[q]), encoding="utf-8").read())[1].split("\n")
                    koncowe[q] = "\n".join(w[a:b])
                else:
                    koncowe[q] = p5.tresc_wiersze(open(pliki[q], encoding="utf-8").read())[1] or ""
        return koncowe[q]
    T = {}

    def t_(q):
        if q not in T:
            x = tekst(q)
            T[q] = p5.T(x) if x is not None else None
        return T[q]
    wynik = []
    for rel in zak:
        q = int(n.rok_katalog(rel).group(5))
        org = p5.tresc_wiersze(open(org_map.get(rel, pliki[q]), encoding="utf-8").read())[1]
        kon = tekst(q)
        rz = p5.zakres_w_oryginale(org, kon)
        w = org.split("\n")
        if rz is None:
            wynik.append({"p": rel, "blad": "postac-koncowa-nie-jest-fragmentem-oryginalu"})
            continue
        a, b = rz
        okn = [t_(x) for x in range(q - 10, q + 11) if x in pliki and t_(x) is not None]
        brak, war = [], []
        for i in list(range(0, a)) + list(range(b, len(w))):
            for o in p5.odc(w[i]):
                if p5.obecny(o, okn):
                    continue
                if p5.wariant(o, okn) is not None or p5.wariant_liter(o, okn) is not None:
                    war.append(o[:160])
                else:
                    brak.append(o[:160])
        st = n.starty(kon)
        obce = sorted({k for i, k in st if k != q and 0 < abs(k - q) <= 10})
        own = [i for i, k in st if k == q]
        pref = [x for x in kon.split("\n")[:own[0]] if x.strip()] if len(own) == 1 else None
        wynik.append({"p": rel, "brak": brak, "wariant": war, "obce_poczatki": obce,
                      "prefiks_niepustych": None if pref is None else len(pref)})
    return wynik


def main():
    plan = {}
    if "--plan" in sys.argv:
        d = json.load(open(sys.argv[sys.argv.index("--plan") + 1], encoding="utf-8"))
        for r in d["wyniki"]:
            for x in r["wynik"]:
                if x["decyzja"] == "zmiana":
                    plan[x["p"]] = (x["a"], x["b"])
    wykaz = sys.argv[sys.argv.index("--wykaz") + 1] if "--wykaz" in sys.argv else KAT + "/WER4-P1-tekst-sasiada-watpliwy.tsv"
    zak = [w.split("\t")[0].removeprefix("akty/") for w in open(wykaz, encoding="utf-8") if w.strip()]
    zak = [p for p in zak if os.path.exists(os.path.join(AKTY, p))]
    org_map = oryginaly()
    grupy = collections.defaultdict(list)
    for p in zak:
        grupy[os.path.dirname(p)].append(p)
    wyn = []
    with ProcessPoolExecutor(10) as ex:
        for r in ex.map(job, [(k, v, org_map, plan) for k, v in sorted(grupy.items())]):
            wyn += r
    lic = collections.Counter()
    for x in wyn:
        lic["plikow"] += 1
        if x.get("blad"):
            lic["blad"] += 1
            continue
        lic["odcinkow-brak"] += len(x["brak"])
        lic["plikow-z-brakiem"] += bool(x["brak"])
        lic["znakow-brak"] += sum(len(o) for o in x["brak"])
        lic["odcinkow-wariant-ocr"] += len(x["wariant"])
        lic["plikow-z-obcym-poczatkiem"] += bool(x["obce_poczatki"])
    print(json.dumps(lic, ensure_ascii=False, indent=1))
    out = KAT + "/petla-4-wer5/kontrola" + ("-plan" if plan else "") + ".json"
    json.dump(wyn, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("wynik:", out)


if __name__ == "__main__":
    main()
