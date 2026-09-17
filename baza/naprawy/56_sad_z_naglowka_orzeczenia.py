#!/usr/bin/env python3
"""Konkretny sad odczytany z naglowka orzeczenia.

506 264 orzeczen ma szczebel (SO, SA, SR), ale nie ma wskazania **ktorego**
sadu — kolumna `sad_id` stoi pusta. Bez niej nie da sie odpowiedziec na
pytanie „co orzeka moj sad okregowy", ani zbudowac filtra po sadzie.

Nazwa sadu stoi w komparycji dokumentu: „Sąd Okręgowy w Białymstoku". Slownik
`wspolne.sad` ma 396 sadow z pelnymi nazwami — szukamy najdluzszej nazwy ze
slownika, ktora pada w pierwszych 6 000 znakow tresci.

Dlaczego **najdluzszej**: „Sąd Rejonowy w Bielsku Podlaskim" zawiera w sobie
„Sąd Rejonowy w Bielsku", a sady o nazwach zagniezdzonych istnieja naprawde.
Branie pierwszego trafienia przypisaloby orzeczenia do sadu sasiedniego.

Dodatkowo szczebel nazwy musi zgadzac sie ze szczeblem w kolumnie `organ` —
w uzasadnieniu sadu okregowego pada nazwa sadu rejonowego, od ktorego wniesiono
apelacje, i bez tego sprawdzianu polowa apelacji trafilaby do sadow rejonowych.

Zapis addytywny, rejestr cofniecia `naprawy.sad_orzeczenia_20260917`.

    python3 baza/naprawy/56_sad_z_naglowka_orzeczenia.py --na-sucho
    python3 baza/naprawy/56_sad_z_naglowka_orzeczenia.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
import re

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "sad-orzeczenia-2026-09-17"
OKNO = 6000
PARTIA = 20000
# Slownik sadow nazywa szczeble slowami, orzeczenia — skrotami.
SZCZEBEL = {"apelacyjny": "SA", "okregowy": "SO", "rejonowy": "SR"}


def norma(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        db.execute("SET statement_timeout = '900s'")
        sady = [(i, norma(n), sz) for i, n, sz in db.execute(
            "SELECT id, nazwa, szczebel FROM wspolne.sad WHERE nazwa IS NOT NULL")]
        # Najdluzsze nazwy najpierw — inaczej nazwa zagniezdzona wygrywa.
        sady.sort(key=lambda x: -len(x[1]))
        print(f"sadow w slowniku: {len(sady)}")

        dobre: list[tuple[int, int]] = []
        odrzucone = 0
        ostatni = 0
        while True:
            wiersze = db.execute(
                "SELECT nr, organ, left(tresc, %s) FROM orzecznictwo.orzeczenie "
                "WHERE sad_id IS NULL AND organ IN ('SA','SO','SR') "
                "  AND coalesce(znakow_tresci, 0) > 0 AND nr > %s "
                "ORDER BY nr LIMIT %s", (OKNO, ostatni, PARTIA)).fetchall()
            if not wiersze:
                break
            ostatni = wiersze[-1][0]
            for nr, organ, tresc in wiersze:
                glowa = norma(tresc)
                trafienie = next(((i, sz) for i, n, sz in sady if n in glowa), None)
                if not trafienie:
                    continue
                if SZCZEBEL.get(trafienie[1] or "") not in (None, organ):
                    odrzucone += 1
                    continue
                dobre.append((trafienie[0], nr))
            print(f"  przejrzane do nr {ostatni}: dopasowane {len(dobre)}, "
                  f"odrzucone szczeblem {odrzucone}", flush=True)

        print(f"dopasowane: {len(dobre)}   odrzucone szczeblem: {odrzucone}")
        if not w.wykonaj or not dobre:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.sad_orzeczenia_20260917
                      (nr bigint PRIMARY KEY, sad_id bigint, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.sad_orzeczenia_20260917 VALUES (%s,%s,%s) "
                            "ON CONFLICT (nr) DO NOTHING",
                            [(nr, sad, BIEG) for sad, nr in dobre])
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET sad_id = %s "
                            "WHERE nr = %s AND sad_id IS NULL", dobre)
        db.commit()
        print(f"wpisano: {len(dobre)}")


if __name__ == "__main__":
    main()
