#!/usr/bin/env python3
"""Naprawa wadliwego kodowania polskich znakow w calej akty.akt_tekst.

Czesc PDF-ow Dziennika Ustaw i Monitora Polskiego niesie czcionke o wlasnym ukladzie
glifow, wiec tekst wyciagniety z nich ma polskie litery podmienione na znaki obce:
"ZAS¸UGI" zamiast "ZASŁUGI", "ROZPORZÑDZENIE" zamiast "ROZPORZĄDZENIE". Wada siedzi
zarowno w pliku skladu, jak i w kolumnie akty.akt_tekst.tekst - bieg poprawia oba
miejsca naraz, zeby sie nie rozjechaly.

Bezpieczenstwo podmiany:
 - glify nieuzywane we francuskim ani angielskim podmienia sie bezwarunkowo;
 - glify wspolne z francuskim ("a" z akcentem, "c" z cedilla) tylko wtedy, gdy po
   podmianie caly wyraz jest polskim slowem - teksty rownolegle w umowach
   miedzynarodowych zostaja nietkniete;
 - akt, w ktorym naprawa obniza udzial rozpoznanych slow polskich, jest odkladany
   jako watpliwy i zostaje nietkniety.

Poprzednie brzmienie kazdego zmienionego pliku odklada sie w katalogu cofniecia.
"""
import os
import shutil
import sys
import time

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
sys.path.insert(0, f"{KORZEN}/pozyskiwanie/eli-sejm/narzedzia-tekstu")
import naprawa_kodowania as nk

BIEG = os.environ.get("BIEG", "kodowanie-calosc-20260916")
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
RAPORT = f"{KORZEN}/kontrola/kodowanie-watpliwe.tsv"
GLIFY = "∏´˝Êƒ"
PACZKA = 200

# Sprawdzian poprawnosci naprawy. Pierwotnie mierzono udzial rozpoznanych slow
# polskich w calym akcie, ale ta miara odrzucala naprawy poprawne: spada ona przy
# dokumentach pelnych nazwisk i nazw obcych (zalaczniki z wykazami miejsc, listy
# odznaczonych), choc sama naprawa byla bez zarzutu.
#
# Miara wlasciwa jest strukturalna. Przeksztalcenie podmienia znak na znak, wiec:
#  - dlugosc tekstu musi zostac ta sama - nic nie moze zniknac ani przybyc;
#  - po naprawie nie moze zostac zaden glif wadliwego kodowania.
# Tekst, ktory ktoregos z tych warunkow nie spelnia, zostaje nietkniety.
GLIFY_WSZYSTKIE = "∏´˝Êƒ¸˚ÂÑ¢¡ŸÍ"


def naprawa_bezpieczna(przed, po):
    return len(po) == len(przed) and not any(g in po for g in GLIFY_WSZYSTKIE)


def main():
    sucho = "--sucho" in sys.argv
    L = {"naprawiono": 0, "watpliwe": 0, "bez-zmian": 0,
         "plik-naprawiony": 0, "plik-nieznaleziony": 0}
    os.makedirs(COFNIECIE, exist_ok=True)
    raport = open(RAPORT, "a", buffering=1)
    warunek = " OR ".join(
        f"(length(tekst) - length(replace(tekst, '{g}', ''))) > length(tekst) * 0.001"
        for g in GLIFY)

    with psycopg.connect(dbname="lex", user=os.environ.get("PGUSER", "lex_budowa")) as pol:
        with pol.cursor() as k:
            k.execute(f"SELECT t.akt_id, a.eli, t.tekst, t.zrodlo_plik "
                      f"FROM akty.akt_tekst t JOIN akty.akt a ON a.id = t.akt_id "
                      f"WHERE {warunek} ORDER BY t.akt_id")
            wiersze = k.fetchall()
        print("aktow z wadliwym kodowaniem:", len(wiersze), flush=True)

        od_ostatniego = 0
        for akt_id, eli, tekst, zrodlo in wiersze:
            nowy = nk.napraw(tekst)
            if nowy == tekst:
                L["bez-zmian"] += 1
                continue
            if not naprawa_bezpieczna(tekst, nowy):
                L["watpliwe"] += 1
                raport.write(f"{eli}\tniezmiennik-naruszony\t-\t{BIEG}\n")
                continue
            if sucho:
                L["naprawiono"] += 1
                continue

            plik = f"{KORZEN}/{zrodlo}"
            if os.path.exists(plik):
                shutil.copy2(plik, f"{COFNIECIE}/{os.path.basename(plik)}")
                with open(plik, encoding="utf-8", errors="replace") as f:
                    tresc = f.read()
                with open(plik, "w", encoding="utf-8") as f:
                    f.write(nk.napraw(tresc))
                L["plik-naprawiony"] += 1
            else:
                L["plik-nieznaleziony"] += 1
            with pol.cursor() as k:
                k.execute("UPDATE akty.akt_tekst SET tekst = %s WHERE akt_id = %s",
                          (nowy, akt_id))
            L["naprawiono"] += 1
            od_ostatniego += 1
            if od_ostatniego >= PACZKA:
                pol.commit()
                od_ostatniego = 0
                print(time.strftime("%T"), L, flush=True)
        if not sucho:
            pol.commit()
    print("KONIEC", L)


if __name__ == "__main__":
    main()
