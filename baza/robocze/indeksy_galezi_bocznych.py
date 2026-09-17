#!/usr/bin/env python3
"""Indeksy pelnotekstowe galezi bocznych — cierpliwie, z limitem blokady.

CREATE INDEX CONCURRENTLY bierze na chwile blokade, a do `nadzor_budowa.tresc`
wciaz dopisuje ladowacz. Limit dwoch sekund sprawia, ze odmowa nikomu nie
szkodzi; wracamy co pol minuty.
"""
import time

import psycopg

DSN = "host=127.0.0.1 dbname=lex user=lex_budowa"
# Wyrazenie musi byc **dokladnie takie samo** jak w zapytaniu toru, inaczej
# planista indeksu nie uzyje. Kazdy brakujacy indeks to tor, ktory odpada na
# limicie czasu i opoznia cala odpowiedz uslugi.
INDEKSY = [
    ("nadzor_tresc_gin", "nadzor_budowa.tresc", "tekst"),
    # Metryka nadzoru: tor pyta tytul **razem** z przedmiotem, wiec indeks musi
    # stac na tym samym zlaczeniu. Bez niego tor przeszukiwal 56 tys. wierszy
    # licząc tsvector w locie i zajmowal 18 s przy 2 s na samej tresci.
    ("nadzor_metryka_gin", "nadzor_budowa.akt_nadzoru",
     "coalesce(tytul,'') || ' ' || coalesce(przedmiot,'')"),
    ("jednostka_ue_tekst_gin", "prawo_ue_budowa.jednostka_ue", "tekst"),
    ("jednostka_resort_tekst_gin", "dzienniki_resortowe_budowa.jednostka_redakcyjna", "tekst"),
    ("jednostka_samorzad_tekst_gin", "samorzady_budowa.jednostka_redakcyjna", "tekst"),
]

def wazny(db, nazwa: str) -> bool:
    w = db.execute("SELECT x.indisvalid FROM pg_index x JOIN pg_class c ON c.oid = x.indexrelid "
                   "WHERE c.relname = %s", (nazwa,)).fetchone()
    return bool(w and w[0])


for nazwa, tabela, kolumna in INDEKSY:
    schemat = tabela.split(".")[0]
    for proba in range(1, 121):
        try:
            with psycopg.connect(DSN, autocommit=True) as db:
                if wazny(db, nazwa):
                    print(f"{nazwa}: juz wazny", flush=True)
                    break
                # Nieudany bieg CONCURRENTLY zostawia indeks niewazny — zdejmujemy
                # go, zeby nastepna proba zaczela czysto.
                db.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {schemat}.{nazwa}")
                db.execute("SET lock_timeout = '2s'")
                wyrazenie = (f"left({kolumna}, 200000)" if kolumna.isidentifier()
                             else f"({kolumna})")
                db.execute(f"CREATE INDEX CONCURRENTLY {nazwa} ON {tabela} "
                           f"USING gin (to_tsvector('polski', {wyrazenie}))")
                db.execute(f"ANALYZE {tabela}")
            print(f"{nazwa} gotowy w probie {proba}", flush=True)
            break
        except (psycopg.errors.LockNotAvailable, psycopg.errors.DeadlockDetected):
            time.sleep(30)
    else:
        print(f"{nazwa}: nie zlapano ciszy", flush=True)
