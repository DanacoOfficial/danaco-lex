#!/usr/bin/env python3
"""Dublety orzeczen: ten sam wyrok wczytany dwa razy z dwoch zrodel.

CO SIE STALO
------------
Material orzeczniczy wszedl do bazy dwoma drogami: `wyciag-starej-bazy`
(przeniesienie z poprzedniej bazy) i `portal-ms-indeks` (metryki Portalu
Orzeczen). Zaden z biegow nie odsiewal wobec drugiego, wiec ten sam wyrok
— ta sama sygnatura, ten sam sad, ta sama data — stoi w bazie dwa razy.
Prawnik dostaje w wynikach te sama sprawe dwukrotnie.

Pomiar: 238 980 grup, 246 907 wierszy nadmiarowych.

REGULA
------
W grupie zostaje wiersz o **dluzszej tresci** (pelniejszy dokument), przy
remisie — o nizszym numerze DanacoLex (starszy wpis, do ktorego moga juz
odsylac powolania). Reszta dostaje `duplikat_do` wskazujace wiodacy numer.
Nic nie kasujemy: wiersz zostaje, traci tylko samodzielnosc w wynikach, a
rejestr `naprawy.dublery_orzeczen_20260918` pozwala cofnac oznaczenie.

    python3 baza/naprawy/59_dublery_orzeczen.py --na-sucho
    python3 baza/naprawy/59_dublery_orzeczen.py --wykonaj
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.dublery_orzeczen_20260918"

WYBOR = """
SELECT nr, wiodacy FROM (
  SELECT nr,
         first_value(nr) OVER (PARTITION BY sygnatura, sad_id, data_orzeczenia
                               ORDER BY coalesce(znakow_tresci,0) DESC, nr ASC) AS wiodacy
  FROM orzecznictwo.orzeczenie
  WHERE sygnatura IS NOT NULL AND sad_id IS NOT NULL
    AND data_orzeczenia IS NOT NULL AND duplikat_do IS NULL
) z WHERE nr <> wiodacy
"""


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        kur = db.cursor()
        kur.execute("SET statement_timeout = 0")
        kur.execute(WYBOR)
        pary = kur.fetchall()
        print(f"wierszy do oznaczenia: {len(pary)}")
        if not w.wykonaj:
            for p in pary[:5]:
                print("  ", p)
            return 0

        kur.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR}
                        (nr bigint PRIMARY KEY, wiodacy bigint NOT NULL)""")
        kur.executemany(f"INSERT INTO {REJESTR} (nr, wiodacy) VALUES (%s, %s) "
                        "ON CONFLICT (nr) DO NOTHING", pary)
        kur.executemany("UPDATE orzecznictwo.orzeczenie SET duplikat_do = %s WHERE nr = %s",
                        [(wio, nr) for nr, wio in pary])
        db.commit()
        print(f"oznaczone: {len(pary)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
