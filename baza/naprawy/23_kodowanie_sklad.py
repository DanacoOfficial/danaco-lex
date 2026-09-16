#!/usr/bin/env python3
"""Naprawa wadliwego kodowania w plikach skladu tekstowego.

Bieg 22 poprawil kolumne akty.akt_tekst.tekst, ale u czesci aktow kolumna
zrodlo_plik wskazuje sciezke sprzed przemianowania galezi (DU zamiast DzU),
wiec plik nie zostal odnaleziony i sklad rozjechalby sie z baza.

Ten bieg idzie od strony plikow: bierze wykaz plikow skladu zawierajacych wadliwe
glify i poprawia je tym samym przeksztalceniem. Plik, w ktorym naprawa obnizalaby
udzial rozpoznanych slow polskich, zostaje nietkniety.

Poprzednie brzmienie kazdego zmienionego pliku odklada sie w katalogu cofniecia.
"""
import os
import pickle
import re
import shutil
import sys
import time

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
sys.path.insert(0, f"{KORZEN}/pozyskiwanie/eli-sejm/narzedzia-tekstu")
import naprawa_kodowania as nk

BIEG = os.environ.get("BIEG", "kodowanie-sklad-20260916")
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
RAPORT = f"{KORZEN}/kontrola/kodowanie-watpliwe.tsv"
PROG_SPADKU = 0.02

SLOWA = re.compile(r"[a-ząćęłńóśźż]{3,}")
SLOWNIK = pickle.load(open(f"{KORZEN}/pozyskiwanie/eli-sejm/narzedzia-tekstu/slownik.pkl", "rb"))


def udzial_polskich(t):
    tok = SLOWA.findall(t.lower())
    return sum(1 for w in tok if w in SLOWNIK) / len(tok) if tok else 0.0


def main():
    sucho = "--sucho" in sys.argv
    wykaz = [w.strip() for w in open(sys.argv[1], encoding="utf-8") if w.strip()]
    L = {"naprawiono": 0, "watpliwe": 0, "bez-zmian": 0, "brak-pliku": 0}
    os.makedirs(COFNIECIE, exist_ok=True)
    raport = open(RAPORT, "a", buffering=1)
    start = time.time()

    for i, wzgledna in enumerate(wykaz, 1):
        plik = f"{SKLAD}/{wzgledna}"
        if not os.path.exists(plik):
            L["brak-pliku"] += 1
            continue
        with open(plik, encoding="utf-8", errors="replace") as f:
            tekst = f.read()
        nowy = nk.napraw(tekst)
        if nowy == tekst:
            L["bez-zmian"] += 1
            continue
        if udzial_polskich(tekst) - udzial_polskich(nowy) > PROG_SPADKU:
            L["watpliwe"] += 1
            raport.write(f"{wzgledna}\twatpliwy-spadek-udzialu-plik\t-\t{BIEG}\n")
            continue
        if not sucho:
            shutil.copy2(plik, f"{COFNIECIE}/{os.path.basename(plik)}")
            with open(plik, "w", encoding="utf-8") as f:
                f.write(nowy)
        L["naprawiono"] += 1
        if i % 2000 == 0:
            print(int(time.time() - start), "s", i, L, flush=True)
    print("KONIEC", L)


if __name__ == "__main__":
    main()
