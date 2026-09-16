#!/usr/bin/env python3
"""Zamkniecie tych pozycji kolejki prawa miejscowego, ktore rozstrzyga materiał, nie praca.

Trzy grupy schodza z kolejki, kazda z wlasnym oznaczeniem w tabeli aktu:

* `brak znacznika paragrafu w korpusie` - dokument bez budowy przepisu (rozstrzygniecie
  nadzorcze, wyrok, sprawozdanie, obwieszczenie). Akt dostaje
  `podzial_redakcyjny = 'brak-z-natury-materialu'`.
* `organ spoza samorządu terytorialnego` - prezes URE, komisarz wyborczy, sad, RDOS.
  Do gminy przypiac sie nie da; akt dostaje `bez_terytorium_powod`.
* `nazwa organu nierozpoznana`, gdy w polu organu stoi kilka organow rozdzielonych
  srednikiem (porozumienia miedzygminne) - jedno przypiecie nie istnieje.

Wiersz kolejki nie jest kasowany, tylko dostaje `stan = 'rozstrzygniete'`.
Cofniecie: UPDATE ... SET stan='otwarte' po tych samych warunkach oraz
wyzerowanie obu kolumn oznaczenia.
"""
from __future__ import annotations

import argparse
import os

import psycopg

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
S = "prawo_miejscowe_budowa"

GRUPY = (
    (
        "bez podziału redakcyjnego",
        "k.powod = 'segmentacja: brak znacznika paragrafu w korpusie'",
        "podzial_redakcyjny",
        "brak-z-natury-materialu",
    ),
    (
        "organ spoza samorządu",
        "k.powod LIKE 'organ spoza samorządu terytorialnego%%'",
        "bez_terytorium_powod",
        "organ-spoza-samorzadu",
    ),
    (
        "kilka organów w jednym akcie",
        # Porozumienie miedzygminne wymienia dwa organy - srednikiem albo spojnikiem `i`.
        # Jedno przypiecie terytorialne tam nie istnieje, wiec akt zostaje bez niego.
        "k.powod LIKE 'nazwa organu nierozpoznana%%' AND ("
        "  k.szczegoly->>'organ' LIKE '%%;%%'"
        "  OR k.szczegoly->>'organ' ~* '(rady|sejmiku|zarządu|wójta|burmistrza|prezydenta"
        "|starosty|wojewody|marszałka).*\\m(i|oraz)\\M.*(rady|sejmiku|zarządu|wójta"
        "|burmistrza|prezydenta|starosty|wojewody|marszałka)')",
        "bez_terytorium_powod",
        "kilka-organow-porozumienie",
    ),
)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=5000)
    a = p.parse_args()

    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        for nazwa, warunek, kolumna, wartosc in GRUPY:
            zamkniete = 0
            while True:
                with baza.cursor() as kur:
                    kur.execute(
                        f"""
                        WITH partia AS (
                            SELECT k.id, k.klucz FROM {S}.kolejka_reczna k
                            WHERE k.stan = 'otwarte' AND ({warunek})
                            ORDER BY k.id LIMIT %s
                        ), oznacz AS (
                            UPDATE {S}.akt_miejscowy m SET {kolumna} = %s
                            WHERE m.klucz IN (SELECT klucz FROM partia)
                        )
                        UPDATE {S}.kolejka_reczna k SET stan = 'rozstrzygniete'
                        WHERE k.id IN (SELECT id FROM partia)
                        """,
                        (a.partia, wartosc),
                    )
                    n = kur.rowcount
                baza.commit()
                if n == 0:
                    break
                zamkniete += n
            print(f"{nazwa}: zamknieto {zamkniete}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
