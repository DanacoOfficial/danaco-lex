#!/usr/bin/env python3
"""Etykiety wektorów autotez — dosypka do kolekcji `lex_tezy_v3`.

Kolekcja powstała 15.09 z samych tez (`pismiennictwo.teza`, 147 003 punkty), zanim
autotezy weszły do bazy. `pismiennictwo.autoteza` ma 67 532 wiersze i ani jednego
punktu w kolekcji — wyszukiwanie znaczeniowe ich nie widzi.

Etykieta składana dokładnie tak, jak w `buduj_etykiety_tez_v3.py` (norma z rozbioru
`pismiennictwo.norma_tezy` → surowy zapis normy → sama treść), więc punkty autotez
leżą w tej samej przestrzeni co punkty tez. Identyfikator punktu to `autoteza.nr`
z `wspolne.indeks` — rozłączny z numerami tez, więc dosypka nie rusza istniejących
punktów.

    python-lex baza/wektory/buduj_etykiety_autotez.py --sucho
    python-lex baza/wektory/buduj_etykiety_autotez.py
    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/licz_wektory_onnx.py autotezy3 8
    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/zasil_autotezy_v3.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

import psycopg

TU = Path(__file__).resolve().parent
sys.path.insert(0, str(TU))

from buduj_etykiety_tez_v3 import (
    DSN,
    LIMIT_ZNAKOW,
    MIN_ZNAKOW,
    W,
    skroc,
    zapis_normy,
)

WYJSCIE = W / "etykiety-autotezy3-v2.jsonl"
METRYKA = W / "METRYKA-etykiety-autotezy3.json"

ZAPYTANIE = """
WITH glowna AS (
    SELECT DISTINCT ON (n.autoteza_id) n.autoteza_id, n.id AS norma_id
      FROM pismiennictwo.norma_tezy n
     WHERE n.autoteza_id IS NOT NULL
       AND EXISTS (SELECT 1 FROM pismiennictwo.norma_tezy_jednostka j
                    WHERE j.norma_tezy_id = n.id)
     ORDER BY n.autoteza_id, (n.stan = 'rozwiazana') DESC, n.bieg DESC, n.id
)
SELECT a.nr, a.orzeczenie_nr, a.teza, a.norma, a.akt_prawny, a.flagi,
       o.sygnatura, o.galaz,
       (SELECT json_agg(json_build_object('numer', j.numer_kanon, 'dopisek', j.dopisek,
                                          'poziom', jj.poziom, 'tytul', ak.tytul)
                        ORDER BY j.czlon, j.id)
          FROM pismiennictwo.norma_tezy_jednostka j
          JOIN akty.jednostka jj ON jj.id = j.jednostka_id
          JOIN akty.akt ak ON ak.id = jj.akt_id
         WHERE j.norma_tezy_id = g.norma_id) AS jednostki
  FROM pismiennictwo.autoteza a
  JOIN orzecznictwo.orzeczenie o ON o.nr = a.orzeczenie_nr
  LEFT JOIN glowna g ON g.autoteza_id = a.id
 WHERE a.nr IS NOT NULL
   AND a.do_publikacji
   AND a.status = 'gotowa'
   AND length(btrim(coalesce(a.teza, ''))) >= %s
 ORDER BY a.nr
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sucho", action="store_true")
    a = ap.parse_args()

    licz: collections.Counter = collections.Counter()
    probka: list[str] = []
    wy = None if a.sucho else WYJSCIE.open("w", encoding="utf-8")
    try:
        with psycopg.connect(DSN, connect_timeout=15) as pol:
            pol.execute("SET statement_timeout = '60min'")
            with pol.cursor(name="autotezy3") as kur:
                kur.itersize = 20_000
                kur.execute(ZAPYTANIE, (MIN_ZNAKOW,))
                for (nr, orz_nr, teza, norma, akt_prawny, flagi,
                     sygnatura, galaz, jednostki) in kur:
                    licz["czytanych"] += 1
                    if "do_ponownej_ekstrakcji" in (flagi or []):
                        licz["pominietych_wstrzymanych"] += 1
                        continue
                    if jednostki:
                        przod, zrodlo = zapis_normy(jednostki, licz), "rozbior"
                    elif norma and norma.strip():
                        przod = " ".join(x for x in (norma.strip(),
                                                     (akt_prawny or "").strip()) if x)
                        zrodlo = "norma-nierozlozona"
                    else:
                        przod, zrodlo = "", "bez-normy"
                    licz[f"norma:{zrodlo}"] += 1
                    tresc = re.sub(r"\*\*\s*Teza\s*\d*\s*:?\s*\*\*\s*:?", " ", teza)
                    tresc = re.sub(r"\s+", " ", tresc.replace("**", "")).strip()
                    if przod:
                        przod = skroc(przod, LIMIT_ZNAKOW // 2)
                        etykieta = f"{przod}: {skroc(tresc, LIMIT_ZNAKOW - len(przod) - 2)}"
                    else:
                        etykieta = skroc(tresc, LIMIT_ZNAKOW)
                    licz["zapisanych"] += 1
                    wiersz = {"nr": nr, "orzeczenie_nr": orz_nr, "etykieta": etykieta,
                              "znakow": len(etykieta), "norma": przod,
                              "norma_zrodlo": zrodlo, "sygnatura": sygnatura or "",
                              "dziedzina": galaz or "", "pochodzenie": "autoteza"}
                    if len(probka) < 10 and licz["zapisanych"] % 6661 == 1:
                        probka.append(etykieta)
                    if wy is not None:
                        wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
    finally:
        if wy is not None:
            wy.close()

    metryka = dict(sorted(licz.items()))
    if not a.sucho:
        METRYKA.write_text(json.dumps(metryka, ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8")
    print(json.dumps({"metryka": metryka, "probka": probka},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
