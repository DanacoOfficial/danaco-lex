#!/usr/bin/env python3
"""Przenosi wyciagniety tekst aktow prawa miedzynarodowego do skladu tekstowego.

Przed zapisem: naprawa kodowania polskich znakow (czesc PDF-ow ISAP niesie
czcionke o wlasnym ukladzie glifow) i ocena czytelnosci, bo tekst starych aktow
pochodzi z rozpoznania skanu i bywa nieczytelny.

Tekst ponizej progu czytelnosci nie trafia do skladu, tylko do KWARANTANNA.tsv.
Pliku istniejacego nie nadpisuje - w skladzie pracuja rownolegle inne biegi.
"""
import os
import pickle
import re
import sys
import time

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
ZRODLO = os.environ.get("ZRODLO", f"{KORZEN}/zrodla/01-akty-prawne/eli-umowy-miedzynarodowe-20260916")
NARZ = os.environ.get("NARZEDZIA", f"{KORZEN}/pozyskiwanie/eli-sejm/narzedzia-tekstu")
sys.path.insert(0, NARZ)
import naprawa_kodowania as nk

PROG_TRAFNOSC = 0.20
PROG_SLOW = 25
SKROT_SKLADU = {"DU": "DzU"}
W = re.compile(r"[a-ząćęłńóśźż]{3,}")
SLOWNIK = pickle.load(open(os.path.join(NARZ, "slownik.pkl"), "rb"))
L = {"do-skladu": 0, "juz-w-skladzie": 0, "kwarantanna": 0, "pusty": 0, "naprawione-kodowanie": 0}


def czytelnosc(t):
    tok = W.findall(t.lower())
    if not tok:
        return 0.0, 0
    traf = sum(1 for w in tok if w in SLOWNIK)
    return traf / len(tok), traf


def main():
    poch = open(f"{SKLAD}/POCHODZENIE.tsv", "a", buffering=1)
    kwar = open(f"{SKLAD}/KWARANTANNA.tsv", "a", buffering=1)
    znacznik = time.strftime("%FT%T")
    pliki = [os.path.join(k, n) for k, _, f in os.walk(ZRODLO) for n in f if n.endswith(".txt")]
    for p in sorted(pliki):
        wzg = os.path.relpath(p, ZRODLO)[:-4]          # <publikator>/<rok>/<pozycja>
        pub, rok, poz = wzg.split(os.sep)
        t = open(p, encoding="utf-8", errors="replace").read()
        if nk.dotkniety(t):
            t = nk.napraw(t)
            L["naprawione-kodowanie"] += 1
        t = t.strip()
        if not t:
            L["pusty"] += 1
            continue
        rate, traf = czytelnosc(t)
        if rate < PROG_TRAFNOSC or traf < PROG_SLOW:
            kwar.write(f"{p}\tnieczytelny-skan:trafnosc={rate:.3f},slow={traf}\t{len(t)}\n")
            L["kwarantanna"] += 1
            continue
        skrot = SKROT_SKLADU.get(pub, pub)
        kat = f"{SKLAD}/{skrot}/{rok}"
        os.makedirs(kat, exist_ok=True)
        cel = f"{kat}/{skrot}_{rok}_{poz}.txt"
        if os.path.exists(cel):                        # sprawdzenie tuz przed zapisem
            L["juz-w-skladzie"] += 1
            continue
        tmp = f"{cel}.czesciowy"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(t + "\n")
        try:
            os.link(tmp, cel)
        except FileExistsError:
            L["juz-w-skladzie"] += 1
            os.remove(tmp)
            continue
        os.remove(tmp)
        poch.write(f"{os.path.basename(cel)}\t{p}\tpdftotext trafnosc={rate:.3f}\t{znacznik}\n")
        L["do-skladu"] += 1
    print(L)


if __name__ == "__main__":
    main()
