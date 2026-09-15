#!/usr/bin/env python-lex
"""Naprawa adresów trwałych jednostek redakcyjnych w `wspolne.indeks`.

PRZYCZYNA WADY (rozdz. 10, poz. 20 w STAN-BUDOWY.md)
----------------------------------------------------
`baza/segmentacja/rejestr_danacolex.py` policzył rejestr z plików źródłowych,
zanim powstała tablica `akty.jednostka`, i wpisał do kolumny `klucz`
identyfikator **z pliku `artykuly.*.jsonl.zst`**. Tymczasem `akty.jednostka.id`
to `GENERATED ALWAYS AS IDENTITY` nadawane dopiero przy `COPY`, w porządku
`(eli, numer_kanon)`. Blok `przejmij-jednostka` z `baza/indeksy/10-numer-nadanie.sql`
zestawił `wspolne.indeks.klucz = akty.jednostka.id`, czyli identyfikator źródłowy
z identyfikatorem bazy. Oba zbiory są gęste od 1 w górę, więc dopasowanie się
udało dla każdej jednostki — ale numer i adres trafiły do **cudzego** wiersza.
Akty tej wady nie mają, bo ich `klucz` liczono po `eli`, czyli w tym samym
porządku, w jakim baza nadała `akty.akt.id`.

CO ROBI TEN SKRYPT
------------------
Przelicza **wyłącznie** `wspolne.indeks.adres_trwaly` dla `rodzaj = 'jednostka'`
z klucza naturalnego `(akty.akt.eli, akty.jednostka.numer_kanon)` — tą samą
konwencją, co blok `jednostka` w `baza/indeksy/10-numer-nadanie.sql`:

    /akty/<eli>/<wspolne.adres_segment(poziom, numer_kanon)>

a przy kolizji adresu — pierwsze wystąpienie (najniższe `id`) zachowuje postać
czystą, kolejne dostają przyrostek `/j-<id>`.

CZEGO TEN SKRYPT NIE ROBI
-------------------------
* **Nie zmienia numerów DanacoLex.** `nr` jest trwały (rozdz. 4.2) — kolumna
  `nr` ani `klucz` nie są ruszane. Zmienia się jedno pole: `adres_trwaly`.
* **Nie robi `TRUNCATE`.** Ścieżka z `baza/importuj_indeks_danacolex.sh` jest
  dziś nieprzejezdna z dwóch powodów: (1) `wspolne.indeks` jest wskazywany
  kluczami obcymi z sześciu tablic bytów, więc `TRUNCATE` bez `CASCADE` się nie
  powiedzie, a z `CASCADE` wyczyściłby wczytaną bazę; (2) skasowałby zmiany
  wprowadzone w rejestrze po imporcie — m.in. wycofanie numerów 446 wstrzymanym
  autotezom (decyzja 35).
* **Nie dotyka wierszy innych rodzajów** niż `jednostka`.

Wszystko w jednej transakcji. Dwa przejścia (najpierw adres tymczasowy, potem
docelowy), żeby więz `UNIQUE (adres_trwaly)` nie potknął się o przestawienie
adresów między wierszami. Skrypt jest idempotentny — powtórzony bieg na
naprawionej bazie nic nie zmienia.

Uruchomienie:
    python-lex baza/napraw_adresy_jednostek.py            # naprawa
    python-lex baza/napraw_adresy_jednostek.py --na-sucho # sam pomiar
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import psycopg

DSN_DOMYSLNY = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
ETAP = "naprawa-adresow-jednostek"
SKRYPT = "baza/napraw_adresy_jednostek.py"

# Adres kanoniczny jednostki — jedno miejsce, z którego bierze go i pomiar,
# i zapis. Konwencja identyczna z blokiem `jednostka` w 10-numer-nadanie.sql.
ADRES_CZYSTY = (
    "'/akty/' || a.eli || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon)"
)

SQL_POMIAR = """
SELECT count(*)                                              AS wszystkich,
       count(*) FILTER (WHERE i.adres_trwaly = d.adres)      AS zgodnych,
       count(*) FILTER (WHERE i.adres_trwaly <> d.adres)     AS niezgodnych
  FROM akty.jednostka j
  JOIN akty.akt a       ON a.id = j.akt_id
  JOIN wspolne.indeks i ON i.nr = j.nr AND i.rodzaj = 'jednostka'
  JOIN docelowe d       ON d.nr = j.nr
"""

# Adres docelowy każdej jednostki, z rozstrzygnięciem kolizji.
SQL_DOCELOWE = f"""
CREATE TEMP TABLE docelowe ON COMMIT DROP AS
WITH kandydaci AS (
  SELECT j.id, j.nr, {ADRES_CZYSTY} AS czysty
    FROM akty.jednostka j
    JOIN akty.akt a ON a.id = j.akt_id
)
SELECT k.id, k.nr,
       CASE WHEN row_number() OVER (PARTITION BY k.czysty ORDER BY k.id) = 1
            THEN k.czysty
            ELSE k.czysty || '/j-' || k.id
       END AS adres
  FROM kandydaci k;
CREATE UNIQUE INDEX ON docelowe (nr);
"""


def licz(kur, sql: str, *args) -> tuple:
    kur.execute(sql, *args)
    return kur.fetchone()


def main() -> int:
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--dsn", default=os.environ.get("LEX_DSN", DSN_DOMYSLNY))
    arg.add_argument("--na-sucho", action="store_true",
                     help="policz rozjazd i wycofaj transakcję")
    a = arg.parse_args()

    metryka: dict[str, object] = {
        "etap": ETAP,
        "skrypt": SKRYPT,
        "start": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "na_sucho": a.na_sucho,
    }

    with psycopg.connect(a.dsn, autocommit=False) as pol:
        with pol.cursor() as kur:
            # Jeżeli rejestr jest właśnie zmieniany przez inny bieg, wolimy
            # odmówić startu niż czekać w kolejce blokad z otwartą transakcją.
            kur.execute("SET lock_timeout = '30s'")
            kur.execute("SET statement_timeout = '30min'")

            kur.execute("SELECT wspolne.bieg_start(%s, %s)", (ETAP, SKRYPT))
            bieg = kur.fetchone()[0]

            kur.execute(SQL_DOCELOWE)

            przed = licz(kur, SQL_POMIAR)
            metryka["przed"] = {"wszystkich": przed[0], "zgodnych": przed[1],
                                "niezgodnych": przed[2]}
            print(f"przed: {przed[1]} zgodnych / {przed[0]} "
                  f"({przed[2]} niezgodnych)", flush=True)

            # Kolizje adresu czystego — ile jednostek musi wziąć `/j-<id>`.
            kolizje = licz(kur, """
                SELECT count(*) FROM docelowe WHERE adres LIKE '%%/j-%%'
            """)[0]
            metryka["adresow_z_rozroznieniem"] = kolizje

            # Adres docelowy nie może zderzyć się z adresem innego rodzaju.
            obce = licz(kur, """
                SELECT count(*) FROM wspolne.indeks i
                  JOIN docelowe d ON d.adres = i.adres_trwaly
                 WHERE i.rodzaj <> 'jednostka'
            """)[0]
            if obce:
                raise SystemExit(
                    f"ODMOWA — {obce} adresów docelowych jest już zajętych przez "
                    "wpisy innego rodzaju; naprawa wymaga rozstrzygnięcia ręcznego")

            if a.na_sucho:
                kur.execute("SELECT wspolne.bieg_koniec(%s, 'ok', %s, 0, 0, %s)",
                            (bieg, przed[0], json.dumps(
                                {"tryb": "na-sucho", "niezgodnych": przed[2]})))
                pol.rollback()
                metryka["wynik"] = "na-sucho — nic nie zapisano"
                print(json.dumps(metryka, ensure_ascii=False, indent=1))
                return 0

            # Dwa przejścia: adres tymczasowy zdejmuje ryzyko przejściowego
            # naruszenia UNIQUE przy przestawieniu adresów między wierszami.
            kur.execute("""
                UPDATE wspolne.indeks i
                   SET adres_trwaly = '/w-naprawie/jednostka/' || i.nr
                  FROM docelowe d
                 WHERE i.rodzaj = 'jednostka' AND i.nr = d.nr
                   AND i.adres_trwaly <> d.adres
            """)
            przestawionych = kur.rowcount
            kur.execute("""
                UPDATE wspolne.indeks i
                   SET adres_trwaly = d.adres
                  FROM docelowe d
                 WHERE i.rodzaj = 'jednostka' AND i.nr = d.nr
                   AND i.adres_trwaly <> d.adres
            """)
            zapisanych = kur.rowcount
            metryka["zmienionych_wierszy"] = zapisanych
            if przestawionych != zapisanych:
                raise SystemExit(
                    f"ODMOWA — przejście 1 zmieniło {przestawionych} wierszy, "
                    f"przejście 2 {zapisanych}; transakcja wycofana")

            po = licz(kur, SQL_POMIAR)
            metryka["po"] = {"wszystkich": po[0], "zgodnych": po[1],
                             "niezgodnych": po[2]}
            if po[2] != 0:
                raise SystemExit(
                    f"ODMOWA — po naprawie zostaje {po[2]} niezgodnych adresów; "
                    "transakcja wycofana")

            # Spójność rejestru w obie strony, na wszystkich rodzajach.
            spojnosc = {}
            for rodzaj, tabela in (("jednostka", "akty.jednostka"),
                                   ("akt", "akty.akt"),
                                   ("teza", "pismiennictwo.teza"),
                                   ("autoteza", "pismiennictwo.autoteza"),
                                   ("linia", "pismiennictwo.linia"),
                                   ("komentarz", "pismiennictwo.komentarz"),
                                   ("orzeczenie", "orzecznictwo.orzeczenie")):
                bez_bytu = licz(kur, f"""
                    SELECT count(*) FROM wspolne.indeks i
                     WHERE i.rodzaj = '{rodzaj}'
                       AND NOT EXISTS (SELECT 1 FROM {tabela} t WHERE t.nr = i.nr)
                """)[0]
                bez_wpisu = licz(kur, f"""
                    SELECT count(*) FROM {tabela} t
                     WHERE t.nr IS NOT NULL
                       AND NOT EXISTS (SELECT 1 FROM wspolne.indeks i
                                        WHERE i.nr = t.nr AND i.rodzaj = '{rodzaj}')
                """)[0]
                spojnosc[rodzaj] = {"wpisow_bez_bytu": bez_bytu,
                                    "bytow_bez_wpisu": bez_wpisu}
            metryka["spojnosc_rejestru"] = spojnosc

            adresow, roznych = licz(kur, """
                SELECT count(*), count(DISTINCT adres_trwaly) FROM wspolne.indeks
            """)
            metryka["indeks_wierszy"] = adresow
            metryka["indeks_roznych_adresow"] = roznych
            if adresow != roznych:
                raise SystemExit(
                    f"ODMOWA — {adresow - roznych} powtórzonych adresów w rejestrze; "
                    "transakcja wycofana")

            kur.execute("SELECT wspolne.bieg_koniec(%s, 'ok', %s, %s, 0, %s)",
                        (bieg, przed[0], zapisanych, json.dumps({
                            "zgodnych_przed": przed[1],
                            "zgodnych_po": po[1],
                            "adresow_z_rozroznieniem": kolizje,
                            "numerow_zmienionych": 0,
                            "podstawa": "STAN-BUDOWY.md poz. 20; rozdz. 4.2 i 10",
                        })))
        pol.commit()

    metryka["koniec"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    metryka["wynik"] = "ok"
    print(json.dumps(metryka, ensure_ascii=False, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
