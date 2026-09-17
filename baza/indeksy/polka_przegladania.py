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

POLKI = [
    ("kodeksy", "Kodeksy", 1),
    ("hasla", "Hasła przedmiotowe wydawcy", 2),
    ("terytorium", "Prawo miejscowe po terytorium", 3),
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
    for kod, nazwa, kolejnosc in POLKI:
        pol.execute("INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, kolejnosc, bieg) "
                    "VALUES ('polka', NULL, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                    (kod, nazwa, kolejnosc, BIEG))

    # 1. Kodeksy — skrot wlasny, nie zastepczy adres `DU2026.1046`
    pol.execute("""
        INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, nr, adres, kolejnosc, bieg)
        SELECT 'kodeks', 'kodeksy', a.skrot, coalesce(a.nazwa_potoczna, a.tytul), 1,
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
        SELECT 'haslo', 'hasla', h.id::text, h.nazwa, count(*) FILTER (WHERE a.w_mocy),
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

    if a.wykonaj:
        pol.commit()
    else:
        pol.rollback()
    licznik["tryb"] = "wykonaj" if a.wykonaj else "na-sucho"
    print(json.dumps(licznik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
