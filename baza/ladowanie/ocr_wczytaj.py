#!/usr/bin/env python3
"""Wczytanie tekstow OCR do akty.akt_tekst na podstawie rejestru biegu.

Wejscie: kontrola/ocr-wynik.jsonl (wiersze przyjete maja sciezke pliku w skladzie).
Zapis wylacznie addytywny: ON CONFLICT DO NOTHING, cudzego tekstu nie nadpisuje.
Aktom, ktorym sie udalo, czysci brak_tekstu_powod.
Rejestr cofniecia: kontrola/ocr-cofniecie-<bieg>.tsv - lista akt_id dopisanych w tym biegu.
"""
import json, os, sys, time
import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
REJESTR = os.environ.get("REJESTR", f"{KORZEN}/kontrola/ocr-wynik.jsonl")
POSTAC = "tekst ogloszony"
SPOSOB = "ocr tesseract 5 ze skanu API ELI"


def main():
    bieg = os.environ.get("BIEG_ID", time.strftime("%Y%m%d-%H%M%S"))
    cofniecie = f"{KORZEN}/kontrola/ocr-cofniecie-{bieg}.tsv"
    wczytane = dodane = pominiete = 0
    with psycopg.connect("dbname=lex") as pol, open(cofniecie, "a", encoding="utf-8") as cof:
        with pol.cursor() as kur:
            for wiersz in open(REJESTR, encoding="utf-8"):
                w = json.loads(wiersz)
                if not w.get("przyjeto") or not w.get("sciezka"):
                    continue
                if not os.path.exists(w["sciezka"]):
                    continue
                tekst = open(w["sciezka"], encoding="utf-8").read()
                wczytane += 1
                kur.execute(
                    """insert into akty.akt_tekst
                       (akt_id, postac, tekst, zrodlo_plik, odpowiada_stanowi_biezacemu,
                        powod_oceny, sposob_wydobycia)
                       values (%s, %s, %s, %s, false, 'tekst ogloszony ze skanu', %s)
                       on conflict (akt_id) do nothing""",
                    (w["id"], POSTAC, tekst, w["sciezka"], SPOSOB))
                if kur.rowcount:
                    dodane += 1
                    cof.write(f"{w['id']}\t{w['sciezka']}\n")
                    kur.execute(
                        "update akty.akt set brak_tekstu_powod = null where id = %s", (w["id"],))
                else:
                    pominiete += 1
            pol.commit()
    print(f"rejestr={REJESTR} przyjetych={wczytane} dodano={dodane} "
          f"pominieto_bo_juz_byl={pominiete} cofniecie={cofniecie}")


if __name__ == "__main__":
    main()
