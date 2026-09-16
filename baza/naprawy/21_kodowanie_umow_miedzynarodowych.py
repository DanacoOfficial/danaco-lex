#!/usr/bin/env python3
"""Naprawa kodowania polskich znakow w tekstach aktow prawa miedzynarodowego.

Czesc PDF-ow Dziennika Ustaw niesie czcionke o wlasnym ukladzie glifow, wiec tekst
wyciagniety z nich ma polskie litery podmienione na znaki obce ("podró˝nych"
zamiast "podróżnych"). Wada siedzi zarowno w pliku skladu, jak i w akty.akt_tekst.

Bieg poprawia oba miejsca dla aktow prawa miedzynarodowego. Poprzednie brzmienie
pliku odklada sie w katalogu cofniecia, wiec zmiane da sie wycofac.
"""
import os
import shutil
import sys
import time

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
sys.path.insert(0, f"{KORZEN}/pozyskiwanie/eli-sejm/narzedzia-tekstu")
import naprawa_kodowania as nk

COFNIECIE = f"{KORZEN}/baza/robocze/cofniecie-kodowania-20260916"
TYPY = ("Umowa międzynarodowa", "Oświadczenie rządowe", "Konwencja",
        "Protokół", "Układ", "Porozumienie")


def main():
    sucho = "--sucho" in sys.argv
    L = {"naprawiono": 0, "plik-naprawiony": 0, "plik-nieznaleziony": 0, "bez-zmian": 0}
    os.makedirs(COFNIECIE, exist_ok=True)
    with psycopg.connect(dbname="lex", user=os.environ.get("PGUSER", "lex_budowa")) as pol:
        with pol.cursor() as k:
            k.execute("""
                SELECT t.akt_id, t.tekst, t.zrodlo_plik
                FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
                WHERE a.typ = ANY(%s)
                  AND (length(t.tekst) - length(replace(t.tekst, '∏', ''))) > length(t.tekst) * 0.001
            """, (list(TYPY),))
            wiersze = k.fetchall()
        print("aktow z wadliwym kodowaniem:", len(wiersze), flush=True)

        for akt_id, tekst, zrodlo in wiersze:
            nowy = nk.napraw(tekst)
            if nowy == tekst:
                L["bez-zmian"] += 1
                continue
            if not sucho:
                plik = f"{KORZEN}/{zrodlo}"
                if os.path.exists(plik):
                    shutil.copy2(plik, f"{COFNIECIE}/{os.path.basename(plik)}")
                    with open(plik, "w", encoding="utf-8") as f:
                        f.write(nk.napraw(open(plik, encoding="utf-8", errors="replace").read()))
                    L["plik-naprawiony"] += 1
                else:
                    L["plik-nieznaleziony"] += 1
                with pol.cursor() as k:
                    k.execute("UPDATE akty.akt_tekst SET tekst=%s WHERE akt_id=%s", (nowy, akt_id))
            L["naprawiono"] += 1
            if L["naprawiono"] % 100 == 0:
                pol.commit()
                print(time.strftime("%T"), L, flush=True)
        if not sucho:
            pol.commit()
    print("KONIEC", L)


if __name__ == "__main__":
    main()
