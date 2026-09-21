#!/usr/bin/env python3
"""Tekst aktu centralnego w bazie (`akty.akt_tekst`) wyrównany do pliku składu po wymianie pliku.

Po naprawie 82 w składzie Dz.U. i M.P. stoi tekst wydania ogłoszonego w miejsce tekstu ujednoliconego Kancelarii
Sejmu, a baza wciąż niesie stary tekst pod nazwą „tekst ogloszony". Tu: tekst, ścieżka pliku i sposób wydobycia
z pliku składu; stary wiersz do rejestru `naprawy.akt_tekst_ze_skladu_20260919` (cofnięcie w sekundy).

    python-lex baza/naprawy/85_akt_tekst_ze_skladu.py LISTA [--wykonaj]

LISTA: nazwy plików składu (DzU_1997_483.txt, MP_2002_398.txt), po jednej w wierszu.
"""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
REJESTR = "naprawy.akt_tekst_ze_skladu_20260919"
SPOSOB = "z-pliku-skladu-2026-09-19"
RX = re.compile(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (akt_id bigint PRIMARY KEY, tekst text NOT NULL,"
                      " zrodlo_plik text, sposob_wydobycia text, kiedy timestamptz NOT NULL DEFAULT now())")
        for nazwa in w.lista.read_text(encoding="utf-8").split():
            m = RX.match(nazwa)
            eli = f"{'DU' if m[1] == 'DzU' else 'MP'}/{m[2]}/{m[3]}"
            plik = Path("zrodla") / "akty" / m[1] / m[2] / nazwa
            nowy = (KORZEN / plik).read_text(encoding="utf-8")
            wiersz = c.execute("SELECT a.id, t.tekst FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id"
                               " WHERE a.eli = %s", (eli,)).fetchone()
            if wiersz is None:
                print(f"brak wiersza tekstu w bazie: {eli}")
                continue
            akt_id, stary = wiersz
            print(f"{'bez zmian' if stary == nowy else 'wymiana'}: {eli} znaków {len(stary)} → {len(nowy)}")
            if stary == nowy or not w.wykonaj:
                continue
            c.execute(f"INSERT INTO {REJESTR} (akt_id, tekst, zrodlo_plik, sposob_wydobycia) SELECT akt_id, tekst,"
                      " zrodlo_plik, sposob_wydobycia FROM akty.akt_tekst WHERE akt_id = %s ON CONFLICT DO NOTHING", (akt_id,))
            c.execute("UPDATE akty.akt_tekst SET tekst = %s, zrodlo_plik = %s, sposob_wydobycia = %s WHERE akt_id = %s",
                      (nowy, str(plik), SPOSOB, akt_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
