#!/usr/bin/env python3
"""Przypisanie galezi prawa orzeczeniom na podstawie kodu repertorium.

Kod repertorium nadaje sad przy wpisie sprawy do repertorium, wiec jest
wskazaniem urzedowym, a nie nasza interpretacja tresci. Pomiar wstepny pokazal,
ze kod odczytuje sie z sygnatury dla 98 procent orzeczen.

Rozstrzyganie wieloznacznosci: kody K, P, U i C znacza co innego w Trybunale
Konstytucyjnym niz w sadzie powszechnym. Dlatego organ ma pierwszenstwo przed
kodem tam, gdzie kod jest wieloznaczny.

Wynik: zrodla/03-orzecznictwo/pomocnicze/galezie-orzeczen.jsonl.zst — po wierszu na orzeczenie.
Pozycja bez rozstrzygniecia dostaje galaz null i powod, nigdy cichej pustki.
"""
import collections
import json
import os
import re
import sqlite3
import subprocess
import sys

BAZA = "/danaco/projekty/danaco-lex/stara-baza/baza-lex-migawka-20260914/lex.db"
MAPA = "/danaco/projekty/danaco-lex/katalogowanie/kody-repertorium-galezie.json"
CEL = "/danaco/projekty/danaco-lex/zrodla/wyciag"

RZYM = r"(?:[IVXLC]{1,6})"
RE_KOD = re.compile(
    rf"^\s*(?:{RZYM}\s+)?([A-Za-zĆŁŃÓŚŹŻćłńóśźż]{{1,6}}(?:/[A-Za-zĆŁŃÓŚŹŻćłńóśźż]{{1,5}})?)\s*\d")
RE_TSUE = re.compile(r"^\s*([CTF])-\d+")

# Organ rozstrzyga tam, gdzie kod jest wieloznaczny.
ORGAN_GALAZ = {
    "TK": "konstytucyjne",
    "TSUE": "miedzynarodowe-europejskie",
    "KIO": "gospodarcze",
    "NSA": None,   # kod rozstrzyga: OSK ogolne, FSK finansowe, GSK gospodarcze
    "WSA": "administracyjne",
    "interpretacja": "poza-orzecznictwem",
}


def wczytaj_mape():
    d = json.load(open(MAPA, encoding="utf-8"))
    kod_do_galezi, przedrostki = {}, []
    for galaz, opis in d["galezie"].items():
        for k in opis.get("kody", []):
            kod_do_galezi.setdefault(k, galaz)
        for p in opis.get("przedrostki", []):
            przedrostki.append((p, galaz))
    for nazwa, opis in d.get("poza-orzecznictwem", {}).items():
        for p in opis.get("przedrostki", []):
            przedrostki.append((p, "poza-orzecznictwem:" + nazwa))
        for k in opis.get("kody", []):
            kod_do_galezi.setdefault(k, "poza-orzecznictwem:" + nazwa)
    przedrostki.sort(key=lambda x: -len(x[0]))
    return kod_do_galezi, przedrostki


def main():
    kod_do_galezi, przedrostki = wczytaj_mape()
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    c.execute("PRAGMA mmap_size=4294967296")

    wyjscie = os.path.join(CEL, "galezie-orzeczen.jsonl")
    licz = collections.Counter()
    powody = collections.Counter()
    n = 0
    with open(wyjscie, "w", encoding="utf-8") as f:
        for oid, syg, typ in c.execute(
                "SELECT id, sygnatura, sad_typ FROM orzeczenia INDEXED BY idx_orz_sygn"):
            n += 1
            syg = (syg or "").strip()
            galaz = zrodlo = kod = None

            if typ in ORGAN_GALAZ and ORGAN_GALAZ[typ]:
                galaz, zrodlo = ORGAN_GALAZ[typ], "organ"

            if galaz is None and syg:
                m = RE_TSUE.match(syg)
                if m:
                    galaz, zrodlo, kod = "miedzynarodowe-europejskie", "sygnatura-tsue", m.group(1)
                else:
                    for p, g in przedrostki:
                        if syg.startswith(p) or f" {p}" in syg[:12]:
                            galaz, zrodlo, kod = g, "przedrostek", p
                            break
            if galaz is None and syg:
                m = RE_KOD.match(syg)
                if m:
                    kod = m.group(1)
                    rdzen = kod.split("/")[0]
                    g = kod_do_galezi.get(kod) or kod_do_galezi.get(rdzen)
                    if g:
                        galaz, zrodlo = g, "kod-repertorium"

            if galaz is None:
                powody["kod nierozpoznany" if syg else "brak sygnatury"] += 1

            licz[galaz or "_nieprzypisane"] += 1
            f.write(json.dumps({"id": oid, "sygnatura": syg, "organ": typ,
                                "kod": kod, "galaz": galaz, "zrodlo_przypisania": zrodlo},
                               ensure_ascii=False) + "\n")
            if n % 500_000 == 0:
                print(f"  ... {n:,}".replace(",", " ")); sys.stdout.flush()

    subprocess.run(["zstd", "-3", "-q", "--rm", "-T4", wyjscie], check=True)

    przypisane = n - licz["_nieprzypisane"]
    print(f"\norzeczen: {n:,}".replace(",", " "))
    print(f"przypisanych: {przypisane:,} ({przypisane*100//n} %)".replace(",", " "))
    print(f"nieprzypisanych: {licz['_nieprzypisane']:,}".replace(",", " "))
    print("\nwedlug galezi:")
    for g, v in licz.most_common():
        print(f"  {g:34s} {v:>10,}".replace(",", " "))
    if powody:
        print("\npowody braku przypisania:")
        for p, v in powody.most_common():
            print(f"  {p:34s} {v:>10,}".replace(",", " "))
    json.dump({"orzeczen": n, "przypisanych": przypisane,
               "wedlug_galezi": dict(licz), "powody_braku": dict(powody)},
              open(os.path.join(CEL, "METRYKA-galezie-orzeczen.json"), "w"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
