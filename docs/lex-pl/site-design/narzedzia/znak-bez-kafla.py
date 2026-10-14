#!/usr/bin/env python3
"""Przejscie znaku na wersje bez kafla jako podstawowa.

Kafel przestaje byc elementem znaku podstawowego (dziennik decyzji, pozycja 11;
rozstrzygniecie zleceniodawcy z 3 wrzesnia). Skutki sa mechaniczne i dlatego
wykonuje je narzedzie, a nie reka:

  * z pliku znika prostokat podloza `<rect ... fill="#0C1F14"/>` o wymiarze sygnetu;
  * na podlozu jasnym kafel dawal ramie i literom ciemne tlo. Bez niego zloto marki
    #AE8A38 daje na kremie 2,86 : 1, ponizej progu 3,0 : 1 (WCAG 1.4.11), a litery
    kremowe #F3F1EB znikaja calkowicie. Dlatego w wariantach na jasnym: zloto marki
    przechodzi w zloto ciemne #8C6F2D, a litery kremowe w zielen napisu #1A4D2E;
  * w wariantach `-na-ciemnym` podlozem jest strona, nie kafel — barwy zostaja.

Krzywe nie sa ruszane: zmienia sie wypelnienie i znika prostokat.

Uruchomienie:
    python3 narzedzia/znak-bez-kafla.py <katalog-znaku> [--zapisz]
"""
import os
import re
import shutil
import sys

KAFEL = re.compile(r'<rect width="64" height="64" rx="14" fill="#0C1F14"\s*/>')
ZLOTO, ZLOTO_CIEMNE = "#AE8A38", "#8C6F2D"
KREM, ZIELEN = "#F3F1EB", "#1A4D2E"

# pliki, ktore trace kafel; "jasne" = dodatkowo zamiana barw
JASNE = ["sygnet", "sygnet-uproszczony", "logo-poziomy", "logo-poziomy-deskryptor",
         "logo-pionowy", "logo-pionowy-deskryptor"]
CIEMNE = ["logo-poziomy-na-ciemnym", "logo-poziomy-deskryptor-na-ciemnym",
          "logo-pionowy-na-ciemnym", "logo-pionowy-deskryptor-na-ciemnym"]
# istniejacy plik na jasnym tle, ktory kafla nie mial, ale niesie zloto marki
TYLKO_BARWY = ["sygnet-bez-kafla"]
# kopie zachowawcze i nowe warianty: (nowa nazwa, zrodlo, czy przeliczac barwy)
# sygnet-kafel  — plik dotychczasowy zachowany bez zmiany, do nosnikow z pola wymuszonego
# sygnet-na-ciemnym — ten sam rysunek bez kafla, ale na kanwie 64 x 64 i w barwach
#                     na ciemnym; kanwa musi byc ta sama co w sygnet.svg, inaczej para
#                     jasny/ciemny ma dwa rozne pola ochronne
KOPIE = [("sygnet-kafel", "sygnet", None), ("sygnet-na-ciemnym", "sygnet", False)]


def przelicz(tresc, jasny):
    tresc, ile = KAFEL.subn("", tresc)
    if jasny:
        tresc = tresc.replace('fill="%s"' % KREM, 'fill="%s"' % ZIELEN)
        tresc = tresc.replace('fill="%s"' % ZLOTO, 'fill="%s"' % ZLOTO_CIEMNE)
        tresc = tresc.replace('stroke="%s"' % ZLOTO, 'stroke="%s"' % ZLOTO_CIEMNE)
    return tresc, ile


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    kat = os.path.join(sys.argv[1], "svg")
    zapisz = "--zapisz" in sys.argv
    zmienione = []

    for nowa, stara, jasny in KOPIE:
        zr = os.path.join(kat, stara + ".svg")
        cel = os.path.join(kat, nowa + ".svg")
        if not os.path.exists(zr):
            print("  {:44s} BRAK ZRODLA {}".format(nowa, stara))
            return 1
        tresc = open(zr, encoding="utf-8").read()
        if jasny is None:
            wynik, opis = tresc, "kopia bez zmian"
        else:
            wynik, ile = przelicz(tresc, jasny)
            opis = "kafli usunietych: {} · barwy: {}".format(
                ile, "przeliczone" if jasny else "bez zmian")
        stan = "istnieje" if os.path.exists(cel) else "do wytworzenia"
        print("  {:44s} <- {:34s} {} · {}".format(
            nowa + ".svg", stara + ".svg", stan, opis))
        if zapisz and not os.path.exists(cel):
            open(cel, "w", encoding="utf-8").write(wynik)
            zmienione.append(nowa)

    for nazwa in JASNE + CIEMNE + TYLKO_BARWY:
        p = os.path.join(kat, nazwa + ".svg")
        if not os.path.exists(p):
            print("  {:44s} BRAK PLIKU".format(nazwa))
            return 1
        tresc = open(p, encoding="utf-8").read()
        nowa, ile = przelicz(tresc, nazwa in JASNE or nazwa in TYLKO_BARWY)
        if nowa == tresc:
            print("  {:44s} juz bez kafla".format(nazwa + ".svg"))
            continue
        print("  {:44s} kafli usunietych: {} · barwy: {}".format(
            nazwa + ".svg", ile, "przeliczone" if nazwa not in CIEMNE else "bez zmian"))
        if zapisz:
            open(p, "w", encoding="utf-8").write(nowa)
            zmienione.append(nazwa)

    if not zapisz:
        print("\nnic nie zapisano — uruchom z --zapisz")
    else:
        print("\nplikow zmienionych: {}".format(len(zmienione)))
        print("podstawy do przerysowania pochodnych:")
        print("  " + " ".join(sorted(zmienione)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
