#!/usr/bin/env python3
"""Szczebel sadu dla orzeczen z etykieta `inny`.

58 115 orzeczen ma organ `inny` — worek, do ktorego wpadlo wszystko, czego
pierwszy zaciag nie rozpoznal. Sygnatury (`I C 1289/14`, `I Ns 358/15`,
`VI Nsm 854/19`) i naglowki tresci pokazuja, ze to w ogromnej wiekszosci sady
powszechne, tyle ze nikt ich nie zakwalifikowal.

Regula i jej trafnosc sa te same co w biegu 50 (szczebel z naglowka tresci),
zmierzone na 45 tys. orzeczen o szczeblu znanym z repertorium: SA 99,9 %,
SO 98,4 %, SR 89,1 %. Pierwszenstwo apelacyjny > okregowy > rejonowy.

Zapis addytywny, rejestr cofniecia `naprawy.organ_inny_20260917`.

    python3 baza/naprawy/54_szczebel_dla_organu_inny.py --na-sucho
    python3 baza/naprawy/54_szczebel_dla_organu_inny.py --wykonaj
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "organ-inny-2026-09-17b"
# Okno 1 500 znakow bierze komparycje, ale czesc dokumentow zaczyna sie od
# formularza uzasadnienia albo od wykazu przepisow i nazwa sadu pada dopiero
# dalej. Rozszerzenie do 6 000 znakow dodaje 6 064 rozpoznania na 24 133
# nierozpoznanych — nie zmieniajac reguly ani pierwszenstwa.
REGULA = """
  CASE WHEN position('sąd apelacyjn' in lower(left(tresc, 6000))) > 0 THEN 'SA'
       WHEN position('sąd okręgow'   in lower(left(tresc, 6000))) > 0 THEN 'SO'
       WHEN position('sąd rejonow'   in lower(left(tresc, 6000))) > 0 THEN 'SR'
  END"""


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        db.execute("SET statement_timeout = '900s'")
        for szczebel, ile in db.execute(
                f"SELECT coalesce({REGULA}, 'brak'), count(*) "
                "FROM orzecznictwo.orzeczenie WHERE organ IN ('inny', 'powszechny') "
                "GROUP BY 1 ORDER BY 2 DESC"):
            print(f"  {szczebel:<5} {ile}")
        if not w.wykonaj:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.organ_inny_20260917
                      (nr bigint PRIMARY KEY, organ_przed text, organ_po text, bieg text)""")
        db.execute(f"""INSERT INTO naprawy.organ_inny_20260917
                       SELECT nr, organ, {REGULA}, %s FROM orzecznictwo.orzeczenie
                       WHERE organ IN ('inny', 'powszechny') AND {REGULA} IS NOT NULL
                       ON CONFLICT (nr) DO NOTHING""", (BIEG,))
        zmiany = db.execute("""UPDATE orzecznictwo.orzeczenie o SET organ = r.organ_po
                               FROM naprawy.organ_inny_20260917 r
                               WHERE r.nr = o.nr AND r.bieg = %s AND o.organ IN ('inny', 'powszechny')""",
                            (BIEG,)).rowcount
        db.commit()
        print(f"przepisano: {zmiany}")


if __name__ == "__main__":
    main()
