#!/usr/bin/env python3
"""Rozstrzygniecia nadzorcze wojewodow i uchwaly kolegiow RIO do bazy.

Bieg dociagowy przywiozl na dysk zbior, ktorego wczesniej nie bylo wcale:
rozstrzygniecia nadzorcze z wojewodzkich dziennikow urzedowych i uchwaly
kolegiow regionalnych izb obrachunkowych. Metryka stoi w `_wykaz.json`
wojewodztwa, tresc w `<rok>/<pozycja>.html`.

Idzie to do osobnego schematu `nadzor_budowa`, nie do prawa miejscowego: to nie
sa akty prawa miejscowego, tylko rozstrzygniecia organu nadzoru **o** takich
aktach. Laczy je z prawem miejscowym kanal ogloszenia, nie charakter.

Bieg jest wznawialny i moze isc w kolko — pozycja juz wczytana jest pomijana,
a tresc dopisywana, gdy plik pojawi sie pozniej (pobieranie wciaz trwa).

    python3 baza/ladowanie/nadzor_wczytaj.py --na-sucho
    python3 baza/ladowanie/nadzor_wczytaj.py --wykonaj
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import os
import re

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
ZRODLA = "/danaco/projekty/danaco-lex/zrodla_biblioteka/akty-prawne"
BIEG = "nadzor-2026-09-17"
DZIALY = {"nadzorcze": "rozstrzygniecie_nadzorcze", "rio": "uchwala_rio"}

BLOKOWE = re.compile(r"</(p|div|tr|li|h[1-6]|table)\s*>|<br\s*/?>", re.I)
ZNACZNIK = re.compile(r"<[^>]+>")
PUSTE = re.compile(r"[ \t\xa0]+")
LINIE = re.compile(r"\n{3,}")


def na_tekst(surowe: str) -> str:
    t = BLOKOWE.sub("\n", surowe or "")
    t = html.unescape(ZNACZNIK.sub(" ", t))
    t = PUSTE.sub(" ", t.replace("\xa0", " "))
    return LINIE.sub("\n\n", "\n".join(w.strip() for w in t.split("\n"))).strip()


def data(x: str | None) -> str | None:
    return x.split("T")[0] if x else None


def pozycje(dzial: str):
    """Metryki wszystkich wojewodztw danego dzialu, z trescia, gdy juz jest."""
    for wykaz in sorted(glob.glob(os.path.join(ZRODLA, dzial, "*", "_wykaz.json"))):
        katalog = os.path.dirname(wykaz)
        woj = os.path.basename(katalog)
        d = json.load(open(wykaz, encoding="utf-8"))
        for p in d.get("pozycje", []):
            rok, poz = p.get("Year"), p.get("Position")
            if not rok or not poz:
                continue
            # Dwa ksztalty nazwy u tego samego wydawcy: `02707.html` oraz
            # `157-02707.html`, gdzie przedrostek to numer zeszytu dziennika.
            # Szukanie wylacznie pierwszego ksztaltu zostawialo 4 685 plikow
            # nietknietych na dysku i wygladalo to na brak u wydawcy.
            katalog_roku = os.path.join(katalog, str(rok))
            plik = os.path.join(katalog_roku, f"{int(poz):05d}.html")
            if not os.path.exists(plik):
                znalezione = glob.glob(os.path.join(katalog_roku, f"*-{int(poz):05d}.html"))
                plik = znalezione[0] if znalezione else plik
            tekst = na_tekst(open(plik, encoding="utf-8", errors="replace").read()) \
                if os.path.exists(plik) else None
            yield {
                "rodzaj": DZIALY[dzial], "wojewodztwo": woj,
                "organ": p.get("Publisher") or p.get("PublishersListFlat"),
                "sygnatura": p.get("CaseNumber"), "tytul": p.get("Title"),
                "przedmiot": p.get("Subject"), "data_aktu": data(p.get("ActDate")),
                "data_publikacji": data(p.get("PublicationDate")), "rok": int(rok),
                "pozycja": int(poz), "publikator": d.get("host"),
                "plik_zrodlowy": plik if tekst else None, "tekst": tekst,
            }


def zdjete(db) -> set:
    """Pozycje zdjete jako duplikat miedzy dzialami. Ten sam akt stoi w wykazie
    `nadzorcze` i w wykazie `rio` tego samego wojewodztwa, wiec bez tego rejestru
    kazdy kolejny bieg wstawialby go z powrotem."""
    rej = db.execute(
        "SELECT to_regclass('naprawy.nadzor_duplikaty_20260917')").fetchone()[0]
    if not rej:
        return set()
    return {tuple(r) for r in db.execute(
        "SELECT rodzaj, wojewodztwo, rok, pozycja FROM naprawy.nadzor_duplikaty_20260917")}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        for dzial in DZIALY:
            odpadki = zdjete(db)
            wiersze = [p for p in pozycje(dzial)
                       if (p["rodzaj"], p["wojewodztwo"], p["rok"], p["pozycja"])
                       not in odpadki]
            z_trescia = sum(1 for p in wiersze if p["tekst"])
            print(f"{dzial}: metryk {len(wiersze)}, z trescia {z_trescia}")
            if not w.wykonaj:
                continue
            with db.cursor() as kur:
                kur.executemany(
                    "INSERT INTO nadzor_budowa.akt_nadzoru (rodzaj, wojewodztwo, organ, "
                    " sygnatura, tytul, przedmiot, data_aktu, data_publikacji, rok, pozycja, "
                    " publikator, plik_zrodlowy, znakow_tresci, bieg) "
                    "VALUES (%(rodzaj)s,%(wojewodztwo)s,%(organ)s,%(sygnatura)s,%(tytul)s,"
                    " %(przedmiot)s,%(data_aktu)s,%(data_publikacji)s,%(rok)s,%(pozycja)s,"
                    " %(publikator)s,%(plik_zrodlowy)s,%(znakow)s,'" + BIEG + "') "
                    "ON CONFLICT (rodzaj, wojewodztwo, rok, pozycja) DO UPDATE SET "
                    " plik_zrodlowy = coalesce(EXCLUDED.plik_zrodlowy, "
                    "     nadzor_budowa.akt_nadzoru.plik_zrodlowy), "
                    " znakow_tresci = greatest(EXCLUDED.znakow_tresci, "
                    "     nadzor_budowa.akt_nadzoru.znakow_tresci)",
                    [{**p, "znakow": len(p["tekst"] or "")} for p in wiersze])
                # Tresc osobno: wiersz metryki ma stac nawet wtedy, gdy plik
                # jeszcze nie przyszedl — pobieranie trwa.
                klucze = {(p["rodzaj"], p["wojewodztwo"], p["rok"], p["pozycja"]): p["tekst"]
                          for p in wiersze if p["tekst"]}
                if klucze:
                    mapa = {(r[1], r[2], r[3], r[4]): r[0] for r in db.execute(
                        "SELECT id, rodzaj, wojewodztwo, rok, pozycja FROM nadzor_budowa.akt_nadzoru "
                        "WHERE rodzaj = %s", (DZIALY[dzial],))}
                    kur.executemany(
                        "INSERT INTO nadzor_budowa.tresc VALUES (%s,%s) "
                        "ON CONFLICT (akt_id) DO UPDATE SET tekst = EXCLUDED.tekst",
                        [(mapa[k], t) for k, t in klucze.items() if k in mapa])
            db.commit()
        print(db.execute("SELECT rodzaj, count(*), count(*) FILTER (WHERE znakow_tresci > 0) "
                         "FROM nadzor_budowa.akt_nadzoru GROUP BY 1").fetchall())


if __name__ == "__main__":
    main()
