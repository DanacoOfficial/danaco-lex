#!/usr/bin/env python3
"""Krok 5 naprawy N16: losowanie warstwowe zbioru wzorcowego precyzji z rozstrzygnietych krawedzi.

Warstwa = rodzina przeslanki, ktora rozstrzygnela krawedz. Kazda warstwa dostaje udzial
proporcjonalny do swojej wielkosci, ale nie mniej niz dolny prog — inaczej przeslanki rzadkie
nie mialyby zadnej oceny. Kolejnosc wpisow jest naprzemienna miedzy warstwami, zeby przerwana
ocena reczna i tak pokryla wszystkie przeslanki. Dowod przy kazdym wpisie: fragment kontekstu
wokol powolania, pelna lista kandydatow z metadanymi i wybrany cel.
"""
import collections
import json
import os
import random
import re

ROBOCZY = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/n16"
WYNIK = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/graf-cytowan-v3"
ROZMIAR = 300
DOLNY_PROG = 18
ZIARNO = 20260914


def warstwa(przeslanka, ma_kontekst):
    """Rodzina przeslanki: najsilniejszy skladnik decyduje o przynaleznosci do warstwy.

    Slabe rozstrzygacze dzieli sie dodatkowo wedle tego, czy krawedz miala w ogole kontekst
    cytowania — bez kontekstu opieraja sie wylacznie na metadanych wykazu i to inna jakosc.
    """
    for nazwa in ("data-pelna", "miasto-sadu", "organ", "rodzaj", "rok"):
        if nazwa in przeslanka.split("+"):
            return nazwa
    return przeslanka + ("" if ma_kontekst else "|bez-kontekstu")


def fragment(teksty, sygnatura, promien=190):
    for t in teksty or []:
        if not t:
            continue
        i = t.lower().find(sygnatura.lower())
        if i < 0:
            wzor = re.compile(re.escape(sygnatura).replace(r"\ ", r"\s+"), re.IGNORECASE)
            m = wzor.search(t)
            i = m.start() if m else -1
        if i >= 0:
            return re.sub(r"\s+", " ", t[max(0, i - promien):i + len(sygnatura) + promien]).strip()
    for t in teksty or []:
        if t:
            return re.sub(r"\s+", " ", t[:2 * promien]).strip()
    return None


def main():
    os.makedirs(WYNIK, exist_ok=True)
    wedlug_warstw = collections.defaultdict(list)
    for w in open(os.path.join(ROBOCZY, "dowody.jsonl"), encoding="utf-8"):
        d = json.loads(w)
        wedlug_warstw[warstwa(d["rek"]["przeslanka"], bool([t for t in (d.get("kontekst") or []) if t]))].append(d)
    ogolem = sum(len(v) for v in wedlug_warstw.values())
    przydzial = {}
    for nazwa, poz in wedlug_warstw.items():
        przydzial[nazwa] = min(len(poz), max(DOLNY_PROG, round(ROZMIAR * len(poz) / ogolem)))
    while sum(przydzial.values()) > ROZMIAR:
        najw = max(przydzial, key=lambda n: przydzial[n])
        przydzial[najw] -= 1
    rng = random.Random(ZIARNO)
    wylosowane = {n: rng.sample(wedlug_warstw[n], przydzial[n]) for n in przydzial}
    kolejnosc, indeksy = [], {n: 0 for n in przydzial}
    while len(kolejnosc) < sum(przydzial.values()):
        for n in sorted(przydzial):
            if indeksy[n] < przydzial[n]:
                kolejnosc.append((n, wylosowane[n][indeksy[n]]))
                indeksy[n] += 1
    with open(os.path.join(WYNIK, "zbior-wzorcowy-precyzji-300.jsonl"), "w", encoding="utf-8") as wy:
        for nr, (nazwa, d) in enumerate(kolejnosc, 1):
            r = d["rek"]
            kandydaci = []
            for k in r.get("kandydaci") or []:
                m = (d.get("meta_kandydatow") or {}).get(str(k["danaco_id"]))
                kandydaci.append({"danaco_id": k["danaco_id"], "organ": (m or [k.get("organ")])[0],
                                  "sad": m[1] if m else None, "rodzaj": m[3] if m else k.get("rodzaj"),
                                  "data": m[4] if m else k.get("data"),
                                  "wybrany": k["danaco_id"] == r["cel_danaco_id"]})
            wy.write(json.dumps({"nr": nr, "warstwa": nazwa, "przeslanka": r["przeslanka"],
                                 "sposob_rozwiazania": r["sposob_rozwiazania"], "pewnosc": r["pewnosc"],
                                 "zrodlo_danaco_id": r["zrodlo_danaco_id"], "zrodlo_sygnatura": d.get("zrodlo_sygnatura"),
                                 "zrodlo_organ": d.get("zrodlo_organ"), "zrodlo_data": d.get("zrodlo_data"),
                                 "charakter": r.get("charakter"), "sygnatura_cel": r["sygnatura_cel"],
                                 "cel_danaco_id": r["cel_danaco_id"], "kandydaci": kandydaci,
                                 "kontekst_cytowania": fragment(d.get("kontekst"), r["sygnatura_cel"]),
                                 "ocena_reczna": None, "uzasadnienie_oceny": None}, ensure_ascii=False) + "\n")
    print(json.dumps({"rozstrzygnietych": ogolem, "warstw": len(wedlug_warstw),
                      "przydzial": dict(sorted(przydzial.items())), "wylosowano": sum(przydzial.values())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
