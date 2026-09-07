#!/usr/bin/env python3
"""Opakowanie fragmentow HTML w samodzielne dokumenty do druku i do przegladarki.

Dokumenty prezentacyjne pakietu sa pisane jako fragmenty: bez `<!doctype>`, `<html>`,
`<head>` i `<body>`, bo w tej postaci trafiaja na strone. Do druku i do otwarcia
z dysku potrzebna jest wersja samodzielna. Roznica miedzy nimi jest mechaniczna,
wiec musi byc wytwarzana, a nie utrzymywana recznie: opakowanie pisane raz zostaje
w tyle przy pierwszej poprawce dokumentu, a nikt tego nie widzi, bo obie wersje
otwieraja sie poprawnie.

Podzial na glowe i cialo: od gory fragmentu idzie ciag elementow naleznych glowie
(`<title>`, `<link>`, `<meta>`, `<style>`, komentarze i odstepy); pierwszy element
spoza tego zbioru zaczyna cialo dokumentu.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/opakuj-dokumenty.py            # sprawdza, nic nie zapisuje
    python3 narzedzia/opakuj-dokumenty.py --zapisz   # wytwarza opakowania
"""
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARY = [("marka/ksiega-marki.html", "marka/ksiega-marki-do-druku.html", "pl",
         "Księga Marki Danaco LEX")]

GLOWA = ("title", "link", "meta", "style", "base")
POCZATEK = (
    '<!doctype html>\n<html lang="{jezyk}">\n<head>\n'
    '<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
    '<style>html{{color-scheme:light}}body{{margin:0;font:14px system-ui,sans-serif}}'
    'img{{max-width:100%}}[hidden]{{display:none!important}}</style>\n'
)
KONIEC = "\n</body>\n</html>\n"


def podzial(fragment):
    """Zwraca (glowa, cialo) — punkt podzialu na pierwszym elemencie spoza glowy."""
    i = 0
    while True:
        m = re.compile(r"\S").search(fragment, i)
        if not m:
            return fragment, ""
        p = m.start()
        if fragment.startswith("<!--", p):
            k = fragment.find("-->", p)
            i = len(fragment) if k < 0 else k + 3
            continue
        m = re.compile(r"<([a-zA-Z][a-zA-Z0-9]*)").match(fragment, p)
        if not m or m.group(1).lower() not in GLOWA:
            return fragment[:p], fragment[p:]
        znacznik = m.group(1).lower()
        if znacznik in ("link", "meta", "base"):
            k = fragment.find(">", p)
            i = len(fragment) if k < 0 else k + 1
        else:
            k = fragment.lower().find("</" + znacznik + ">", p)
            i = len(fragment) if k < 0 else k + len(znacznik) + 3


def main():
    zapisz = "--zapisz" in sys.argv
    bledy = 0
    for zrodlo, cel, jezyk, _ in PARY:
        pz = os.path.join(PAKIET, zrodlo)
        pc = os.path.join(PAKIET, cel)
        if not os.path.exists(pz):
            print("  {:44s} BRAK FRAGMENTU".format(zrodlo))
            bledy += 1
            continue
        fragment = open(pz, encoding="utf-8").read()
        glowa, cialo = podzial(fragment)
        oczekiwany = (POCZATEK.format(jezyk=jezyk) + glowa
                      + "</head>\n<body>\n" + cialo.rstrip("\n") + KONIEC)
        jest = open(pc, encoding="utf-8").read() if os.path.exists(pc) else None
        if jest == oczekiwany:
            print("  {:44s} aktualne ({} B)".format(cel, len(oczekiwany)))
            continue
        if zapisz:
            open(pc, "w", encoding="utf-8").write(oczekiwany)
            print("  {:44s} wytworzone ({} B)".format(cel, len(oczekiwany)))
        else:
            print("  {:44s} NIEAKTUALNE — uruchom z --zapisz".format(cel))
            bledy += 1
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
