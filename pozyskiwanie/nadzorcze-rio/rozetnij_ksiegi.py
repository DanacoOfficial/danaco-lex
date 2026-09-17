#!/usr/bin/env python3
"""Rozciecie ksiag dziennika wojewodzkiego na pojedyncze akty.

Starsze roczniki wydawcy nie maja pliku pojedynczego aktu — `GetActPdf` oddaje
cala ksiege dziennika, te sama dla kazdej pozycji w niej zawartej. Pobieracz
wzial wiec ksiege raz (inaczej samo slaskie zajeloby 165 GB kopii tego samego)
i zostawil obok `NNNN.pozycje` z wykazem aktow, ktore w niej siedza.

Ciecie idzie **po zywej pagienie**, nie po tresci: kazda strona dziennika ma
naglowek postaci „Województwa Podlaskiego Nr 161 ⎯ 13836 ⎯ Poz. 1739", a przy
przejsciu — „Poz. 1738 i 1739". Strona nalezy do kazdej pozycji wymienionej
w swoim naglowku; strona graniczna trafia do obu aktow, bo lepiej powtorzyc
akapit niz uciac akt w polowie.

Wynik: `<rok>/<pozycja>.txt` obok plikow pobranych pojedynczo, wiec ladowacz
nadzoru bierze je bez zmian.

    python3 pozyskiwanie/nadzorcze-rio/rozetnij_ksiegi.py --na-sucho
    python3 pozyskiwanie/nadzorcze-rio/rozetnij_ksiegi.py --wykonaj
"""
from __future__ import annotations

import argparse
import glob
import os
import re

ZRODLA = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne"
# Zywa pagina: „Województwa Podlaskiego Nr 161 ⎯ 13836 ⎯ Poz. 1739". Kreska
# miedzy numerem strony bywa rozna u kazdego wydawcy (⎯, —, –), wiec nie opieramy
# sie na niej, tylko na parze „Nr <numer dziennika>" i „Poz. <wykaz>" na koncu
# wiersza. Trzymanie sie jednej kreski kosztowalo 24 rozciete akty zamiast setek.
PAGINA = re.compile(r"(?m)^.*?\bNr\s*\d+\b.*?Poz\.\s*([\d\s,ai]+)\s*$")
LICZBA = re.compile(r"\d+")


def strony(tekst: str) -> list[tuple[set[int], str]]:
    """Tekst ksiegi na strony wraz z pozycjami, ktore wymienia ich pagina."""
    wynik: list[tuple[set[int], str]] = []
    ciecia = list(PAGINA.finditer(tekst))
    for i, m in enumerate(ciecia):
        koniec = ciecia[i + 1].start() if i + 1 < len(ciecia) else len(tekst)
        pozycje = {int(x) for x in LICZBA.findall(m.group(1))}
        wynik.append((pozycje, tekst[m.end():koniec]))
    return wynik


def rozetnij(ksiega_txt: str, wykonaj: bool) -> tuple[int, int]:
    katalog_roku = os.path.dirname(os.path.dirname(ksiega_txt))
    wykaz = ksiega_txt[:-4] + ".pozycje"
    if not os.path.exists(wykaz):
        return 0, 0
    chciane = [int(w) for w in open(wykaz, encoding="utf-8").read().split() if w.isdigit()]
    tekst = open(ksiega_txt, encoding="utf-8", errors="replace").read()
    mapa = strony(tekst)
    zapisane = puste = 0
    for pozycja in chciane:
        cel = os.path.join(katalog_roku, f"{pozycja:05d}.html")
        if os.path.exists(cel):
            continue
        czesci = [t for poz, t in mapa if pozycja in poz]
        if not czesci:
            puste += 1
            continue
        tresc = "\n".join(czesci).strip()
        if len(tresc) < 200:
            puste += 1
            continue
        if wykonaj:
            # Zapis jako HTML, bo ladowacz nadzoru czyta `<rok>/<pozycja>.html`;
            # tresc jest juz tekstem, wiec pakujemy ja w jeden akapit.
            with open(cel + ".tmp", "w", encoding="utf-8") as f:
                f.write("<html><head><meta charset='UTF-8'></head><p>"
                        + tresc.replace("\n", "</p><p>") + "</p>")
            os.replace(cel + ".tmp", cel)
        zapisane += 1
    return zapisane, puste


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    razem = pustych = 0
    for dzial in ("nadzorcze", "rio"):
        for ksiega in sorted(glob.glob(os.path.join(ZRODLA, dzial, "*", "*", "_ksiegi", "*.txt"))):
            z, p = rozetnij(ksiega, w.wykonaj)
            razem += z
            pustych += p
    print(f"rozcietych: {razem}   bez tresci w ksiedze: {pustych}   "
          f"tryb: {'wykonaj' if w.wykonaj else 'na-sucho'}")


if __name__ == "__main__":
    main()
