#!/usr/bin/env python3
"""Kontrola liczb deklarowanych w dokumentach.

Dokumenty podaja liczby: ile jest tokenow, ikon, klas komponentow, plikow
wyjsciowych, etapow bramki. Kazda z nich jest przepisana recznie i kazda cicho
sie starzeje przy pierwszej zmianie zakresu — a czytelnik nie ma jak sprawdzic,
ktora wersja jest prawdziwa. Kontrola liczy je ze zbioru i porownuje z proza.

Sprawdzane sa wylacznie liczby, ktore da sie policzyc jednoznacznie. Zdania
opisujace stan historyczny (dziennik decyzji) sa pomijane — tam liczba ma
opisywac stan sprzed zmiany.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-liczb.py
"""
import json
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# dziennik decyzji opisuje stany historyczne — liczba sprzed zmiany jest tam poprawna
POMIJANE = ("dokumentacja/DZIENNIK-DECYZJI.md", "znak/PORTFOLIO.md", "znak/KSIEGA-ZNAKU.md")


def policz_tokeny():
    p = os.path.join(PAKIET, "design", "system", "zrodlo", "tokeny.json")
    if not os.path.exists(p):
        return None
    dane = json.load(open(p, encoding="utf-8"))

    def licz(o):
        if isinstance(o, dict):
            if "$value" in o:
                return 1
            return sum(licz(v) for v in o.values())
        return 0
    return licz(dane)


def policz_ikony():
    kat = os.path.join(PAKIET, "znak", "ikony", "svg")
    return len([n for n in os.listdir(kat) if n.endswith(".svg")]) if os.path.isdir(kat) else None


def policz_klasy():
    p = os.path.join(PAKIET, "design", "system", "komponenty", "komponenty.css")
    if not os.path.exists(p):
        return None
    return len(set(re.findall(r"\.(lx-[a-z0-9_-]+)", open(p, encoding="utf-8").read())))


def policz_wyjscia():
    kat = os.path.join(PAKIET, "materialy", "wyjscie")
    if not os.path.isdir(kat):
        return None
    return sum(len(f) for _, _, f in os.walk(kat))


def policz_etapy():
    p = os.path.join(PAKIET, "narzedzia", "bramka.sh")
    if not os.path.exists(p):
        return None
    kroki = re.findall(r'krok "(\d+)/(\d+)', open(p, encoding="utf-8").read())
    return int(kroki[-1][1]) if kroki else None


def policz_komunikaty():
    p = os.path.join(PAKIET, "marka", "komunikaty.json")
    if not os.path.exists(p):
        return None
    dane = json.load(open(p, encoding="utf-8"))
    for k in ("komunikaty", "pozycje"):
        if isinstance(dane, dict) and isinstance(dane.get(k), list):
            return len(dane[k])
    return len(dane) if isinstance(dane, list) else None


def policz_zastane():
    """Pliki zastane: caly znak/ poza dopisanym znak/ikony/ plus trzy pliki design/.

    Liczy sie tylko wtedy, gdy galaz znaku jest KOMPLETNA — czyli pakiet lezy
    w katalogu docelowym z pelnym portfolio zleceniodawcy. Kotwica kompletnosci
    to znak/portfolio-logotypu.html: plik wystepuje wylacznie w pelnym portfolio,
    nie ma go ani w kopii roboczej, ani w niepelnym zlozeniu testowym. Bez niego
    miara zwraca None (pomijana), zeby niepelna galaz nie dawala falszywego rozjazdu.
    """
    if not os.path.exists(os.path.join(PAKIET, "znak", "portfolio-logotypu.html")):
        return None
    ile = 0
    for korzen, _, nazwy in os.walk(os.path.join(PAKIET, "znak")):
        wzgl = os.path.relpath(korzen, PAKIET).replace("\\", "/")
        if wzgl == "znak/ikony" or wzgl.startswith("znak/ikony/"):
            continue
        ile += len(nazwy)
    for n in ("tokeny.css", "tokeny.json", "makieta-odniesienia.html"):
        if os.path.exists(os.path.join(PAKIET, "design", n)):
            ile += 1
    return ile


def policz_pozycje_karty():
    """Pozycje karty kierunkowej: sygnatury A-01 .. G-03, liczone jako zbior."""
    p = os.path.join(PAKIET, "dokumentacja", "karta-kierunkowa.html")
    if not os.path.exists(p):
        return None
    tekst = open(p, encoding="utf-8", errors="replace").read()
    return len(set(re.findall(r"\b[A-G]-\d{2}\b", tekst)))


def policz_formaty():
    """Wiersze wykazu formatow w SPECYFIKACJA.md, rozdzial 2."""
    p = os.path.join(PAKIET, "materialy", "SPECYFIKACJA.md")
    if not os.path.exists(p):
        return None
    tekst = open(p, encoding="utf-8", errors="replace").read()
    m = re.search(r"## 2\. Wykaz formatow|## 2\. Wykaz format\w+", tekst)
    if not m:
        return None
    ogon = tekst[m.end():]
    ogon = ogon.split("\n## ")[0]
    wiersze = [w for w in ogon.splitlines() if w.startswith("| ") and "---" not in w]
    return max(len(wiersze) - 1, 0)  # bez wiersza naglowkowego


def policz_kontrole():
    """Kontrole skladowe w narzedziach: pliki kontrola-*.py, kontrola-*.js i audyt-*."""
    kat = os.path.join(PAKIET, "narzedzia")
    if not os.path.isdir(kat):
        return None
    return len([n for n in os.listdir(kat)
                if (n.startswith("kontrola-") or n.startswith("audyt-"))
                and n.endswith((".py", ".js"))])


# (nazwa, funkcja liczaca, wzorzec w tekscie z jedna grupa liczbowa)
MIARY = [
    ("tokenow w zrodle", policz_tokeny, r"(?:tokenów|tokenow)\s*\((\d+)\s*pozycj"),
    ("ikon w zestawie", policz_ikony,
     r"(?:zestaw|liczy|razem:?\s*\**)\s*(\d+)\s*(?:ikon|znak\w*\s+interfejsu)"),
    ("klas warstwy komponentow", policz_klasy, r"liczy\s+(\d+)\s+klas"),
    ("plikow wyjsciowych materialow", policz_wyjscia, r"(\d+)\s+plików bajt po bajcie"),
    ("etapow bramki", policz_etapy,
     r"bramk[ai][^.\n]{0,40}?(\d+)\s*etap|—\s*(\d+)\s*etapów, kod 0"),
    ("komunikatow w katalogu", policz_komunikaty, r"katalogiem\s+(\d+)\s+komunikat"),
    ("pozycji karty kierunkowej", policz_pozycje_karty, r"przegląd\s+(\d+)\s+pozycj|(\d+)\s+pozycji w siedmiu częściach"),
    ("formatow w wykazie", policz_formaty, r"(\d+)\s+formatów z wykazu"),
    ("kontroli skladowych", policz_kontrole, r"(\d+)\s+kontroli skladowych|(\d+)\s+kontroli składowych"),
    ("plikow zastanych", policz_zastane,
     r"(?:Żaden z \*\*|Plików zastanych \| |pokazał\n?\*\*)(\d+)\s*(?:plików zastanych|\|)"),
]


def main():
    pliki = []
    for korzen, _, nazwy in os.walk(PAKIET):
        if "node_modules" in korzen or "__pycache__" in korzen:
            continue
        for n in nazwy:
            if n.endswith((".md", ".html")):
                p = os.path.join(korzen, n)
                if os.path.relpath(p, PAKIET).replace("\\", "/") not in POMIJANE:
                    pliki.append(p)

    bledy = 0
    for nazwa, licz, wzorzec in MIARY:
        rzeczywista = licz()
        if rzeczywista is None:
            print("{:34s} nie da sie policzyc — pomijam".format(nazwa))
            continue
        znalezione = []
        for p in sorted(pliki):
            tekst = open(p, encoding="utf-8", errors="replace").read()
            for m in re.finditer(wzorzec, tekst):
                liczba = next((g for g in m.groups() if g), None)
                if liczba:
                    znalezione.append((os.path.relpath(p, PAKIET), int(liczba)))
        zle = [(f, w) for f, w in znalezione if w != rzeczywista]
        print("{:34s} rzeczywiscie {:4d} · powolan w tekstach {:2d}{}".format(
            nazwa, rzeczywista, len(znalezione), "" if not zle else "  ROZJAZD"))
        for f, w in zle:
            print("    {:52s} podaje {}".format(f, w))
            bledy += 1
    if bledy:
        print("\n  {} liczb w dokumentach nie zgadza sie ze zbiorem.".format(bledy))
        print("  Popraw tekst albo — jesli liczba jest opisem stanu sprzed zmiany —")
        print("  przenies zdanie do dziennika decyzji, ktory jest z kontroli wylaczony.")
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
