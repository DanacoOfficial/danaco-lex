#!/usr/bin/env python3
"""Znacznik dla aktów, pod którymi leży tekst innego aktu.

Rozstrzyga nagłówek nadany przez wydawcę wewnątrz samego tekstu
(`Warszawa, dnia … Poz. N`): jeżeli w grupie aktów o identycznej treści nagłówek
wskazuje dokładnie jeden akt, pozostałe niosą cudzy tekst. Wykaz powstaje
w pomiarze i leży w `kontrola/sklad-cudzy-tekst-20260916.tsv`.

Rejestr cofnięcia: `naprawy.wady_przed_20260916`, znacznik biegu ten sam co
w biegu 30 — cofnięcie obu jednym poleceniem.
"""
from __future__ import annotations

import csv
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
BIEG = "zrodlo-plik-i-wady-skladu-2026-09-16"
WADA = "tekst-cudzy-wedle-naglowka"
WYKAZ = "kontrola/sklad-cudzy-tekst-20260916.tsv"


def main() -> int:
    with open(WYKAZ, encoding="utf-8") as f:
        klucze = [(r["pub"], int(r["rok"]), int(r["poz"]))
                  for r in csv.DictReader(f, delimiter="\t") if r["rola"] == "cudzy-tekst"]
    pol = psycopg.connect(DSN)
    ident = pol.execute("""select a.id from akty.akt a
                           join (select * from unnest(%s::text[], %s::int[], %s::int[])
                                 as u(pub, rok, poz)) u
                             on u.pub = a.publikator and u.rok = a.rok and u.poz = a.pozycja""",
                        ([k[0] for k in klucze], [k[1] for k in klucze],
                         [k[2] for k in klucze])).fetchall()
    ident = [r[0] for r in ident]
    # odczyt otworzył już transakcję; bez tego `transaction()` założyłby tylko
    # punkt zapisu wewnątrz niej i zapis zniknąłby przy zamknięciu połączenia
    pol.commit()
    with pol.transaction():
        pol.execute("""insert into naprawy.wady_przed_20260916 (akt_id, wada, bieg)
                       select id, %s, %s from unnest(%s::bigint[]) id
                       on conflict do nothing""", (WADA, BIEG, ident))
        pol.execute("""update akty.akt a set wady = (
                         select array_agg(distinct x) from unnest(coalesce(a.wady,'{}') || array[%s]) x)
                       where a.id = any(%s) and not (coalesce(a.wady,'{}') @> array[%s])""",
                    (WADA, ident, WADA))
    print(f"aktow w wykazie: {len(klucze)}, dopasowanych w bazie: {len(ident)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
