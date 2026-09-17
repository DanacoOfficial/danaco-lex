#!/usr/bin/env python3
"""Nadanie numerow DanacoLex aktom nadzoru nad samorzadem.

Numer bierzemy z `wspolne.danacolex_nr_seq` i wpisujemy do `wspolne.indeks`
pod rodzajem `akt_nadzoru`. Adres trwaly ma postac
`/nadzor/<rodzaj>/<wojewodztwo>/<rok>/<pozycja>` — wyprowadzony z adresu
publikacyjnego wydawcy (wojewodzki dziennik urzedowy), nie z nazwy pliku.

Zapisy addytywne: numerowane sa wylacznie akty, ktore numeru jeszcze nie maja.
Bieg mozna powtarzac — pobieranie trwa i wierszy przybywa.

    python3 baza/indeksy/nadzor_nr.py
    python3 baza/indeksy/nadzor_nr.py --sprawdz
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
SCHEMAT = "nadzor_budowa"
SKROT = {"rozstrzygniecie_nadzorcze": "nadzorcze", "uchwala_rio": "rio"}
PARTIA = 1000


def nadaj() -> int:
    nadane = 0
    with psycopg.connect(DSN) as db:
        while True:
            with db.cursor() as kur:
                kur.execute(
                    f"""SELECT id, rodzaj, wojewodztwo, rok, pozycja
                          FROM {SCHEMAT}.akt_nadzoru
                         WHERE nr IS NULL
                         ORDER BY rodzaj, wojewodztwo, rok, pozycja
                         LIMIT %s""", (PARTIA,))
                partia = kur.fetchall()
                if not partia:
                    break
                for akt_id, rodzaj, woj, rok, pozycja in partia:
                    kur.execute("SELECT nextval('wspolne.danacolex_nr_seq')")
                    nr = kur.fetchone()[0]
                    kur.execute(
                        "INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela,"
                        " klucz, adres_trwaly) VALUES (%s,'akt_nadzoru',%s,'akt_nadzoru',%s,%s)",
                        (nr, SCHEMAT, akt_id,
                         f"/nadzor/{SKROT[rodzaj]}/{woj}/{rok}/{pozycja}"))
                    kur.execute(f"UPDATE {SCHEMAT}.akt_nadzoru SET nr = %s WHERE id = %s",
                                (nr, akt_id))
                    nadane += 1
            db.commit()
            print(f"nadane: {nadane}", flush=True)
    return nadane


def sprawdz() -> int:
    with psycopg.connect(DSN) as db:
        aktow, z_numerem = db.execute(
            f"SELECT count(*), count(nr) FROM {SCHEMAT}.akt_nadzoru").fetchone()
        w_rejestrze = db.execute(
            "SELECT count(*) FROM wspolne.indeks WHERE rodzaj = 'akt_nadzoru'").fetchone()[0]
        # Akt bez numeru to kolejka — ladowacz jeszcze pracuje. Akt z numerem
        # i bez wiersza rejestru to ubytek i wymaga sprawdzenia adresu trwalego.
        ubytek = db.execute(
            f"SELECT count(*) FROM {SCHEMAT}.akt_nadzoru a WHERE a.nr IS NOT NULL "
            "AND NOT EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.nr = a.nr)").fetchone()[0]
    print(f"akty: {aktow}, z numerem: {z_numerem}, w rejestrze: {w_rejestrze}, ubytek: {ubytek}")
    return 1 if ubytek else 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--sprawdz", action="store_true")
    w = a.parse_args()
    if w.sprawdz:
        return sprawdz()
    nadaj()
    return sprawdz()


if __name__ == "__main__":
    raise SystemExit(main())
