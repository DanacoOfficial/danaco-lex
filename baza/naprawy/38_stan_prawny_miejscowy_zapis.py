"""Zapis stanu prawnego aktow prawa miejscowego.

Zrodlem zapisu sa dwie tablice przygotowane wczesniej: naprawy.stan_plan_20260916
(fakt - uchylenie wprost albo stwierdzenie niewaznosci przez organ nadzoru lub sad)
oraz naprawy.zastapienie_20260916 (wnioskowanie - akt zastepujacy ten sam przedmiot
w tej samej jednostce). Poprzedni stan kazdego ruszonego aktu idzie do
naprawy.stan_miejscowy_20260916. Partie ida w osobnych transakcjach.
"""

import os
import sys
import time

import psycopg

BIEG = "stan-miejscowy-20260916"
PARTIA = 20000

FAKT = """
with kand as (
  select p.akt_id, p.stan_po, p.stan_zrodlo, p.stan_pewnosc, p.stan_data, p.akt_zrodlowy_id
  from naprawy.stan_plan_20260916 p
  join prawo_miejscowe_budowa.akt_miejscowy a on a.id = p.akt_id
  where p.akt_id between %s and %s and a.stan_prawny = 'nieustalony'
),
rej as (
  insert into naprawy.stan_miejscowy_20260916
    (akt_id, stan_przed, stan_po, stan_zrodlo, stan_pewnosc, stan_data, akt_zrodlowy_id, bieg)
  select k.akt_id, a.stan_prawny, k.stan_po, k.stan_zrodlo, k.stan_pewnosc, k.stan_data,
         k.akt_zrodlowy_id, %s
  from kand k join prawo_miejscowe_budowa.akt_miejscowy a on a.id = k.akt_id
  on conflict (akt_id) do nothing
  returning akt_id
)
update prawo_miejscowe_budowa.akt_miejscowy a
   set stan_prawny = k.stan_po, stan_zrodlo = k.stan_zrodlo,
       stan_pewnosc = k.stan_pewnosc, stan_data = k.stan_data
  from kand k
 where a.id = k.akt_id and a.id in (select akt_id from rej)
"""

WNIOSEK = """
with kand as (
  select z.akt_id, 'uchylony'::text stan_po, 'zastapienie-tego-samego-przedmiotu'::text stan_zrodlo,
         'wnioskowanie'::text stan_pewnosc, z.data_nastepcy stan_data, z.nastepca_id akt_zrodlowy_id
  from naprawy.zastapienie_20260916 z
  join prawo_miejscowe_budowa.akt_miejscowy a on a.id = z.akt_id
  where z.akt_id between %s and %s and a.stan_prawny = 'nieustalony'
),
rej as (
  insert into naprawy.stan_miejscowy_20260916
    (akt_id, stan_przed, stan_po, stan_zrodlo, stan_pewnosc, stan_data, akt_zrodlowy_id, bieg)
  select k.akt_id, a.stan_prawny, k.stan_po, k.stan_zrodlo, k.stan_pewnosc, k.stan_data,
         k.akt_zrodlowy_id, %s
  from kand k join prawo_miejscowe_budowa.akt_miejscowy a on a.id = k.akt_id
  on conflict (akt_id) do nothing
  returning akt_id
)
update prawo_miejscowe_budowa.akt_miejscowy a
   set stan_prawny = k.stan_po, stan_zrodlo = k.stan_zrodlo,
       stan_pewnosc = k.stan_pewnosc, stan_data = k.stan_data
  from kand k
 where a.id = k.akt_id and a.id in (select akt_id from rej)
"""


def main() -> None:
    dsn = os.environ.get("DANACO_LEX_DSN")
    if not dsn:
        sys.exit("brak DANACO_LEX_DSN")
    with psycopg.connect(dsn) as spis:
        cur = spis.cursor()
        cur.execute("select min(id), max(id) from prawo_miejscowe_budowa.akt_miejscowy")
        lo, hi = cur.fetchone()
    start = time.time()
    for nazwa, zapytanie in (("fakt", FAKT), ("wnioskowanie", WNIOSEK)):
        ruszono = 0
        with psycopg.connect(dsn) as spis:
            i = lo
            while i <= hi:
                with spis.cursor() as cur:
                    cur.execute(zapytanie, (i, min(i + PARTIA - 1, hi), BIEG))
                    ruszono += cur.rowcount
                spis.commit()
                i += PARTIA
        print(f"{nazwa}: ruszono {ruszono} aktow, czas {time.time()-start:.0f}s", flush=True)


if __name__ == "__main__":
    main()
