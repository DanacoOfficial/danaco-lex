#!/usr/bin/env python3
"""Czyszczenie smieci drukarskich we wszystkich tekstach OCR - w bazie i w skladzie.

Dla kazdego akty.akt_tekst o sposobie wydobycia zaczynajacym sie od "ocr":
usuwa zywa pagine, stopki i strzepy skanu (baza/czyszczenie/czysc_teksty_ocr.py),
naprawia oznaczenia jednostek redakcyjnych, po czym zapisuje wynik do kolumny tekst
oraz do pliku w skladzie wskazanego przez zrodlo_plik.

Bezpiecznik: tekst tracacy wiecej niz 25% objetosci zostaje nietkniety i trafia
do kontrola/ocr-czyszczenie-przeglad.tsv.
Rejestr cofniecia: kontrola/ocr-czyszczenie-cofniecie-<bieg>.tsv - dlugosc przed i po.
"""
import os, sys, time
sys.path.insert(0, "/danaco/projekty/danaco-lex/baza/czyszczenie")
from czysc_teksty_ocr import czysc, ocen
import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
PRZEGLAD = f"{KORZEN}/kontrola/ocr-czyszczenie-przeglad.tsv"
PACZKA = 500


def main():
    bieg = os.environ.get("BIEG_ID", time.strftime("%Y%m%d-%H%M%S"))
    cofn = f"{KORZEN}/kontrola/ocr-czyszczenie-cofniecie-{bieg}.tsv"
    licz = {"obejrzano": 0, "oczyszczono": 0, "bez_zmian": 0, "do_przegladu": 0,
            "plikow": 0, "znakow_usunietych": 0}
    with psycopg.connect("dbname=lex") as pol, \
         open(cofn, "a", encoding="utf-8") as cof, \
         open(PRZEGLAD, "a", encoding="utf-8") as prz:
        # Wykaz identyfikatorow pobierany z gory: kursor serwerowy nie przezylby
        # zatwierdzania paczek w trakcie petli.
        with pol.cursor() as spis:
            spis.execute("select akt_id from akty.akt_tekst "
                         "where sposob_wydobycia like 'ocr%%' order by akt_id")
            identyfikatory = [w[0] for w in spis.fetchall()]
        zapis = pol.cursor()

        def porcje():
            for i in range(0, len(identyfikatory), PACZKA):
                with pol.cursor() as k:
                    k.execute("select akt_id, tekst, zrodlo_plik from akty.akt_tekst "
                              "where akt_id = any(%s) order by akt_id",
                              (identyfikatory[i:i + PACZKA],))
                    yield from k.fetchall()

        for akt_id, tekst, plik in porcje():
            licz["obejrzano"] += 1
            po, _ = czysc(tekst)
            ok, utrata = ocen(tekst, po)
            if not ok:
                licz["do_przegladu"] += 1
                prz.write(f"{akt_id}\t{plik}\tutrata={utrata}\t{len(tekst)}\n")
                continue
            if po == tekst:
                licz["bez_zmian"] += 1
                continue
            zapis.execute("update akty.akt_tekst set tekst = %s where akt_id = %s",
                          (po, akt_id))
            cof.write(f"{akt_id}\t{len(tekst)}\t{len(po)}\t{plik}\n")
            licz["oczyszczono"] += 1
            licz["znakow_usunietych"] += len(tekst) - len(po)
            if plik and os.path.exists(plik) and plik.endswith(".txt"):
                try:
                    with open(plik, "w", encoding="utf-8") as f:
                        f.write(po)
                    licz["plikow"] += 1
                except OSError as e:
                    prz.write(f"{akt_id}\t{plik}\tzapis-pliku: {e}\t{len(tekst)}\n")
            if licz["obejrzano"] % 2000 == 0:
                pol.commit()
                print(time.strftime("%F %T"), licz, flush=True)
        pol.commit()
    print("KONIEC", licz, "cofniecie:", cofn, flush=True)


if __name__ == "__main__":
    main()
