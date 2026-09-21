#!/usr/bin/env python3
"""Tezy orzeczeń z pomyłką strony kodowej 1250/1252 („u¿yte”, „okreœlenie”, „tak¿e”).

Skan składu 19.09.2026 wieczorem (po naprawach 84 i 102) znalazł tę pomyłkę jeszcze w sekcji „Teza:” kilku plików SN
z lat 1997–2005 — w bazie w `pismiennictwo.teza` (5 tez: 2 z bazy zastanej, 3 autotezy GPU z zepsutego wejścia).
Treści orzeczeń są czyste. Tu: teza przez mapę naprawy 84 (`popraw`), stara do rejestru
`naprawy.tezy_cp1250_20260919`; numery orzeczeń (głównych) do przebudowy plików:
`ewidencja/orzeczenia/TEZY-CP1250-20260919.nr.txt`.

    python-lex baza/naprawy/117_tezy_cp1250.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
REJESTR = "naprawy.tezy_cp1250_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "TEZY-CP1250-20260919.nr.txt"
WZOR = r"(u¿y|tak¿e|zosta³|nale¿|mo¿e| siê |okreœl|¿e )"
_spec = importlib.util.spec_from_file_location("n84", Path(__file__).with_name("84_kodowanie_cp1250_dzienniki.py"))
n84 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n84)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute("""SELECT t.id, t.orzeczenie_nr, coalesce(o.duplikat_do, o.nr), t.teza
                               FROM pismiennictwo.teza t JOIN orzecznictwo.orzeczenie o ON o.nr = t.orzeczenie_nr
                               WHERE t.duplikat_do IS NULL AND t.teza ~ %s""", (WZOR,)).fetchall()
        zmiany = []
        for tid, onr, glowny, teza in wiersze:
            nowa = n84.popraw(teza)
            print(f"{tid} ({onr}): {teza[:90]!r}\n    → {nowa[:90]!r}")
            if nowa != teza:
                zmiany.append((tid, glowny, teza, nowa))
        if not w.wykonaj or not zmiany:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (teza_id bigint PRIMARY KEY, stara_teza text,"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (teza_id, stara_teza) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                          [(t, s) for t, _, s, _ in zmiany])
            k.executemany("UPDATE pismiennictwo.teza SET teza = %s WHERE id = %s", [(n, t) for t, _, _, n in zmiany])
    WYKAZ.write_text("".join(f"{g}\n" for g in sorted({g for _, g, _, _ in zmiany})), encoding="utf-8")
    print(f"zapisano: {len(zmiany)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
