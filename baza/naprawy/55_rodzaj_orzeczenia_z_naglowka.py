#!/usr/bin/env python3
"""Rodzaj orzeczenia odczytany z naglowka tresci.

36 088 orzeczen nie ma rodzaju, choc dokument oglasza go w pierwszym wierszu
wielkimi literami: WYROK, POSTANOWIENIE, UCHWAŁA, ZARZĄDZENIE. Bez rodzaju
orzeczenia nie da sie odfiltrowac ani opisac w wyniku wyszukiwania.

Czytamy **pierwsze 600 znakow** i bierzemy pierwsze slowo-rodzaj, ktore tam
pada. Kolejnosc sprawdzania ma znaczenie: postanowienie o odrzuceniu skargi
na wyrok zawiera oba slowa, ale wlasnym rodzajem jest to, ktore stoi w naglowku
— dlatego rozstrzyga **polozenie w tekscie**, nie kolejnosc w regule.

Zapis addytywny, rejestr cofniecia `naprawy.rodzaj_orzeczenia_20260917`.

    python3 baza/naprawy/55_rodzaj_orzeczenia_z_naglowka.py --na-sucho
    python3 baza/naprawy/55_rodzaj_orzeczenia_z_naglowka.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
import re

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "rodzaj-orzeczenia-2026-09-17"
RODZAJE = [("postanowienie", re.compile(r"POSTANOWIENIE", re.IGNORECASE)),
           ("wyrok", re.compile(r"WYROK", re.IGNORECASE)),
           ("uchwała", re.compile(r"UCHWA[ŁL]A", re.IGNORECASE)),
           ("zarządzenie", re.compile(r"ZARZ[ĄA]DZENIE", re.IGNORECASE))]


def rodzaj_z_tresci(tresc: str) -> str | None:
    glowa = (tresc or "")[:600]
    trafienia = [(m.start(), nazwa) for nazwa, wz in RODZAJE
                 if (m := wz.search(glowa))]
    return min(trafienia)[1] if trafienia else None


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        db.execute("SET statement_timeout = '900s'")
        wiersze = db.execute(
            "SELECT nr, left(tresc, 600) FROM orzecznictwo.orzeczenie "
            "WHERE rodzaj IS NULL AND coalesce(znakow_tresci, 0) > 0").fetchall()
        dobre = [(nr, r) for nr, t in wiersze if (r := rodzaj_z_tresci(t))]
        print(f"bez rodzaju z trescia: {len(wiersze)}   odczytane: {len(dobre)}")
        if not w.wykonaj or not dobre:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.rodzaj_orzeczenia_20260917
                      (nr bigint PRIMARY KEY, rodzaj_po text, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.rodzaj_orzeczenia_20260917 "
                            "VALUES (%s,%s,%s) ON CONFLICT (nr) DO NOTHING",
                            [(nr, r, BIEG) for nr, r in dobre])
            # Kolejnosc parametrow musi odpowiadac kolejnosci w zapytaniu:
            # `dobre` trzyma (nr, rodzaj), a UPDATE potrzebuje (rodzaj, nr).
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET rodzaj = %s "
                            "WHERE nr = %s AND rodzaj IS NULL",
                            [(r, nr) for nr, r in dobre])
        db.commit()
        print(f"wpisano: {len(dobre)}")


if __name__ == "__main__":
    main()
