#!/usr/bin/env python3
"""Tekst aktu z dziennika ministra albo urzędu centralnego w bazie wyrównany do pliku składu po wymianie (naprawa 66).

19.09.2026 naprawa 66 wymieniła 2 088 plików dzienników resortowych (krzaki, szyfr, cudzy akt pod numerem pozycji)
na tekst pobrany od wydawcy; `dzienniki_resortowe_budowa.tekst_aktu` niosła dalej stary tekst. Tu: tekst, liczba
znaków i źródło z pliku składu (akt wskazany przez katalog publikatora, rok i pozycję); stary wiersz do rejestru
`naprawy.tekst_resortowy_ze_skladu_20260919`. Brak wiersza tekstu przy istniejącym akcie — wstawienie.

    python-lex baza/naprawy/104_tekst_resortowy_ze_skladu.py [--wykonaj] [--pliki LISTA]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
REJESTR = "naprawy.tekst_resortowy_ze_skladu_20260919"
RX = re.compile(r"_(\d{4})_(\d+)\.txt$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--pliki", type=Path, help="lista ścieżek plików (względem projektu) zamiast wpisów naprawy 66")
    w = a.parse_args()
    pliki = set()
    if w.pliki:
        pliki = {KORZEN / s for s in w.pliki.read_text(encoding="utf-8").split()
                 if s.startswith(("zrodla/akty/DzUrzMin/", "zrodla/akty/DzUrzCentr/"))}
    for wiersz in ([] if w.pliki else POCHODZENIE.read_text(encoding="utf-8").splitlines()):
        c = wiersz.split("\t")
        if len(c) > 5 and c[1] in ("DzUrzMin", "DzUrzCentr") and c[4].startswith("66_") and c[5].startswith("2026-09-19"):
            pliki.add(KORZEN / c[2])
    liczby = Counter()
    with psycopg.connect(DSN) as c:
        katalogi = {kat: pid for pid, kat in c.execute("SELECT id, katalog FROM dzienniki_resortowe_budowa.publikator")}
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (akt_id bigint PRIMARY KEY, stary_tekst text,"
                      " kiedy timestamptz NOT NULL DEFAULT now())")
        for plik in sorted(pliki):
            if not plik.exists():
                liczby["plik-nie-istnieje"] += 1
                continue
            m = RX.search(plik.name)
            pid = katalogi.get(plik.parts[-3])
            akt = c.execute("""SELECT a.id, t.tekst FROM dzienniki_resortowe_budowa.akt_resortowy a LEFT JOIN
                               dzienniki_resortowe_budowa.tekst_aktu t ON t.akt_id = a.id
                               WHERE a.publikator_id = %s AND a.rok = %s AND a.pozycja = %s""",
                            (pid, int(m[1]), int(m[2]))).fetchone() if pid else None
            if akt is None:
                liczby["brak-aktu"] += 1
                continue
            nowy = plik.read_text(encoding="utf-8")
            if akt[1] == nowy:
                liczby["zgodny"] += 1
                continue
            liczby["wstawienie" if akt[1] is None else "wymiana"] += 1
            if w.wykonaj:
                c.execute(f"INSERT INTO {REJESTR} (akt_id, stary_tekst) VALUES (%s, %s) ON CONFLICT DO NOTHING", (akt[0], akt[1]))
                c.execute("""INSERT INTO dzienniki_resortowe_budowa.tekst_aktu (akt_id, tekst, liczba_znakow, zrodlo, bieg)
                             VALUES (%s, %s, %s, 'sklad 2026-09-19', '104_tekst_resortowy_ze_skladu')
                             ON CONFLICT (akt_id) DO UPDATE SET tekst = EXCLUDED.tekst, liczba_znakow = EXCLUDED.liczba_znakow,
                             zrodlo = EXCLUDED.zrodlo""", (akt[0], nowy, len(nowy)))
    print(dict(liczby))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
