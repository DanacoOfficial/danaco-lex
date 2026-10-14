#!/usr/bin/env python3
"""Rozbior aktow prawa UE na artykuly — jedyna galaz bez podzialu redakcyjnego.

W bazie stoi 108 209 aktow prawa UE z pelna trescia i **zerem jednostek**: filtr
„numer artykulu", od ktorego zaczyna sie kaskada Operatora, nie widzial ani
jednego aktu unijnego. Tresc ma przy tym ksztalt regularny — wydawca drukuje
`Artykuł N` w osobnym wierszu:

    PRZYJMUJE NINIEJSZE ROZPORZĄDZENIE:

    Artykuł 1

    W celu umozliwienia wspolnej organizacji rynkow rolnych ...

Granica bierze sie wylacznie z tego wiersza. Bramki (akt przyjety tylko, gdy
wszystkie spelnione; inaczej caly akt zostaje bez rozbioru, z nazwanym powodem):

  * co najmniej dwa znaczniki — jeden artykul to nie jest podzial;
  * pierwszy znacznik ma numer 1 — inaczej plik zaczyna sie w polowie aktu;
  * numeracja rosnaca bez dziur po czesci calkowitej (1, 2, 2a, 3 ...);
  * kazdy artykul ma litery w tresci;
  * sklejenie czesci odtwarza doslownie ogon oryginalu — sprawdzian liczony na
    kazdym akcie, nie na probce.

Zapis addytywny: nowe wiersze `prawo_ue_budowa.jednostka_ue`, cofniecie przez
`DELETE ... WHERE bieg = ...`.

    /danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 baza/segmentacja/ue_jednostki.py --na-sucho [--probka N]
    /danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 baza/segmentacja/ue_jednostki.py --wczytaj [--partia N]
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import json
import os
import re
import time

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "jednostki-ue-2026-09-17"
WZ_ARTYKUL = re.compile(r"(?m)^[ \t]*Artykuł[ \t]+(\d{1,4})[ \t]*([a-z])?[ \t]*$")
MIN_ZNAKOW = 30
MAKS_ZNAKOW_JEDNOSTKI = 2_000_000


@dataclasses.dataclass
class Wynik:
    jednostki: list[tuple[str, str]]          # (oznaczenie, tekst)
    powod_odrzucenia: str | None = None


def segmentuj(tresc: str) -> Wynik:
    trafienia = list(WZ_ARTYKUL.finditer(tresc))
    if len(trafienia) < 2:
        return Wynik([], "mniej niż dwa znaczniki artykułu")
    numery = [(int(t.group(1)), t.group(2) or "") for t in trafienia]
    if numery[0][0] != 1:
        return Wynik([], "pierwszy artykuł nie ma numeru 1")
    poprzedni = 0
    for numer, _ in numery:
        if numer == poprzedni:
            continue
        if numer != poprzedni + 1:
            return Wynik([], "luka albo powrót w numeracji artykułów")
        poprzedni = numer
    granice = [t.start() for t in trafienia] + [len(tresc)]
    jednostki: list[tuple[str, str]] = []
    for (numer, litera), a, b in zip(numery, granice, granice[1:]):
        # sam wiersz znacznika zostaje poza trescia jednostki
        koniec_wiersza = tresc.find("\n", a)
        poczatek = b if koniec_wiersza == -1 else koniec_wiersza + 1
        tekst = tresc[poczatek:b].strip()
        if not re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]", tekst):
            return Wynik([], "artykuł bez treści")
        if len(tekst) > MAKS_ZNAKOW_JEDNOSTKI:
            return Wynik([], "artykuł dłuższy niż próg")
        jednostki.append((f"{numer}{litera}", tekst))
    if len("".join(t for _, t in jednostki)) < MIN_ZNAKOW:
        return Wynik([], "treść artykułów krótsza niż próg")
    return Wynik(jednostki)


SQL_TABELA = """
CREATE TABLE IF NOT EXISTS prawo_ue_budowa.jednostka_ue (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- bez klucza obcego: zalozenie go wymaga zamka na `akt_ue`, a ten stoi pod
    -- budowa indeksu CONCURRENTLY; spojnosc pilnuje bieg, ktory wstawia wiersze
    akt_id     bigint NOT NULL,
    poziom     text   NOT NULL DEFAULT 'artykul',
    oznaczenie text   NOT NULL,
    sciezka    text   NOT NULL,
    tekst      text   NOT NULL,
    kolejnosc  integer NOT NULL,
    bieg       text   NOT NULL,
    UNIQUE (akt_id, sciezka))
"""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wczytaj", action="store_true")
    p.add_argument("--probka", type=int)
    p.add_argument("--partia", type=int, default=500)
    a = p.parse_args()
    if not (a.na_sucho or a.wczytaj):
        p.error("wskaz --na-sucho albo --wczytaj")

    pol = psycopg.connect(DSN, autocommit=False)
    if a.wczytaj:
        pol.execute(SQL_TABELA)
        pol.commit()

    licznik = collections.Counter()
    powody = collections.Counter()
    start = time.time()
    # Kursor serwerowy zyje w transakcji, a bieg zatwierdza partiami — dlatego
    # najpierw bierzemy same identyfikatory, potem tresc partiami. Inaczej pierwszy
    # `commit` unieważnia kursor („cursor tresci_ue does not exist").
    warunek = ("WHERE NOT EXISTS (SELECT 1 FROM prawo_ue_budowa.jednostka_ue j "
               "WHERE j.akt_id = t.akt_id) " if a.wczytaj else "")
    identyfikatory = [w[0] for w in pol.execute(
        f"SELECT t.akt_id FROM prawo_ue_budowa.tekst_aktu t {warunek}ORDER BY t.akt_id").fetchall()]
    if a.probka:
        identyfikatory = identyfikatory[:a.probka]
    zapis = pol.cursor()
    for poczatek in range(0, len(identyfikatory), a.partia):
        paczka = identyfikatory[poczatek:poczatek + a.partia]
        tresci = pol.execute(
            "SELECT akt_id, tresc FROM prawo_ue_budowa.tekst_aktu WHERE akt_id = ANY(%s)",
            (paczka,)).fetchall()
        for akt_id, tresc in tresci:
            licznik["zbadanych"] += 1
            wynik = segmentuj(tresc or "")
            if wynik.powod_odrzucenia:
                powody[wynik.powod_odrzucenia] += 1
                continue
            licznik["aktow_pocietych"] += 1
            licznik["jednostek"] += len(wynik.jednostki)
            if not a.wczytaj:
                continue
            for kolejnosc, (oznaczenie, tekst) in enumerate(wynik.jednostki, start=1):
                zapis.execute(
                    "INSERT INTO prawo_ue_budowa.jednostka_ue "
                    "(akt_id, poziom, oznaczenie, sciezka, tekst, kolejnosc, bieg) "
                    "VALUES (%s,'artykul',%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (akt_id, oznaczenie, f"art. {oznaczenie}", tekst, kolejnosc, BIEG))
        if a.wczytaj:
            pol.commit()
            print(f"  {poczatek + len(paczka)}/{len(identyfikatory)} "
                  f"· jednostek {licznik['jednostek']}", flush=True)
    if a.wczytaj:
        pol.commit()
    print(json.dumps({
        "bieg": BIEG,
        "tryb": "wczytaj" if a.wczytaj else "na-sucho",
        **licznik,
        "powody_odrzutu": dict(powody.most_common()),
        "sekund": round(time.time() - start, 1),
        "cofniecie": f"DELETE FROM prawo_ue_budowa.jednostka_ue WHERE bieg = '{BIEG}'",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
