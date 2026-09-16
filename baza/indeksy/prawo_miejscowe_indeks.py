#!/usr/bin/env python3
"""Wpis nowych aktow prawa miejscowego do rejestru `wspolne.indeks`.

Numer DanacoLex akty dostaja juz przy wczytaniu (kolumna `nr` z sekwencji
`wspolne.danacolex_nr_seq`). Ten skrypt dokłada brakujace wiersze rejestru pod
rodzajem `akt_miejscowy`. Zapis jest addytywny i wznawialny - partiami, kazda w
osobnej transakcji, `ON CONFLICT DO NOTHING`.

Cofniecie: DELETE FROM wspolne.indeks WHERE rodzaj = 'akt_miejscowy' AND klucz IN
(SELECT id FROM prawo_miejscowe_budowa.akt_miejscowy WHERE bieg = '<bieg>');
"""
from __future__ import annotations

import argparse
import os
import sys

import psycopg

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
SCHEMAT = "prawo_miejscowe_budowa"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=5000)
    a = p.parse_args()

    wpisano = 0
    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        while True:
            with baza.cursor() as kur:
                kur.execute(
                    f"""
                    WITH brakujace AS (
                        SELECT m.id, m.nr, m.wojewodztwo, m.rok, m.pozycja
                        FROM {SCHEMAT}.akt_miejscowy m
                        LEFT JOIN wspolne.indeks i
                          ON i.schemat = %s AND i.tabela = 'akt_miejscowy' AND i.klucz = m.id
                        WHERE m.nr IS NOT NULL AND i.nr IS NULL
                        LIMIT %s
                    )
                    INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
                    SELECT nr, 'akt_miejscowy', %s, 'akt_miejscowy', id,
                           '/akty-miejscowe/' || wojewodztwo || '/' || rok || '/' || pozycja
                    FROM brakujace
                    ON CONFLICT DO NOTHING
                    """,
                    (SCHEMAT, a.partia, SCHEMAT),
                )
                n = kur.rowcount
            baza.commit()
            if n == 0:
                break
            wpisano += n
            print(f"wpisano {wpisano}", flush=True)
    print(f"razem {wpisano}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
