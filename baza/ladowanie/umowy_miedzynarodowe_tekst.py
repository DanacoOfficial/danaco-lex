#!/usr/bin/env python3
"""Wczytuje do akty.akt_tekst tresc aktow prawa miedzynarodowego lezaca juz w skladzie.

Akty typow "Umowa miedzynarodowa", "Oswiadczenie rzadowe", "Konwencja", "Protokol",
"Uklad" i "Porozumienie" maja w akty.akt metryke, a znaczna ich czesc ma tez plik
w skladzie tekstowym - brakuje wylacznie wiersza w akty.akt_tekst.

Bieg jest wylacznie addytywny: wstawia wiersze dla aktow, ktore zadnego nie maja,
i niczego nie kasuje ani nie nadpisuje. Akt, ktory wiersz juz ma, zostaje nietkniety.
"""
import os
import sys
import time

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
SKROT = {"DU": "DzU", "MP": "MP"}
TYPY = ("Umowa międzynarodowa", "Oświadczenie rządowe", "Konwencja",
        "Protokół", "Układ", "Porozumienie", "Traktat", "Statut", "Umowa",
        "Deklaracja")
PACZKA = 100
MIN_ZNAKOW = 200


def main():
    sucho = "--sucho" in sys.argv
    L = {"wstawiono": 0, "brak-pliku": 0, "za-krotki": 0}
    with psycopg.connect(dbname="lex", user=os.environ.get("PGUSER", "lex_budowa")) as pol:
        with pol.cursor() as k:
            k.execute("""
                SELECT a.id, a.publikator, a.rok, a.pozycja, a.czy_nowelizowany
                FROM akty.akt a
                LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id
                WHERE a.typ = ANY(%s) AND t.akt_id IS NULL
                ORDER BY a.id
            """, (list(TYPY),))
            akty = k.fetchall()
        print("aktow bez wiersza w akty.akt_tekst:", len(akty), flush=True)

        partia = []
        for akt_id, pub, rok, poz, nowelizowany in akty:
            s = SKROT[pub]
            wzgledna = f"zrodla/00-tekst-jednolity/{s}/{rok}/{s}_{rok}_{poz}.txt"
            pelna = f"{KORZEN}/{wzgledna}"
            if not os.path.exists(pelna):
                L["brak-pliku"] += 1
                continue
            tekst = open(pelna, encoding="utf-8", errors="replace").read().strip()
            if len(tekst) < MIN_ZNAKOW:
                L["za-krotki"] += 1
                continue
            biezacy = not nowelizowany
            powod = ("tekst postaci O; rejestr nie wykazuje nowelizacji aktu" if biezacy
                     else "tekst postaci O; rejestr wykazuje nowelizacje aktu")
            sposob = ('ocr tesseract ze skanu API ELI' if os.environ.get('OCR') else
                      'pdftotext z postaci PDF API ELI')
            partia.append((akt_id, "tekst ogloszony", tekst, wzgledna, biezacy, powod, sposob))
            if len(partia) >= PACZKA and not sucho:
                wstaw(pol, partia, L)
                partia = []
        if partia and not sucho:
            wstaw(pol, partia, L)
    print("KONIEC", L)


def wstaw(pol, partia, L):
    """Na bazie pracuja rownolegle inne biegi, wiec zakleszczenie jest spodziewane
    i paczke powtarza sie, zamiast przerywac caly bieg."""
    for proba in range(6):
        try:
            _wstaw(pol, partia)
            break
        except psycopg.errors.DeadlockDetected:
            pol.rollback()
            time.sleep(2 * (proba + 1))
    else:
        L["zakleszczenie"] = L.get("zakleszczenie", 0) + len(partia)
        return
    L["wstawiono"] += len(partia)
    print(time.strftime("%T"), "wstawiono narastajaco:", L["wstawiono"], flush=True)


def _wstaw(pol, partia):
    with pol.cursor() as k:
        k.executemany("""
            INSERT INTO akty.akt_tekst
                (akt_id, postac, tekst, zrodlo_plik, odpowiada_stanowi_biezacemu,
                 powod_oceny, sposob_wydobycia)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (akt_id) DO NOTHING
        """, partia)
    pol.commit()


if __name__ == "__main__":
    main()
