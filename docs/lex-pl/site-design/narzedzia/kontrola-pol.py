#!/usr/bin/env python3
"""Kontrola pol bezpiecznych nosnikow.

`SPECYFIKACJA.md`, rozdz. 3, podaje pole bezpieczne dla kazdego rodzaju nosnika:
tresc nie moze w nie wchodzic. Regula dotyczy TRESCI — nie tla, nie motywu
graficznego, nie pasow barwnych, ktore z zalozenia siegaja krawedzi. Po zamianie
tekstu na kontury nic w pliku tych dwoch rzeczy nie odroznia, wiec generator
oznacza tresc grupa `data-rola="tresc"` i kontrola renderuje wylacznie te grupy.

Regula niesprawdzalna jest ta, ktora sie lamie: strefa martwa roll-upu (dolne
500 mm zaslania stolik i nogi) albo pole bezpieczne wizytowki (8 mm od krawedzi
netto, inaczej tresc scina noz introligatorski) kosztuja caly naklad.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-pol.py
"""
import io
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WYJSCIE = os.path.join(PAKIET, "materialy", "wyjscie")
BOK = 800                    # szerokosc rasteryzacji
MARGINES_BLEDU = 1.0         # jednostki pliku — na zaokraglenia rasteryzacji

# plik -> (spad, lewo, prawo, gora, dol) w jednostkach pliku; wg SPECYFIKACJA rozdz. 3
POLA = {
    "rollup-850x2000.svg":          (20, 80, 80, 120, 500),
    "wizytowka-awers-85x55.svg":    (3, 8, 8, 8, 8),
    "wizytowka-rewers-85x55.svg":   (3, 8, 8, 8, 8),
    "billboard-6000x3000.svg":      (30, 150, 150, 150, 150),
    "citylight-1200x1800.svg":      (10, 60, 60, 60, 60),
    "papier-firmowy-A4.svg":        (3, 8, 8, 8, 8),   # pole bezpieczne, nie pole tekstu
    "social-kwadrat-1080x1080.svg": (0, 80, 80, 80, 80),
    "social-pion-1080x1920.svg":    (0, 90, 90, 90, 90),
    "baner-728x090.svg":            (0, 16, 16, 16, 16),
    "baner-300x250.svg":            (0, 16, 16, 16, 16),
    "baner-336x280.svg":            (0, 16, 16, 16, 16),
    "baner-320x100.svg":            (0, 16, 16, 16, 16),
    "baner-160x600.svg":            (0, 12, 12, 12, 12),   # ponizej 200 px szerokosci
}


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

    print("pola bezpieczne: {} nosnikow w wykazie".format(len(POLA)))
    bledy = 0
    bez_znacznika = []
    for nazwa, (spad, L, P, G, D) in sorted(POLA.items()):
        p = os.path.join(WYJSCIE, nazwa)
        if not os.path.exists(p):
            print("  {:34s} BRAK PLIKU".format(nazwa))
            bledy += 1
            continue
        tresc = open(p, encoding="utf-8").read()
        m = re.search(r'<svg[^>]*?width="([\d.]+)(?:mm|px)?"[^>]*?height="([\d.]+)', tresc)
        fw, fh = float(m.group(1)), float(m.group(2))
        if 'data-rola="tresc"' not in tresc:
            bez_znacznika.append(nazwa)
            continue
        # Grup tresci nie da sie wyciac i wyrenderowac osobno: siedza wewnatrz grup
        # z wlasnymi przeksztalceniami (sygnet ma translate), wiec wyjete traca
        # pozycje. Renderujemy wiec dwa razy — z trescia i bez niej — i bierzemy
        # roznice masek. To daje piksele tresci we wlasciwym miejscu.
        bez = re.sub(r'<g data-rola="tresc">.*?</g>', "", tresc, flags=re.S)
        obraz_a = Image.open(io.BytesIO(cairosvg.svg2png(
            bytestring=tresc.encode("utf-8"), output_width=BOK))).convert("RGB")
        obraz_b = Image.open(io.BytesIO(cairosvg.svg2png(
            bytestring=bez.encode("utf-8"), output_width=BOK))).convert("RGB")
        obraz = obraz_a
        maska = numpy.abs(numpy.array(obraz_a).astype(int)
                          - numpy.array(obraz_b).astype(int)).max(axis=2) > 30
        if not maska.any():
            print("  {:34s} brak tresci do sprawdzenia".format(nazwa))
            continue
        ys, xs = numpy.nonzero(maska)
        # Uklad wspolrzednych pliku zaczyna sie na krawedzi NETTO: viewBox ma
        # poczatek w (-spad, -spad), a spad wychodzi poza nia. Piksel 0 rasteryzacji
        # odpowiada wiec wspolrzednej -spad, nie 0.
        sk = fw / obraz.size[0]
        lewo, prawo = -spad + xs.min() * sk, -spad + (xs.max() + 1) * sk
        gora, dol = -spad + ys.min() * sk, -spad + (ys.max() + 1) * sk
        netto_w, netto_h = fw - 2 * spad, fh - 2 * spad
        granice = (L, netto_w - P, G, netto_h - D)
        naruszenia = []
        if lewo < granice[0] - MARGINES_BLEDU:
            naruszenia.append("lewa o {:.1f}".format(granice[0] - lewo))
        if prawo > granice[1] + MARGINES_BLEDU:
            naruszenia.append("prawa o {:.1f}".format(prawo - granice[1]))
        if gora < granice[2] - MARGINES_BLEDU:
            naruszenia.append("gorna o {:.1f}".format(granice[2] - gora))
        if dol > granice[3] + MARGINES_BLEDU:
            naruszenia.append("dolna o {:.1f}".format(dol - granice[3]))
        if naruszenia:
            print("  {:34s} TRESC POZA POLEM: {}".format(nazwa, " · ".join(naruszenia)))
            bledy += 1
        else:
            print("  {:34s} tresc w polu (zapas {:.0f}/{:.0f}/{:.0f}/{:.0f})".format(
                nazwa, lewo - granice[0], granice[1] - prawo,
                gora - granice[2], granice[3] - dol))

    if bez_znacznika:
        print("\n  bez grup data-rola=\"tresc\" — {}: {}".format(
            len(bez_znacznika), ", ".join(bez_znacznika)))
        print("  Generator znakuje tresc od wersji 1.2.0; wytworz nosniki ponownie.")
        bledy += 1
    if bledy:
        print("\n  Pole bezpieczne to wymiar produkcyjny, nie zalecenie —")
        print("  tresc w polu spadu scina noz, tresc w strefie martwej zaslania stolik.")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
