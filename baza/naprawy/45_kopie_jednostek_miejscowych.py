#!/usr/bin/env python3
"""Zdjęcie powtórzonych jednostek prawa miejscowego wstawionych drugim rozbiorem.

Pomiar (dokumentacja/POWTORZONE-JEDNOSTKI-MIEJSCOWE.md): 14 624 grupy, w których
akt ma dwie jednostki o tej samej ścieżce i tej samej kolejności, a treść w parze
jest identyczna co do odcisku md5 we wszystkich 14 624 grupach. To ślad rozbioru
puszczonego po tym samym akcie drugi raz, nie dwa różne przepisy.

Warunek zdjęcia — obie części muszą być spełnione, inaczej grupa zostaje:

1. treść korzenia zachowanego i kopii identyczna co do md5;
2. poddrzewa obu korzeni mają **identyczny zbiór** par (ścieżka, odcisk treści)
   — czyli kopia nie niesie ani jednej jednostki, której nie ma pod zachowanym
   korzeniem. Bez tego sprawdzianu zdjęcie poddrzewa zabrałoby treść.

Zachowujemy zawsze jednostkę o najmniejszym `id` (najwcześniej wstawioną).
Zdjęte wiersze lądują w rejestrze `naprawy.jednostki_kopie_zdjete_20260917`
w całości jako jsonb, razem z wpisami rejestru numerów; cofnięcie to wstawienie
ich z powrotem.

    python3 baza/naprawy/45_kopie_jednostek_miejscowych.py --na-sucho
    python3 baza/naprawy/45_kopie_jednostek_miejscowych.py --wykonaj
"""
from __future__ import annotations

import argparse
import os

import psycopg

REJESTR = """
CREATE TABLE IF NOT EXISTS naprawy.jednostki_kopie_zdjete_20260917 (
  id bigint PRIMARY KEY,
  akt_id bigint NOT NULL,
  wiersz jsonb NOT NULL,
  wpis_indeksu jsonb,
  zdjeto timestamptz NOT NULL DEFAULT now())
"""

# Korzenie-kopie: drugie i dalsze wystąpienie (ścieżka + kolejność) w akcie.
KOPIE = """
CREATE TEMP TABLE kopie ON COMMIT DROP AS
WITH grupy AS (
  SELECT akt_id, sciezka, kolejnosc
    FROM prawo_miejscowe_budowa.jednostka_redakcyjna
   WHERE poziom IN ('paragraf','zalacznik')
   GROUP BY 1,2,3 HAVING count(*) > 1),
ponumerowane AS (
  SELECT j.id, j.akt_id, j.tekst,
         first_value(j.id) OVER (PARTITION BY j.akt_id, j.sciezka, j.kolejnosc
                                 ORDER BY j.id) AS zachowany,
         row_number() OVER (PARTITION BY j.akt_id, j.sciezka, j.kolejnosc
                            ORDER BY j.id) AS lp
    FROM prawo_miejscowe_budowa.jednostka_redakcyjna j
    JOIN grupy g ON g.akt_id = j.akt_id AND g.sciezka = j.sciezka
                AND g.kolejnosc = j.kolejnosc)
SELECT id, akt_id, zachowany FROM ponumerowane WHERE lp > 1
"""

# Poddrzewo korzenia: jednostka i wszystko, co pod nią wisi.
PODDRZEWO = """
CREATE TEMP TABLE poddrzewa ON COMMIT DROP AS
WITH RECURSIVE w AS (
  SELECT k.id AS korzen, j.id, j.sciezka, md5(j.tekst) AS odcisk
    FROM kopie k JOIN prawo_miejscowe_budowa.jednostka_redakcyjna j ON j.id = k.id
  UNION ALL
  SELECT w.korzen, d.id, d.sciezka, md5(d.tekst)
    FROM w JOIN prawo_miejscowe_budowa.jednostka_redakcyjna d ON d.rodzic_id = w.id),
z AS (
  SELECT k.zachowany AS korzen, j.id, j.sciezka, md5(j.tekst) AS odcisk
    FROM kopie k JOIN prawo_miejscowe_budowa.jednostka_redakcyjna j ON j.id = k.zachowany
  UNION ALL
  SELECT z.korzen, d.id, d.sciezka, md5(d.tekst)
    FROM z JOIN prawo_miejscowe_budowa.jednostka_redakcyjna d ON d.rodzic_id = z.id)
SELECT * FROM (
  SELECT k.id AS kopia, k.zachowany,
         (SELECT array_agg(w.sciezka || ':' || w.odcisk ORDER BY w.sciezka, w.odcisk)
            FROM w WHERE w.korzen = k.id) AS ksztalt_kopii,
         (SELECT array_agg(z.sciezka || ':' || z.odcisk ORDER BY z.sciezka, z.odcisk)
            FROM z WHERE z.korzen = k.zachowany) AS ksztalt_zachowanego
    FROM kopie k) x
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wykonaj", action="store_true")
    a = ap.parse_args()
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol, pol.cursor() as kur:
        kur.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        kur.execute(REJESTR)
        kur.execute(KOPIE)
        kur.execute(PODDRZEWO)
        kur.execute("""SELECT count(*) FILTER (WHERE ksztalt_kopii = ksztalt_zachowanego),
                              count(*) FILTER (WHERE ksztalt_kopii IS DISTINCT FROM ksztalt_zachowanego)
                         FROM poddrzewa""")
        zgodne, rozne = kur.fetchone()
        print(f"kopii razem: {zgodne + rozne} · poddrzewo zgodne: {zgodne} · "
              f"poddrzewo różne (zostaje): {rozne}", flush=True)
        if not a.wykonaj:
            pol.rollback()
            return 0
        kur.execute("""
        CREATE TEMP TABLE do_zdjecia ON COMMIT DROP AS
        WITH RECURSIVE w AS (
          SELECT p.kopia AS korzen, j.id FROM poddrzewa p
            JOIN prawo_miejscowe_budowa.jednostka_redakcyjna j ON j.id = p.kopia
           WHERE p.ksztalt_kopii = p.ksztalt_zachowanego
          UNION ALL
          SELECT w.korzen, d.id FROM w
            JOIN prawo_miejscowe_budowa.jednostka_redakcyjna d ON d.rodzic_id = w.id)
        SELECT DISTINCT id FROM w""")
        kur.execute("SELECT count(*) FROM do_zdjecia")
        ile = kur.fetchone()[0]
        print(f"wierszy do zdjęcia wraz z poddrzewami: {ile}", flush=True)
        kur.execute("""
        INSERT INTO naprawy.jednostki_kopie_zdjete_20260917 (id, akt_id, wiersz, wpis_indeksu)
        SELECT j.id, j.akt_id, to_jsonb(j), to_jsonb(i)
          FROM prawo_miejscowe_budowa.jednostka_redakcyjna j
          JOIN do_zdjecia d ON d.id = j.id
          LEFT JOIN wspolne.indeks i ON i.schemat='prawo_miejscowe_budowa'
                                    AND i.tabela='jednostka_redakcyjna' AND i.klucz=j.id
        ON CONFLICT (id) DO NOTHING""")
        kur.execute("""DELETE FROM wspolne.indeks i USING do_zdjecia d
                        WHERE i.schemat='prawo_miejscowe_budowa'
                          AND i.tabela='jednostka_redakcyjna' AND i.klucz=d.id""")
        usuniete_indeks = kur.rowcount
        kur.execute("""DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna j
                        USING do_zdjecia d WHERE j.id = d.id""")
        usuniete = kur.rowcount
        pol.commit()
        print(f"zdjęte jednostki: {usuniete} · wpisy rejestru numerów: {usuniete_indeks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
