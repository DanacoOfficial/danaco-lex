#!/usr/bin/env python3
"""Sad orzeczenia wziety z metryki Portalu Orzeczen, nie z tresci.

270 028 orzeczen nie ma wskazania sadu. Szukanie nazwy w tresci (bieg 56) nie
domyka tego, bo Portal wystawia **osobno sentencje i osobno uzasadnienie**,
a nazwa sadu stoi w komparycji — czyli w tej czesci, ktorej przy samym
uzasadnieniu nie ma. Dokument ma 30 tys. znakow i ani jednej wzmianki o sadzie.

Ale Portal jest zorganizowany po sadach: kazde orzeczenie **z definicji** ma
sad, bo inaczej nie mialoby gdzie byc ogloszone. Indeks na dysku
(`portal-ms-indeks`, 468 062 pozycje) niesie przy kazdej pozycji `courtId`
i date. Bierzemy sad stamtad.

`courtId` to identyfikator Portalu, ktorego nasz slownik nie zna. Nie zgadujemy
go z nazw w `excerpt` — tam komparycji czesto tez brak (99 identyfikatorow na
340). Zamiast tego **uczymy sie go z wlasnych danych**: bierzemy orzeczenia,
ktorym sad zostal juz przypisany z komparycji (bieg 56), laczymy je z indeksem
po sygnaturze i dacie i dla kazdego `courtId` sprawdzamy, ktory sad wychodzi.
Identyfikator przyjmujemy tylko wtedy, gdy jeden sad ma **co najmniej 90 %
glosow przy minimum 20 probkach** — inaczej zostawiamy bez przypisania.

Zapis addytywny, rejestr cofniecia `naprawy.sad_z_portalu_20260917`.

    python3 baza/naprawy/58_sad_z_indeksu_portalu.py --na-sucho
    python3 baza/naprawy/58_sad_z_indeksu_portalu.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import unicodedata

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
INDEKS = "/danaco/projekty/danaco-lex/zrodla/orzecznictwo/portal-ms-indeks"
BIEG = "sad-z-portalu-2026-09-17"
WZ_SAD = re.compile(r"Sąd (Apelacyjny|Okręgowy|Rejonowy) w ([A-ZĄĆĘŁŃÓŚŹŻ][\w\-ąćęłńóśźż]*"
                    r"(?: [A-ZĄĆĘŁŃÓŚŹŻ][\w\-ąćęłńóśźż]*)?)")
PROG_WIEKSZOSCI = 0.8


def norma(s: str) -> str:
    s = (s or "").lower().replace("ł", "l")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"\s+", " ", "".join(z for z in s if not unicodedata.combining(z))).strip()


def pary_indeksu() -> dict[str, str]:
    """`sygnatura|data` -> courtId Portalu."""
    pary: dict[str, str] = {}
    for plik in glob.glob(os.path.join(INDEKS, "*.jsonl")):
        for wiersz in open(plik, encoding="utf-8"):
            try:
                d = json.loads(wiersz)
            except Exception:
                continue
            kod, sygn = d.get("courtId"), d.get("signature")
            if not kod or not sygn:
                continue
            pary[f'{norma(sygn)}|{(d.get("date") or "")[:10]}'] = kod
    return pary


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    pary = pary_indeksu()
    print(f"pozycji indeksu: {len(pary)}", flush=True)

    with psycopg.connect(DSN, autocommit=False) as db:
        db.execute("SET statement_timeout = '900s'")
        # Nauka: courtId -> sad, na orzeczeniach, ktorym sad juz przypisano.
        glosy: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
        for nr, sygn, data, sad in db.execute(
                "SELECT nr, sygnatura_norm, data_orzeczenia, sad_id "
                "FROM orzecznictwo.orzeczenie WHERE sad_id IS NOT NULL "
                "  AND sygnatura_norm IS NOT NULL AND data_orzeczenia IS NOT NULL"):
            kod = pary.get(f"{norma(sygn)}|{data.isoformat()}")
            if kod:
                glosy[kod][sad] += 1
        kod_na_sad = {}
        for kod, licz in glosy.items():
            sad, ile = licz.most_common(1)[0]
            razem = sum(licz.values())
            if razem >= 20 and ile / razem >= 0.9:
                kod_na_sad[kod] = sad
        print(f"identyfikatorow nauczonych: {len(kod_na_sad)} z {len(glosy)}", flush=True)

        wiersze = db.execute(
            "SELECT nr, sygnatura_norm, data_orzeczenia FROM orzecznictwo.orzeczenie "
            "WHERE sad_id IS NULL AND sygnatura_norm IS NOT NULL "
            "  AND data_orzeczenia IS NOT NULL").fetchall()
        dobre = []
        for nr, sygn, data in wiersze:
            kod = pary.get(f"{norma(sygn)}|{data.isoformat()}")
            sad = kod_na_sad.get(kod) if kod else None
            if sad:
                dobre.append((sad, nr))
        print(f"bez sadu do sprawdzenia: {len(wiersze)}   dopasowane z Portalu: {len(dobre)}")
        if not w.wykonaj or not dobre:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.sad_z_portalu_20260917
                      (nr bigint PRIMARY KEY, sad_id bigint, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.sad_z_portalu_20260917 VALUES (%s,%s,%s) "
                            "ON CONFLICT (nr) DO NOTHING",
                            [(nr, sad, BIEG) for sad, nr in dobre])
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET sad_id = %s "
                            "WHERE nr = %s AND sad_id IS NULL", dobre)
        db.commit()
        print(f"wpisano: {len(dobre)}")


if __name__ == "__main__":
    main()
