#!/usr/bin/env python3
"""Zdjecie 838 duplikatow aktow miejscowych powstalych przy dwoch biegach naraz.

Dwa biegi ladowania — `prawo-miejscowe-2026-09-16-dobor` i `prawo-miejscowe-domkniecie`
— pracowaly rownolegle nad tym samym materialem. Pominiecie aktu juz wczytanego
sprawdza sie po kluczu, ale akt wczytany przez drugi bieg *w trakcie* przebiegu
pierwszego jest dla niego niewidoczny. Powstalo 838 par o tym samym kluczu.

Wada wyszla nie z komunikatu o bledzie, lecz z kontroli rozjazdu: 838 aktow mialo
numer DanacoLex i nie mialo wiersza w `wspolne.indeks`, bo adres trwaly zajal juz
blizniak. To ten sam ksztalt wady, ktory ta kontrola mialaby wylapywac.

Rozstrzygniecie: **zostaje ten wiersz z pary, ktory ma wpis w rejestrze**, bez
wzgledu na to, ktory bieg go zapisal. Wpis w rejestrze niesie numer DanacoLex,
a numer raz nadany jest adresem trwalym — przepiecie go byloby gorsze niz
zostawienie drugiego wiersza.

Zapis addytywny: usuwane wiersze ida w calosci do `naprawy.duplikaty_miejscowe_20260916`,
cofniecie to jeden INSERT z tej tabeli.

    python-lex baza/naprawy/43_duplikaty_aktow_miejscowych.py --na-sucho
    python-lex baza/naprawy/43_duplikaty_aktow_miejscowych.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
BIEG = "zdjecie-duplikatow-miejscowych-20260916"
REJESTR = "naprawy.duplikaty_miejscowe_20260916"

WYBOR = """
WITH pary AS (
    SELECT klucz FROM prawo_miejscowe_budowa.akt_miejscowy
     GROUP BY klucz HAVING count(*) > 1
), ocena AS (
    SELECT a.id, a.klucz, a.bieg,
           (i.nr IS NOT NULL) AS ma_indeks,
           row_number() OVER (PARTITION BY a.klucz
                              ORDER BY (i.nr IS NOT NULL) DESC, a.id) AS ranga
      FROM prawo_miejscowe_budowa.akt_miejscowy a
      JOIN pary p ON p.klucz = a.klucz
      LEFT JOIN wspolne.indeks i
             ON i.tabela = 'akt_miejscowy' AND i.klucz = a.id
)
SELECT id, klucz, bieg, ma_indeks FROM ocena WHERE ranga > 1
"""


def log(m: str) -> None:
    print(time.strftime("%H:%M:%S"), m, flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--na-sucho", action="store_true")
    a = ap.parse_args()
    if not (a.wykonaj or a.na_sucho):
        ap.error("podaj --wykonaj albo --na-sucho")

    with psycopg.connect(DSN) as pol:
        with pol.cursor() as kur:
            kur.execute(WYBOR)
            do_zdjecia = kur.fetchall()
        log(f"par z duplikatem: {len(do_zdjecia)}")
        z_indeksem = sum(1 for _, _, _, mi in do_zdjecia if mi)
        log(f"  z tego zdejmowanych mimo wpisu w rejestrze: {z_indeksem}"
            f" (powinno byc 0 — inaczej para ma dwa wpisy)")
        wg_biegu: dict[str, int] = {}
        for _, _, bieg, _ in do_zdjecia:
            wg_biegu[bieg] = wg_biegu.get(bieg, 0) + 1
        for bieg, n in sorted(wg_biegu.items()):
            log(f"  {bieg}: {n}")

        if a.na_sucho:
            return 0

        ident = [i for i, _, _, _ in do_zdjecia]
        with pol.cursor() as kur:
            kur.execute(f"""
                CREATE TABLE IF NOT EXISTS {REJESTR} (
                    id bigint PRIMARY KEY,
                    wiersz jsonb NOT NULL,
                    teksty jsonb NOT NULL,
                    bieg text NOT NULL,
                    kiedy timestamptz NOT NULL DEFAULT now()
                )
            """)
        pol.commit()

        zdjete = 0
        for i in range(0, len(ident), 200):
            partia = ident[i:i + 200]
            with pol.cursor() as kur:
                kur.execute(f"""
                    INSERT INTO {REJESTR} (id, wiersz, teksty, bieg)
                    SELECT a.id, to_jsonb(a),
                           jsonb_build_object(
                               'tekst_aktu', coalesce((SELECT jsonb_agg(to_jsonb(t))
                                   FROM prawo_miejscowe_budowa.tekst_aktu t
                                  WHERE t.akt_id = a.id), '[]'::jsonb),
                               'podstawa_prawna', coalesce((SELECT jsonb_agg(to_jsonb(p))
                                   FROM prawo_miejscowe_budowa.podstawa_prawna p
                                  WHERE p.akt_id = a.id), '[]'::jsonb),
                               'akt_miejscowosc', coalesce((SELECT jsonb_agg(to_jsonb(m))
                                   FROM prawo_miejscowe_budowa.akt_miejscowosc m
                                  WHERE m.akt_id = a.id), '[]'::jsonb),
                               'powiazanie_aktu', coalesce((SELECT jsonb_agg(to_jsonb(w))
                                   FROM prawo_miejscowe_budowa.powiazanie_aktu w
                                  WHERE w.akt_id = a.id), '[]'::jsonb)),
                           %s
                      FROM prawo_miejscowe_budowa.akt_miejscowy a
                     WHERE a.id = ANY(%s)
                    ON CONFLICT (id) DO NOTHING
                """, (BIEG, partia))
                for tab in ("podstawa_prawna", "akt_miejscowosc", "powiazanie_aktu",
                            "tekst_aktu"):
                    kur.execute(
                        f"DELETE FROM prawo_miejscowe_budowa.{tab} WHERE akt_id = ANY(%s)",
                        (partia,))
                kur.execute("DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna WHERE akt_id = ANY(%s)",
                            (partia,))
                kur.execute("DELETE FROM prawo_miejscowe_budowa.akt_miejscowy WHERE id = ANY(%s)",
                            (partia,))
                ruszone = kur.rowcount
            pol.commit()
            zdjete += ruszone
            log(f"  zdjete {zdjete}/{len(ident)}")

        with pol.cursor() as kur:
            kur.execute("""
                SELECT count(*) FROM (SELECT klucz FROM prawo_miejscowe_budowa.akt_miejscowy
                                       GROUP BY klucz HAVING count(*) > 1) x
            """)
            zostalo = kur.fetchone()[0]
            kur.execute("SELECT count(*) FROM prawo_miejscowe_budowa.akt_miejscowy")
            aktow = kur.fetchone()[0]
        log(f"koniec · zdjete {zdjete} · duplikatow zostalo {zostalo} · aktow {aktow}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
