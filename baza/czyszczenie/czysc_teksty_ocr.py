#!/usr/bin/env python3
"""Usuwa smieci drukarskie z tekstow OCR skanow Dziennika Ustaw i Monitora Polskiego.

Usuwane sa wylacznie powtarzalne elementy strony: zywa pagina ("Dziennik Ustaw Nr N",
"Dziennik Ustaw - N - Poz. N", "Monitor Polski Nr A-N"), stopki z pozycja ("Poz. N i N"),
numery stron ("- N -", "Strona N") oraz strzepy z krawedzi skanu (pojedyncze znaki
interpunkcyjne i kreski w osobnym wierszu). Tresc normatywna i blok tytulowy aktu -
nietkniete: zaden wzorzec nie dotyka wiersza zaczynajacego sie od nazwy rodzaju aktu,
daty, oznaczenia jednostki redakcyjnej ani zdania.

Bezpiecznik: plik tracacy wiecej niz PROG_UTRATY objetosci zostaje nietkniety i trafia
do przegladu.
"""
import re, sys

PROG_UTRATY = 0.25

PAGINA = [
    # zywa pagina publikatora. Odwolania w tresci ("(Dz. U. Nr 7, poz. 56)") stoja
    # wewnatrz dlugich wierszy zdaniowych, wiec limit dlugosci je chroni.
    re.compile(r"^[\s|=,.\-–—!]{0,6}(?:Dziennik\s+Ustaw|Dziennik\s+Praw|Monitor\s+Polski"
               r"|Dz(?:iennik)?\s*\.?\s*U\s*\.?\s*(?:R\s*\.?\s*P\s*\.?)?)"
               r"(?![a-ząćęłńóśźż]).{0,70}$", re.I),
    # stopka z pozycjami: "Poz. 133, 134 i 135"
    re.compile(r"^[\s|=,.\-–—]*Poz[.:,;!]?\s*\d+(?:\s*[,i]\s*\d+)*[\s.,|=–—-]*$", re.I),
    # numer zeszytu w osobnym wierszu: "Nr 22,", "Ne 22.", "Nr. 7"
    re.compile(r"^[\s|=,.]{0,4}N[erRo]?\.?\s*[A-Z]?-?\s*\d{1,4}[\s.,;|=]*$"),
    # numer strony: "- 176 -", "Strona 3", "Strona 3 z 8"
    re.compile(r"^[\s|=,.]*[–—\-]{1,2}\s*\d{1,5}\s*[–—\-]{1,2}[\s.,|=]*$"),
    re.compile(r"^\s*Strona\s+\d+(?:\s+z\s+\d+)?\s*$", re.I),
    # strzep z krawedzi skanu: same znaki nieliterowe albo 1-2 litery przy interpunkcji
    re.compile(r"^[\s|=_~^`'\"\\/+*<>.,;:!?°«»–—\-]{1,6}$"),
    re.compile(r"^[\s,.;:|=]{0,3}[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{1,2}[\s,.;:|=]{0,3}$"),
]
SMIECI_ZNAKI = str.maketrans("", "", "﻿\x0c\x00")

sys.path.insert(0, "/danaco/projekty/danaco-lex/.narzedzia/ocr/bin")
from ocr_akt import napraw as napraw_oznaczenia

def czysc(tekst):
    """Zwraca (tekst_oczyszczony, ile_wierszy_usunieto)."""
    usuniete = 0
    wynik = []
    for w in tekst.translate(SMIECI_ZNAKI).split("\n"):
        if w.strip() and any(wz.match(w) for wz in PAGINA):
            usuniete += 1
            continue
        wynik.append(w.rstrip())
    t = "\n".join(wynik)
    t = napraw_oznaczenia(t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return (t + "\n" if t else ""), usuniete


def ocen(przed, po):
    """(czy_przyjac, udzial_utraty)."""
    if not przed:
        return False, 0.0
    utrata = 1 - len(po) / len(przed)
    return utrata <= PROG_UTRATY, round(utrata, 4)


if __name__ == "__main__":
    t = open(sys.argv[1], encoding="utf-8").read()
    po, n = czysc(t)
    ok, u = ocen(t, po)
    sys.stderr.write(f"usuniete wiersze={n} utrata={u} przyjeto={ok}\n")
    sys.stdout.write(po if ok else t)
