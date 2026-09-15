#!/usr/bin/env python3
"""Zlozenie kompletu autotez do odbioru: dedup (jedna, najlepsza teza na orzeczenie) + poprawki
mechaniczne w miejsce blednych (nazwa aktu, indeks gorny, ODCIECIE SKROTU AKTU z jednostki),
flagi jakosci. Zadnej tezy sie nie odrzuca. Wynik: komplet-do-odbioru/komplet-autotez.jsonl.

Reuzywa logiki z popraw_tezy.py (import, bez modyfikacji tamtego pliku).
Uzycie: python zloz_komplet.py
"""
import collections, glob, json, os, re, sys

TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TU)
import popraw_tezy as PT  # kanon_aktu, indeks_gorny, popraw, flaguj, stale kodeksow

CEL = os.path.join(TU, "komplet-do-odbioru")

# Skrot aktu -> kanoniczny tytul. Kolejnosc: dluzsze/zlozone najpierw (kpc przed kc, kpk/kks przed kk).
SKROTY = [
    (r"k\.?p\.?c\.?", PT.KPC), (r"k\.?p\.?k\.?", PT.KPK), (r"k\.?k\.?s\.?", PT.KKS),
    (r"k\.?k\.?w\.?", PT.KKW), (r"k\.?p\.?a\.?", PT.KPA), (r"k\.?p\.?w\.?", PT.KPW),
    (r"k\.?r\.?o\.?", PT.KRO), (r"k\.?s\.?h\.?", PT.KSH), (r"k\.?c\.?", PT.KC),
    (r"k\.?k\.?", PT.KK), (r"k\.?p\.?", PT.KP), (r"k\.?w\.?", PT.KW),
]
SKROTY = [(re.compile(r"\s*\b" + p + r"(?=$|[\s,;)])", re.I), k) for p, k in SKROTY]


def odetnij_skrot(jedn):
    """'art. 481 k.c.' -> ('art. 481', KC). Zwraca (czysta_jednostka, wykryty_kanon|None)."""
    if not isinstance(jedn, str) or not jedn.strip():
        return jedn, None
    kanon, out = None, jedn
    for rgx, kan in SKROTY:
        if rgx.search(out):
            if kanon is None:
                kanon = kan
            out = rgx.sub("", out)
    out = re.sub(r"\s+", " ", out).strip().rstrip(",;").strip()
    return out, kanon


def pelny_akt(a):
    return isinstance(a, str) and a.strip().lower().startswith("ustawa z dnia")


def priorytet(r):
    """Wyzsze = lepsze zrodlo. v3 (5xxx) > powtorki (9xxx) > stary (0xxx)."""
    p = str(r.get("paczka", ""))
    baza = 3 if p.startswith("5") else 2 if p.startswith("9") else 1
    ma_teze = 1 if (r.get("status") == "gotowa" and (r.get("teza") or "").strip()) else 0
    return (ma_teze, baza, len((r.get("teza") or "")))


def main():
    os.makedirs(CEL, exist_ok=True)
    pliki = [p for p in sorted(glob.glob(os.path.join(TU, "wyniki", "tezy-*.jsonl"))) if not p.endswith("-test.jsonl")]
    najlepszy = {}
    wierszy = 0
    for plik in pliki:
        for w in open(plik, encoding="utf-8"):
            if not w.strip():
                continue
            try:
                r = json.loads(w)
            except (json.JSONDecodeError, ValueError):
                continue
            wierszy += 1
            d = r.get("danaco_id")
            if d is None:
                continue
            if d not in najlepszy or priorytet(r) > priorytet(najlepszy[d]):
                najlepszy[d] = r
    rekordy = list(najlepszy.values())

    # licznik identycznych tez (do flagi teza-szablonowa) na zbiorze deduplikowanym
    licznik = collections.Counter()
    for r in rekordy:
        t = r.get("teza")
        if isinstance(t, str) and t.strip():
            licznik[t.strip()] += 1

    stat = collections.Counter()
    wyj = []
    for r in rekordy:
        r, _ = PT.popraw(r)                      # kanon aktu + indeks gorny (Unicode)
        jedn = r.get("jednostka_redakcyjna")
        czysta, kanon = odetnij_skrot(jedn)
        if isinstance(jedn, str) and czysta != jedn:
            r.setdefault("poprawki", []).append({"pole": "jednostka_redakcyjna", "bylo": jedn, "jest": czysta, "typ": "odciecie-skrotu"})
            r["jednostka_redakcyjna"] = czysta
            stat["odciety-skrot-z-jednostki"] += 1
            # uzupelnij/napraw akt na podstawie skrotu, gdy pusty albo niepelny (bez daty)
            if kanon and not pelny_akt(r.get("akt_prawny")):
                r["akt_prawny"] = kanon
                stat["akt-uzupelniony-ze-skrotu"] += 1
        r = PT.flaguj(r, licznik)
        for fl in (r.get("flagi") or []):
            stat["flaga:" + fl] += 1
        stat["rekordow"] += 1
        wyj.append(json.dumps(r, ensure_ascii=False))

    cel_plik = os.path.join(CEL, "komplet-autotez.jsonl")
    with open(cel_plik + ".part", "w", encoding="utf-8") as f:
        f.write("\n".join(wyj) + "\n")
    os.replace(cel_plik + ".part", cel_plik)

    podsumowanie = {
        "wierszy_wejsciowych": wierszy,
        "unikalnych_orzeczen": len(rekordy),
        "plik": os.path.relpath(cel_plik, TU),
        "poprawki": {k: v for k, v in stat.items() if not k.startswith("flaga:")},
        "flagi": {k[6:]: v for k, v in stat.items() if k.startswith("flaga:")},
    }
    print(json.dumps(podsumowanie, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
