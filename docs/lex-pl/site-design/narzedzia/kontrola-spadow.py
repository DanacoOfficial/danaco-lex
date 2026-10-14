#!/usr/bin/env python3
"""Kontrola spadow: wykaz formatow wobec plikow produkcyjnych.

`materialy/SPECYFIKACJA.md` jest umowa z drukarnia: podaje wymiar netto i spad
dla kazdego nosnika. Plik produkcyjny musi miec wymiar netto powiekszony o spad
z kazdej strony. Rozjazd miedzy tablica a plikiem konczy sie tak samo jak zly
wymiar strony — material wraca z druku do wyrzucenia — z ta roznica, ze tu nikt
nie zauwazy niczego az do odbioru nakladu.

Sprawdza, ze dla kazdego wiersza tablicy z podanym spadem istnieje plik SVG
o wymiarze `netto + 2 x spad`, a dla wierszy bez spadu — plik o wymiarze netto.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-spadow.py
"""
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(PAKIET, "materialy", "SPECYFIKACJA.md")
WYJSCIE = os.path.join(PAKIET, "materialy", "wyjscie")
TOLERANCJA = 0.51          # jednostki pliku

# Nazwy plikow, ktorych nie da sie dopasowac po wymiarze netto: papier firmowy
# nazywa sie formatem znormalizowanym, a baner pas ma w nazwie zero wiodace.
# Wiersz bez dopasowania przechodzilby bez sprawdzenia — czyli dokladnie ta dziura,
# ktorej ta kontrola ma nie miec.
ALIASY = {
    "210x297": ["papier-firmowy-A4.svg"],
    "728x90": ["baner-728x090.svg"],
}

WIERSZ = re.compile(
    r"^\|\s*([^|]+?)\s*\|\s*(\d+)\s*×\s*(\d+)\s*\|\s*(mm|px)\s*\|\s*(\d+\s*mm|—)\s*\|", re.M)


def wymiar_svg(sciezka):
    tresc = open(sciezka, encoding="utf-8").read(2000)
    m = re.search(r'<svg[^>]*?width="([\d.]+)(mm|px)?"[^>]*?height="([\d.]+)(mm|px)?"', tresc)
    if not m:
        return None
    return float(m.group(1)), float(m.group(3)), (m.group(2) or "px")


def main():
    if not (os.path.exists(SPEC) and os.path.isdir(WYJSCIE)):
        print("brak specyfikacji albo katalogu wyjsciowego — pomijam")
        return 0
    tresc = open(SPEC, encoding="utf-8").read()
    wiersze = WIERSZ.findall(tresc)
    if not wiersze:
        print("  NIE UDALO SIE ODCZYTAC TABLICY FORMATOW ze SPECYFIKACJA.md")
        return 1

    pliki = {n: os.path.join(WYJSCIE, n) for n in os.listdir(WYJSCIE) if n.endswith(".svg")}
    print("wykaz formatow: {} wierszy · plikow SVG w wyjsciu: {}".format(
        len(wiersze), len(pliki)))

    bledy = 0
    sprawdzonych = 0
    for nazwa, w, h, jednostka, spad_txt in wiersze:
        netto = (float(w), float(h))
        spad = 0.0 if spad_txt.strip() == "—" else float(spad_txt.replace("mm", "").strip())
        oczekiwany = (netto[0] + 2 * spad, netto[1] + 2 * spad)
        # plik rozpoznajemy po wymiarze netto w nazwie (tak sa nazwane nosniki)
        klucz = "{}x{}".format(int(netto[0]), int(netto[1]))
        kandydaci = [n for n in pliki if klucz in n] or \
                    [n for n in ALIASY.get(klucz, []) if n in pliki]
        if not kandydaci:
            print("  {:34s} BRAK PLIKU dla wymiaru {} — dodaj alias albo popraw nazwe".format(
                nazwa[:34], klucz))
            bledy += 1
            continue
        for n in sorted(kandydaci):
            wym = wymiar_svg(pliki[n])
            sprawdzonych += 1
            if wym is None:
                print("  {:42s} nie da sie odczytac wymiaru".format(n))
                bledy += 1
                continue
            if wym[2] != jednostka:
                print("  {:42s} JEDNOSTKA {} wobec {} w tablicy".format(n, wym[2], jednostka))
                bledy += 1
                continue
            if max(abs(a - b) for a, b in zip(oczekiwany, wym[:2])) > TOLERANCJA:
                print("  {:42s} WYMIAR {:.0f} x {:.0f} wobec oczekiwanego {:.0f} x {:.0f} "
                      "(netto {:.0f} x {:.0f} + 2 x {:.0f} mm spadu)".format(
                          n, wym[0], wym[1], oczekiwany[0], oczekiwany[1],
                          netto[0], netto[1], spad))
                bledy += 1

    if bledy:
        print("\n  {} niezgodnosci miedzy tablica formatow a plikami.".format(bledy))
        print("  Tablica w SPECYFIKACJA.md jest umowa z drukarnia — popraw plik albo tablice.")
        return 1
    print("  {} plikow zgodnych z tablica (netto + 2 x spad)".format(sprawdzonych))
    return 0


if __name__ == "__main__":
    sys.exit(main())
