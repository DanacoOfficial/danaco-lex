#!/usr/bin/env python3
"""Zdjecie znacznika `brak_tekstu_powod` z aktow, ktore tekst maja.

Znacznik mowi, czego u wydawcy nie ma. Po odzyskaniu tresci — OCR-em albo ponownym
pobraniem — nikt go nie zdejmowal, wiec baza podawala akt z trescia jako pusty.
Kazdy bieg, ktory ufa temu polu, omijal takie akty.

Znacznik schodzi wylacznie z aktow, ktore maja tekst przechodzacy prog skladu
(200 znakow niebialych). Akt z trescia ponizej progu znacznik zachowuje — tam
tresci naprawde nie ma.

Poprzednie wartosci ida do `naprawy.powod_braku_zdjety_20260916`; cofniecie to
jeden UPDATE z tej tabeli. Partiami, kazda w osobnej transakcji.

    python-lex baza/naprawy/25_zdejmij_znacznik_braku_tekstu.py --na-sucho
    python-lex baza/naprawy/25_zdejmij_znacznik_braku_tekstu.py --wykonaj [--partia N]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
BIEG = "zdjecie-znacznika-braku-tekstu-20260916"
REJESTR = "naprawy.powod_braku_zdjety_20260916"
PROG = 200

WYBOR = f"""
SELECT a.id, a.brak_tekstu_powod
  FROM akty.akt a
  JOIN akty.akt_tekst t ON t.akt_id = a.id
 WHERE a.brak_tekstu_powod IS NOT NULL
   AND length(regexp_replace(t.tekst, '\\s', '', 'g')) >= {PROG}
 ORDER BY a.id
 LIMIT %s
"""


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--partia", type=int, default=5000)
    a = p.parse_args()
    if not (a.wykonaj or a.na_sucho):
        p.error("podaj --wykonaj albo --na-sucho")

    with psycopg.connect(DSN) as pol:
        with pol.cursor() as kur:
            kur.execute("""
                SELECT a.brak_tekstu_powod, count(*)
                  FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
                 WHERE a.brak_tekstu_powod IS NOT NULL
                   AND length(regexp_replace(t.tekst, '\\s', '', 'g')) >= %s
                 GROUP BY 1 ORDER BY 2 DESC
            """, (PROG,))
            wiersze = kur.fetchall()
        razem = sum(n for _, n in wiersze)
        for powod, n in wiersze:
            log(f"  {powod}: {n}")
        log(f"do zdjecia razem: {razem}")

        with pol.cursor() as kur:
            kur.execute("""
                SELECT count(*) FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
                 WHERE a.brak_tekstu_powod IS NOT NULL
                   AND length(regexp_replace(t.tekst, '\\s', '', 'g')) < %s
            """, (PROG,))
            zostaje = kur.fetchone()[0]
        log(f"zostaje ze znacznikiem (tresc ponizej progu): {zostaje}")

        if a.na_sucho:
            return 0

        with pol.cursor() as kur:
            kur.execute(f"""
                CREATE TABLE IF NOT EXISTS {REJESTR} (
                    akt_id bigint PRIMARY KEY,
                    powod_przed text NOT NULL,
                    bieg text NOT NULL,
                    kiedy timestamptz NOT NULL DEFAULT now()
                )
            """)
        pol.commit()

        zdjete = 0
        while True:
            with pol.cursor() as kur:
                kur.execute(WYBOR, (a.partia,))
                partia = kur.fetchall()
                if not partia:
                    break
                kur.executemany(
                    f"INSERT INTO {REJESTR} (akt_id, powod_przed, bieg) VALUES (%s,%s,%s)"
                    " ON CONFLICT (akt_id) DO NOTHING",
                    [(i, p_, BIEG) for i, p_ in partia])
                kur.execute(
                    "UPDATE akty.akt SET brak_tekstu_powod = NULL WHERE id = ANY(%s)",
                    ([i for i, _ in partia],))
                ruszone = kur.rowcount
            pol.commit()
            if ruszone != len(partia):
                log(f"ROZJAZD: wybrano {len(partia)}, zmieniono {ruszone} — przerywam")
                return 1
            zdjete += ruszone
            log(f"  zdjete {zdjete}/{razem}")

        with pol.cursor() as kur:
            kur.execute("SELECT count(*) FROM akty.akt WHERE brak_tekstu_powod IS NOT NULL")
            po = kur.fetchone()[0]
            kur.execute(f"SELECT count(*) FROM {REJESTR} WHERE bieg = %s", (BIEG,))
            w_rejestrze = kur.fetchone()[0]
        log(f"koniec · zdjete {zdjete} · w rejestrze cofniecia {w_rejestrze}"
            f" · ze znacznikiem zostaje {po}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
