#!/usr/bin/env python3
"""Cofnięcie liter wstawionych skryptem 20 — po identyfikatorze biegu.

Kolejność FK: brzmienie → jednostka → indeks → rejestr.
  * akty.brzmienie.jednostka_id → akty.jednostka
  * akty.jednostka.nr           → wspolne.indeks.nr
Usuwa WYŁĄCZNIE wiersze o nr z naprawy.podjednostki_wstawione dla danego biegu,
poziom 'lit'. Zero dotknięcia art/par/ust/pkt.

    /danaco/programy/bin/python-lex baza/naprawy/20_cofniecie_liter.py --bieg lit-... [--wykonaj]
"""
from __future__ import annotations
import argparse, os, psycopg

DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--wykonaj", action="store_true")
    a = ap.parse_args()
    pol = psycopg.connect(DSN)
    with pol.cursor() as k:
        k.execute("""SELECT count(*) FROM naprawy.podjednostki_wstawione r
                     JOIN akty.jednostka j ON j.nr=r.nr
                     WHERE r.bieg=%s AND j.poziom='lit'""", (a.bieg,))
        n = k.fetchone()[0]
        print(f"bieg={a.bieg}: liter do cofnięcia (poziom=lit) = {n}")
        if not a.wykonaj:
            print("PODGLĄD — nic nie usunięto (dodaj --wykonaj)")
            return 0
        # 1) brzmienia dzieci
        k.execute("""DELETE FROM akty.brzmienie b USING naprawy.podjednostki_wstawione r,
                         akty.jednostka j
                     WHERE b.jednostka_id=j.id AND j.nr=r.nr
                       AND r.bieg=%s AND j.poziom='lit'""", (a.bieg,))
        db = k.rowcount
        # 2) jednostki
        k.execute("""DELETE FROM akty.jednostka j USING naprawy.podjednostki_wstawione r
                     WHERE j.nr=r.nr AND r.bieg=%s AND j.poziom='lit'""", (a.bieg,))
        dj = k.rowcount
        # 3) indeks
        k.execute("""DELETE FROM wspolne.indeks i USING naprawy.podjednostki_wstawione r
                     WHERE i.nr=r.nr AND r.bieg=%s""", (a.bieg,))
        di = k.rowcount
        # 4) rejestr
        k.execute("DELETE FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (a.bieg,))
        dr = k.rowcount
    pol.commit()
    print(f"usunięto: brzmienia={db} jednostki={dj} indeks={di} rejestr={dr}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
