#!/usr/bin/env python3
"""Eksport etykiet i ladunkow punktow `lex_przepisy_v2` do policzenia na podach.

Procesor tej maszyny liczy BGE-M3 w tempie ok. 3 tys. punktow na godzine przy
zajetej maszynie — 118 tys. brakujacych punktow to doba z okladem. Karta w chmurze
robi to w minutach. Zeby jednak nie wysylac w swiat calej bazy, na poda jedzie
**sama etykieta** (numer, nazwa aktu, tytul przepisu — to, co i tak stoi w wyniku
wyszukiwania), a ladunek punktu zostaje tutaj i laczy sie z wektorem po numerze
DanacoLex przy wczytaniu.

Pomija punkty juz stojace w kolekcji, wiec kazdy przebieg wysyla tylko brakujace.

    python3 baza/wektory/runpod/eksport_etykiet_v2.py --czesci 10
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

KORZEN = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN))
sys.path.insert(0, str(KORZEN / "baza/wektory"))

import wektory_jednostki_v2 as W  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--czesci", type=int, default=10)
    ap.add_argument("--katalog", default=str(KORZEN / "zrodla/wyciag/wektory-v2-podzial"))
    a = ap.parse_args()

    import psycopg
    from psycopg.rows import dict_row

    katalog = pathlib.Path(a.katalog)
    katalog.mkdir(parents=True, exist_ok=True)
    zrobione = W.nry_w_kolekcji()
    print(f"w kolekcji: {len(zrobione)}", flush=True)

    with psycopg.connect(W.DSN, autocommit=True) as con:
        cutoff = W.cutoff_teraz(con)
        with con.cursor(row_factory=dict_row) as cur:
            cur.execute(W.SQL_CEL, {"cutoff": cutoff, "modul": 1, "reszta": 0})
            wiersze = cur.fetchall()
    print(f"kandydatow: {len(wiersze)}", flush=True)

    etykiety = [katalog.joinpath(f"etykiety-{i:02d}.jsonl").open("w", encoding="utf-8")
                for i in range(a.czesci)]
    ladunki = [katalog.joinpath(f"ladunki-{i:02d}.jsonl").open("w", encoding="utf-8")
               for i in range(a.czesci)]
    wypisanych = pominietych = odrzuconych = 0
    for rekord in wiersze:
        if rekord["nr"] in zrobione:
            pominietych += 1
            continue
        e = W.G6.zbuduj_etykiety(rekord)
        jak = W.jakosc_tekstu(rekord["tekst"])
        powod = W.G6.powod_wykluczenia(rekord["tekst"], e["nazwa"], rekord["typ"])
        if powod in W.WYKLUCZ_PER_JEDN and W.substancjalny(rekord["tekst"]) > W.PROG_TRESCI:
            powod = None
        if (powod or not e["fraza"] or W.G6.RX_ADNOTACJA.match(e["fraza"])
                or jak < 0.6):
            odrzuconych += 1
            continue
        i = wypisanych % a.czesci
        etykiety[i].write(json.dumps({"nr": rekord["nr"], "etykieta": e["etykieta"]},
                                     ensure_ascii=False) + "\n")
        ladunki[i].write(json.dumps(W.punkt(e, rekord), ensure_ascii=False) + "\n")
        wypisanych += 1
    for f in etykiety + ladunki:
        f.close()
    print(json.dumps({"katalog": str(katalog), "czesci": a.czesci, "cutoff_nr": cutoff,
                      "wypisanych": wypisanych, "pominietych": pominietych,
                      "odrzuconych": odrzuconych}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
