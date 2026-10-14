#!/usr/bin/env python3
"""Kontrola jednego zrodla ikon.

Zestaw ikon Danaco LEX ma jedno zrodlo: znak/ikony/svg/*.svg, z ktorych
generator sklada sprite.svg. Dokument, ktory rysuje ikone wlasnym <path> zamiast
odwolac sie do symbolu, tworzy druga definicje tego samego ksztaltu — i te dwie
definicje rozjezdzaja sie po pierwszej poprawce. Ten sam blad wystapil wczesniej
przy monogramie (decyzja 23).

Sprawdza:
  1. spojnosc zestawu: pliki svg == symbole w sprite == pozycje w WYKAZ.json;
  2. czy kazde <use href="#lx-ikona-..."> trafia w istniejacy symbol;
  3. czy zaden dokument nie rysuje ikony 24x24 wlasnym ksztaltem.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-ikon.py
"""
import glob
import json
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IKONY = os.path.join(PAKIET, "znak", "ikony")
# Pliki zastane w katalogu (wlasnosc zleceniodawcy, pakiet ich nie zmienia).
# Ich wlasne ksztalty ikon sa raportowane, ale nie przerywaja bramki.
PLIKI_ZASTANE = {
    "design/makieta-odniesienia.html",
    "znak/portfolio-logotypu.html",
}

# svg ikonowy: viewBox 24x24 z wlasnym ksztaltem zamiast <use>
IKONA_WLASNA = re.compile(
    r'<svg[^>]*viewBox="0 0 24 24"[^>]*>(?!\s*<use)(.*?)</svg>', re.S)


def main():
    # Wykaz plikow zastanych to lista sciezek — wpis bez pliku jest pominieciem
    # bez skutku i falszywie sugeruje, ze cos jest sprawdzane inaczej. Sprawdzamy
    # go jednak dopiero po scaleniu: przed scaleniem pliki zleceniodawcy leza poza
    # pakietem i ich brak jest stanem normalnym, nie usterka wykazu.
    # Zglaszamy jako uwage, nie jako blad: przed scaleniem pliki zleceniodawcy leza
    # poza pakietem i ich brak jest stanem normalnym. Wartoscia tej linijki jest
    # widocznosc — literowka w sciezce daje pominiecie bez skutku, ktorego inaczej
    # nikt nie zauwazy.
    martwe = sorted(p for p in PLIKI_ZASTANE
                    if not os.path.exists(os.path.join(PAKIET, p)))
    if martwe:
        print("  uwaga: wykaz plikow zastanych wymienia {} bez odpowiednika "
              "w katalogu (przed scaleniem to normalne)".format(", ".join(martwe)))

    sprite_p = os.path.join(IKONY, "sprite.svg")
    if not os.path.exists(sprite_p):
        print("brak sprite.svg — pomijam")
        return 0
    sprite = open(sprite_p, encoding="utf-8").read()
    symbole = set(re.findall(r'<symbol id="(lx-ikona-[^"]+)"', sprite))
    pliki = {os.path.basename(p)[:-4]
             for p in glob.glob(os.path.join(IKONY, "svg", "*.svg"))}
    bledy = 0

    print("zestaw ikon: {} plikow svg · {} symboli w sprite".format(len(pliki), len(symbole)))
    krotkie = {s[len("lx-ikona-"):] for s in symbole}
    if krotkie != pliki:
        print("  ROZJAZD ZESTAWU — w plikach bez symbolu: {} · w sprite bez pliku: {}".format(
            sorted(pliki - krotkie), sorted(krotkie - pliki)))
        bledy += 1

    wykaz_p = os.path.join(IKONY, "WYKAZ.json")
    if os.path.exists(wykaz_p):
        dane = json.load(open(wykaz_p, encoding="utf-8"))
        nazwy = set()

        def zbierz(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "nazwa" and isinstance(v, str):
                        nazwy.add(v)
                    zbierz(v)
            elif isinstance(o, list):
                for v in o:
                    zbierz(v)
        zbierz(dane)
        if nazwy != pliki:
            print("  WYKAZ NIEZGODNY Z PLIKAMI — roznica: {}".format(
                sorted(nazwy ^ pliki)[:8]))
            bledy += 1

    dokumenty = [p for p in glob.glob(os.path.join(PAKIET, "**", "*.html"), recursive=True)
                 if "node_modules" not in p]
    odwolan = 0
    wlasne = []
    zastane = []
    for p in sorted(dokumenty):
        s = open(p, encoding="utf-8", errors="replace").read()
        nazwa = os.path.relpath(p, PAKIET)
        lokalne = set(re.findall(r'<symbol id="(lx-ikona-[^"]+)"', s))
        for m in re.finditer(r'<use[^>]*href="#(lx-ikona-[^"]+)"', s):
            odwolan += 1
            if m.group(1) not in symbole and m.group(1) not in lokalne:
                print("  ODWOLANIE BEZ SYMBOLU: {} w {}".format(m.group(1), nazwa))
                bledy += 1
        if nazwa.startswith("znak/ikony"):
            continue          # arkusz i sprite z definicji zawieraja ksztalty
        if nazwa in PLIKI_ZASTANE:
            # Plik zleceniodawcy — nie wolno go zmieniac, wiec jego wlasne ksztalty
            # sa faktem do odnotowania, nie usterka pakietu. Raportujemy osobno.
            for m in IKONA_WLASNA.finditer(s):
                if "<symbol" not in m.group(0):
                    zastane.append((nazwa, re.sub(r"\s+", " ", m.group(1))[:60]))
            continue
        for m in IKONA_WLASNA.finditer(s):
            if "<symbol" in m.group(0):
                continue
            wlasne.append((nazwa, re.sub(r"\s+", " ", m.group(1))[:60]))

    print("odwolan <use> w dokumentach: {}".format(odwolan))
    if wlasne:
        print("  IKONY RYSOWANE POZA ZESTAWEM — {}:".format(len(wlasne)))
        for nazwa, tresc in wlasne[:10]:
            print("    {}  {}".format(nazwa, tresc))
        print("\n  Kazdy taki ksztalt to druga definicja ikony. Nalezy dodac ikone")
        print("  do generuj-ikony.py i odwolac sie przez <use href=\"#lx-ikona-...\">.")
        bledy += 1
    else:
        print("  zaden dokument pakietu nie rysuje ikony poza zestawem")
    if zastane:
        print("\n  w plikach zastanych (nie zmieniamy ich — informacyjnie): {}".format(
            len(zastane)))
        for nazwa, tresc in zastane[:6]:
            print("    {}  {}".format(nazwa, tresc))
        print("    Ksztalty wlasne wzorca roznia sie od zestawu w szczegolach")
        print("    (np. promien lupy 7 wobec 6,5). Ujednolicenie wymaga zgody")
        print("    na zmiane pliku zrodlowego — patrz dokumentacja/BRAKI-W-ZRODLE.md.")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
