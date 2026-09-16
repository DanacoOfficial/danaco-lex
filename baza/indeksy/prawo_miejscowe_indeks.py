#!/usr/bin/env python3
"""Wpis nowych aktow prawa miejscowego do rejestru `wspolne.indeks`.

Numer DanacoLex akty dostaja juz przy wczytaniu (kolumna `nr` z sekwencji
`wspolne.danacolex_nr_seq`). Ten skrypt dokłada brakujace wiersze rejestru pod
rodzajem `akt_miejscowy`. Zapis jest addytywny i wznawialny - partiami, kazda w
osobnej transakcji, `ON CONFLICT DO NOTHING`.

Cofniecie: DELETE FROM wspolne.indeks WHERE rodzaj = 'akt_miejscowy' AND klucz IN
(SELECT id FROM prawo_miejscowe_budowa.akt_miejscowy WHERE bieg = '<bieg>');
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ladowanie"))
import wspolne as wsp                                               # noqa: E402

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
SCHEMAT = "prawo_miejscowe_budowa"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=5000)
    a = p.parse_args()

    wpisano = 0
    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        # Partie ida po rosnacym `id`, nie po samym LIMIT-cie: partia, ktora w calosci
        # trafi na zajety adres trwaly, wstawia zero wierszy, a mimo to petla musi ruszyc
        # dalej. Przerwanie na zerowym `rowcount` gubilo reszte aktow bez numeru.
        ostatni = 0
        while True:
            with baza.cursor() as kur:
                kur.execute(
                    f"""SELECT m.id, m.nr,
                               '/akty-miejscowe/' || m.wojewodztwo || '/' || m.rok
                               || '/' || m.pozycja
                        FROM {SCHEMAT}.akt_miejscowy m
                        LEFT JOIN wspolne.indeks i
                          ON i.schemat = %s AND i.tabela = 'akt_miejscowy' AND i.klucz = m.id
                        WHERE m.nr IS NOT NULL AND i.nr IS NULL AND m.id > %s
                        ORDER BY m.id LIMIT %s""",
                    (SCHEMAT, ostatni, a.partia),
                )
                partia = kur.fetchall()
            if not partia:
                break
            with baza.cursor() as kur:
                kur.executemany(
                    "INSERT INTO wspolne.indeks "
                    "(nr, rodzaj, schemat, tabela, klucz, adres_trwaly) "
                    "VALUES (%s, 'akt_miejscowy', %s, 'akt_miejscowy', %s, %s) "
                    "ON CONFLICT DO NOTHING",
                    [(nr, SCHEMAT, ident, adres) for ident, nr, adres in partia],
                )
                n = kur.rowcount
            baza.commit()
            ostatni = partia[-1][0]
            wpisano += max(n or 0, 0)
            print(f"wpisano {wpisano}, ostatni id {ostatni}", flush=True)

        # Kontrola rozjazdu. Dwa stany wygladaja tak samo w prostym zliczeniu,
        # a znacza co innego: akt bez numeru to KOLEJKA (ladowacz jeszcze pracuje),
        # akt z numerem i bez wiersza rejestru to UBYTEK - `ON CONFLICT DO NOTHING`
        # przemilczal zajety adres trwaly. Rozjazd bierze sie z rocznikow
        # archiwalnych: dwa numery dziennika potrafia miec te sama pozycje, wiec
        # adres `/akty-miejscowe/<woj>/<rok>/<poz>` sie powtarza.
        with baza.cursor() as kur:
            stan = wsp.rozjazd_numerowania(kur, SCHEMAT, "akt_miejscowy", "akt_miejscowy")
    print(f"razem {wpisano}")
    print(wsp.opisz_rozjazd(stan, SCHEMAT), flush=True)
    # Kolejka nie jest bledem - bieg konczy sie dobrze. Ubytek jest.
    return 1 if stan["ubytek"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
