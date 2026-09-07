#!/usr/bin/env python3
"""Kontrola specyfikacji barwy dla druku.

Zleceniodawca rozstrzygnal, ze barwa idzie do drukarni wzorcem Pantone, a nie
receptura procesowa. To jest regula, ktora starzeje sie cicho: wystarczy, ze ktos
dopisze "C 0 / M 20 / Y 70 / K 10" w jednym dokumencie i drukarnia dostanie dwie
sprzeczne podstawy — a rozbieznosc wyjdzie dopiero na nakladzie.

Sprawdzane sa trzy rzeczy:
  1. w tekstach pakietu nie wystepuje receptura procesowa (zapis czteroskladnikowy),
  2. kazdy wiersz tablicy barw w SPECYFIKACJA.md pkt 4 ma wypelniona kolumne wzorca
     — albo numerem Pantone, albo materialem (papier, folia), albo adnotacja
     "wylacznie ekran"; pusta komorka to brak ustalenia udajacy ustalenie,
  3. numery Pantone uzyte w specyfikacji i w ksiedze sa te same.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-barw-druku.py
"""
import os
import re
import sys

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Dokumenty, ktore z natury opisuja zakaz i musza go zacytowac.
POMIJANE = {
    "materialy/SPECYFIKACJA.md",
    "marka/ksiega-marki.html",
    "marka/ksiega-marki-do-druku.html",
    "dokumentacja/DZIENNIK-DECYZJI.md",
    "dokumentacja/WPLYW-NA-PORTFOLIO.md",
    "narzedzia/kontrola-barw-druku.py",
}
POMIJANE_KATALOGI = {"node_modules", "__pycache__", "wyjscie", "kroje"}

# "C 0 M 20 Y 70 K 10", "C0/M20/Y70/K10", "0/20/70/10 CMYK"
RECEPTURA = re.compile(
    r"\bC\s*\d{1,3}\s*[/,\s]\s*M\s*\d{1,3}\s*[/,\s]\s*Y\s*\d{1,3}\s*[/,\s]\s*K\s*\d{1,3}\b"
    r"|\b\d{1,3}\s*/\s*\d{1,3}\s*/\s*\d{1,3}\s*/\s*\d{1,3}\b\s*(?:CMYK|cmyk)",
)
PANTONE = re.compile(r"Pantone\s+([0-9]{3,4}|[A-Z]?[0-9]{2,4})\s*([CU])\b")


def pliki():
    for korzen, katalogi, nazwy in os.walk(PAKIET):
        katalogi[:] = [k for k in katalogi if k not in POMIJANE_KATALOGI]
        for n in nazwy:
            if not n.endswith((".md", ".html", ".json", ".py", ".js", ".ts")):
                continue
            p = os.path.join(korzen, n)
            wzgl = os.path.relpath(p, PAKIET).replace("\\", "/")
            if wzgl in POMIJANE:
                continue
            yield wzgl, p


def main():
    bledy = 0

    trafienia = []
    for wzgl, p in pliki():
        tresc = open(p, encoding="utf-8", errors="replace").read()
        for m in RECEPTURA.finditer(tresc):
            trafienia.append((wzgl, m.group(0).strip()))
    print("receptury procesowe poza dokumentami normatywnymi: {}".format(len(trafienia)))
    for wzgl, tekst in trafienia:
        print("    {:48s} {}".format(wzgl, tekst))
        bledy += 1

    spec = os.path.join(PAKIET, "materialy", "SPECYFIKACJA.md")
    numery_spec = set()
    if os.path.exists(spec):
        tresc = open(spec, encoding="utf-8").read()
        m = re.search(r"## 4\..*?(?=\n## )", tresc, re.S)
        blok = m.group(0) if m else ""
        wiersze = [w for w in blok.splitlines()
                   if w.startswith("| ") and "---" not in w and "Zastosowanie" not in w]
        puste = []
        for w in wiersze:
            kol = [c.strip() for c in w.strip("|").split("|")]
            if len(kol) < 3 or not kol[2] or kol[2] == "—":
                puste.append(kol[0] if kol else w)
        print("\nwierszy tablicy barw: {} · bez wzorca dla drukarni: {}".format(
            len(wiersze), len(puste)))
        for nazwa in puste:
            print("    {:48s} pusta kolumna wzorca".format(nazwa))
            bledy += 1
        numery_spec = {m.group(0) for m in PANTONE.finditer(blok)}

    ksiega = os.path.join(PAKIET, "marka", "ksiega-marki.html")
    numery_ksiegi = set()
    if os.path.exists(ksiega):
        numery_ksiegi = {m.group(0) for m in PANTONE.finditer(
            open(ksiega, encoding="utf-8").read())}
    tylko_spec = numery_spec - numery_ksiegi
    tylko_ksiega = numery_ksiegi - numery_spec
    print("\nwzorce Pantone — specyfikacja: {} · ksiega: {}".format(
        len(numery_spec), len(numery_ksiegi)))
    for n in sorted(tylko_spec):
        print("    {:48s} jest w specyfikacji, brak w ksiedze".format(n))
        bledy += 1
    for n in sorted(tylko_ksiega):
        print("    {:48s} jest w ksiedze, brak w specyfikacji".format(n))
        bledy += 1
    if not tylko_spec and not tylko_ksiega:
        print("  oba dokumenty podaja te same numery")

    if bledy:
        print("\n  {} niezgodnosci w specyfikacji barwy dla druku.".format(bledy))
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
