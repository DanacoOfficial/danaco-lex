#!/usr/bin/env python3
"""Polka przegladania aktow — drzewo, po ktorym uzytkownik klika bez znajomosci numeru.

Wyszukiwanie po tresci mamy; brakowalo drogi „wchodze i przegladam": kodeksy,
hasla przedmiotowe wydawcy, terytorium. Ta polka to buduje **wylacznie z tego,
co dal wydawca** — zaden akt nie dostaje tu klasyfikacji wymyslonej przez nas:

  * `kodeks`   — akt w mocy ze skrotem wlasnym i slowem „kodeks" w tytule
                 (KC, KPC, KK, KPK, KPA, KP, KSH, KRIO, KW, KKS, KKW, KM, KWyb);
  * `haslo`    — haslo przedmiotowe ISAP (`wspolne.haslo_przedmiotowe`, 2 476
                 pozycji) z liczba aktow w mocy, ktore wydawca nim opisal;
  * `wojewodztwo` — prawo miejscowe po terytorium, z liczba aktow.

Zapis addytywny do `wspolne.polka`; przebudowa kasuje tylko wlasne wiersze biegu.

    python3 baza/indeksy/polka_przegladania.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "polka-przegladania-2026-09-17"

TABELA = """
CREATE TABLE IF NOT EXISTS wspolne.polka (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    poziom    text   NOT NULL,          -- polka | kodeks | haslo | wojewodztwo
    rodzic    text,                     -- kod polki nadrzednej
    kod       text   NOT NULL,
    nazwa     text   NOT NULL,
    aktow     bigint NOT NULL DEFAULT 0,
    nr        bigint,                   -- numer DanacoLex, gdy wezel jest aktem
    adres     text,                     -- adres trwaly, gdy wezel jest aktem
    kolejnosc integer NOT NULL DEFAULT 0,
    bieg      text   NOT NULL,
    UNIQUE (poziom, kod))
"""

# Drzewo ma trzy pietra, nie jedno klikniecie do kodeksu:
#   prawo krajowe / miejscowe / UE / resortowe / samorzadowe
#     -> dziedziny (hasla wydawcy), rodzaje aktow, ustawy kodeksowe
#       -> akt -> jednostka
POLKI = [
    ("prawo-krajowe", "Prawo krajowe — Dziennik Ustaw i Monitor Polski", 1, None),
    ("prawo-miejscowe", "Prawo miejscowe", 2, None),
    ("prawo-ue", "Prawo Unii Europejskiej", 3, None),
    ("dzienniki-resortowe", "Dzienniki urzędowe ministrów i urzędów centralnych", 4, None),
    ("samorzady-zawodowe", "Samorządy zawodowe", 5, None),
    ("nadzor", "Nadzór nad samorządem terytorialnym", 6, None),
    ("krajowe-dziedziny", "Dziedziny prawa", 1, "prawo-krajowe"),
    ("krajowe-rodzaje", "Rodzaje aktów", 2, "prawo-krajowe"),
    ("krajowe-kodeksy", "Ustawy kodeksowe", 3, "prawo-krajowe"),
    ("terytorium", "Województwa", 1, "prawo-miejscowe"),
    ("miejscowe-rodzaje", "Rodzaje aktów", 2, "prawo-miejscowe"),
    ("ue-rodzaje", "Rodzaje aktów", 1, "prawo-ue"),
    ("resortowe-publikatory", "Publikatory", 1, "dzienniki-resortowe"),
    ("samorzady-izby", "Izby i samorządy", 1, "samorzady-zawodowe"),
    ("nadzor-rodzaje", "Rodzaje rozstrzygnięć", 1, "nadzor"),
    ("nadzor-wojewodztwa", "Województwa", 2, "nadzor"),
]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()

    pol = psycopg.connect(DSN, autocommit=False)
    pol.execute(TABELA)
    pol.execute("GRANT SELECT ON wspolne.polka TO lex_odczyt")
    pol.commit()
    if a.wykonaj:
        pol.execute("DELETE FROM wspolne.polka WHERE bieg = %s", (BIEG,))

    licznik = {}
    for kod, nazwa, kolejnosc, rodzic in POLKI:
        pol.execute("INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, kolejnosc, bieg) "
                    "VALUES ('polka', %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                    (rodzic, kod, nazwa, kolejnosc, BIEG))

    # 1. Kodeksy — skrot wlasny, nie zastepczy adres `DU2026.1046`
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, nr, adres, kolejnosc, bieg)
        SELECT 'kodeks', 'krajowe-kodeksy', a.skrot, a.tytul, 1,
               a.nr, i.adres_trwaly, row_number() OVER (ORDER BY a.skrot), %s
          FROM akty.akt a
          LEFT JOIN wspolne.indeks i ON i.schemat='akty' AND i.tabela='akt' AND i.klucz=a.id
         WHERE a.w_mocy AND a.skrot IS NOT NULL AND a.skrot !~ '^DU[0-9]'
           AND (a.tytul ILIKE '%%kodeks%%' OR a.nazwa_potoczna ILIKE '%%kodeks%%')
        ON CONFLICT DO NOTHING""", (BIEG,))
    licznik["kodeksow"] = pol.execute(
        "SELECT count(*) FROM wspolne.polka WHERE poziom='kodeks'").fetchone()[0]

    # 2. Hasla przedmiotowe — licznik po aktach w mocy
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'haslo', 'krajowe-dziedziny', h.id::text, h.nazwa, count(*) FILTER (WHERE a.w_mocy),
               row_number() OVER (ORDER BY count(*) FILTER (WHERE a.w_mocy) DESC), %s
          FROM wspolne.haslo_przedmiotowe h
          JOIN akty.akt_haslo ah ON ah.haslo_id = h.id
          JOIN akty.akt a ON a.id = ah.akt_id
         GROUP BY h.id, h.nazwa
        HAVING count(*) FILTER (WHERE a.w_mocy) > 0
        ON CONFLICT DO NOTHING""", (BIEG,))
    licznik["hasel"] = pol.execute(
        "SELECT count(*) FROM wspolne.polka WHERE poziom='haslo'").fetchone()[0]

    # 3. Terytorium — prawo miejscowe po wojewodztwie
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'wojewodztwo', 'terytorium', wojewodztwo, initcap(wojewodztwo), count(*),
               row_number() OVER (ORDER BY wojewodztwo), %s
          FROM prawo_miejscowe_budowa.akt_miejscowy
         GROUP BY wojewodztwo
        ON CONFLICT DO NOTHING""", (BIEG,))
    licznik["wojewodztw"] = pol.execute(
        "SELECT count(*) FROM wspolne.polka WHERE poziom='wojewodztwo'").fetchone()[0]

    # 4. Rodzaje aktow — wprost ze slownika wydawcy (`akty.akt.typ`)
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'rodzaj', 'krajowe-rodzaje', lower(typ), typ, count(*) FILTER (WHERE w_mocy),
               row_number() OVER (ORDER BY count(*) DESC), %s
          FROM akty.akt WHERE typ IS NOT NULL AND typ <> '' GROUP BY typ
        ON CONFLICT DO NOTHING""", (BIEG,))
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'rodzaj-miejscowy', 'miejscowe-rodzaje', typ, initcap(typ), count(*),
               row_number() OVER (ORDER BY count(*) DESC), %s
          FROM prawo_miejscowe_budowa.akt_miejscowy WHERE typ IS NOT NULL AND typ <> ''
         GROUP BY typ ON CONFLICT DO NOTHING""", (BIEG,))
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'rodzaj-ue', 'ue-rodzaje', rodzaj, initcap(rodzaj), count(*),
               row_number() OVER (ORDER BY count(*) DESC), %s
          FROM prawo_ue_budowa.akt_ue WHERE rodzaj IS NOT NULL AND rodzaj <> ''
         GROUP BY rodzaj ON CONFLICT DO NOTHING""", (BIEG,))
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'publikator', 'resortowe-publikatory', p.kod_eli, p.nazwa, count(r.id),
               row_number() OVER (ORDER BY count(r.id) DESC), %s
          FROM dzienniki_resortowe_budowa.publikator p
          LEFT JOIN dzienniki_resortowe_budowa.akt_resortowy r ON r.publikator_id = p.id
         GROUP BY p.kod_eli, p.nazwa ON CONFLICT DO NOTHING""", (BIEG,))
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'samorzad', 'samorzady-izby', samorzad, upper(samorzad), count(*),
               row_number() OVER (ORDER BY count(*) DESC), %s
          FROM samorzady_budowa.akt GROUP BY samorzad ON CONFLICT DO NOTHING""", (BIEG,))
    for poziom, klucz in (("rodzaj", "rodzajow_krajowych"), ("rodzaj-miejscowy", "rodzajow_miejscowych"),
                          ("rodzaj-ue", "rodzajow_ue"), ("publikator", "publikatorow"),
                          ("samorzad", "samorzadow")):
        licznik[klucz] = pol.execute(
            "SELECT count(*) FROM wspolne.polka WHERE poziom=%s", (poziom,)).fetchone()[0]

    # Nadzor nad samorzadem: rozstrzygniecia nadzorcze wojewodow i uchwaly
    # kolegiow RIO. Dwa piora podzialu — rodzaj rozstrzygniecia i wojewodztwo —
    # bo prawnik pyta albo „co uchylil wojewoda", albo „co sie dzialo u nas".
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'rodzaj-nadzoru', 'nadzor-rodzaje', rodzaj,
               CASE rodzaj WHEN 'rozstrzygniecie_nadzorcze'
                             THEN 'Rozstrzygnięcia nadzorcze wojewodów'
                           ELSE 'Uchwały kolegiów regionalnych izb obrachunkowych' END,
               count(*), row_number() OVER (ORDER BY count(*) DESC), %s
          FROM nadzor_budowa.akt_nadzoru GROUP BY rodzaj
        ON CONFLICT DO NOTHING""", (BIEG,))
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
        SELECT 'wojewodztwo-nadzoru', 'nadzor-wojewodztwa', wojewodztwo,
               initcap(replace(wojewodztwo, '-', ' ')), count(*),
               row_number() OVER (ORDER BY count(*) DESC), %s
          FROM nadzor_budowa.akt_nadzoru GROUP BY wojewodztwo
        ON CONFLICT DO NOTHING""", (BIEG,))
    licznik["nadzoru"] = pol.execute(
        "SELECT count(*) FROM wspolne.polka WHERE poziom LIKE '%%nadzoru'").fetchone()[0]

    # Licznik na polce: dla galezi — ile aktow jest w tej galezi (nie suma dzieci,
    # bo akt wisi pod kilkoma haslami naraz i suma klamalaby), dla polek srodkowych
    # — ile pozycji ma polka.
    for kod, zapytanie in (
            ("prawo-krajowe", "SELECT count(*) FROM akty.akt"),
            ("prawo-miejscowe", "SELECT count(*) FROM prawo_miejscowe_budowa.akt_miejscowy"),
            ("prawo-ue", "SELECT count(*) FROM prawo_ue_budowa.akt_ue"),
            ("dzienniki-resortowe", "SELECT count(*) FROM dzienniki_resortowe_budowa.akt_resortowy"),
            ("samorzady-zawodowe", "SELECT count(*) FROM samorzady_budowa.akt"),
            ("nadzor", "SELECT count(*) FROM nadzor_budowa.akt_nadzoru")):
        pol.execute("UPDATE wspolne.polka SET aktow = (" + zapytanie + ") WHERE kod = %s", (kod,))
    pol.execute("""
        UPDATE wspolne.polka p SET aktow = s.ile
          FROM (SELECT rodzic, count(*) AS ile FROM wspolne.polka
                 WHERE rodzic IS NOT NULL GROUP BY rodzic) s
         WHERE p.kod = s.rodzic AND p.poziom = 'polka' AND p.rodzic IS NOT NULL""")

    if a.wykonaj:
        pol.commit()
    else:
        pol.rollback()
    licznik["tryb"] = "wykonaj" if a.wykonaj else "na-sucho"
    print(json.dumps(licznik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
