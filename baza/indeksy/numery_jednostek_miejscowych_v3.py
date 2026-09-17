#!/usr/bin/env python3
"""Numery DanacoLex dla jednostek miejscowych — wersja idąca aktami, nie całą tabelą.

Wersja pierwsza brała partię zapytaniem z warunkiem „nie ma jeszcze w rejestrze"
na całej tabeli 30,35 mln wierszy: pierwsza partia poszła po 3 sekundach, druga
liczyła minuty, bo każda kolejna przegląda tabelę od nowa. Ta wersja przechodzi
akty zakresami numerów i dla każdego zakresu wstawia jego paragrafy i załączniki
— praca jest wtedy proporcjonalna do zakresu, nie do całości.

Numery bierzemy z tej samej sekwencji co wszystkie inne byty
(`wspolne.danacolex_nr_seq`). Wersja druga rozdawała je własnym licznikiem od
200 000 000 i to był błąd: sekwencja została z tyłu, więc pierwszy ładowacz,
który po niej sięgnął (samorządy), dostał numery już zajęte i jego wpisy
do rejestru przepadały po cichu na `ON CONFLICT DO NOTHING`. Wykryła to dopiero
bramka rozjazdu indeksu. Jedna sekwencja, jeden licznik.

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

WSTAW = """
WITH do_nadania AS (
  SELECT j.id, i.adres_trwaly AS adres_aktu,
         -- Ścieżka nie jest w akcie jednoznaczna: 94 680 par jednostek dzieli
         -- ścieżkę z inną jednostką tego samego aktu (najczęściej „zał. N",
         -- gdy uchwała niesie załącznik własny i załącznik uchwały zmienianej).
         -- Adres trwały musi być jednoznaczny, więc drugie i dalsze wystąpienie
         -- dostaje przyrostek z identyfikatorem wiersza. Kolejność do tego nie
         -- wystarcza: bywa w akcie powtórzona razem ze ścieżką (120 jednostek),
         -- co jest osobnym znaleziskiem o samym materiale. Bez przyrostka
         -- 138 402 jednostki zostawały bez numeru po cichu — wpis przepadał
         -- na ON CONFLICT.
         j.sciezka || CASE WHEN EXISTS (
                            SELECT 1 FROM prawo_miejscowe_budowa.jednostka_redakcyjna w
                             WHERE w.akt_id = j.akt_id AND w.sciezka = j.sciezka
                               AND (w.kolejnosc, w.id) < (j.kolejnosc, j.id))
                           THEN '~' || j.id::text ELSE '' END AS sciezka,
         row_number() OVER (ORDER BY a.nr, j.kolejnosc, j.id) AS lp
    FROM prawo_miejscowe_budowa.akt_miejscowy a
    JOIN prawo_miejscowe_budowa.jednostka_redakcyjna j ON j.akt_id = a.id
    JOIN wspolne.indeks i ON i.schemat = 'prawo_miejscowe_budowa'
                         AND i.tabela = 'akt_miejscowy' AND i.klucz = a.id
   WHERE a.nr >= %(od_aktu)s AND a.nr < %(do_aktu)s
     AND j.poziom = ANY(%(poziomy)s)
     AND NOT EXISTS (SELECT 1 FROM wspolne.indeks x
                      WHERE x.schemat = 'prawo_miejscowe_budowa'
                        AND x.tabela = 'jednostka_redakcyjna' AND x.klucz = j.id)
)
INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
SELECT nextval('wspolne.danacolex_nr_seq'), %(rodzaj)s, 'prawo_miejscowe_budowa',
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
        zrobione = 0
        start = time.monotonic()
        biezacy = od
        while biezacy <= do:
            with pol.cursor() as kur:
                kur.execute(WSTAW, {"od_aktu": biezacy, "do_aktu": biezacy + a.aktow,
                                    "poziomy": list(POZIOMY), "rodzaj": RODZAJ})
                ile = kur.rowcount
            pol.commit()
            zrobione += ile
            # Numery aktów nie są ciągłe: po dzisiejszym przestawieniu sekwencji
            # najstarsze akty mają numery od 174,7 mln, a nowe od 220 mln — między
            # nimi leży 45 mln numerów, których nikt nie wydał. Krok stały kazałby
            # przejść 2 295 pustych zakresów, więc przeskakujemy wprost do numeru
            # najbliższego aktu powyżej bieżącego zakresu.
            biezacy += a.aktow
            with pol.cursor() as kur:
                kur.execute("SELECT min(nr) FROM prawo_miejscowe_budowa.akt_miejscowy"
                            " WHERE nr >= %s", (biezacy,))
                nastepny = kur.fetchone()[0]
            if nastepny is None:
                break
            biezacy = max(biezacy, nastepny)
            if ile:
                tempo = zrobione / max(time.monotonic() - start, 1)
                print(f"akty do {biezacy} · nadane {zrobione} · {tempo:.0f}/s", flush=True)
        print(f"koniec · nadanych numerów: {zrobione}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
