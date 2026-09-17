#!/usr/bin/env python3
"""Szczebel sadu powszechnego odczytany z repertorium sygnatury.

453 738 orzeczen ma u nas etykiete `powszechny` bez szczebla — jeden worek na
sady rejonowe, okregowe i apelacyjne. Szczebel niesie **repertorium sygnatury**,
czyli czlon miedzy wydzialem rzymskim a numerem sprawy: `I ACa 123/20` to sad
apelacyjny, `IV Ca 45/19` — okregowy, `II Ns 7/21` — rejonowy.

Przypisujemy **tylko repertoria jednoznaczne**. `C`, `K`, `P` i `GC` prowadza
zarowno sady rejonowe, jak i okregowe (ta sama litera, inna wlasciwosc rzeczowa)
— tych nie ruszamy, bo sygnatura ich nie rozroznia. Jawna luka jest lepsza od
polowy orzeczen wpisanych na chybil trafil.

Zapis addytywny: poprzednia wartosc `organ` idzie do rejestru cofniecia
`naprawy.organ_przed_20260917`.

    python3 baza/naprawy/49_szczebel_sadu_z_sygnatury.py --na-sucho
    python3 baza/naprawy/49_szczebel_sadu_z_sygnatury.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "szczebel-sadu-2026-09-17"

# Repertoria jednoznaczne. Zrodlo: rozporzadzenie o biurowosci sadowej i praktyka
# repertoriow — czlon z litera „A" na poczatku to sad apelacyjny, czlony
# odwolawcze (`Ca`, `Ka`, `Pa`, `Ua`, `Ga`) i zazaleniowe (`Cz`, `Kz`, `Gz`, `Pz`,
# `Uz`) prowadzi sad okregowy, `U` (ubezpieczenia spoleczne) — sad okregowy
# jako pierwsza instancja, `Am*` — Sad Ochrony Konkurencji i Konsumentow
# (wydzial Sadu Okregowego w Warszawie), `Ns`, `RC`, `W`, `Nc` — sad rejonowy.
SZCZEBEL = {
    "SA": ["ACA", "AKA", "AUA", "APA", "ACZ", "AGA", "AKZ", "AUZ", "AGZ", "AMA"],
    "SO": ["CA", "KA", "PA", "UA", "GA", "CZ", "KZ", "GZ", "PZ", "UZ", "U", "S",
           "AME", "AMC", "AMT", "AMK", "AMW"],
    "SR": ["NS", "RC", "W", "NC", "CPS", "RNS", "KO", "CO"],
}
# `AMA` to Sad Ochrony Konkurencji i Konsumentow, nie apelacyjny — poprawka niżej.
SZCZEBEL["SA"].remove("AMA")
SZCZEBEL["SO"].append("AMA")

WYDOBYCIE = "substring(sygnatura_norm from '^(?:[IVXLC]+ )?([A-Z]+(?:/[A-Z]+)?)')"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    pol = psycopg.connect(DSN, autocommit=False)
    if a.wykonaj:
        pol.execute("""
            CREATE TABLE IF NOT EXISTS naprawy.organ_przed_20260917 (
                nr bigint PRIMARY KEY, organ_przed text NOT NULL, organ_po text NOT NULL,
                repertorium text, bieg text NOT NULL,
                zapisano timestamptz NOT NULL DEFAULT now())""")
        pol.commit()

    wynik = {}
    for szczebel, repertoria in SZCZEBEL.items():
        ile = pol.execute(
            f"SELECT count(*) FROM orzecznictwo.orzeczenie "
            f" WHERE organ = 'powszechny' AND {WYDOBYCIE} = ANY(%s)", (repertoria,)).fetchone()[0]
        wynik[szczebel] = ile
        if not a.wykonaj:
            continue
        pol.execute(f"""
            INSERT INTO naprawy.organ_przed_20260917 (nr, organ_przed, organ_po, repertorium, bieg)
            SELECT nr, organ, %s, {WYDOBYCIE}, %s FROM orzecznictwo.orzeczenie
             WHERE organ = 'powszechny' AND {WYDOBYCIE} = ANY(%s)
            ON CONFLICT DO NOTHING""", (szczebel, BIEG, repertoria))
        pol.execute(f"""
            UPDATE orzecznictwo.orzeczenie SET organ = %s
             WHERE organ = 'powszechny' AND {WYDOBYCIE} = ANY(%s)""", (szczebel, repertoria))
        pol.commit()

    wynik["zostaje_powszechny"] = pol.execute(
        "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE organ='powszechny'").fetchone()[0]
    wynik["niejednoznaczne_repertoria"] = [
        {"repertorium": r, "orzeczen": n} for r, n in pol.execute(
            f"SELECT {WYDOBYCIE}, count(*) FROM orzecznictwo.orzeczenie "
            f" WHERE organ='powszechny' GROUP BY 1 ORDER BY 2 DESC LIMIT 8").fetchall()]
    wynik["tryb"] = "wykonaj" if a.wykonaj else "na-sucho"
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
