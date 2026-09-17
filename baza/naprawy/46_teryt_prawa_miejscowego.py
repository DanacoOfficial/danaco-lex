#!/usr/bin/env python3
"""Przypiecie terytorium dla aktow prawa miejscowego juz stojacych w bazie.

`baza/segmentacja/lokalne_terytorium.py` przypina akt do jednostki TERC podczas
wczytywania, z pliku naglowkow. Akty wczytane wczesniej — zanim rejestr nazw
nauczyl sie Warszawy stolecznej i miejscownika („w Nowym MIESCIE nad Pilica") —
zostaly bez `jednostka_teryt`, przez co filtr terytorialny ich nie widzi.

Ten bieg puszcza te sama funkcje przypiecia na `organ_surowy` z bazy i zapisuje
wynik tylko tam, gdzie pole jest puste. Zapis addytywny, rejestr cofniecia
`naprawy.teryt_przed_20260917` trzyma stan sprzed zapisu.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/46_teryt_prawa_miejscowego.py --na-sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/46_teryt_prawa_miejscowego.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza/segmentacja"))
import lokalne_terytorium as lt  # noqa: E402

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "teryt-prawa-miejscowego-2026-09-17"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--partia", type=int, default=5000)
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    drzewo = lt.DrzewoTerytorialne(lt.domyslny_terc())
    pol = psycopg.connect(DSN, autocommit=False)
    if a.wykonaj:
        pol.execute("""
            CREATE TABLE IF NOT EXISTS naprawy.teryt_przed_20260917 (
                akt_id      bigint      NOT NULL,
                teryt_przed text,
                poziom_przed text,
                teryt_po    text        NOT NULL,
                poziom_po   text        NOT NULL,
                bieg        text        NOT NULL,
                zapisano    timestamptz NOT NULL DEFAULT now(),
                PRIMARY KEY (akt_id, bieg))""")
        pol.commit()

    licznik = collections.Counter()
    powody = collections.Counter()
    start = time.time()
    kursor = pol.cursor(name="teryt_braki")
    kursor.execute("""
        SELECT id, organ_surowy, wojewodztwo, poziom_obowiazywania
          FROM prawo_miejscowe_budowa.akt_miejscowy
         WHERE jednostka_teryt IS NULL AND organ_surowy IS NOT NULL AND organ_surowy <> ''
         ORDER BY id""")
    zapis = pol.cursor()
    partia = []
    for akt_id, organ, woj, poziom in kursor:
        licznik["zbadanych"] += 1
        przypiecie = drzewo.przypnij(organ, woj)
        if not przypiecie.przypiety:
            powody[(przypiecie.powod_kolejki or "?").split(":")[0]] += 1
            continue
        licznik["przypietych"] += 1
        licznik[f"poziom-{przypiecie.poziom}"] += 1
        partia.append((akt_id, poziom, przypiecie.teryt, przypiecie.poziom))
        if a.wykonaj and len(partia) >= a.partia:
            _zapisz(zapis, partia)
            pol.commit()
            partia.clear()
    if a.wykonaj and partia:
        _zapisz(zapis, partia)
        pol.commit()
    kursor.close()

    metryka = {
        "bieg": BIEG,
        "tryb": "wykonaj" if a.wykonaj else "na-sucho",
        **licznik,
        "powody_braku": dict(powody.most_common()),
        "sekund": round(time.time() - start, 1),
        "cofniecie": ("UPDATE prawo_miejscowe_budowa.akt_miejscowy a "
                      "SET jednostka_teryt = r.teryt_przed, poziom_obowiazywania = r.poziom_przed "
                      f"FROM naprawy.teryt_przed_20260917 r WHERE r.akt_id = a.id AND r.bieg = '{BIEG}'"),
    }
    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    return 0


def _zapisz(zapis, partia):
    for akt_id, poziom_przed, teryt, poziom in partia:
        zapis.execute("""
            INSERT INTO naprawy.teryt_przed_20260917
                (akt_id, teryt_przed, poziom_przed, teryt_po, poziom_po, bieg)
            SELECT %s, jednostka_teryt, %s, %s, %s, %s
              FROM prawo_miejscowe_budowa.akt_miejscowy WHERE id = %s
            ON CONFLICT DO NOTHING""",
            (akt_id, poziom_przed, teryt, poziom, BIEG, akt_id))
        zapis.execute("""
            UPDATE prawo_miejscowe_budowa.akt_miejscowy
               SET jednostka_teryt = %s,
                   poziom_obowiazywania = coalesce(poziom_obowiazywania, %s)
             WHERE id = %s AND jednostka_teryt IS NULL""", (teryt, poziom, akt_id))


if __name__ == "__main__":
    raise SystemExit(main())
