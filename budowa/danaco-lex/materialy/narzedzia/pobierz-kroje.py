#!/usr/bin/env python3
"""Pobranie krojow uzywanych w plikach produkcyjnych Danaco LEX.

Kroje nie wchodza do archiwum pakietu — pobiera sie je jednym uruchomieniem.
Wszystkie na licencji SIL OFL 1.1; zrodlem jest usluga Google Fonts.
"""
import os
import re
import urllib.request

KAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kroje")
NAGLOWKI = {"User-Agent": "Mozilla/5.0"}

ZAPYTANIA = {
    "cormorant-700": "family=Cormorant+Garamond:wght@700",
    "jakarta-600": "family=Plus+Jakarta+Sans:wght@600",
    "jakarta-700": "family=Plus+Jakarta+Sans:wght@700",
    "plexmono-400": "family=IBM+Plex+Mono:wght@400",
}


def pobierz(nazwa, zapytanie):
    url = "https://fonts.googleapis.com/css2?{}&display=swap".format(zapytanie)
    css = urllib.request.urlopen(urllib.request.Request(url, headers=NAGLOWKI)).read().decode()
    m = re.search(r"src: url\((https://fonts\.gstatic\.com/[^)]+)\)", css)
    if not m:
        raise RuntimeError("brak adresu pliku kroju w odpowiedzi dla " + nazwa)
    dane = urllib.request.urlopen(urllib.request.Request(m.group(1), headers=NAGLOWKI)).read()
    sciezka = os.path.join(KAT, nazwa + ".ttf")
    with open(sciezka, "wb") as f:
        f.write(dane)
    return sciezka, len(dane)


def main():
    os.makedirs(KAT, exist_ok=True)
    for nazwa, zapytanie in ZAPYTANIA.items():
        sciezka, rozmiar = pobierz(nazwa, zapytanie)
        print("{:16s} {:7d} B  {}".format(nazwa, rozmiar, os.path.relpath(sciezka, KAT)))
    print("kroje gotowe — mozna uruchomic nosniki.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
