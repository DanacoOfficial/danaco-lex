#!/usr/bin/env python3
"""Numery DanacoLex dla jednostek miejscowych — wersja idąca aktami, nie całą tabelą.

Wersja pierwsza brała partię zapytaniem z warunkiem „nie ma jeszcze w rejestrze"
na całej tabeli 30,35 mln wierszy: pierwsza partia poszła po 3 sekundach, druga
liczyła minuty, bo każda kolejna przegląda tabelę od nowa. Ta wersja przechodzi
akty zakresami numerów i dla każdego zakresu wstawia jego paragrafy i załączniki
— praca jest wtedy proporcjonalna do zakresu, nie do całości.

Numery nadajemy od 200 000 000 wzwyż, żeby nie wejść w zakres, który wersja
pierwsza zdążyła rozdać (177 997 510 + 198 403).

Cofnięcie: DELETE FROM wspolne.indeks WHERE rodzaj = 'jednostka_miejscowa';

    python3 baza/indeksy/numery_jednostek_miejscowych_v2.py --wczytaj [--aktow 20000]
"""
from __future__ import annotations

import argparse
import os
import time

import psycopg

RODZAJ = "jednostka_miejscowa"
POZIOMY = ("paragraf", "zalacznik")
OD_NUMERU = 200_000_000

WSTAW = """
WITH do_nadania AS (
  SELECT j.id, j.sciezka, i.adres_trwaly AS adres_aktu,
         row_number() OVER (ORDER BY a.nr, j.kolejnosc, j.id) AS lp
    FROM prawo_miejscowe_budowa.akt_miejscowy a
    JOIN prawo_miejscowe_budowa.jednostka_redakcyjna j ON j.akt_id = a.id
    JOIN wspolne.indeks i ON i.schemat = 'prawo_miejscowe_budowa'
                         AND i.tabela = 'akt_miejscowy' AND i.klucz = a.id
   WHERE a.nr >= %(od_aktu)s AND a.nr < %(do_aktu)s
     AND j.poziom = ANY(%(poziomy)s)
)
INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
SELECT %(od)s + lp - 1, %(rodzaj)s, 'prawo_miejscowe_budowa',
       'jednostka_redakcyjna', id, adres_aktu || '/' || sciezka
  FROM do_nadania
ON CONFLICT DO NOTHING
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--aktow", type=int, default=20_000, help="szerokość zakresu numerów aktów")
    a = ap.parse_args()
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol:
        with pol.cursor() as kur:
            kur.execute("SELECT min(nr), max(nr) FROM prawo_miejscowe_budowa.akt_miejscowy")
            od, do = kur.fetchone()
        print(f"akty: {od}–{do}", flush=True)
        if not a.wczytaj:
            return 0
        nastepny = OD_NUMERU
        zrobione = 0
        start = time.monotonic()
        biezacy = od
        while biezacy <= do:
            with pol.cursor() as kur:
                kur.execute(WSTAW, {"od_aktu": biezacy, "do_aktu": biezacy + a.aktow,
                                    "poziomy": list(POZIOMY), "od": nastepny,
                                    "rodzaj": RODZAJ})
                ile = kur.rowcount
            pol.commit()
            nastepny += max(ile, 0) + a.aktow  # zapas, żeby numery się nie zazębiły
            zrobione += ile
            biezacy += a.aktow
            if ile:
                tempo = zrobione / max(time.monotonic() - start, 1)
                print(f"akty do {biezacy} · nadane {zrobione} · {tempo:.0f}/s", flush=True)
        print(f"koniec · nadanych numerów: {zrobione}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
