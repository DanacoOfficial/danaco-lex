#!/usr/bin/env python3
"""Kontrola przelomow ukladu.

CSS nie pozwala uzyc var() w zapytaniu medialnym, wiec szerokosc przelomu musi
byc w arkuszu wpisana liczba. To jedyne miejsce w systemie, w ktorym wartosc
tokenu wystepuje jako literal — i wlasnie dlatego wymaga kontroli: bez niej
przelom w warstwie komponentow rozjezdza sie z przelomem opisanym w dokumentach
i z presetem Tailwinda, a nikt tego nie zauwaza, bo zaden z tych plikow nie
odwoluje sie do pozostalych.

Sprawdza:
  1. czy kazde @media (max-width: N) w warstwie komponentow trafia w token
     `uklad/przelom-*` ze zrodla;
  2. czy dokumenty normatywne, mowiac o przelomie, podaja te sama liczbe;
  3. czy preset Tailwinda ma komplet przelomow.

Dokumenty prezentacyjne (ksiega, karta, makiety) maja wlasne przelomy skladu
typograficznego i sa z kontroli wylaczone — patrz WYLACZONE.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-przelomow.py
"""
import json
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZRODLO = os.path.join(PAKIET, "design", "system", "zrodlo", "tokeny.json")
KOMPONENTY = os.path.join(PAKIET, "design", "system", "komponenty", "komponenty.css")
PRESET = os.path.join(PAKIET, "design", "system", "wyjscie", "tailwind.preset.js")
DOKUMENTY = [
    os.path.join(PAKIET, "design", "DESIGN-VIEW.md"),
    os.path.join(PAKIET, "design", "DESIGN-SYSTEM.md"),
]
# przelomy skladu typograficznego, nie ukladu produktu
WYLACZONE = ("marka/ksiega-marki.html", "dokumentacja/karta-kierunkowa.html",
             "design/makiety/makiety.html")

MEDIA = re.compile(r"@media[^{]*?max-width\s*:\s*(\d+)px")


def main():
    if not os.path.exists(ZRODLO):
        print("brak zrodla tokenow — pomijam")
        return 0
    dane = json.load(open(ZRODLO, encoding="utf-8"))
    przelomy = {k: v["$value"] for k, v in dane.get("uklad", {}).items()
                if k.startswith("przelom-")}
    if not przelomy:
        print("  ZRODLO NIE DEKLARUJE ZADNEGO PRZELOMU")
        return 1
    dozwolone = {v.rstrip("px") for v in przelomy.values()}
    print("przelomy w zrodle: " + " · ".join(
        "{} = {}".format(k.replace("przelom-", ""), v) for k, v in przelomy.items()))

    bledy = 0
    tresc = open(KOMPONENTY, encoding="utf-8").read()
    uzyte = MEDIA.findall(tresc)
    obce = sorted(set(uzyte) - dozwolone)
    print("\nwarstwa komponentow: {} zapytan medialnych z szerokoscia".format(len(uzyte)))
    if obce:
        print("  PRZELOM SPOZA ZRODLA: {}".format(", ".join(o + "px" for o in obce)))
        print("  Dodaj token uklad/przelom-* albo popraw arkusz.")
        bledy += 1
    else:
        print("  kazdy przelom warstwy komponentow ma token w zrodle")

    # Dokumenty: sprawdzamy jeden kierunek — czy kazdy przelom jest opisany.
    # Kierunek odwrotny (czy zadna liczba w dokumencie nie jest spoza zrodla)
    # probowalem i odrzucilem: dokumenty podaja tez szerokosci kolumn i pojemnikow
    # (236, 300, 800, 1400, 1600), wiec kontrola dawala same falszywe trafienia.
    # Lepiej miec jedna regule, ktora zawsze cos znaczy, niz dwie, z ktorych
    # jedna trzeba ignorowac.
    print("\ndokumenty normatywne")
    opisane = set()
    for p in DOKUMENTY:
        if not os.path.exists(p):
            continue
        tekst = open(p, encoding="utf-8").read()
        for wartosc in dozwolone:
            if re.search(r"\b" + wartosc + r"\s*px", tekst):
                opisane.add(wartosc)
    nieopisane = sorted(dozwolone - opisane, key=int)
    if nieopisane:
        print("  PRZELOM BEZ OPISU W DOKUMENTACH: {}".format(
            ", ".join(n + " px" for n in nieopisane)))
        print("  Arkusz zmienia uklad przy tej szerokosci, a zadna regula tego")
        print("  nie tlumaczy. Opisz przelom w DESIGN-SYSTEM.md rozdz. 11.")
        bledy += 1
    else:
        print("  wszystkie {} przelomy opisane".format(len(dozwolone)))

    if os.path.exists(PRESET):
        s = open(PRESET, encoding="utf-8").read()
        brak = [k for k, v in przelomy.items() if v not in s]
        print("\npreset Tailwinda: {} z {} przelomow".format(
            len(przelomy) - len(brak), len(przelomy)))
        if brak:
            print("  BRAK W PRESECIE: {}".format(", ".join(brak)))
            bledy += 1

    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
