#!/usr/bin/env python3
"""Cierpliwe rozszerzenie warunku `wspolne.indeks` o rodzaj `akt_nadzoru`.

Rejestr numerow nie ma chwili ciszy — petle numerowania pisza do niego bez
przerwy, a ALTER TABLE potrzebuje blokady wylacznej. Bez limitu blokady
polecenie ustawia za soba kolejke wszystkich czytelnikow i kladzie usluge
(17.09.2026 tak wlasnie stanela po raz trzeci).

Dlatego pukamy cierpliwie: kazda proba czeka na blokade najwyzej dwie sekundy,
wiec odmowa nikomu nie szkodzi, a bieg wraca co pol minuty przez kilka godzin,
az trafi na przerwe miedzy partiami.
"""
import time

import psycopg

RODZAJE = ("'orzeczenie','akt','jednostka','teza','autoteza','linia','komentarz',"
           "'akt_miejscowy','jednostka_miejscowa','interpretacja','akt_ue','jednostka_ue',"
           "'akt_resortowy','jednostka_resortowa','akt_samorzadu','jednostka_samorzadu',"
           "'akt_nadzoru'")
DSN = "host=127.0.0.1 dbname=lex user=lex_budowa"


def main() -> int:
    for proba in range(1, 721):          # ~6 godzin prob co pol minuty
        try:
            with psycopg.connect(DSN) as db:
                db.execute("SET lock_timeout = '2s'")
                db.execute("ALTER TABLE wspolne.indeks DROP CONSTRAINT indeks_rodzaj_check")
                db.execute("ALTER TABLE wspolne.indeks ADD CONSTRAINT indeks_rodzaj_check "
                           f"CHECK (rodzaj = ANY (ARRAY[{RODZAJE}])) NOT VALID")
                db.commit()
            print(f"warunek rozszerzony w probie {proba}", flush=True)
            return 0
        except psycopg.errors.LockNotAvailable:
            if proba % 20 == 0:
                print(f"proba {proba}: rejestr wciaz zajety", flush=True)
            time.sleep(30)
    print("nie zlapano ciszy na rejestrze", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
