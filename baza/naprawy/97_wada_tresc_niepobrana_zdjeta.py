#!/usr/bin/env python3
"""Wada `tresc-jeszcze-niepobrana` (i `tresc-oslona-wydawcy`) zdjęta z orzeczeń, które mają treść.

19.09.2026: wszystkie 14 094 orzeczenia TSUE i 313 ETPCz niosły wadę „treść jeszcze niepobrana”, choć treść stała
w bazie (TSUE jako XHTML z CELLAR, od naprawy 93 czysty tekst). Rejestr luk liczył je jako zaległość. Wada wynika
z wczytania, a nie ze stanu — tu schodzi tam, gdzie `tresc` jest niepusta. Stare wady do rejestru
`naprawy.wada_niepobrana_20260919`.

    python-lex baza/naprawy/97_wada_tresc_niepobrana_zdjeta.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.wada_niepobrana_20260919"
WARUNEK = ("('tresc-jeszcze-niepobrana' = ANY(wady) OR 'tresc-oslona-wydawcy' = ANY(wady))"
           " AND coalesce(tresc, '') <> ''")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        for organ, ile in c.execute(f"SELECT organ, count(*) FROM orzecznictwo.orzeczenie WHERE {WARUNEK} GROUP BY 1"):
            print(organ, ile)
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stare_wady text[],"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        c.execute(f"INSERT INTO {REJESTR} (nr, stare_wady) SELECT nr, wady FROM orzecznictwo.orzeczenie WHERE {WARUNEK}"
                  " ON CONFLICT DO NOTHING")
        n = c.execute(f"""UPDATE orzecznictwo.orzeczenie SET wady = array_remove(array_remove(wady,
                          'tresc-jeszcze-niepobrana'), 'tresc-oslona-wydawcy') WHERE {WARUNEK}""").rowcount
        print(f"zdjęto wadę w {n} wierszach")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
