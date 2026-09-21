#!/usr/bin/env python3
"""Komentarze do ustawy o prokuraturze: kropki prowadzące spisu jako ciągi „����” (U+FFFD).

Skan składu 19.09.2026 wieczorem: 140 plików `zrodla/komentarze/prawo-o-prokuraturze/` (i tyle samo wierszy
`pismiennictwo.komentarz`) ma w wierszach odsyłaczy „[tytuł jednostki] ���������� 467” — kropki prowadzące do
numeru strony zamienione przy konwersji na znaki zastępcze (czasem z poprzedzającym znakiem \\x08). Treść nie ginie:
ciąg to ozdobnik. Tu: ciąg (z \\x08) → „…”; stara treść do rejestru `naprawy.komentarze_znaki_zastepcze_20260919`,
stary plik do `zrodla/kwarantanna/2026-09-19-komentarze-znaki-zastepcze/`.

    python-lex baza/naprawy/118_komentarze_znaki_zastepcze.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "komentarze"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-komentarze-znaki-zastepcze"
REJESTR = "naprawy.komentarze_znaki_zastepcze_20260919"
RX = re.compile("\x08?�+")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute("SELECT id, tresc FROM pismiennictwo.komentarz WHERE tresc LIKE '%' || chr(65533) || '%'").fetchall()
        zmiany = [(i, t, RX.sub("…", t)) for i, t in wiersze]
        print(f"komentarzy w bazie: {len(zmiany)}")
        if w.wykonaj and zmiany:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (id bigint PRIMARY KEY, stara_tresc text,"
                      " kiedy timestamptz NOT NULL DEFAULT now())")
            with c.cursor() as k:
                k.executemany(f"INSERT INTO {REJESTR} (id, stara_tresc) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                              [(i, s) for i, s, _ in zmiany])
                k.executemany("UPDATE pismiennictwo.komentarz SET tresc = %s, znakow = length(%s) WHERE id = %s",
                              [(n, n, i) for i, _, n in zmiany])
    pliki = 0
    for plik in sorted(SKLAD.rglob("*.txt")):
        tekst = plik.read_text(encoding="utf-8")
        if "�" not in tekst:
            continue
        pliki += 1
        if w.wykonaj:
            cel = KWARANTANNA / plik.relative_to(SKLAD)
            cel.parent.mkdir(parents=True, exist_ok=True)
            if not cel.exists():
                os.rename(plik, cel)
            plik.write_text(RX.sub("…", tekst), encoding="utf-8")
    print(f"plików składu: {pliki}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
