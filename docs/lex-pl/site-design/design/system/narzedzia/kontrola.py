#!/usr/bin/env python3
"""Kontrola rozjazdu wyjsc tokenow (do uruchomienia w pre-commit i w CI).

Regeneruje wyjscia do katalogu tymczasowego i porownuje sumy kontrolne
z plikami w wyjscie/. Rozjazd konczy sie kodem 1 i wykazem plikow.
Dodatkowo odrzuca literaly barwy w plikach komponentow (reguła C-01).
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import shutil

KAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WYJSCIE = os.path.join(KAT, "wyjscie")
GENERATOR = os.path.join(KAT, "narzedzia", "generuj.py")
KOMPONENTY = os.path.join(KAT, "komponenty")

LITERAL = re.compile(r"(#[0-9a-fA-F]{3,8}\b|rgba?\()")
DOZWOLONE_PLIKI = {"tokeny.css"}

# Standard CSS (DL-CSS-01): zamkniety wykaz selektorow typu dopuszczonych
# w warstwie komponentow — elementy niosace znaczenie dla czytnika ekranu.
TYPY_DOZWOLONE = {"ins", "del", "mark", "sup", "strong"}
SELEKTOR_TYPU = re.compile(r"(?:^|[\s,>+~])([a-zA-Z][a-zA-Z0-9]*)(?=[\s,{:.\[]|$)")
CZAS_WPROST = re.compile(r"transition:[^;]*\b\d+m?s\b")


def suma(sciezka):
    with open(sciezka, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sprawdz_rozjazd():
    if not os.path.isdir(WYJSCIE):
        print("brak katalogu wyjscie/ — uruchom generuj.py")
        return ["<wszystkie>"]
    tymcz = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(KAT, "zrodlo"), os.path.join(tymcz, "zrodlo"))
        os.makedirs(os.path.join(tymcz, "narzedzia"), exist_ok=True)
        shutil.copy(GENERATOR, os.path.join(tymcz, "narzedzia", "generuj.py"))
        subprocess.run([sys.executable, os.path.join(tymcz, "narzedzia", "generuj.py")],
                       check=True, stdout=subprocess.DEVNULL)
        nowe = os.path.join(tymcz, "wyjscie")
        rozne = []
        for nazwa in sorted(os.listdir(nowe)):
            a = os.path.join(nowe, nazwa)
            b = os.path.join(WYJSCIE, nazwa)
            if not os.path.exists(b) or suma(a) != suma(b):
                rozne.append(nazwa)
        return rozne
    finally:
        shutil.rmtree(tymcz, ignore_errors=True)


def sprawdz_literaly():
    trafienia = []
    if not os.path.isdir(KOMPONENTY):
        return trafienia
    for katalog, _, pliki in os.walk(KOMPONENTY):
        for nazwa in pliki:
            if not nazwa.endswith((".css", ".ts", ".tsx")) or nazwa in DOZWOLONE_PLIKI:
                continue
            sciezka = os.path.join(katalog, nazwa)
            with open(sciezka, encoding="utf-8") as f:
                for nr, wiersz in enumerate(f, 1):
                    if LITERAL.search(wiersz) and "var(--" not in wiersz:
                        trafienia.append("{}:{}: {}".format(
                            os.path.relpath(sciezka, KAT), nr, wiersz.strip()[:80]))
    return trafienia


def sprawdz_standard():
    """Kontrola zgodnosci ze standardem DL-CSS-01: !important, selektory typu,
    czasy przejscia wpisane wprost zamiast tokenu."""
    trafienia = []
    if not os.path.isdir(KOMPONENTY):
        return trafienia
    for katalog, _, pliki in os.walk(KOMPONENTY):
        for nazwa in sorted(pliki):
            if not nazwa.endswith(".css"):
                continue
            sciezka = os.path.join(katalog, nazwa)
            wzgledna = os.path.relpath(sciezka, KAT)
            with open(sciezka, encoding="utf-8") as f:
                for nr, wiersz in enumerate(f, 1):
                    czysty = wiersz.split("/*")[0]
                    if "!important" in czysty:
                        trafienia.append("{}:{}: !important".format(wzgledna, nr))
                    if CZAS_WPROST.search(czysty):
                        trafienia.append("{}:{}: czas przejscia wpisany wprost".format(wzgledna, nr))
                    if "{" in czysty and not czysty.lstrip().startswith("@"):
                        selektor = czysty.split("{")[0]
                        for m in SELEKTOR_TYPU.finditer(selektor):
                            typ = m.group(1)
                            if typ in TYPY_DOZWOLONE or typ in ("from", "to"):
                                continue
                            if selektor[max(0, m.start(1) - 1)] in ".#-_%":
                                continue
                            trafienia.append("{}:{}: selektor typu <{}>".format(wzgledna, nr, typ))
    return trafienia


def main():
    bledy = 0
    rozne = sprawdz_rozjazd()
    if rozne:
        bledy += 1
        print("ROZJAZD wyjsc wobec zrodla:")
        for n in rozne:
            print("  " + n)
    else:
        print("wyjscia zgodne ze zrodlem")

    literaly = sprawdz_literaly()
    if literaly:
        bledy += 1
        print("LITERALY barwy poza warstwa tokenow:")
        for t in literaly:
            print("  " + t)
    else:
        print("brak literalow barwy w komponentach")

    standard = sprawdz_standard()
    if standard:
        bledy += 1
        print("ODSTEPSTWA od standardu DL-CSS-01:")
        for t in standard:
            print("  " + t)
    else:
        print("warstwa komponentow zgodna ze standardem DL-CSS-01")
    return 1 if bledy else 0


if __name__ == "__main__":
    raise SystemExit(main())
