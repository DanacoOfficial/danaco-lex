#!/usr/bin/env python3
"""Zestawienie aktow, ktorym OCR sie nie udal - do recznego przegladu.

Zrodlo: kontrola/ocr-wynik.jsonl. Wynik: kontrola/ocr-do-przegladu.tsv
oraz podsumowanie powodow na stdout.
"""
import collections, json, os

KORZEN = "/danaco/projekty/danaco-lex"
REJESTR = f"{KORZEN}/kontrola/ocr-wynik.jsonl"
WYNIK = f"{KORZEN}/kontrola/ocr-do-przegladu.tsv"


def rodzaj(powod):
    p = powod.lower()
    if "brak skanu" in p:
        return "brak skanu na dysku"
    if "za malo tresci" in p:
        return "skan pusty albo prawie pusty"
    if "brak polskich znakow" in p or "za malo liter" in p:
        return "belkot - sprawdzian jakosci"
    if "juz istnieje" in p or "w miedzyczasie" in p:
        return "tekst z innego biegu, nie ruszano"
    return "blad przetwarzania skanu"


def main():
    licz = collections.Counter()
    with open(WYNIK, "w", encoding="utf-8") as w:
        w.write("eli\takt_id\trodzaj\tpowod\tskan\n")
        for wiersz in open(REJESTR, encoding="utf-8"):
            r = json.loads(wiersz)
            if r.get("przyjeto"):
                continue
            g = rodzaj(r.get("powod", ""))
            licz[g] += 1
            w.write(f"{r.get('eli','')}\t{r['id']}\t{g}\t{r.get('powod','')[:200]}\t{r.get('pdf','')}\n")
    for k, v in licz.most_common():
        print(f"{v}\t{k}")
    print(f"razem\t{sum(licz.values())}\t-> {WYNIK}")


if __name__ == "__main__":
    main()
