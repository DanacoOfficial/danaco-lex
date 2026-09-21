#!/usr/bin/env python3
"""Sygnatury ze śmieciami na końcu („I Ns 1923/13:”, „XII Co 9146/13,: -”, „(...):ć zażalenie”, „KIO 2674/”).

Przegląd sygnatur orzeczeń głównych 19.09.2026 (uwaga weryfikatora orzeczeń o nazwach plików uproszczonych szerzej
niż ukośnik i spacja): 12 sygnatur kończy się dwukropkiem, przecinkiem albo urwanym zapisem. W 11 z nich treść
zaczyna się wierszem metryki wydawcy („postanowienie Sąd Okręgowy w Kaliszu 2014-01-21 II Cz 997/13 Stan prawny…”),
a w bazie stoi sygnatura sprawy pierwszej instancji z dwukropkiem z opisu — naprawa 96 ich nie wzięła, bo data
w bazie była inna niż w metryce albo przed nazwą sądu stały dwa słowa („uzasadnienie wyroku”). Tu: sygnatura i data
z wiersza metryki. KIO bez roku w sygnaturze — rok z daty wyroku. Rejestr
`naprawy.sygnatura_ze_smieciami_20260919` (stara sygnatura, jej postać `sygnatura_norm` i data); numery do przebudowy plików:
`ewidencja/orzeczenia/SYGNATURA-ZE-SMIECIAMI-20260919.nr.txt`. Po biegu — naprawa 98 (to samo orzeczenie mogło
już być w bazie pod właściwą sygnaturą).

    python-lex baza/naprawy/115_sygnatura_ze_smieciami.py [--wykonaj]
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
REJESTR = "naprawy.sygnatura_ze_smieciami_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "SYGNATURA-ZE-SMIECIAMI-20260919.nr.txt"
RX_METRYKA = re.compile(r"^\s*(?:[^\d\n]*?)Sąd (?:Okręgowy|Rejonowy|Apelacyjny|Najwyższy)[^\d\n]*?"
                        r"(\d{4}-\d{2}-\d{2}) ((?:[IVXL]+ )?[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+(?: [A-Za-z]+)? \d{1,6}/\d{2}) "
                        r"Stan prawny")
RX_KIO = re.compile(r"^KIO (\d{1,5})/$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute(r"""SELECT nr, sygnatura, data_orzeczenia, tresc FROM orzecznictwo.orzeczenie
                                WHERE duplikat_do IS NULL AND (sygnatura ~ '[^[:alnum:])]\s*$' OR sygnatura ~ '^[^[:alnum:]]'
                                      OR sygnatura ~ '\s(i|oraz|-)\s*$')""").fetchall()
        zmiany = []
        for nr, syg, data, tresc in wiersze:
            m = RX_METRYKA.match(" ".join((tresc or "").split())[:300])
            k = RX_KIO.match(syg)
            if m:
                nowa, nowa_data = m.group(2), m.group(1)
            elif k and data:
                nowa, nowa_data = f"KIO {k.group(1)}/{data.year % 100:02d}", str(data)
            else:
                print(f"  bez zmiany: {nr} {syg!r}")
                continue
            print(f"  {nr}: {syg!r} {data} → {nowa!r} {nowa_data}")
            zmiany.append((nr, syg, data, nowa, nowa_data))
        if not w.wykonaj or not zmiany:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_sygnatura text,"
                  " stara_data date, kiedy timestamptz NOT NULL DEFAULT now(), stara_norm text)")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, stara_sygnatura, stara_data, stara_norm)"
                          " SELECT %s, %s, %s, sygnatura_norm FROM orzecznictwo.orzeczenie WHERE nr = %s"
                          " ON CONFLICT DO NOTHING", [(n, s, d, n) for n, s, d, _, _ in zmiany])
            # sygnatura_norm — jak w naprawie 96: wersaliki, odstępy zwężone.
            k.executemany("UPDATE orzecznictwo.orzeczenie SET sygnatura = %s, sygnatura_norm = %s,"
                          " data_orzeczenia = %s::date WHERE nr = %s",
                          [(s, " ".join(s.upper().split()), d, n) for n, _, _, s, d in zmiany])
    WYKAZ.write_text("".join(f"{n}\n" for n, *_ in zmiany), encoding="utf-8")
    print(f"zapisano: {len(zmiany)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
