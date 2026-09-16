#!/usr/bin/env python3
"""Zbiór odniesienia: 200 zapytań o znanej poprawnej odpowiedzi.

Pytanie powstaje z tytułu przepisu, który w bazie jest; odpowiedzią jest numer
DanacoLex jednostki i aktu. Zbiór mierzy wyszukiwanie przed wektorowaniem i po
nim, a przede wszystkim kaskadę filtrów: dział prawa przypisany zapytaniu jest
działem, z którego wynik ma pochodzić. Wynik z innego działu to błąd, choćby
tekst pasował.

Działu prawa baza nie zna (kolumna drzewo_dziedzina_kod jest pusta dla
wszystkich 164 434 aktów centralnych), więc dla zbioru odniesienia bierzemy go z
kodeksu, do którego przepis należy — to jedyne miejsce, gdzie przynależność jest
bezsporna.
"""
from __future__ import annotations

import os
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[1]
WYNIK = KORZEN / "kontrola" / "zapytania-odniesienia.tsv"

# dział prawa -> ELI aktu, z którego bierzemy przepisy
ZRODLA = [
    ("karne", "DU/1997/553"),
    ("karne", "DU/1997/555"),
    ("karne", "DU/1999/930"),
    ("wykroczenia", "DU/1971/114"),
    ("cywilne", "DU/1964/93"),
    ("cywilne", "DU/1964/296"),
    ("handlowe", "DU/2000/1037"),
    ("pracy", "DU/1974/141"),
    ("administracyjne", "DU/1960/168"),
    ("podatkowe", "DU/1997/926"),
    ("podatkowe", "DU/2004/535"),
    ("budowlane", "DU/1994/414"),
    ("drogowe", "DU/1997/602"),
    ("ochrona-zabytkow", "DU/2003/1568"),
    ("srodowiskowe", "DU/1996/622"),
]
NA_AKT = 14

SQL = """
SELECT a.nr, a.tytul, j.nr, j.oznaczenie, j.tytul
  FROM akty.jednostka j
  JOIN akty.akt a ON a.id = j.akt_id
 WHERE a.eli = %s
   AND j.poziom = 'art'
   AND j.tytul IS NOT NULL
   AND length(j.tytul) BETWEEN 10 AND 120
   AND NOT j.uchylony
 ORDER BY length(j.tytul) DESC, j.nr
 LIMIT %s
"""


def main() -> int:
    wiersze: list[tuple] = []
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol, pol.cursor() as kur:
        for dzial, eli in ZRODLA:
            kur.execute(SQL, (eli, NA_AKT))
            for akt_nr, akt_tytul, jed_nr, ozn, jed_tytul in kur.fetchall():
                wiersze.append((dzial, jed_tytul.strip().rstrip("."), jed_nr,
                                akt_nr, ozn or "", akt_tytul[:120], eli))
    with WYNIK.open("w", encoding="utf-8") as f:
        f.write("dzial\tpytanie\tjednostka_nr\takt_nr\toznaczenie\takt_tytul\teli\n")
        for w in wiersze:
            f.write("\t".join(str(p) for p in w) + "\n")
    braki = {d for d, _ in ZRODLA} - {w[0] for w in wiersze}
    print(f"zapytań: {len(wiersze)} · działów: {len({w[0] for w in wiersze})}")
    if braki:
        print(f"działy bez przepisów: {sorted(braki)}")
    print(f"wykaz: {WYNIK}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
