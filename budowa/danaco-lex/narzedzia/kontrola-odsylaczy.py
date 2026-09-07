"""Kontrola odsylaczy do rozdzialow.

Dokumenty w tym zbiorze powoluja sie na siebie po numerze rozdzialu — makieta
odniesienia na DESIGN-VIEW.md, ksiega znaku na DESIGN-SYSTEM.md, ton glosu na
granice systemu. Numer rozdzialu jest w tych powolaniach jedyna wspolrzedna,
wiec przenumerowanie rozdzialu w jednym pliku cicho psuje odsylacz w drugim.

Kontrola przechodzi caly katalog (po scaleniu: pliki zastane i pakiet razem)
i sprawdza, ze kazdy powolany numer istnieje w dokumencie docelowym.

Domyslna sciezka zrodla: katalog pakietu (po scaleniu zrodlo i pakiet to jeden katalog)

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-odsylaczy.py [katalog-zrodlowy]
"""
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZRODLO_DOMYSLNE = PAKIET

# dokument powolywany  ->  odpowiadajacy plik w pakiecie
MAPA = {
    "DESIGN-VIEW.md": "design/DESIGN-VIEW.md",
    "DESIGN-SYSTEM.md": "design/DESIGN-SYSTEM.md",
    "KSIEGA-PROJEKTOWA.md": "marka/KSIEGA-PROJEKTOWA.md",
    "KSIEGA-ZNAKU.md": None,          # istnieje w zrodle
}

POWOLANIE = re.compile(
    r"(DESIGN-VIEW\.md|DESIGN-SYSTEM\.md|KSIEGA-PROJEKTOWA\.md|KSIEGA-ZNAKU\.md)"
    r"(?:[^<]{0,40}?rozdz\.\s*([\d.]+(?:\s*i\s*[\d.]+)?))?")


def rozdzialy(sciezka):
    with open(sciezka, encoding="utf-8") as f:
        tresc = f.read()
    return {m.group(1) for m in re.finditer(r"(?m)^#{2,3}\s+(\d+(?:\.\d+)?)\.?\s", tresc)}



def sygnatury(pakiet):
    """Zgodnosc numeracji ekranow miedzy makietami a karta kierunkowa.

    Oba dokumenty uzywaja jednej numeracji (B-xx, C-xx, D-xx). Numer nadany w
    makietach musi istniec w karcie i oznaczac to samo — inaczej dwa dokumenty
    mowia "D-12" o dwoch roznych rzeczach, czego nikt nie zauwaza, dopoki nie
    zestawi ich obok siebie.
    """
    makiety = os.path.join(pakiet, "design", "makiety", "makiety.html")
    karta = os.path.join(pakiet, "dokumentacja", "karta-kierunkowa.html")
    if not (os.path.exists(makiety) and os.path.exists(karta)):
        return 0
    w_makietach = set(re.findall(r'ekran__sygnatura">([A-Z]-\d+)<',
                                 open(makiety, encoding="utf-8").read()))
    w_karcie = set(re.findall(r'<code>([A-Z]-\d+)</code>',
                              open(karta, encoding="utf-8").read()))
    brak = sorted(w_makietach - w_karcie)
    print("\nnumeracja ekranow: {} w makietach, {} pozycji w karcie".format(
        len(w_makietach), len(w_karcie)))
    if brak:
        print("  SYGNATURA Z MAKIET BEZ POZYCJI W KARCIE: {}".format(", ".join(brak)))
        print("  Numeracja jest wspolna — nadanie numeru w makietach wymaga pozycji w karcie.")
        return 1
    print("  kazda sygnatura z makiet ma pozycje w karcie")
    return 0


def main():
    zrodlo = sys.argv[1] if len(sys.argv) > 1 else ZRODLO_DOMYSLNE
    if not os.path.isdir(zrodlo):
        print("brak katalogu zrodlowego: " + zrodlo)
        return 0

    powolania = {}
    for katalog, _, pliki in os.walk(zrodlo):
        for nazwa in pliki:
            if not nazwa.endswith((".html", ".md")):
                continue
            sciezka = os.path.join(katalog, nazwa)
            with open(sciezka, encoding="utf-8", errors="replace") as f:
                tresc = f.read()
            for m in POWOLANIE.finditer(tresc):
                dok, rozdz = m.group(1), m.group(2)
                if not rozdz:
                    continue
                for cz in re.split(r"\s*i\s*", rozdz):
                    cz = cz.strip().rstrip(".")
                    if cz:
                        powolania.setdefault(dok, set()).add(cz)

    bledy = 0
    for dok in sorted(powolania):
        cel = MAPA.get(dok)
        if cel is None:
            print("{:24s} powolania: {} — dokument w zrodle, pomijam".format(
                dok, ", ".join(sorted(powolania[dok]))))
            continue
        plik = os.path.join(PAKIET, cel)
        if not os.path.exists(plik):
            bledy += 1
            print("{:24s} BRAK DOKUMENTU: {}".format(dok, cel))
            continue
        maja = rozdzialy(plik)
        brak = sorted(r for r in powolania[dok] if r not in maja)
        if brak:
            bledy += 1
            print("{:24s} BRAK ROZDZIALOW {} w {}".format(dok, ", ".join(brak), cel))
        else:
            print("{:24s} powolania {} — wszystkie trafiaja w {}".format(
                dok, ", ".join(sorted(powolania[dok])), cel))

    if bledy:
        print("\nodsylacze prowadzace donikad: {}".format(bledy))
    else:
        print("\nkazdy odsylacz zrodla trafia w istniejacy rozdzial")
    bledy += sygnatury(PAKIET)
    return 1 if bledy else 0


if __name__ == "__main__":
    raise SystemExit(main())
