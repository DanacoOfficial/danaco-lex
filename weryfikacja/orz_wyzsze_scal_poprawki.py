#!/usr/bin/env python3
"""Nalozenie osmiu paczek korekt W1-W6c na produkt „orzecznictwo wyzsze” — wynik obok, nie w miejscu.

Produkty zrodlowe zostaja nietkniete; wersja poprawiona trafia do naprawa/orz-wyzsze-v2/.
Zasady scalenia, ustalone przy odbiorze paczek 14.09.2026:
- kolejnosc W1, W3, W4, W2, W5, W6a, W6b, W6c — W2 po W4, bo rekord 2528748 z 1996 r. to NSA,
  a sama regula W4 dalaby WSA (wojewodzkich sadow administracyjnych wtedy nie bylo);
- korekty pola `wady` stosowane jako roznica (dodane/zdjete wzgledem `stara`), bo kilka paczek
  zmienia wady tego samego rekordu, a kazda zapisala pelna liste ze swojego punktu widzenia;
- rekord dodawany dwa razy (16 „Pigulek wiedzy” w W1 i W5) — bierzemy raz, wersje W5 z kategoria;
- W6b: zdjecie znacznika kodowania dla 1775718 i 882425 odrzucone — tresc to smieci binarne;
- rekordy usuniete przez deduplikacje WSA/NSA wypadaja z wersji poprawionej (mapa przepiec);
- rekordy przeniesione do sadow powszechnych ida do osobnego pliku przekazania, bo produkt
  `orzeczenia-powszechne` nalezy do innej galezi;
- dwie rozne wartosci tego samego pola z dwoch paczek: wygrywa pozniejsza, konflikt jest liczony.
"""
import collections
import json
import os
import sys

NAPRAWA = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
POPRAWKI = os.path.join(NAPRAWA, "orz-wyzsze-poprawki")
WYNIK = os.path.join(NAPRAWA, "orz-wyzsze-v2")
MAPA = sys.argv[1] if len(sys.argv) > 1 else ""
KOLEJNOSC = ["W1-zgubione", "W3-powszechne-jako-wyzsze", "W4-wyroki-jako-interpretacje", "W2-nsa-jako-wsa",
             "W5-pisma-i-omowienia", "W6a-daty-i-kio", "W6b-kodowanie-i-organ-interpretacji", "W6c-sygnatury-i-tk"]
# inny-rozbior przed interpretacjami: rekord przenoszony tam z interpretacji juz ma w nim
# wlasna kopie, ktora ma pierwszenstwo.
PRODUKTY = ["orzeczenia-wyzsze", "inny-rozbior", "nie-orzeczenia", "interpretacje-podatkowe"]
W6B_POMIN = {1775718, 882425}


def nazwa(p):
    return (p or "").replace(".jsonl", "")


def wczytaj_korekty():
    pola = collections.defaultdict(dict)        # did -> pole -> (nowa, paczka)
    wady = collections.defaultdict(lambda: [set(), set()])  # did -> [dodane, zdjete]
    cel = {}                                     # did -> plik docelowy
    dodane = {}                                  # did -> (plik, rekord)
    metryka = []
    licz = collections.Counter()
    for paczka in KOLEJNOSC:
        for w in open(os.path.join(POPRAWKI, paczka + ".jsonl"), encoding="utf-8").read().split("\n"):
            if not w.strip():
                continue
            k = json.loads(w)
            did, pole, stara, nowa = k.get("danaco_id"), k.get("pole"), k.get("stara"), k.get("nowa")
            if k.get("plik_produktu") == "METRYKA-orz-wyzsze.json":
                metryka.append(k)
                continue
            did = int(did)
            if paczka.startswith("W6b") and did in W6B_POMIN and pole == "wady":
                licz["W6b-pominiete-smieci-binarne"] += 1
                continue
            if isinstance(nowa, dict):           # pelny rekord dopisywany
                plik = nazwa(k.get("plik_produktu"))
                if did in dodane and not paczka.startswith("W5"):
                    licz["dodanie-powtorzone-pominiete"] += 1
                    continue
                if did in dodane:
                    licz["dodanie-powtorzone-zastapione-W5"] += 1
                dodane[did] = (plik, nowa)
                continue
            if pole == "plik_produktu":
                # Przeniesienie dotyczy kopii w pliku `stara`; kopia tego samego rekordu
                # w innym pliku (np. inny-rozbior) zostaje tam, gdzie jest.
                cel[(did, nazwa(stara))] = nazwa(nowa)
                continue
            if pole == "wady":
                s, n = set(stara or []), set(nowa or [])
                wady[did][0] |= n - s
                wady[did][1] |= s - n
                continue
            if pole in pola[did] and pola[did][pole][0] != nowa:
                licz["konflikt-pola-wygrywa-pozniejsza"] += 1
            pola[did][pole] = (nowa, paczka)
            licz["korekt-pol"] += 1
    return pola, wady, cel, dodane, metryka, licz


def zastosuj(rek, did, pola, wady):
    for pole, (wartosc, _) in pola.get(did, {}).items():
        rek[pole] = wartosc
    if did in wady:
        dod, zdj = wady[did]
        rek["wady"] = [x for x in (rek.get("wady") or []) if x not in zdj] + sorted(dod - set(rek.get("wady") or []))
    return rek


def main():
    pola, wady, cel, dodane, metryka, licz = wczytaj_korekty()
    usuniete = set()
    if MAPA:
        for w in open(MAPA, encoding="utf-8").read().split("\n"):
            if w.strip():
                usuniete.add(json.loads(w)["danaco_id_usuniety"])
    os.makedirs(WYNIK, exist_ok=True)
    wyjscia = {p: open(os.path.join(WYNIK, p + ".jsonl.part"), "w", encoding="utf-8")
               for p in PRODUKTY + ["poza-galezia", "do-orzeczen-powszechnych"]}
    wiersze = collections.Counter()

    zapisane = collections.defaultdict(set)

    def zapisz(plik, rek):
        plik = plik if plik in wyjscia else "do-orzeczen-powszechnych" if "powszechne" in plik else plik
        if plik not in wyjscia:
            wyjscia[plik] = open(os.path.join(WYNIK, plik + ".jsonl.part"), "w", encoding="utf-8")
        # Rekord przenoszony do pliku, w ktorym juz jest (W4: interpretacje -> inny-rozbior), nie dubluje sie.
        if rek.get("danaco_id") in zapisane[plik]:
            licz["pominiete-juz-w-pliku:" + plik] += 1
            return
        zapisane[plik].add(rek.get("danaco_id"))
        wyjscia[plik].write(json.dumps(rek, ensure_ascii=False) + "\n")
        wiersze[plik] += 1

    widziane = set()
    for produkt in PRODUKTY:
        for w in open(os.path.join(NAPRAWA, produkt + ".jsonl"), encoding="utf-8"):
            if not w.strip():
                continue
            rek = json.loads(w)
            did = rek.get("danaco_id")
            licz["wejscie:" + produkt] += 1
            if did in usuniete:
                licz["usuniete-deduplikacja"] += 1
                continue
            widziane.add(did)
            docelowy = cel.get((did, produkt), produkt)
            zapisz(docelowy, zastosuj(rek, did, pola, wady))
            if docelowy != produkt:
                licz[f"przeniesione:{produkt}->{docelowy}"] += 1
    for did, (plik, rek) in dodane.items():
        if did in widziane:
            licz["dodanie-juz-obecne-pominiete"] += 1
            continue
        if did in usuniete:
            licz["dodanie-usuniete-deduplikacja"] += 1
            continue
        docelowy = cel.get((did, plik), plik)
        zapisz(docelowy, zastosuj(rek, did, pola, wady))
        licz["dodane:" + docelowy] += 1
    for f in wyjscia.values():
        f.close()
    for p in list(wyjscia):
        os.replace(os.path.join(WYNIK, p + ".jsonl.part"), os.path.join(WYNIK, p + ".jsonl"))
    wynik = {"wiersze_wyjscia": dict(wiersze), "liczniki": dict(licz),
             "sprostowania_metryki": metryka, "kolejnosc_paczek": KOLEJNOSC}
    json.dump(wynik, open(os.path.join(WYNIK, "METRYKA-scalenia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"wiersze_wyjscia": dict(wiersze), "liczniki": dict(licz)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
