#!/usr/bin/env python3
"""Generator metryk katalogowych.

W kazdym katalogu glownym zrodel powstaje METRYKA.md: ile plikow, jakiej postaci,
co niosa i skad pochodza. Liczby sa liczone, nie przepisywane — dokument nie moze
sie rozjechac ze stanem dysku, bo powstaje z tego stanu.
"""
import json
import os
import collections

KORZEN = "/danaco/projekty/danaco-lex"
ZRODLA = os.path.join(KORZEN, "zrodla")

# Opis przeznaczenia katalogu i pochodzenia materialu.
OPISY = {
    "akty-prawne": ("Akty prawne — materiał źródłowy",
                    "Rejestr ELI Kancelarii Sejmu oraz zbiory otwarte. Jeden akt występuje "
                    "w kilku postaciach: ujednoliconej, jednolitej ogłoszonej i oryginalnej."),
    "orzeczenia": ("Orzecznictwo — materiał źródłowy",
                   "Paczki z systemu zastanego oraz wypisy treści z bazy. Materiał spakowany "
                   "po źródłach pozyskania, nie po sądach."),
    "komentarze": ("Komentarze do przepisów",
                   "Legalis, dostawy LEX i treść rozebrana z bazy zastanej."),
    "linie-orzecznicze": ("Linie orzecznicze",
                          "Opracowania linii, po jednym pliku na linię."),
    "tezy-urzedowe": ("Tezy urzędowe", "Tezy publikowane w zbiorach urzędowych."),
    "autotezy": ("Autotezy z biegów wcześniejszych",
                 "Tezy generowane modelem. Materiał wymaga bramki pokrycia cytatem."),
    "autotezy-gpu": ("Autotezy z maszyn GPU",
                     "Tezy z wynajętych maszyn GPU. Kontrola z 06.09.2026 wykazała "
                     "halucynacje — to surowiec, nie materiał gotowy."),
    "instytucje": ("Instytucje wymiaru sprawiedliwości",
                   "Sądy, prokuratury, komornicy, wydziały i właściwość. Podstawa podziału "
                   "orzecznictwa na sądy."),
    "wzory-pism": ("Wzory pism procesowych", "Wzory pism."),
    "wyciag": ("Wyciąg treści z bazy zastanej",
               "Treść rozebrana z migawki lex.db na pliki JSONL, z podziałem na grupy. "
               "To jest postać robocza źródeł, na której pracujemy."),
}


def zmierz(sciezka):
    n = b = 0
    rodzaje = collections.Counter()
    for r, _, fs in os.walk(sciezka):
        for f in fs:
            if f.startswith("."):
                continue
            p = os.path.join(r, f)
            try:
                b += os.path.getsize(p)
            except OSError:
                continue
            n += 1
            rodzaje[os.path.splitext(f)[1].lower() or "(bez rozszerzenia)"] += 1
    return n, b, rodzaje


def liczba(n):
    """Separator tysiecy jako spacja, zgodnie z polska norma."""
    return f"{n:,}".replace(",", "\u00a0")


def ludzko(b):
    for jedn, prog in (("GB", 1073741824), ("MB", 1048576), ("kB", 1024)):
        if b >= prog:
            return f"{b/prog:.1f} {jedn}".replace(".", ",")
    return f"{liczba(b)} B"


def metryka_katalogu(sciezka, nazwa):
    tytul, opis = OPISY.get(nazwa, (nazwa, ""))
    n, b, rodzaje = zmierz(sciezka)
    w = [f"# {tytul}\n", opis + "\n" if opis else "",
         f"**Stan na 14.09.2026: {liczba(n)} plików, {ludzko(b)}.**\n"]

    pod = []
    for d in sorted(os.listdir(sciezka)):
        pd = os.path.join(sciezka, d)
        if not os.path.isdir(pd) or d.startswith("."):
            continue
        pn, pb, _ = zmierz(pd)
        pod.append((d, pn, pb))
    if pod:
        w.append("\n## Podkatalogi\n")
        w.append("| Katalog | Plików | Objętość |\n|---|---:|---:|\n")
        for d, pn, pb in sorted(pod, key=lambda x: -x[2]):
            w.append(f"| `{d}/` | {liczba(pn)} | {ludzko(pb)} |\n")

    if rodzaje:
        w.append("\n## Postać plików\n")
        w.append("| Rozszerzenie | Plików |\n|---|---:|\n")
        for r, c in rodzaje.most_common(10):
            w.append(f"| `{r}` | {liczba(c)} |\n")

    w.append("\nMetryka wyliczona ze stanu dysku skryptem "
             "`katalogowanie/metryki_katalogow.py` — nie przepisuj jej ręcznie.\n")
    return "".join(w)


def main():
    zapisane = []
    for nazwa in sorted(os.listdir(ZRODLA)):
        p = os.path.join(ZRODLA, nazwa)
        if not os.path.isdir(p) or nazwa.startswith("_") or nazwa.startswith("."):
            continue
        tresc = metryka_katalogu(p, nazwa)
        with open(os.path.join(p, "METRYKA.md"), "w", encoding="utf-8") as f:
            f.write(tresc)
        zapisane.append(nazwa)
        print(f"  {nazwa}")
    print(f"metryk zapisanych: {len(zapisane)}")


if __name__ == "__main__":
    main()
