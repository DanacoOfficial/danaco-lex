#!/usr/bin/env python3
"""Tekst aktu UE w bazie (`prawo_ue_budowa.tekst_aktu`) wyrównany do pliku składu po wymianie pliku (naprawa 67).

Naprawa 67 zastąpiła w składzie pliki prawa UE, w których zamiast tekstu stały bajty obrazka (miliony krzaków),
tekstem z CELLAR; baza niosła dalej stary tekst. Tu: tekst i liczba znaków z pliku składu, stary wiersz do rejestru
`naprawy.tekst_ue_ze_skladu_20260919`. Wejście: pliki DzUrzUE wymienione 19.09.2026 wedle
`ewidencja/akty/POCHODZENIE-v2.tsv` (narzędzie 67).

    python-lex baza/naprawy/103_tekst_ue_ze_skladu.py [--wykonaj] [--pliki LISTA]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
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
REJESTR = "naprawy.tekst_ue_ze_skladu_20260919"
RX = re.compile(r"^DzUrzUE_\d{4}_(.+)\.txt$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--pliki", type=Path, help="lista ścieżek plików DzUrzUE zamiast wpisów naprawy 67 (np. po naprawie 116)")
    w = a.parse_args()
    pliki = {}
    if w.pliki:
        pliki = {Path(s).name: KORZEN / s for s in w.pliki.read_text(encoding="utf-8").split()}
    for wiersz in ([] if w.pliki else POCHODZENIE.read_text(encoding="utf-8").splitlines()):
        c = wiersz.split("\t")
        if len(c) > 5 and c[1] == "DzUrzUE" and c[4].startswith("67_") and c[5].startswith("2026-09-19"):
            pliki[c[0]] = KORZEN / c[2]
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (akt_id bigint PRIMARY KEY, stara_tresc text, stare_znakow integer,"
                      " kiedy timestamptz NOT NULL DEFAULT now())")
        for nazwa, plik in sorted(pliki.items()):
            celex = RX.match(nazwa)[1].replace("_", "/")
            wiersz = c.execute("SELECT a.id, t.tresc FROM prawo_ue_budowa.akt_ue a JOIN prawo_ue_budowa.tekst_aktu t"
                               " ON t.akt_id = a.id WHERE a.celex = %s", (celex,)).fetchone()
            if wiersz is None or not plik.exists():
                print(f"brak wiersza albo pliku: {nazwa}")
                continue
            nowy = plik.read_text(encoding="utf-8")
            print(f"{'bez zmian' if wiersz[1] == nowy else 'wymiana'}: {celex} {len(wiersz[1])} → {len(nowy)}")
            if wiersz[1] != nowy and w.wykonaj:
                c.execute(f"INSERT INTO {REJESTR} (akt_id, stara_tresc, stare_znakow) SELECT akt_id, tresc, znakow"
                          " FROM prawo_ue_budowa.tekst_aktu WHERE akt_id = %s ON CONFLICT DO NOTHING", (wiersz[0],))
                c.execute("UPDATE prawo_ue_budowa.tekst_aktu SET tresc = %s, znakow = %s WHERE akt_id = %s",
                          (nowy, len(nowy), wiersz[0]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
