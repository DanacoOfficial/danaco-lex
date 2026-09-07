#!/usr/bin/env python3
"""Kontrola odwolan do wlasnosci niestandardowych CSS.

Sprawdza dwie rzeczy w kazdym pliku CSS i HTML pakietu:

  1. czy kazde `var(--x)` ma gdzies deklaracje `--x:` — odwolanie bez deklaracji
     jest cicha usterka: przegladarka nie zglasza bledu, tylko bierze wartosc
     zapasowa albo nie ustawia wlasciwosci wcale, wiec literowka w nazwie tokenu
     przechodzi przez przeglad i ujawnia sie dopiero na produkcji;
  2. ktore tokeny sa zadeklarowane, a nigdzie nie czytane — to nie jest blad
     (warstwa tokenow celowo opisuje pelna skale, nie tylko to, co pokazuja
     makiety), ale rozjazd rosnacy w czasie oznacza martwy kod.

Blad (kod 1) daje wylacznie punkt 1.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-tokenow-w-uzyciu.py
"""
import glob
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# deklaracja: `--x:` poprzedzone otwarciem bloku, srednikiem albo poczatkiem
# wiersza. Wyklucza modyfikatory BEM w selektorach (`.lx-btn--obrys:hover`).
# Deklaracja: `--x:` po otwarciu bloku, sredniku, poczatku wiersza albo w atrybucie
# style="" (wlasnosc ustawiana na elemencie jest deklaracja tak samo jak w arkuszu).
# Wyklucza modyfikatory BEM w selektorach (`.lx-btn--obrys:hover`).
DEKLARACJA = re.compile(r'(?:^|[{;"\']|\*/)\s*(--[A-Za-z0-9_-]+)\s*:', re.M)
ODWOLANIE = re.compile(r'var\(\s*(--[A-Za-z0-9_-]+)\s*([,)])')


def main():
    pliki = []
    for wzorzec in ("**/*.css", "**/*.html"):
        pliki += [p for p in glob.glob(os.path.join(PAKIET, wzorzec), recursive=True)
                  if "node_modules" not in p]
    zadeklarowane = {}
    odwolania = {}
    for p in sorted(pliki):
        s = open(p, encoding="utf-8", errors="replace").read()
        nazwa = os.path.relpath(p, PAKIET)
        for m in DEKLARACJA.finditer(s):
            zadeklarowane.setdefault(m.group(1), set()).add(nazwa)
        for m in ODWOLANIE.finditer(s):
            odwolania.setdefault(m.group(1), []).append((nazwa, m.group(2) == ","))

    print("plikow: {} · wlasnosci zadeklarowanych: {} · odwolywanych: {}".format(
        len(pliki), len(zadeklarowane), len(odwolania)))

    # Odwolanie z wartoscia zapasowa — var(--x, 1) — nie moze niczego zepsuc:
    # brak deklaracji daje wartosc domyslna. Tak ustawia sie wlasnosci z JavaScriptu
    # (np. --skala liczona po zmierzeniu ramki), czego statyczny przeglad nie widzi.
    brak = sorted(n for n in odwolania
                  if n not in zadeklarowane
                  and not all(zapasowa for _, zapasowa in odwolania[n]))
    if brak:
        print("\n  ODWOLANIA BEZ DEKLARACJI — {}:".format(len(brak)))
        for n in brak:
            gdzie = odwolania[n]
            zapasowa = sum(1 for _, f in gdzie if f)
            print("    {:34s} uzyc {:3d} · z wartoscia zapasowa {}".format(
                n, len(gdzie), zapasowa))
            for plik in sorted({g for g, _ in gdzie})[:3]:
                print("      " + plik)
        return 1
    print("  kazde odwolanie var() ma deklaracje")

    martwe = sorted(set(zadeklarowane) - set(odwolania))
    print("\n  zadeklarowanych a nieczytanych: {} (informacyjnie — warstwa tokenow "
          "opisuje pelna skale)".format(len(martwe)))
    if martwe:
        print("    " + ", ".join(martwe[:10]) + ("…" if len(martwe) > 10 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
