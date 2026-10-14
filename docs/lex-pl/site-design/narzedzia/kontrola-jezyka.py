#!/usr/bin/env python3
"""Kontrola jezyka wobec standardu tonu glosu (DL-TG-01).

Sprawdza dwie rzeczy w tekstach widocznych dla uzytkownika:
  1. czy nie wystepuje zadne ze sformulowan zabronionych,
  2. czy katalog komunikatow (komunikaty.json) jest zgodny z TON-GLOSU.md.

Kontrola omija dokumentacje normatywna, ktora te sformulowania cytuje
z natury rzeczy — wykaz w POMIJANE.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-jezyka.py
"""
import json
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KATALOG = os.path.join(PAKIET, "marka", "komunikaty.json")

# Dokumenty, ktore z natury cytuja sformulowania zabronione (definiuja je).
POMIJANE = {
    "marka/TON-GLOSU.md",
    "marka/komunikaty.json",
    "marka/ksiega-marki.html",
    "marka/ksiega-marki-do-druku.html",
    "design/DESIGN-VIEW.md",
    "design/WZORCE-PRODUKTOWE.md",
    "dokumentacja/DZIENNIK-DECYZJI.md",
    "dokumentacja/karta-kierunkowa.html",
}

ROZSZERZENIA = (".html", ".md", ".json", ".ts", ".js")
# "wyjscie" i "kroje" nie zawieraja tekstu do sprawdzenia: nosniki maja tekst
# zamieniony na kontury, a kroje to pliki binarne. Katalog "dane" jest sprawdzany —
# siedzi w nim tresc, ktora trafia na nosniki serii, wiec podlega tym samym regulom
# co kazdy inny tekst widoczny dla czytelnika.
POMIJANE_KATALOGI = {"node_modules", "__pycache__", "wyjscie", "kroje"}


def teksty_widoczne(tresc, rozszerzenie):
    """Dla HTML odrzuca zawartosc <style> i <script> oraz znaczniki."""
    if rozszerzenie != ".html":
        return tresc
    tresc = re.sub(r"<style.*?</style>", " ", tresc, flags=re.S)
    tresc = re.sub(r"<script.*?</script>", " ", tresc, flags=re.S)
    tresc = re.sub(r"<!--.*?-->", " ", tresc, flags=re.S)
    return re.sub(r"<[^>]+>", " ", tresc)


def main():
    if not os.path.exists(KATALOG):
        print("brak katalogu komunikatow: " + KATALOG)
        return 1
    with open(KATALOG, encoding="utf-8") as f:
        dane = json.load(f)
    # Wykaz pominiec jest lista sciezek — czyli starzeje sie tak samo jak kazda
    # inna. Wpis wskazujacy na plik, ktorego juz nie ma, to pominiecie bez skutku;
    # gorzej: sugeruje, ze cos jest sprawdzane inaczej, niz jest naprawde.
    martwe = sorted(p for p in POMIJANE if not os.path.exists(os.path.join(PAKIET, p)))
    if martwe:
        print("  WPIS W WYKAZIE POMINIEC BEZ PLIKU: {}".format(", ".join(martwe)))
        print("  Wszystkie pozycje wykazu to dokumenty pakietu, wiec brak pliku")
        print("  oznacza literowke albo zmiane nazwy — popraw wpis.")
        return 1

    zabronione = dane["zabronione"]
    wzorce = [(f, re.compile(re.escape(f), re.IGNORECASE)) for f in zabronione]

    trafienia = []
    for katalog, podkatalogi, pliki in os.walk(PAKIET):
        podkatalogi[:] = [d for d in podkatalogi if d not in POMIJANE_KATALOGI]
        for nazwa in sorted(pliki):
            rozsz = os.path.splitext(nazwa)[1]
            if rozsz not in ROZSZERZENIA:
                continue
            sciezka = os.path.join(katalog, nazwa)
            wzgledna = os.path.relpath(sciezka, PAKIET).replace(os.sep, "/")
            if wzgledna in POMIJANE:
                continue
            with open(sciezka, encoding="utf-8", errors="replace") as f:
                tresc = teksty_widoczne(f.read(), rozsz)
            for fraza, wzorzec in wzorce:
                for m in wzorzec.finditer(tresc):
                    nr = tresc.count("\n", 0, m.start()) + 1
                    okolica = " ".join(tresc[max(0, m.start() - 45):m.end() + 45].split())
                    trafienia.append("{}:{}: „{}” — {}".format(wzgledna, nr, fraza, okolica))

    print("komunikatow w katalogu: {} · sformulowan zabronionych: {}".format(
        len(dane["komunikaty"]), len(zabronione)))
    # Wariant skrocony jest wymagany tylko tam, gdzie pelna tresc przekracza
    # 40 znakow albo nie jest wzorcem z polami do podstawienia.
    bez_skroconego = [k["id"] for k in dane["komunikaty"]
                      if k["skrocony"] is None
                      and k["grupa"] != "granice-systemu"
                      and len(k["tresc"]) > 40
                      and not k["pola"]]
    if bez_skroconego:
        print("komunikaty bez wariantu skroconego: " + ", ".join(bez_skroconego))

    if trafienia:
        print("\nSFORMULOWANIA ZABRONIONE w tekstach widocznych:")
        for t in trafienia:
            print("  " + t)
        return 1
    print("\nbrak sformulowan zabronionych w tekstach widocznych")
    return 0


if __name__ == "__main__":
    sys.exit(main())
