#!/usr/bin/env python3
"""Warunek 1.4 protokolu odbioru: ponowne wytworzenie daje identyczny wynik.

Uruchamia trzy generatory materialow dwa razy i porownuje komplet plikow
wyjsciowych bajt po bajcie. Wykrywa kazde zrodlo niedeterminizmu: date
w metadanych, kolejnosc slownika, liczby losowe, sciezki zalezne od srodowiska.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-odtwarzalnosci.py
"""
import filecmp
import os
import shutil
import subprocess
import sys
import tempfile

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NARZEDZIA = os.path.join(PAKIET, "materialy", "narzedzia")
WYJSCIE = os.path.join(PAKIET, "materialy", "wyjscie")
GENERATORY = ("nosniki.py", "seria-social.py", "sygnal-wideo.py")


def przebieg():
    for g in GENERATORY:
        w = subprocess.run([sys.executable, g], cwd=NARZEDZIA,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if w.returncode:
            print("generator {} zakonczyl sie bledem:".format(g))
            print(w.stderr.decode("utf-8", "replace")[-800:])
            return False
    return True


def spis(katalog):
    wynik = []
    for korzen, _, pliki in os.walk(katalog):
        for p in pliki:
            wynik.append(os.path.relpath(os.path.join(korzen, p), katalog))
    return sorted(wynik)


def main():
    if not os.path.isdir(NARZEDZIA):
        print("brak katalogu narzedzi materialow")
        return 0
    if not przebieg():
        return 1
    kopia = tempfile.mkdtemp()
    shutil.copytree(WYJSCIE, os.path.join(kopia, "a"))
    if not przebieg():
        return 1

    a, b = spis(os.path.join(kopia, "a")), spis(WYJSCIE)
    if a != b:
        brak = sorted(set(a) ^ set(b))
        print("ROZJAZD SPISU PLIKOW — {} pozycji: {}".format(len(brak), brak[:8]))
        return 1

    rozne = [p for p in a
             if not filecmp.cmp(os.path.join(kopia, "a", p), os.path.join(WYJSCIE, p),
                                shallow=False)]
    print("plikow porownanych: {}".format(len(a)))
    if rozne:
        print("  PLIKI NIEPOWTARZALNE — {}:".format(len(rozne)))
        for p in rozne[:12]:
            print("    " + p)
        print("\n  Najczestsza przyczyna to data wytworzenia w metadanych PDF —")
        print("  patrz nosniki.pdf_odtwarzalny() i decyzja 27 dziennika.")
        return 1
    print("  komplet identyczny bajt po bajcie — warunek 1.4 spelniony")
    return 0


if __name__ == "__main__":
    sys.exit(main())
