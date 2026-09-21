#!/usr/bin/env python3
"""Kody pol Worda wklejone w tresc dokumentu jako zwykly tekst.

Czesc orzeczen ma w zrodle doslowny napis `HYPERLINK "http://..."` wstawiony
w srodek zdania — nie jest to znacznik RTF, tylko tekst dokumentu, wiec zaden
czytnik go nie zdejmie (LibreOffice oddaje go tak samo). Efekt: `art. 11
ustHYPERLINK "http://isap..."` zamiast `art. 11 ust`.

Zdejmujemy sam kod pola razem z adresem; tekst po obu stronach skleja sie
z powrotem. Przy okazji `[pic]` — zastepnik po obrazku — i `PAGEREF`, `TOC`,
`INCLUDEPICTURE`, ktore trafiaja tam ta sama droga.

    python3 baza/czyszczenie/artefakty_w_tresci.py --na-sucho
    python3 baza/czyszczenie/artefakty_w_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
import re

ZRODLA = "/danaco/projekty/danaco-lex/zrodla"

# Cudzyslow w tych dokumentach bywa prosty ("), drukarski („ ") albo ostrokatny
# (« »). Pierwsza wersja wzorca znala tylko prosty i zostawiala pliki, w ktorych
# Word wstawil cudzyslow typograficzny. ZNAKI to sama tresc klasy znakow — nie
# wolno jej owijac w nawiasy kwadratowe dwa razy, bo klasa w klasie sie nie sklada.
ZNAKI = '"\u201e\u201d\u201c\u00ab\u00bb'
C = f"[{ZNAKI}]"
NIE_C = f"[^{ZNAKI}]"

WZORCE = [
    # Pole hiperlacza bywa zapisane na piec sposobow: ze spacja i bez niej
    # (`sygn.aktHYPERLINK"http://...`), bez cudzyslowu otwierajacego
    # (`HYPERLINKmailto:gmina@op.pl"`), bez cudzyslowow w ogole
    # (`HYPERLINK http://www.`) i z przecinkiem przed adresem
    # (`HYPERLINK, "https://..."`). Dlatego po slowie wymagamy **schematu
    # adresu** (`http://`, `https://`, `mailto:`), a nie cudzyslowu — inaczej
    # wzorzec zjadlby angielskie slowo `HYPERLINKS` z tytulu artykulu
    # o hiperlaczach (`HYPERLINKS TO SUCH WORKS`), ktore jest prawidlowa trescia.
    re.compile(rf'\s*HYPERLINK\s*,?\s*{C}?\s*(?:https?://|mailto:)[^\s{ZNAKI}]*{C}?'
               rf'(?:\s*\\l\s*{C}{NIE_C}*{C})?\s*'),
    re.compile(rf'\s*INCLUDEPICTURE\s+{C}{NIE_C}*{C}[^\n]*'),
    re.compile(r'\s*PAGEREF\s+\S+(?:\s+\\\S+)*'),
    re.compile(rf'\s*TOC\s+\\o\s+{C}{NIE_C}*{C}[^\n]*'),
    re.compile(r"\[pic\]"),
]
ZNACZNIKI = ("HYPERLINK", "INCLUDEPICTURE", "PAGEREF", "TOC \\o", "[pic]")


def oczysc(tekst: str) -> str:
    for wz in WZORCE:
        tekst = wz.sub(" ", tekst)
    return re.sub(r"[ \t]{2,}", " ", tekst)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    zajete, zmienione, przejrzane = 0, 0, 0
    for korzen, _, pliki in os.walk(ZRODLA):
        for n in pliki:
            if not n.endswith(".txt"):
                continue
            s = os.path.join(korzen, n)
            przejrzane += 1
            try:
                with open(s, encoding="utf-8", errors="replace") as f:
                    tresc = f.read()
            except OSError:
                continue
            if not any(z in tresc for z in ZNACZNIKI):
                continue
            zajete += 1
            czysta = oczysc(tresc)
            if czysta != tresc and w.wykonaj:
                with open(s, "w", encoding="utf-8") as f:
                    f.write(czysta)
                zmienione += 1
            if zajete <= 3 and w.na_sucho:
                print("  przyklad:", s, flush=True)
            if przejrzane % 500000 == 0:
                print(f"  przejrzane {przejrzane}, z artefaktami {zajete}", flush=True)
    print(f"KONIEC przejrzane {przejrzane}, z artefaktami {zajete}, poprawione {zmienione}", flush=True)


if __name__ == "__main__":
    main()
