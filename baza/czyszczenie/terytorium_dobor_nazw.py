#!/usr/bin/env python3
"""Dobor przypiecia terytorialnego dla aktow, ktorych nazwy organu rejestr TERC nie przyjal.

Rejestr TERC jest aktualny (wydanie 2026-09-16) - nietrafione nazwy to warianty zapisu
i odmiana: `RADY MIEJSKIEJ GMINY POBIEDZISKA` (zbedne slowo), `RADY MIEJSKIEJ W UJEZDZIE`
(miejscownik), `PREZYDENTA MIASTA BIALEGOSTOKU` (dopelniacz).

Dobierane sa wylacznie dopasowania jednoznaczne:

* akt ma jeden organ - napis z kilkoma organami (porozumienie miedzygminne) jest pomijany,
  bo jedno przypiecie tam nie istnieje;
* po zdjeciu slow funkcyjnych zostaje rdzen dlugosci co najmniej szesciu znakow;
* w wojewodztwie aktu dokladnie jedna gmina TERC zaczyna sie tym samym szescioznakowym
  rdzeniem - przy dwoch kandydatach akt zostaje bez przypiecia.

Zapis: `akt_miejscowy.jednostka_teryt` i `poziom_obowiazywania` tam, gdzie byly puste,
wiersz kolejki dostaje `stan = 'rozstrzygniete'`. Nic nie jest kasowane.
Cofniecie: wyzerowanie obu kolumn dla aktow z `bez_terytorium_powod = 'dobrane-po-rdzeniu'`.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import psycopg

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "baza", "segmentacja"))
import lokalne_naglowek as ln
import lokalne_terytorium as lt

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
S = "prawo_miejscowe_budowa"
DLUGOSC_RDZENIA = 6

WZ_ORGAN = re.compile(
    r"(?i)\b(RAD[YA]|SEJMIKU?|ZARZ[ĄA]D[U]?|W[ÓO]JTA?|BURMISTRZ[AU]?|PREZYDENT[AU]?"
    r"|STAROST[YA]|MARSZA[ŁL]K[AU]?|WOJEWOD[YA])\b")
WZ_POCZATEK = re.compile(
    r"(?i)^.*?\b(?:RAD[YA]|SEJMIKU|ZARZ[ĄA]D[U]?|W[ÓO]JTA?|BURMISTRZA?|PREZYDENTA|STAROSTY)\b")
WZ_FUNKCYJNE = re.compile(r"(?i)\b(MIEJSKIEJ|MIASTA|GMINY|GMINA|W|WE|POWIATU|STO[ŁL]ECZNEGO)\b")


def _rdzen(napis: str) -> str:
    return ln.bez_znakow(napis).upper()


def dopasuj(organ: str, woj_kod: str, gminy: dict[str, list]) -> object | None:
    """Jedna gmina TERC albo nic. Napis z kilkoma organami nie jest dopasowywany."""
    if ";" in organ or len(WZ_ORGAN.findall(organ)) > 1:
        return None
    reszta = WZ_FUNKCYJNE.sub(" ", WZ_POCZATEK.sub("", organ))
    nazwa = _rdzen(reszta).strip(" .,-")
    if len(nazwa) < DLUGOSC_RDZENIA:
        return None
    kandydaci = [g for g in gminy.get(woj_kod, [])
                 if _rdzen(g.nazwa)[:DLUGOSC_RDZENIA] == nazwa[:DLUGOSC_RDZENIA]]
    if len({g.nazwa for g in kandydaci}) != 1:
        return None
    return kandydaci[0]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=2000)
    p.add_argument("--na-sucho", action="store_true")
    a = p.parse_args()

    drzewo = lt.DrzewoTerytorialne(lt.domyslny_terc())
    gminy: dict[str, list] = {}
    kod_woj: dict[str, str] = {}
    for j in drzewo.jednostki.values():
        if j.poziom == "gmina":
            gminy.setdefault(j.woj, []).append(j)
        elif j.poziom == "wojewodztwo":
            kod_woj[ln.bez_znakow(j.nazwa).lower()] = j.woj

    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        with baza.cursor() as kur:
            kur.execute(
                f"""SELECT k.id, k.klucz, k.szczegoly->>'organ', a.wojewodztwo
                    FROM {S}.kolejka_reczna k
                    JOIN {S}.akt_miejscowy a ON a.klucz = k.klucz
                    WHERE k.powod LIKE 'gmina: nazwa nieznaleziona%%' AND k.stan = 'otwarte'""")
            wiersze = kur.fetchall()

        dobrane: list[tuple] = []
        for kid, klucz, organ, woj in wiersze:
            if not organ:
                continue
            trafienie = dopasuj(organ, kod_woj.get(ln.bez_znakow(woj).lower(), ""), gminy)
            if trafienie is not None:
                dobrane.append((kid, klucz, trafienie.teryt))
        print(f"w kolejce {len(wiersze)}, dobranych jednoznacznie {len(dobrane)}", flush=True)
        if a.na_sucho:
            return 0

        for i in range(0, len(dobrane), a.partia):
            partia = dobrane[i:i + a.partia]
            with baza.cursor() as kur:
                kur.executemany(
                    f"UPDATE {S}.akt_miejscowy SET jednostka_teryt = %s, "
                    "poziom_obowiazywania = 'gmina', bez_terytorium_powod = 'dobrane-po-rdzeniu' "
                    "WHERE klucz = %s AND jednostka_teryt IS NULL",
                    [(t, k) for _, k, t in partia])
                kur.executemany(
                    f"UPDATE {S}.kolejka_reczna SET stan = 'rozstrzygniete' WHERE id = %s",
                    [(kid,) for kid, _, _ in partia])
            baza.commit()
            print(f"zapisano {i + len(partia)}/{len(dobrane)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
