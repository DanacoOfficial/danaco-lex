#!/usr/bin/env python3
"""Numery DanacoLex dla artykulow prawa UE.

Jednostki UE powstaly biegiem `jednostki-ue-2026-09-17`; bez wpisu w rejestrze
`wspolne.indeks` nie maja adresu trwalego, wiec usluga nie moze ich zaadresowac.
Numery ida z tej samej sekwencji co wszystkie inne byty
(`wspolne.danacolex_nr_seq`) — jeden licznik dla calego skladu.

Adres trwaly: adres aktu z rejestru + `/art. N`. Gdy akt nie ma jeszcze wlasnego
numeru, jego artykuly czekaja — adres dziecka nie moze wisiec w prozni.

Cofniecie: DELETE FROM wspolne.indeks WHERE rodzaj = 'jednostka_ue';

    python3 baza/indeksy/numery_jednostek_ue.py --wczytaj [--partia 50000]
"""
from __future__ import annotations

import argparse
import os
import time

import psycopg

RODZAJ = "jednostka_ue"

WSTAW = """
WITH do_nadania AS (
  -- Adres trwaly idzie konwencja aktow centralnych (`/akty/DU/2006/1/par-1`),
  -- czyli bez spacji i kropek: `art. 12` -> `art-12`. Sciezka w tabeli zostaje
  -- czytelna dla czlowieka, adres ma byc znosny w URL-u.
  SELECT j.id, i.adres_trwaly AS adres_aktu,
         replace(replace(j.sciezka, 'art. ', 'art-'), ' ', '-') || CASE WHEN EXISTS (
                            SELECT 1 FROM prawo_ue_budowa.jednostka_ue w
                             WHERE w.akt_id = j.akt_id AND w.sciezka = j.sciezka
                               AND (w.kolejnosc, w.id) < (j.kolejnosc, j.id))
                           THEN '~' || j.id::text ELSE '' END AS sciezka
    FROM prawo_ue_budowa.jednostka_ue j
    JOIN wspolne.indeks i ON i.schemat = 'prawo_ue_budowa'
                         AND i.tabela = 'akt_ue' AND i.klucz = j.akt_id
   WHERE j.id >= %(od)s AND j.id < %(do)s
     AND NOT EXISTS (SELECT 1 FROM wspolne.indeks x
                      WHERE x.schemat = 'prawo_ue_budowa'
                        AND x.tabela = 'jednostka_ue' AND x.klucz = j.id)
)
INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
SELECT nextval('wspolne.danacolex_nr_seq'), %(rodzaj)s, 'prawo_ue_budowa',
       'jednostka_ue', id, adres_aktu || '/' || sciezka
  FROM do_nadania
ON CONFLICT DO NOTHING
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--partia", type=int, default=50_000)
    a = ap.parse_args()
    dsn = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
    with psycopg.connect(dsn) as pol:
        with pol.cursor() as kur:
            kur.execute("SELECT min(id), max(id) FROM prawo_ue_budowa.jednostka_ue")
            od, do = kur.fetchone()
        print(f"jednostki: {od}–{do}", flush=True)
        if not a.wczytaj or od is None:
            return 0
        zrobione, start, biezacy = 0, time.monotonic(), od
        while biezacy <= do:
            with pol.cursor() as kur:
                kur.execute(WSTAW, {"od": biezacy, "do": biezacy + a.partia, "rodzaj": RODZAJ})
                ile = kur.rowcount
            pol.commit()
            zrobione += ile
            biezacy += a.partia
            if ile:
                tempo = zrobione / max(time.monotonic() - start, 1)
                print(f"do {biezacy} · nadane {zrobione} · {tempo:.0f}/s", flush=True)
        print(f"koniec · nadanych numerow: {zrobione}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
