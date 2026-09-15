#!/usr/bin/env python3
"""Etap 3b — próby kontrolne przed usunięciem.

Użycie: etap3b_proba.py <katalog_przebiegu> <katalog_wyniku> [ziarno]

Dwie próby losowe (ziarno stałe, żeby próbę dało się odtworzyć):
- ≥ 300 par uznanych za duplikat: 200 z całości (losowanie proste — to z niej liczymy
  precyzję ogólną) plus dolosowanie warstw rzadkich, które w próbie prostej byłyby
  prawie nieobecne, a są najbardziej ryzykowne: podobieństwo < 1, kadłubek zawarty,
  para o różnej sygnaturze w metryce, sąd różny w samej metryce.
- ≥ 100 par „ta sama sprawa (sygnatura), nie duplikat".

Dla każdej pary wypisujemy obie metryki obok siebie, początek obu tekstów (nagłówek)
i różnicę treści słowo po słowie. Różnica liczona jest na tekście ORYGINALNYM
(nie na kluczu z etapu 1), żeby kontrola nie dziedziczyła założeń normalizacji;
fragmenty różniące się wyłącznie odstępami i sklejeniem wyrazów są zliczane osobno.
"""

import difflib
import json
import multiprocessing as mp
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalizacja as N  # noqa: E402
from wspolne_dup import KATALOG_ORZ, MAX_PROCESOW, wiersze_zst  # noqa: E402

PRZEBIEG = sys.argv[1]
WYNIK = sys.argv[2]
ZIARNO = int(sys.argv[3]) if len(sys.argv) > 3 else 20260914
RE_SLOWO = re.compile(r"\w+")


def wyciagnij(zadanie):
    plik, numery = zadanie
    numery = set(numery)
    wynik = {}
    for nr, w in enumerate(wiersze_zst(f"{KATALOG_ORZ}/{plik}")):
        if nr in numery:
            d = json.loads(w)
            wynik[d["danaco_id"]] = {k: d.get(k) for k in ("tekst", "sygnatura", "data_wyroku", "rodzaj", "sad",
                                                             "sad_norm", "zrodlo", "teza", "tytul")}
    return wynik


def roznica(ta, tb, limit=8):
    """Różnica słowna dwóch korpusów. Zwraca (udział słów wspólnych, liczba fragmentów
    różnych merytorycznie, liczba fragmentów różnych tylko sklejeniem, przykłady)."""
    a = RE_SLOWO.findall(unicodedata.normalize("NFKC", ta).lower())[:25000]
    b = RE_SLOWO.findall(unicodedata.normalize("NFKC", tb).lower())[:25000]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    wspolne = sum(bl.size for bl in sm.get_matching_blocks())
    udzial = 2 * wspolne / max(1, len(a) + len(b))
    merytoryczne, sklejenia, przyklady = 0, 0, []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        if "".join(a[i1:i2]) == "".join(b[j1:j2]):
            sklejenia += 1
            continue
        merytoryczne += 1
        if len(przyklady) < limit:
            przyklady.append((op, " ".join(a[max(0, i1 - 3):i2 + 3])[:160], " ".join(b[max(0, j1 - 3):j2 + 3])[:160]))
    return round(udzial, 4), merytoryczne, sklejenia, przyklady, len(a), len(b)


def main():
    rnd = random.Random(ZIARNO)
    dup, nie, syg = [], [], []
    for w in open(f"{PRZEBIEG}/pary.jsonl", "rb"):
        p = json.loads(w)
        if p["duplikat"]:
            dup.append(p)
        elif p["tor"] == 1 and p["sprawa"]:
            nie.append(p)
        if p["tresc"] and p["sprz"] == ["sygnatura-wlasna-rozna"]:
            # warstwa uzasadniająca zaostrzenie: treść zgodna, sprzeczna tylko sygnatura
            syg.append(p)
    print(f"par duplikatów: {len(dup)}, par tej samej sprawy nie-duplikatów: {len(nie)}", flush=True)

    proba_dup = [("losowa", p) for p in rnd.sample(dup, 200)]
    wybrane = {(p["a"], p["b"]) for _, p in proba_dup}
    warstwy = [
        ("podobienstwo<1", lambda p: p["tresc"] == "podobienstwo-0.95", 50),
        ("kadlubek-zawarty", lambda p: p["tresc"] == "kadlubek-zawarty", 40),
        ("rozna-sygnatura-metryki", lambda p: p["tor"] in (2, 3), 40),
        ("sad-rozny-w-metryce", lambda p: "sad-rozny-tylko-w-metryce" in p["znaczniki"], 25),
        ("rozne-katalogi-WSA-NSA", lambda p: p["oa"] != p["ob"], 25),
        ("data-z-naglowka-rozna", lambda p: "data-z-naglowka-rozna" in p["znaczniki"], 25),
    ]
    for nazwa, war, ile in warstwy:
        pula = [p for p in dup if war(p) and (p["a"], p["b"]) not in wybrane]
        for p in rnd.sample(pula, min(ile, len(pula))):
            proba_dup.append((nazwa, p))
            wybrane.add((p["a"], p["b"]))
    proba_nie = [("losowa", p) for p in rnd.sample(nie, min(100, len(nie)))]
    wyb_nie = {(p["a"], p["b"]) for _, p in proba_nie}
    for nazwa, war, ile in [
        ("tresc-zgodna-wykluczona-sprzecznoscia", lambda p: p["tresc"] is not None, 30),
        ("podobienstwo-0.80-0.95", lambda p: p["tresc"] is None and 0.8 <= (p.get("j") or 0) < 0.95, 30),
    ]:
        pula = [p for p in nie if war(p) and (p["a"], p["b"]) not in wyb_nie]
        for p in rnd.sample(pula, min(ile, len(pula))):
            proba_nie.append((nazwa, p))

    proba_syg = [("tresc-zgodna-tylko-sygnatura-rozna", p) for p in rnd.sample(syg, min(100, len(syg)))]
    del syg
    potrzebne_id = {x for _, p in proba_dup + proba_nie + proba_syg for x in (p["a"], p["b"])}
    rekordy = {}
    for w in open(f"{PRZEBIEG}/rekordy.jsonl", "rb"):
        r = json.loads(w)
        if r["id"] in potrzebne_id:
            rekordy[r["id"]] = r
    pliki = defaultdict(list)
    for r in rekordy.values():
        pliki[r["plik"]].append(r["nr"])
    teksty = {}
    with mp.Pool(MAX_PROCESOW) as pula:
        for cz in pula.imap_unordered(wyciagnij, sorted(pliki.items())):
            teksty.update(cz)

    def opis(warstwa, p, plik):
        A, B = rekordy[p["a"]], rekordy[p["b"]]
        TA, TB = teksty[p["a"]], teksty[p["b"]]
        ka, _, fa = N.wydziel_korpus(TA["tekst"] or "")
        kb, _, fb = N.wydziel_korpus(TB["tekst"] or "")
        udz, mer, skl, prz, la, lb = roznica(ka, kb)
        wiersz = {
            "warstwa": warstwa, "a": p["a"], "b": p["b"], "tresc": p["tresc"], "j": p.get("j"), "c": p.get("c"),
            "sprz": p["sprz"], "znaczniki": p["znaczniki"], "udzial_slow_wspolnych": udz,
            "fragmenty_rozne": mer, "fragmenty_tylko_sklejenie": skl, "slow": [la, lb],
            "cyfry_roznica": p.get("cyfry_roznica"),
            "A": {"zrodlo": A["zrodlo"], "organ": A["organ"], "plik": A["plik"], "syg": A["syg"], "syg_nagl": A["syg_nagl"],
                  "data": A["data"], "od": A["od"], "sad": A["sad"], "sad_tresc": A["sad_nagl"] or A["sad_tresc"],
                  "rodzaj": A["rodzaj_surowy"], "zn": A["zn"], "fmt": fa},
            "B": {"zrodlo": B["zrodlo"], "organ": B["organ"], "plik": B["plik"], "syg": B["syg"], "syg_nagl": B["syg_nagl"],
                  "data": B["data"], "od": B["od"], "sad": B["sad"], "sad_tresc": B["sad_nagl"] or B["sad_tresc"],
                  "rodzaj": B["rodzaj_surowy"], "zn": B["zn"], "fmt": fb},
            "poczatek_A": (TA["tekst"] or "")[:260], "poczatek_B": (TB["tekst"] or "")[:260],
            "roznice": prz,
        }
        plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
        return wiersz

    licz = Counter()
    with open(f"{WYNIK}/proba-duplikaty.jsonl", "w", encoding="utf-8") as f:
        for warstwa, p in proba_dup:
            w = opis(warstwa, p, f)
            licz[f"dup|{warstwa}"] += 1
            licz[f"dup|{warstwa}|merytoryczne_roznice>0"] += int(w["fragmenty_rozne"] > 0)
    with open(f"{WYNIK}/proba-ta-sama-sygnatura-nie-duplikat.jsonl", "w", encoding="utf-8") as f:
        for warstwa, p in proba_nie:
            w = opis(warstwa, p, f)
            licz[f"nie|{warstwa}"] += 1
    with open(f"{WYNIK}/proba-ta-sama-tresc-rozna-sygnatura.jsonl", "w", encoding="utf-8") as f:
        for warstwa, p in proba_syg:
            opis(warstwa, p, f)
            licz[f"syg|{warstwa}"] += 1
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
