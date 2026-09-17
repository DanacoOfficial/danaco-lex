#!/usr/bin/env python3
"""Indeks pelnotekstowy tresci aktow nadzoru — cierpliwie, z limitem blokady.

CREATE INDEX CONCURRENTLY bierze na chwile blokade, a do `nadzor_budowa.tresc`
wciaz dopisuje ladowacz. Limit dwoch sekund sprawia, ze odmowa nikomu nie
szkodzi; wracamy co pol minuty.
"""
import time

import psycopg

DSN = "host=127.0.0.1 dbname=lex user=lex_budowa"
SQL = ("CREATE INDEX CONCURRENTLY IF NOT EXISTS nadzor_tresc_gin "
       "ON nadzor_budowa.tresc USING gin (to_tsvector('polski', left(tekst, 200000)))")

for proba in range(1, 241):
    try:
        with psycopg.connect(DSN, autocommit=True) as db:
            db.execute("SET lock_timeout = '2s'")
            db.execute(SQL)
            db.execute("ANALYZE nadzor_budowa.tresc")
            db.execute("ANALYZE nadzor_budowa.akt_nadzoru")
        print(f"indeks nadzoru gotowy w probie {proba}", flush=True)
        break
    except psycopg.errors.LockNotAvailable:
        # Nieudany bieg CONCURRENTLY zostawia indeks niewazny — zdejmujemy go,
        # zeby nastepna proba zaczela czysto.
        with psycopg.connect(DSN, autocommit=True) as db:
            db.execute("DROP INDEX CONCURRENTLY IF EXISTS nadzor_budowa.nadzor_tresc_gin")
        time.sleep(30)
else:
    print("nie zlapano ciszy", flush=True)
