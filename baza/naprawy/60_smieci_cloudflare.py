#!/usr/bin/env python3
"""Strona blokady Cloudflare wczytana jako tresc orzeczenia.

CO SIE STALO
------------
Bieg po ETPCz (HUDOC) trafil na oslone Cloudflare. Wydawca odpowiadal
strona wyzwania — skryptem `__CF$cv$params`, bez ani jednego zdania
orzeczenia — a bieg zapisywal ja tak samo jak dokument. W zrodlach bylo
tak 6 144 z 6 217 plikow `etpcz-hudoc/tekst`, w bazie **9 261** orzeczen.

To gorsze niz brak tresci: orzeczenie wyglada na kompletne, wchodzi do
wynikow wyszukiwania i do wektorow, a prawnik dostaje kod JavaScriptu.

REGULA
------
Tresc zdejmujemy (`NULL`), `znakow_tresci` zerujemy, a `wady` dostaja
znacznik `tresc-oslona-wydawcy`, zeby przy nastepnym dociagu bylo widac,
ktore pozycje trzeba pobrac naprawde. Rejestr `naprawy.smieci_cloudflare_20260918`
trzyma zdjeta tresc, wiec krok jest odwracalny.

    python3 baza/naprawy/60_smieci_cloudflare.py --na-sucho
    python3 baza/naprawy/60_smieci_cloudflare.py --wykonaj
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.smieci_cloudflare_20260918"
WARUNEK = "tresc LIKE '%challenge-platform%' OR tresc LIKE '%__CF$cv$params%'"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        kur = db.cursor()
        kur.execute("SET statement_timeout = 0")
        kur.execute(f"SELECT count(*) FROM orzecznictwo.orzeczenie WHERE {WARUNEK}")
        ile = kur.fetchone()[0]
        print(f"orzeczen z oslona wydawcy: {ile}")
        if not w.wykonaj:
            return 0

        kur.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR}
                        (nr bigint PRIMARY KEY, tresc text, znakow int, wady text[])""")
        kur.execute(f"""INSERT INTO {REJESTR} (nr, tresc, znakow, wady)
                        SELECT nr, tresc, znakow_tresci, wady
                        FROM orzecznictwo.orzeczenie WHERE {WARUNEK}
                        ON CONFLICT (nr) DO NOTHING""")
        kur.execute(f"""UPDATE orzecznictwo.orzeczenie
                        SET tresc = NULL, znakow_tresci = 0,
                            wady = array_append(coalesce(wady, '{{}}'), 'tresc-oslona-wydawcy')
                        WHERE {WARUNEK}""")
        print(f"wyczyszczone: {kur.rowcount}")
        db.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
