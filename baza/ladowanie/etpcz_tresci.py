#!/usr/bin/env python3
"""Tresci wyrokow ETPCz z HUDOC do orzecznictwa.

Metadane 9 576 spraw przeciwko Polsce siedza w bazie od pierwszego biegu, ale
6 215 mialo tresc, a reszta stala pusta. Pobieracz `pozyskiwanie/hudoc` przywiozl
przeksztalcone dokumenty; tutaj wiazemy je z wierszami po numerze skargi
(`extractedappno` = nasza `sygnatura`).

Wiersz z trescia nie jest ruszany — dopisujemy wylacznie tam, gdzie jej nie ma.
Zapis addytywny z rejestrem cofniecia `naprawy.etpcz_tresc_przed_20260917`.

    python3 baza/ladowanie/etpcz_tresci.py --na-sucho
    python3 baza/ladowanie/etpcz_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KATALOG = "/danaco/projekty/danaco-lex/zrodla_biblioteka/orzeczenia/etpcz-hudoc"
BIEG = "etpcz-tresci-2026-09-17"


def z_dysku() -> dict[str, str]:
    """Numer skargi -> tresc. Przy kilku dokumentach na skarge bierzemy dluzszy."""
    wynik: dict[str, str] = {}
    with open(os.path.join(KATALOG, "metadane.jsonl"), encoding="utf-8") as f:
        for wiersz in f:
            c = json.loads(wiersz)
            numer = (c.get("extractedappno") or "").split(";")[0].strip()
            plik = os.path.join(KATALOG, "tekst", c["itemid"] + ".txt")
            if not numer or not os.path.exists(plik):
                continue
            tresc = open(plik, encoding="utf-8", errors="replace").read().strip()
            if len(tresc) > len(wynik.get(numer, "")):
                wynik[numer] = tresc
    return wynik


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    teksty = z_dysku()
    print(f"dokumentow na dysku: {len(teksty)}")
    with psycopg.connect(DSN, autocommit=False) as db:
        puste = {s: nr for s, nr in db.execute(
            "SELECT sygnatura, nr FROM orzecznictwo.orzeczenie "
            "WHERE organ = 'ETPCz' AND coalesce(znakow_tresci, 0) = 0")}
        do_wpisu = [(nr, teksty[s]) for s, nr in puste.items() if s in teksty]
        print(f"pustych wierszy ETPCz: {len(puste)}   do uzupelnienia: {len(do_wpisu)}")
        if not w.wykonaj or not do_wpisu:
            return
        db.execute(f"""CREATE TABLE IF NOT EXISTS naprawy.etpcz_tresc_przed_20260917
                       (nr bigint PRIMARY KEY, bieg text, znakow_przed integer)""")
        with db.cursor() as kur:
            kur.executemany(
                "INSERT INTO naprawy.etpcz_tresc_przed_20260917 VALUES (%s, %s, 0) "
                "ON CONFLICT (nr) DO NOTHING", [(nr, BIEG) for nr, _ in do_wpisu])
            kur.executemany(
                "UPDATE orzecznictwo.orzeczenie SET tresc = %s, "
                "znakow_tresci = length(%s) WHERE nr = %s",
                [(t, t, nr) for nr, t in do_wpisu])
        db.commit()
        print(f"wpisano: {len(do_wpisu)}")


if __name__ == "__main__":
    main()
