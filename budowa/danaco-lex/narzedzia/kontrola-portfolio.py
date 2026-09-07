#!/usr/bin/env python3
"""Kontrola pochodnych: portfolio znaku i wymiary stron PDF.

PORTFOLIO.md stawia warunek: "kazdy plik w tym katalogu powstal przez zlozenie tych
samych sciezek; zaden nie zostal przerysowany". Rastry i PDF-y sa wiec pochodnymi
plikow SVG, nie osobnymi rysunkami. Warunek jest sprawdzalny: renderujac SVG do
szerokosci pochodnej, dostaje sie ten sam obraz.

Kontrola ma sens dopiero po scaleniu, kiedy portfolio lezy w tym samym katalogu co
pakiet. Chroni przed cicha usterka: recznie poprawiony PNG wyglada normalnie, ale
przestaje odpowiadac swojemu zrodlu, a nastepne wytworzenie portfolio go cofa.

Druga czesc sprawdza wymiar strony kazdego PDF-a nosnika wobec wymiaru jego pliku
SVG. Porownanie pikselowe SVG wobec PDF probowalem i odrzucilem: dwa rasteryzatory
nigdy nie zgadzaja sie na krawedziach, wiec roznice ukladaly sie w pasmie 0,1-2 %
bez granicy miedzy "identyczny" a "rozny" — sprawdzian albo przepuszczalby wszystko,
albo zglaszal szum. Wymiar strony jest za to dokladny, a zly wymiar to najdrozszy
blad w druku: material idzie do drukarni w innej skali, niz zamowiono.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-portfolio.py [katalog-zrodlowy]
"""
import io
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROG_PROCENT = 0.05          # udzial pikseli roznych ponad prog wygladzania
PROG_ROZNICY = 16            # roznica skladowej barwy uznawana za istotna


def wymiary_pdf(pakiet):
    """Wymiar strony PDF wobec wymiaru pliku SVG, z ktorego powstal."""
    import subprocess
    kat = os.path.join(pakiet, "materialy", "wyjscie")
    if not os.path.isdir(kat):
        return 0
    if subprocess.run(["which", "pdfinfo"], capture_output=True).returncode:
        print("\nwymiary stron PDF: brak pdfinfo — pomijam")
        return 0
    PT_NA_MM = 72.0 / 25.4
    PT_NA_PX = 0.75                    # 96 px na cal wobec 72 pt na cal
    TOLERANCJA = 0.6                   # pt
    pary = []
    for n in sorted(os.listdir(kat)):
        if not n.endswith(".pdf"):
            continue
        svg = os.path.join(kat, n[:-4] + ".svg")
        if os.path.exists(svg):
            pary.append((svg, os.path.join(kat, n)))
    print("\nwymiary stron PDF: {} nosnikow".format(len(pary)))
    zle = []
    for svg, pdf in pary:
        tresc = open(svg, encoding="utf-8").read()
        m = re.search(r'<svg[^>]*?width="([\d.]+)(mm|px)?"[^>]*?height="([\d.]+)(mm|px)?"',
                      tresc)
        if not m:
            continue
        jednostka = m.group(2) or "px"
        wsp = PT_NA_MM if jednostka == "mm" else PT_NA_PX
        ocz = (float(m.group(1)) * wsp, float(m.group(3)) * wsp)
        info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
        mp = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
        if not mp:
            continue
        jest = (float(mp.group(1)), float(mp.group(2)))
        if max(abs(a - b) for a, b in zip(ocz, jest)) > TOLERANCJA:
            zle.append((os.path.basename(pdf), ocz, jest, jednostka))
    if zle:
        print("  WYMIAR STRONY NIEZGODNY Z PLIKIEM SVG:")
        for nazwa, ocz, jest, jednostka in zle:
            print("    {:42s} oczekiwano {:.2f} x {:.2f} pt, jest {:.2f} x {:.2f} "
                  "(zrodlo w {})".format(nazwa, ocz[0], ocz[1], jest[0], jest[1], jednostka))
        return 1
    print("  kazdy PDF ma wymiar strony zgodny ze swoim SVG (tolerancja {} pt)".format(
        TOLERANCJA))
    return 0


def main():
    zrodlo = sys.argv[1] if len(sys.argv) > 1 else PAKIET
    kat_svg = os.path.join(zrodlo, "znak", "svg")
    kat_png = os.path.join(zrodlo, "znak", "png")
    # Wymiary PDF dotycza nosnikow pakietu, nie portfolio zleceniodawcy — sprawdza
    # sie je takze wtedy, gdy portfolio jest niedostepne (przed scaleniem).
    if not (os.path.isdir(kat_svg) and os.path.isdir(kat_png)):
        print("brak portfolio znaku (znak/svg, znak/png) — pomijam te czesc")
        return wymiary_pdf(PAKIET)
    try:
        import cairosvg
        import numpy
        from PIL import Image
    except ImportError as blad:
        print("brak zaleznosci: {}".format(blad))
        return wymiary_pdf(PAKIET)

    # PNG nazywa sie <podstawa>-<szerokosc>.png albo <podstawa>-<szer>x<wys>.png;
    # SVG to <podstawa>.svg. Pliki bez odpowiednika SVG (ikony aplikacji, awatary,
    # favicon) sa pomijane — powstaja z kadrowania, nie z prostego przeskalowania.
    pary = []
    pominietych = 0
    for nazwa in sorted(os.listdir(kat_png)):
        m = re.match(r"^(.+?)-(\d+)(?:x\d+)?\.png$", nazwa)
        if not m:
            pominietych += 1
            continue
        svg = os.path.join(kat_svg, m.group(1) + ".svg")
        if os.path.exists(svg):
            pary.append((svg, os.path.join(kat_png, nazwa), int(m.group(2))))
        else:
            pominietych += 1

    if not pary:
        print("brak par SVG/PNG do porownania")
        return wymiary_pdf(PAKIET)

    print("par SVG -> PNG do sprawdzenia: {} · bez odpowiednika SVG: {}".format(
        len(pary), pominietych))
    rozjazdy = []
    for svg, png, szer in pary:
        odn = Image.open(png).convert("RGBA")
        wy = cairosvg.svg2png(url=svg, output_width=szer)
        moj = Image.open(io.BytesIO(wy)).convert("RGBA")
        nazwa = os.path.basename(png)
        if moj.size != odn.size:
            rozjazdy.append((nazwa, "rozmiar {} wobec {}".format(moj.size, odn.size)))
            continue
        d = numpy.abs(numpy.array(moj).astype(int)
                      - numpy.array(odn).astype(int)).max(axis=2)
        udzial = 100.0 * int((d > PROG_ROZNICY).sum()) / d.size
        if udzial > PROG_PROCENT:
            rozjazdy.append((nazwa, "{:.3f} % pikseli roznych".format(udzial)))

    if rozjazdy:
        print("  PNG NIE ODTWARZA SWOJEGO SVG — {} z {}:".format(len(rozjazdy), len(pary)))
        for nazwa, powod in rozjazdy[:10]:
            print("    {:44s} {}".format(nazwa, powod))
        print("\n  PORTFOLIO.md mowi, ze zaden plik nie zostal przerysowany.")
        print("  Albo PNG poprawiono recznie, albo SVG zmieniono bez wytworzenia pochodnych.")
        wymiary_pdf(PAKIET)
        return 1
    print("  kazdy PNG odtwarza swoj plik SVG (prog {:.2f} %)".format(PROG_PROCENT))
    return wymiary_pdf(PAKIET)


if __name__ == "__main__":
    sys.exit(main())
