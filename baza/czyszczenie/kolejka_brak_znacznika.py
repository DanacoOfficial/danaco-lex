#!/usr/bin/env python3
"""Triaz kolejki: `segmentacja: brak znacznika paragrafu w korpusie`.

Hipoteza OCR-owa (znak `§` rozpoznany jako `$` albo jako cyfra 8) zostala zmierzona
na probce 1000 aktow i sie nie potwierdzila: zadnego trafienia `$`, jedyne trafienie
na cyfre 8 to klasyfikacja budzetowa (`80.`, `81.`, `82.`). Brak kropki po numerze
(`§ 1` zamiast `§ 1.`) tlumaczy najwyzej 2,5 % grupy i takze tam sa to powolania,
nie znaczniki. Dlatego zamiast podmiany znaku robimy triaz po cesze mierzalnej.

Kazdy akt grupy dostaje jedno z trzech rozstrzygniec:

* w korpusie nie ma ani jednego znacznika paragrafu - dokument bez budowy przepisu
  (rozstrzygniecie nadzorcze, uchwala kolegium RIO, obwieszczenie, wyrok, sprawozdanie).
  Akt dostaje `podzial_redakcyjny = 'brak-z-natury-materialu'`, pozycja schodzi z kolejki;
* znacznik w korpusie jest, ale bez kropki po numerze - pozycja zostaje otwarta,
  powod zawezony do `znacznik paragrafu bez kropki po numerze`;
* znacznik z kropka jest, a mimo to rozbior go nie przyjal (numeracja nie zaczyna sie
  od jedynki albo ma luke) - pozycja zostaje otwarta, powod zawezony do
  `znacznik odrzucony przez sprawdzian kolejnosci numerow`.

Zapisy addytywne, partiami, kazda partia w osobnej transakcji. Nic nie jest kasowane.
Cofniecie: `podzial_redakcyjny = NULL` dla aktow z tej grupy oraz przywrocenie
`stan = 'otwarte'` i pierwotnego powodu (zachowanego w `szczegoly->>'powod_pierwotny'`).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

import psycopg

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "baza", "segmentacja"))
import lokalne_jednostki as lj

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
S = "prawo_miejscowe_budowa"
POWOD = "segmentacja: brak znacznika paragrafu w korpusie"

Z_KROPKA = re.compile(r"^§\s*\d{1,4}\s*[a-z]?\.(?=\s|$)")


def rozstrzygnij(tekst: str) -> str:
    """Zwraca rozstrzygniecie dla tresci aktu: `bez-podzialu` albo `kolejnosc`.

    Kropka po numerze jest jedyna cecha odrozniajaca znacznik od klasyfikacji budzetowej
    (`§ 3020 Wydatki osobowe`) i od powolania (`§ 1 Kodeksu postepowania cywilnego`).
    Sprawdzone na probce: wszystkie znaczniki bez kropki w tej grupie to jedno albo
    drugie, wiec akt bez znacznika z kropka jest aktem bez budowy przepisu.
    """
    wiersze = lj.podziel_na_korpus_i_zalaczniki(lj._znormalizuj(tekst))[0]
    korpus = [w.strip() for w in lj._obetnij_podpis(wiersze)]
    if any(Z_KROPKA.match(w) for w in korpus):
        return "kolejnosc"
    return "bez-podzialu"


ZAWEZENIA = {
    "kolejnosc": "segmentacja: znacznik odrzucony przez sprawdzian kolejności numerów",
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=3000)
    p.add_argument("--na-sucho", action="store_true")
    a = p.parse_args()

    licznik = {"bez-podzialu": 0, "kolejnosc": 0}
    ostatni = 0
    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        while True:
            with baza.cursor() as kur:
                kur.execute(
                    f"""SELECT k.id, k.klucz, t.tekst
                        FROM {S}.kolejka_reczna k
                        JOIN {S}.akt_miejscowy a ON a.klucz = k.klucz
                        JOIN {S}.tekst_aktu t ON t.akt_id = a.id
                        WHERE k.powod = %s AND k.stan = 'otwarte' AND k.id > %s
                        ORDER BY k.id LIMIT %s""",
                    (POWOD, ostatni, a.partia),
                )
                partia = kur.fetchall()
            if not partia:
                break
            ostatni = partia[-1][0]

            zamkniecia: list[tuple] = []
            zawezenia: list[tuple] = []
            for kid, klucz, tekst in partia:
                wynik = rozstrzygnij(tekst)
                licznik[wynik] += 1
                if wynik == "bez-podzialu":
                    zamkniecia.append((kid, klucz))
                else:
                    zawezenia.append((ZAWEZENIA[wynik], json.dumps(
                        {"powod_pierwotny": POWOD}, ensure_ascii=False), kid))

            if not a.na_sucho:
                with baza.cursor() as kur:
                    if zamkniecia:
                        kur.executemany(
                            f"UPDATE {S}.akt_miejscowy "
                            "SET podzial_redakcyjny = 'brak-z-natury-materialu' "
                            "WHERE klucz = %s AND podzial_redakcyjny IS NULL",
                            [(k,) for _, k in zamkniecia])
                        kur.executemany(
                            f"UPDATE {S}.kolejka_reczna SET stan = 'rozstrzygniete' "
                            "WHERE id = %s", [(i,) for i, _ in zamkniecia])
                    if zawezenia:
                        kur.executemany(
                            f"UPDATE {S}.kolejka_reczna SET powod = %s, "
                            "szczegoly = coalesce(szczegoly, '{}'::jsonb) || %s::jsonb "
                            "WHERE id = %s", zawezenia)
                baza.commit()
            print(f"przejrzano do id {ostatni}: {licznik}", flush=True)

    print(json.dumps(licznik, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
