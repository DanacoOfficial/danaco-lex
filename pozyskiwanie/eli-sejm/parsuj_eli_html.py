#!/usr/bin/env python3
"""Parser tekstu aktu z HTML-a rejestru ELI Sejmu.

HTML z ELI niesie semantyke wprost w klasach znacznika, wiec nie trzeba jej
odgadywac z ukladu ani z numeracji:

    unit_part  czesc        unit_book  ksiega      unit_titl  tytul
    unit_bran  dzial        unit_chpt  rozdzial    unit_schp  oddzial
    unit_arti  artykul      unit_para  paragraf    unit_pass  ustep
    unit_pint  punkt        unit_lett  litera      unit_slet  podpunkt

Zagniezdzenie znacznikow odwzorowuje hierarchie aktu, a tresc kazdej jednostki
siedzi w zagniezdzonym "unit-inner".

Rozstrzygniecie wobec bazy zastanej: artykul z paragrafami zostaje JEDNYM
artykulem, a paragrafy sa jego jednostkami podrzednymi. Stary parser rozbijal
je na osobne pozycje i to zawyzalo liczbe jednostek.
"""
import html as _html
import json
import os
import re
import sys
from xml.etree import ElementTree

POZIOMY = {
    "part": ("czesc", 1), "book": ("ksiega", 2), "titl": ("tytul", 3),
    "bran": ("dzial", 4), "chpt": ("rozdzial", 5), "schp": ("oddzial", 6),
    "arti": ("artykul", 7), "para": ("paragraf", 8), "pass": ("ustep", 9),
    "pint": ("punkt", 10), "lett": ("litera", 11), "slet": ("podpunkt", 12),
}
RE_KLASA = re.compile(r"unit_(\w+)")
RE_TAG = re.compile(r"<[^>]+>")
RE_OZNACZENIE = re.compile(
    r"^\s*(Art\.\s*\d+[a-z]*(?:\s*[¹²³⁴⁵⁶⁷⁸⁹]+)?|§\s*\d+[a-z]*|\d+[a-z]*\)|[a-z]\))", re.I)


def czysty(fragment):
    t = RE_TAG.sub(" ", fragment)
    t = _html.unescape(t).replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()


def parsuj(sciezka):
    """Zwraca liste jednostek w kolejnosci wystapienia, z poziomem i sciezka."""
    surowy = open(sciezka, encoding="utf-8", errors="replace").read()
    # Nawiasy wskazuja poczatki blokow; nie budujemy drzewa DOM, bo pliki
    # bywaja niepoprawne skladniowo, a nam wystarcza kolejnosc i glebokosc.
    wynik = []
    stos = []
    for m in re.finditer(r'<div class="(unit unit_\w+[^"]*)"[^>]*>', surowy):
        klasa = m.group(1)
        k = RE_KLASA.search(klasa)
        if not k:
            continue
        rodzaj = k.group(1)
        nazwa, poziom = POZIOMY.get(rodzaj, (rodzaj, 99))
        koniec = surowy.find('<div class="unit unit_', m.end())
        blok = surowy[m.end():koniec if koniec > 0 else len(surowy)]
        wnetrze = re.search(r'<div class="unit-inner"[^>]*>(.*?)$', blok, re.S)
        tresc = czysty(wnetrze.group(1)) if wnetrze else czysty(blok)
        ozn = None
        mo = RE_OZNACZENIE.match(tresc)
        if mo:
            ozn = mo.group(1).strip()
            tresc = tresc[mo.end():].strip()
        while stos and stos[-1][0] >= poziom:
            stos.pop()
        sciezka_jedn = " / ".join(x[1] for x in stos if x[1])
        stos.append((poziom, ozn or nazwa))
        wynik.append({
            "rodzaj": nazwa, "poziom": poziom, "oznaczenie": ozn,
            "sciezka": sciezka_jedn or None, "tekst": tresc,
            "uchylony": tresc.strip().lower().startswith("(uchylon"),
        })
    return wynik


def main():
    if len(sys.argv) < 2:
        print("uzycie: parsuj_eli_html.py <plik.html> [...]")
        return 2
    for p in sys.argv[1:]:
        jedn = parsuj(p)
        art = [j for j in jedn if j["rodzaj"] == "artykul"]
        print(f"{os.path.basename(p):16s} jednostek {len(jedn):>5}  artykulow {len(art):>5}  "
              f"uchylonych {sum(1 for j in jedn if j['uchylony']):>4}")
        for j in jedn[:3]:
            print(f"   [{j['rodzaj']}] {j['oznaczenie'] or ''} {j['tekst'][:80]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
