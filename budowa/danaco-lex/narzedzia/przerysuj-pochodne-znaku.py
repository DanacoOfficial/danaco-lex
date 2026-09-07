#!/usr/bin/env python3
"""Wytworzenie pochodnych portfolio znaku z plikow SVG.

PORTFOLIO.md stawia warunek, ze zaden plik nie zostal przerysowany: rastry i PDF-y
sa pochodnymi SVG. Kiedy plik SVG sie zmienia — a zmienia sie wtedy i tylko wtedy,
kiedy zmienia sie rysunek — pochodne trzeba wytworzyc ponownie tym samym sposobem,
ktorym powstaly. Sposob jest ustalony pomiarem, nie zgadywaniem: odtworzenie
`logo-poziomy-400.png` z `logo-poziomy.svg` przez `cairosvg.svg2png(output_width=400)`
daje plik **bajtowo identyczny** z zastanym, wiec to jest ten sam tor produkcji.

PDF-y roznia sie od zastanych wylacznie strumieniem metadanych (data wytworzenia);
tresc strony i jej wymiar sa identyczne.

Nazewnictwo pochodnych, odczytane z katalogu: `<podstawa>-<szerokosc>.png` oraz
`<podstawa>.pdf`. Pliki powstajace z kadrowania (ikony aplikacji, awatary, favicon)
nie maja prostego odpowiednika SVG i to narzedzie ich nie dotyka.

Uruchomienie:
    python3 narzedzia/przerysuj-pochodne-znaku.py <katalog-znaku> <podstawa> [<podstawa> ...]

gdzie <katalog-znaku> zawiera svg/, png/ i pdf/, a <podstawa> to nazwa pliku SVG
bez rozszerzenia (np. logo-pionowy). Bez podanych podstaw narzedzie wypisuje, co
by zrobilo, i nic nie zapisuje.
"""
import os
import re
import sys


def pochodne(kat, podstawa):
    """Pary (zrodlo, cel, szerokosc) dla jednej podstawy; szerokosc None dla PDF."""
    svg = os.path.join(kat, "svg", podstawa + ".svg")
    if not os.path.exists(svg):
        return None, []
    lista = []
    kat_png = os.path.join(kat, "png")
    if os.path.isdir(kat_png):
        for n in sorted(os.listdir(kat_png)):
            m = re.match(r"^(.+?)-(\d+)\.png$", n)
            if m and m.group(1) == podstawa:
                lista.append((os.path.join(kat_png, n), int(m.group(2))))
    pdf = os.path.join(kat, "pdf", podstawa + ".pdf")
    if os.path.exists(pdf):
        lista.append((pdf, None))
    return svg, lista


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    kat = sys.argv[1]
    podstawy = sys.argv[2:]
    if not podstawy:
        wszystkie = sorted(n[:-4] for n in os.listdir(os.path.join(kat, "svg"))
                           if n.endswith(".svg"))
        print("podstawy dostepne w {}:".format(kat))
        for p in wszystkie:
            _, lista = pochodne(kat, p)
            print("  {:44s} pochodnych: {}".format(p, len(lista)))
        print("\nnic nie zapisano — podaj podstawy do przerysowania")
        return 0

    import cairosvg
    zapisanych = 0
    for p in podstawy:
        svg, lista = pochodne(kat, p)
        if svg is None:
            print("  {:44s} BRAK PLIKU SVG".format(p))
            return 1
        if not lista:
            print("  {:44s} brak pochodnych".format(p))
            continue
        for cel, szer in lista:
            if szer is None:
                dane = cairosvg.svg2pdf(url=svg)
            else:
                dane = cairosvg.svg2png(url=svg, output_width=szer)
            stare = open(cel, "rb").read() if os.path.exists(cel) else b""
            open(cel, "wb").write(dane)
            zapisanych += 1
            print("  {:52s} {:>8d} B{}".format(
                os.path.relpath(cel, kat), len(dane),
                "" if stare != dane else "  (bez zmian)"))
    print("\nwytworzono pochodnych: {}".format(zapisanych))
    return 0


if __name__ == "__main__":
    sys.exit(main())
