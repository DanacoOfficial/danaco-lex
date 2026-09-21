#!/usr/bin/env python3
"""Tekst aktów samorządów zawodowych w bazie (`samorzady_budowa.tresc`) wyrównany do pliku składu.

Próba z 19.09.2026: w ok. 27 % aktów tekst bazy różni się od pliku składu `zrodla/akty/SamorzadZaw/…` — baza niesie
surowy OCR z „$” w miejscu „§”, a plik składu przeszedł później poprawkę paragrafu. Skład jest pierwowzorem, więc
tekst i liczba znaków idą z pliku; stary tekst do rejestru `naprawy.tekst_samorzadow_ze_skladu_20260919`.
Ścieżka pliku: `akt.plik_skladu` z przedrostkiem sprzed przebudowy (`zrodla/00-tekst-jednolity/`) zamienionym na
`zrodla/akty/`.

    python-lex baza/naprawy/107_tekst_samorzadow_ze_skladu.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
REJESTR = "naprawy.tekst_samorzadow_ze_skladu_20260919"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby = Counter()
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (akt_id bigint PRIMARY KEY, stara_tresc text,"
                      " kiedy timestamptz NOT NULL DEFAULT now())")
        for akt_id, plik, stara in c.execute("""SELECT a.id, a.plik_skladu, t.tresc FROM samorzady_budowa.akt a
                                               JOIN samorzady_budowa.tresc t ON t.akt_id = a.id""").fetchall():
            p = KORZEN / (plik or "").replace("zrodla/00-tekst-jednolity/", "zrodla/akty/")
            if not plik or not p.exists():
                liczby["brak-pliku"] += 1
                continue
            nowa = p.read_text(encoding="utf-8")
            if nowa == stara:
                liczby["zgodny"] += 1
                continue
            liczby["wymiana"] += 1
            if w.wykonaj:
                c.execute(f"INSERT INTO {REJESTR} VALUES (%s, %s) ON CONFLICT DO NOTHING", (akt_id, stara))
                c.execute("UPDATE samorzady_budowa.tresc SET tresc = %s, znakow = %s WHERE akt_id = %s",
                          (nowa, len(nowa), akt_id))
    print(dict(liczby))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
