#!/usr/bin/env python3
"""Sygnatura orzeczenia odczytana z naglowka tresci.

598 orzeczen nie ma sygnatury, choc ma tresc — a sygnatura stoi w pierwszym
wierszu dokumentu: `Sygn. akt KIO/130210`, `Sygn. akt II CSK 123/45`. Bez niej
orzeczenia nie da sie ani zacytowac, ani odszukac po adresie, ani powiazac
z tezą.

Bierzemy **wylacznie zapis jawnie oznaczony** jako sygnatura (`Sygn. akt`,
`Sygnatura akt`, `sygn. akt`) z pierwszych 600 znakow. Nie zgadujemy po samym
ksztalcie napisu — w tresci orzeczenia roi sie od sygnatur spraw powolanych,
a wpisanie cudzej sygnatury jest gorsze niz jej brak.

Zapis addytywny, rejestr cofniecia `naprawy.sygnatura_orzeczenia_20260917`.

    python3 baza/naprawy/53_sygnatury_orzeczen_z_tresci.py --na-sucho
    python3 baza/naprawy/53_sygnatury_orzeczen_z_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
import re

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "sygnatura-orzeczenia-2026-09-17"
WZ = re.compile(r"Sygn(?:atura)?\.?\s+akt[:\s]+([A-ZĄĆĘŁŃÓŚŹŻa-z0-9IVXLC/\-\. ]{3,40}?)"
                r"(?=\s{2,}|\s*[\r\n]|\s+(?:WYROK|POSTANOWIENIE|UZASADNIENIE|Dnia)\b|$)",
                re.IGNORECASE)


def sygnatura_z_tresci(tresc: str) -> str | None:
    m = WZ.search((tresc or "")[:600])
    if not m:
        return None
    s = " ".join(m.group(1).split()).strip(" .-")
    return s if 3 <= len(s) <= 40 and any(z.isdigit() for z in s) else None


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        wiersze = db.execute(
            "SELECT nr, left(tresc, 600) FROM orzecznictwo.orzeczenie "
            "WHERE (sygnatura IS NULL OR btrim(sygnatura) = '') "
            "  AND coalesce(znakow_tresci, 0) > 0").fetchall()
        dobre = [(nr, s) for nr, t in wiersze if (s := sygnatura_z_tresci(t))]
        print(f"bez sygnatury z trescia: {len(wiersze)}   odczytane: {len(dobre)}")
        if dobre[:3]:
            print("  probki:", dobre[:3])
        if not w.wykonaj or not dobre:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.sygnatura_orzeczenia_20260917
                      (nr bigint PRIMARY KEY, sygnatura_po text, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.sygnatura_orzeczenia_20260917 "
                            "VALUES (%s,%s,%s) ON CONFLICT (nr) DO NOTHING",
                            [(nr, s, BIEG) for nr, s in dobre])
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET sygnatura = %s "
                            "WHERE nr = %s AND (sygnatura IS NULL OR btrim(sygnatura) = '')",
                            [(s, nr) for nr, s in dobre])
        db.commit()
        print(f"wpisano: {len(dobre)}")


if __name__ == "__main__":
    main()
