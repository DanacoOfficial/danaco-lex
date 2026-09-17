#!/usr/bin/env python3
"""Numery DanacoLex dla jednostek prawa miejscowego — paragrafy i załączniki.

Założenie Operatora: indeksujemy naszymi numerami. Akty miejscowe numery mają
(1 647 246 z 1 647 246), jednostki nie miały żadnych. Numerujemy dwa poziomy:
`paragraf` (7 561 865) i `zalacznik` (2 111 218) — to one bywają przedmiotem
powołania. Ustęp, punkt, litera i tiret zostają adresowane ścieżką w akcie:
numer kosztuje tam tyle samo, a nie jest używany (pomiar i trzy drogi opisane
w `dokumentacja/NUMERY-JEDNOSTEK-MIEJSCOWYCH.md`).

Tabeli `jednostka_redakcyjna` nie ruszamy — numer niesie sam rejestr
`wspolne.indeks`, wskazując wiersz przez `(schemat, tabela, klucz)`. Zapis jest
więc w całości addytywny, a cofnięcie to jedno polecenie:

    DELETE FROM wspolne.indeks WHERE rodzaj = 'jednostka_miejscowa';

Kolejność numerów jest powtarzalna: numer aktu, potem kolejność jednostki
w akcie, potem id. Ten sam bieg puszczony drugi raz nada te same numery tym
samym jednostkom (wiersze już nadane pomija warunek NOT EXISTS).

    python3 baza/indeksy/numery_jednostek_miejscowych.py --na-sucho
    python3 baza/indeksy/numery_jednostek_miejscowych.py --wczytaj [--partia 200000]
"""
from __future__ import annotations

import argparse
import os
import time

import psycopg

RODZAJ = "jednostka_miejscowa"
POZIOMY = ("paragraf", "zalacznik")

ILE = """
SELECT count(*) FROM prawo_miejscowe_budowa.jednostka_redakcyjna j
 WHERE j.poziom = ANY(%s)
   AND NOT EXISTS (SELECT 1 FROM wspolne.indeks i
                    WHERE i.schemat = 'prawo_miejscowe_budowa'
                      AND i.tabela = 'jednostka_redakcyjna' AND i.klucz = j.id)
"""

WSTAW = """
WITH do_nadania AS (
  SELECT j.id, j.sciezka, a.nr AS akt_nr, i.adres_trwaly AS adres_aktu,
         row_number() OVER (ORDER BY a.nr, j.akt_id, j.kolejnosc, j.id) AS lp
    FROM prawo_miejscowe_budowa.jednostka_redakcyjna j
    JOIN prawo_miejscowe_budowa.akt_miejscowy a ON a.id = j.akt_id
    JOIN wspolne.indeks i ON i.schemat = 'prawo_miejscowe_budowa'
                         AND i.tabela = 'akt_miejscowy' AND i.klucz = a.id
   WHERE j.poziom = ANY(%(poziomy)s)
     AND NOT EXISTS (SELECT 1 FROM wspolne.indeks x
                      WHERE x.schemat = 'prawo_miejscowe_budowa'
                        AND x.tabela = 'jednostka_redakcyjna' AND x.klucz = j.id)
   ORDER BY a.nr, j.akt_id, j.kolejnosc, j.id
   LIMIT %(partia)s
)
INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
SELECT %(od)s + lp - 1, %(rodzaj)s, 'prawo_miejscowe_budowa',
       'jednostka_redakcyjna', id, adres_aktu || '/' || sciezka
  FROM do_nadania
ON CONFLICT DO NOTHING
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--partia", type=int, default=200_000)
    a = ap.parse_args()

    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol:
        with pol.cursor() as kur:
            kur.execute(ILE, (list(POZIOMY),))
            zostalo = kur.fetchone()[0]
            kur.execute("SELECT max(nr) FROM wspolne.indeks")
            nastepny = kur.fetchone()[0] + 1
        print(f"do ponumerowania: {zostalo} · pierwszy wolny numer: {nastepny}",
              flush=True)
        if not a.wczytaj:
            return 0
        zrobione = 0
        start = time.monotonic()
        while zostalo > 0:
            with pol.cursor() as kur:
                kur.execute(WSTAW, {"poziomy": list(POZIOMY), "partia": a.partia,
                                    "od": nastepny, "rodzaj": RODZAJ})
                ile = kur.rowcount
            pol.commit()
            if ile == 0:
                print("partia bez wstawień — koniec", flush=True)
                break
            nastepny += ile
            zrobione += ile
            zostalo -= ile
            tempo = zrobione / max(time.monotonic() - start, 1)
            print(f"nadane {zrobione} · zostało {zostalo} · {tempo:.0f}/s", flush=True)
        print(f"koniec · nadanych numerów: {zrobione}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
