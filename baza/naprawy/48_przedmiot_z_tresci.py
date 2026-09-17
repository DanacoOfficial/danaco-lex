#!/usr/bin/env python3
"""Przedmiot aktu prawa miejscowego odczytany z wlasnej tresci.

42 532 akty miejscowe nie maja pola `przedmiot` — wykaz wydawcy go nie podal,
a rozbior naglowka nie rozpoznal, bo plik zaczyna sie skanem albo tabela. Dla
uzytkownika to akt bez opisu: lista wynikow pokazuje sam numer i organ.

Przedmiot stoi w samym akcie, w zwrocie, ktorym wydawca tytuluje kazda uchwale:

    UCHWAŁA NR XLII/298/2017 ... z dnia 30 marca 2017 r.
    w sprawie uchwalenia miejscowego planu zagospodarowania przestrzennego ...

Bierzemy pierwsze `w sprawie …` z **glowy pliku** (3 000 znakow) i ucinamy je na
koncu zdania. Zwrot spoza glowy jest powolaniem cudzego aktu, nie wlasnym
przedmiotem — dlatego glowa, nie caly tekst.

Zapis addytywny, rejestr cofniecia `naprawy.przedmiot_przed_20260917`.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/48_przedmiot_z_tresci.py --na-sucho [--probka N]
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/48_przedmiot_z_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import time

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "przedmiot-z-tresci-2026-09-17"
GLOWA = 3000
MAKS = 240
MIN = 12
WZ_SPRAWA = re.compile(r"(?i)\bw\s+sprawie\b[:\s]+(.{10,400})", re.DOTALL)
WZ_KONIEC = re.compile(r"\.\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])|\n\s*\n")


def przedmiot(tekst: str) -> str | None:
    trafienie = WZ_SPRAWA.search(tekst[:GLOWA])
    if not trafienie:
        return None
    reszta = re.sub(r"[ \t]+", " ", trafienie.group(1))
    koniec = WZ_KONIEC.search(reszta)
    if koniec:
        reszta = reszta[:koniec.start()]
    reszta = re.sub(r"\s+", " ", reszta).strip(" .,;-—–")
    if len(reszta) < MIN:
        return None
    return reszta[:MAKS].strip()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--probka", type=int)
    p.add_argument("--partia", type=int, default=2000)
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    pol = psycopg.connect(DSN, autocommit=False)
    if a.wykonaj:
        pol.execute("""
            CREATE TABLE IF NOT EXISTS naprawy.przedmiot_przed_20260917 (
                akt_id bigint NOT NULL, przedmiot_przed text, przedmiot_po text NOT NULL,
                bieg text NOT NULL, zapisano timestamptz NOT NULL DEFAULT now(),
                PRIMARY KEY (akt_id, bieg))""")
        pol.commit()

    identyfikatory = [w[0] for w in pol.execute(
        "SELECT a.id FROM prawo_miejscowe_budowa.akt_miejscowy a "
        "WHERE (a.przedmiot IS NULL OR a.przedmiot = '') ORDER BY a.id").fetchall()]
    if a.probka:
        identyfikatory = identyfikatory[:a.probka]
    licznik = collections.Counter()
    przyklady: list[str] = []
    start = time.time()
    zapis = pol.cursor()
    for poczatek in range(0, len(identyfikatory), a.partia):
        paczka = identyfikatory[poczatek:poczatek + a.partia]
        wiersze = pol.execute(
            "SELECT akt_id, left(tekst, %s) FROM prawo_miejscowe_budowa.tekst_aktu "
            "WHERE akt_id = ANY(%s)", (GLOWA, paczka)).fetchall()
        for akt_id, glowa in wiersze:
            licznik["zbadanych"] += 1
            wynik = przedmiot(glowa or "")
            if not wynik:
                licznik["bez_zwrotu_w_glowie"] += 1
                continue
            licznik["odczytanych"] += 1
            if len(przyklady) < 5:
                przyklady.append(wynik[:120])
            if not a.wykonaj:
                continue
            zapis.execute("""
                INSERT INTO naprawy.przedmiot_przed_20260917 (akt_id, przedmiot_przed, przedmiot_po, bieg)
                SELECT id, przedmiot, %s, %s FROM prawo_miejscowe_budowa.akt_miejscowy WHERE id = %s
                ON CONFLICT DO NOTHING""", (wynik, BIEG, akt_id))
            zapis.execute(
                "UPDATE prawo_miejscowe_budowa.akt_miejscowy SET przedmiot = %s "
                "WHERE id = %s AND (przedmiot IS NULL OR przedmiot = '')", (wynik, akt_id))
        if a.wykonaj:
            pol.commit()
    print(json.dumps({
        "bieg": BIEG, "tryb": "wykonaj" if a.wykonaj else "na-sucho", **licznik,
        "przyklady": przyklady, "sekund": round(time.time() - start, 1),
        "cofniecie": ("UPDATE prawo_miejscowe_budowa.akt_miejscowy a SET przedmiot = r.przedmiot_przed "
                      f"FROM naprawy.przedmiot_przed_20260917 r WHERE r.akt_id = a.id AND r.bieg = '{BIEG}'"),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
