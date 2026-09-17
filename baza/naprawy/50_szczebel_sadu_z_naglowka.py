#!/usr/bin/env python3
"""Szczebel sadu odczytany z naglowka tresci orzeczenia.

Po biegu 49 (szczebel z repertorium sygnatury) w worku `powszechny` zostalo
161 758 orzeczen z repertoriami dwuznacznymi — `C`, `K`, `P`, `GC` prowadzi
i sad rejonowy, i okregowy. Sygnatura ich nie rozroznia, ale **naglowek tresci
tak**: komparycja zaczyna sie od nazwy sadu orzekajacego.

Zmierzone na 45 tys. orzeczen, ktorych szczebel znamy z repertorium (pierwsze
1500 znakow tresci, pierwszenstwo apelacyjny > okregowy > rejonowy):

    przewidziane SA — trafnosc 99,9 %
    przewidziane SO — trafnosc 98,4 %
    przewidziane SR — trafnosc 89,1 %

SR jest slabsze, bo w czesci orzeczen okregowych naglowek wymienia wylacznie
sad rejonowy, od ktorego wniesiono srodek. Mimo to wpisujemy wszystkie trzy:
worek `powszechny` nie niesie zadnej informacji, a 89 % to wiecej niz zero.
Rozstrzygniecie i regula ida do rejestru cofniecia, wiec kazdy wpis da sie
wycofac pojedynczo.

Zapis addytywny: `naprawy.organ_przed_20260917_naglowek`.

    python3 baza/naprawy/50_szczebel_sadu_z_naglowka.py --na-sucho
    python3 baza/naprawy/50_szczebel_sadu_z_naglowka.py --wykonaj
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "szczebel-z-naglowka-2026-09-17"

REGULA = """
  CASE WHEN position('sąd apelacyjn' in lower(left(tresc, 1500))) > 0 THEN 'SA'
       WHEN position('sąd okręgow'   in lower(left(tresc, 1500))) > 0 THEN 'SO'
       WHEN position('sąd rejonow'   in lower(left(tresc, 1500))) > 0 THEN 'SR'
  END"""


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        podzial = db.execute(
            f"SELECT coalesce({REGULA}, 'brak') AS szczebel, count(*) "
            "FROM orzecznictwo.orzeczenie WHERE organ = 'powszechny' "
            "GROUP BY 1 ORDER BY 2 DESC").fetchall()
        for szczebel, ile in podzial:
            print(f"  {szczebel:<5} {ile}")
        if not w.wykonaj:
            return

        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.organ_przed_20260917_naglowek
                      (nr bigint PRIMARY KEY, organ_przed text, organ_po text, bieg text)""")
        db.execute(f"""INSERT INTO naprawy.organ_przed_20260917_naglowek
                       SELECT nr, organ, {REGULA}, %s FROM orzecznictwo.orzeczenie
                       WHERE organ = 'powszechny' AND {REGULA} IS NOT NULL
                       ON CONFLICT (nr) DO NOTHING""", (BIEG,))
        zmiany = db.execute(f"""UPDATE orzecznictwo.orzeczenie o SET organ = r.organ_po
                                FROM naprawy.organ_przed_20260917_naglowek r
                                WHERE r.nr = o.nr AND r.bieg = %s AND o.organ = 'powszechny'""",
                            (BIEG,)).rowcount
        db.commit()
        print(f"przepisano: {zmiany}")


if __name__ == "__main__":
    main()
