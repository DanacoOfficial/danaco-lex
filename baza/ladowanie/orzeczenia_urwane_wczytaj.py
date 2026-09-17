#!/usr/bin/env python3
"""Tresci urwanych orzeczen z dociagu — CBOSA i sn.pl — do bazy.

132 542 orzeczenia maja w bazie sam naglowek: srednio 450 znakow, urwane
w polowie sentencji. Zrodlem byl `wyciag-starej-bazy`, ktory dla tych pozycji
przywiozl metryke zamiast dokumentu.

Dociag idzie dwoma kanalami, kazdy zapisuje plik nazwany numerem DanacoLex:
CBOSA (sady administracyjne) do `zrodla/03-orzecznictwo/cbosa/`, sn.pl do
`dociag-bez-tresci/tresc/urwane-SN/`.

Wpisujemy **tylko wtedy, gdy nowy tekst jest dluzszy od tego, co stoi w bazie** —
dociag ma uzupelniac urwany dokument, nie zastepowac pelnego krotszym.

Zapis addytywny, rejestr cofniecia `naprawy.tresc_urwana_20260917` trzyma
poprzednia dlugosc, wiec kazdy wpis da sie wycofac.

    python3 baza/ladowanie/orzeczenia_urwane_wczytaj.py --na-sucho
    python3 baza/ladowanie/orzeczenia_urwane_wczytaj.py --wykonaj
"""
from __future__ import annotations

import argparse
import glob
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
ZRODLA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
KATALOGI = [os.path.join(ZRODLA, "cbosa"),
            os.path.join(ZRODLA, "dociag-bez-tresci", "tresc", "urwane-SN"),
            os.path.join(ZRODLA, "dociag-bez-tresci", "tresc", "urwane-SO"),
            os.path.join(ZRODLA, "dociag-bez-tresci", "tresc", "urwane-SR"),
            os.path.join(ZRODLA, "dociag-bez-tresci", "tresc", "urwane-SA")]
BIEG = "tresc-urwana-2026-09-17"


def z_dysku() -> dict[int, str]:
    wynik: dict[int, str] = {}
    for katalog in KATALOGI:
        for plik in glob.glob(os.path.join(katalog, "*.txt")):
            nazwa = os.path.basename(plik)[:-4]
            if not nazwa.isdigit():
                continue
            tekst = open(plik, encoding="utf-8", errors="replace").read()
            tekst = tekst.replace("\x00", "").strip()
            if len(tekst) > len(wynik.get(int(nazwa), "")):
                wynik[int(nazwa)] = tekst
    return wynik


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    teksty = z_dysku()
    print(f"dokumentow na dysku: {len(teksty)}")
    if not teksty:
        return
    with psycopg.connect(DSN, autocommit=False) as db:
        maja = {nr: (dl or 0) for nr, dl in db.execute(
            "SELECT nr, znakow_tresci FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)",
            (list(teksty),))}
        do_wpisu = [(nr, t, maja[nr]) for nr, t in teksty.items()
                    if nr in maja and len(t) > maja[nr]]
        print(f"w bazie: {len(maja)}   dluzszych niz zastane: {len(do_wpisu)}")
        if not w.wykonaj or not do_wpisu:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.tresc_urwana_20260917
                      (nr bigint PRIMARY KEY, znakow_przed integer,
                       znakow_po integer, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.tresc_urwana_20260917 "
                            "VALUES (%s,%s,%s,%s) ON CONFLICT (nr) DO NOTHING",
                            [(nr, przed, len(t), BIEG) for nr, t, przed in do_wpisu])
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET tresc = %s, "
                            "znakow_tresci = length(%s) WHERE nr = %s",
                            [(t, t, nr) for nr, t, _ in do_wpisu])
        db.commit()
        print(f"wpisano: {len(do_wpisu)}")


if __name__ == "__main__":
    main()
