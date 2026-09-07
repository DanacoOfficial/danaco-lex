#!/usr/bin/env python3
"""Kontrola kolizji tresci na nosnikach.

Dwa wiersze tekstu, ktore na siebie nachodza, to usterka widoczna dla kazdego —
a mimo to najlatwiejsza do przeoczenia przy poprawianiu ukladu. Kontrola pol
bezpiecznych jej nie widzi: obie grupy moga miescic sie w polu i jednoczesnie
lezec jedna na drugiej. Ten sprawdzian powstal po tym, jak poprawianie marginesow
nasunelo w trzech nosnikach adres na znak i zdanie na przycisk.

Metoda: kazda grupa `data-rola="tresc"` jest renderowana przez roznice — dokument
z ta grupa wobec dokumentu bez niej — bo wyciete grupy traca przeksztalcenia
rodzica. Potem sprawdza sie, czy maski dwoch grup maja wspolne piksele.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-kolizji.py
"""
import io
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WYJSCIE = os.path.join(PAKIET, "materialy", "wyjscie")
BOK = 520                 # szerokosc rasteryzacji
PROG_PIKSELI = 6          # ponizej tego to styk krawedzi, nie nachodzenie
GRUPA = re.compile(r'<g data-rola="tresc">.*?</g>', re.S)


def main():
    if not os.path.isdir(WYJSCIE):
        print("brak katalogu wyjsciowego — pomijam")
        return 0
    try:
        import cairosvg
        import numpy
        from PIL import Image
    except ImportError as blad:
        print("brak zaleznosci: {}".format(blad))
        return 0

    pliki = sorted(n for n in os.listdir(WYJSCIE) if n.endswith(".svg"))
    print("kolizje tresci: {} nosnikow".format(len(pliki)))
    bledy = 0
    for nazwa in pliki:
        p = os.path.join(WYJSCIE, nazwa)
        tresc = open(p, encoding="utf-8").read()
        zakresy = [m.span() for m in GRUPA.finditer(tresc)]
        if len(zakresy) < 2:
            continue

        def rysuj(dok):
            return numpy.array(Image.open(io.BytesIO(cairosvg.svg2png(
                bytestring=dok.encode("utf-8"), output_width=BOK))).convert("RGB")).astype(int)

        pelny = rysuj(tresc)
        maski = []
        for a, b in zakresy:
            bez = tresc[:a] + tresc[b:]
            maski.append(numpy.abs(pelny - rysuj(bez)).max(axis=2) > 30)
        kolizje = []
        for i in range(len(maski)):
            for j in range(i + 1, len(maski)):
                wspolne = int((maski[i] & maski[j]).sum())
                if wspolne > PROG_PIKSELI:
                    kolizje.append((i + 1, j + 1, wspolne))
        if kolizje:
            print("  {:34s} NACHODZACE GRUPY TRESCI:".format(nazwa))
            for i, j, ile in kolizje[:5]:
                print("      grupa {} i {} — {} wspolnych pikseli".format(i, j, ile))
            bledy += 1
        else:
            print("  {:34s} {} grup, bez nachodzenia".format(nazwa, len(maski)))
    if bledy:
        print("\n  Grupy tresci nie moga na siebie nachodzic. Popraw uklad w generatorze;")
        print("  kontrola pol bezpiecznych tego nie wykryje, bo obie grupy moga byc w polu.")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
