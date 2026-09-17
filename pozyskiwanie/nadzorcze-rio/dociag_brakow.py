#!/usr/bin/env python3
"""Dociag tresci dla pozycji nadzoru, ktore maja metryke w bazie, a nie maja pliku.

Bieg zbiorczy konczyl te pozycje stanem `brak`: HTML nie przyszedl, a ksiega
dziennika nie zostala pobrana. Tu idziemy wylacznie po nich, wielu wydawcow
naraz, i powtarzamy runde, dopoki cokolwiek przybywa.

Ksiega trafia na dysk raz; rozciecie na akty nalezy do `rozetnij_ksiegi.py`.

    python3 pozyskiwanie/nadzorcze-rio/dociag_brakow.py
"""
from __future__ import annotations

import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import psycopg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pobierz as P
from wspolne import log

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
DZIALY = {"rozstrzygniecie_nadzorcze": "nadzorcze", "uchwala_rio": "rio"}
RUNDY = int(os.environ.get("DANACO_RUNDY", "3"))


def zadania():
    """Pozycje bez pliku, zestawione z metryka z `_wykaz.json` wojewodztwa."""
    wykazy = {}
    for dzial in ("nadzorcze", "rio"):
        for plik in glob.glob(os.path.join(P.CEL, dzial, "*", "_wykaz.json")):
            woj = os.path.basename(os.path.dirname(plik))
            d = json.load(open(plik, encoding="utf-8"))
            wykazy[(dzial, woj)] = d
    with psycopg.connect(DSN) as db:
        braki = db.execute(
            "SELECT rodzaj, wojewodztwo, rok, pozycja FROM nadzor_budowa.akt_nadzoru "
            "WHERE plik_zrodlowy IS NULL").fetchall()
    szukane = {(DZIALY[r], w, rok, poz) for r, w, rok, poz in braki}
    for (dzial, woj), d in wykazy.items():
        for p in d.get("pozycje", []):
            rok, poz = p.get("Year"), p.get("Position")
            if rok and poz and (dzial, woj, int(rok), int(poz)) in szukane:
                yield (f"https://{d['host']}/", d["kod"],
                       f"{P.CEL}/{dzial}/{woj}", p)


def main() -> None:
    praca = list(zadania())
    log("pozycji do dociagu:", len(praca))
    for runda in range(1, RUNDY + 1):
        licz: dict[str, int] = {}
        with ThreadPoolExecutor(int(os.environ.get("DANACO_WATKI", "16"))) as ex:
            for stan in ex.map(lambda z: P.jedna(z[0], z[1], z[2], z[3]), praca):
                licz[stan] = licz.get(stan, 0) + 1
        log("runda", runda, licz)
        if not (licz.get("html", 0) or licz.get("pdf", 0) or licz.get("ksiega", 0)):
            break
    log("KONIEC DOCIAGU")


if __name__ == "__main__":
    main()
