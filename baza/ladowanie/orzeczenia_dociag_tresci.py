#!/usr/bin/env python3
"""Tresci orzeczen dociagnietych z Portalu Orzeczen i z SAOS do bazy.

Bieg dociagowy zostawil na dysku dwa sklady, oba z kluczem po numerze
DanacoLex: `portal-ms-dociag` (XML Portalu Orzeczen w polu `tresc`) oraz
`portal-ms-saos` (odpowiedz SAOS, tresc w `saos.data.textContent`). Do bazy nie
poszlo nic — wczytanie jest osobnym, addytywnym krokiem.

Wpisujemy wylacznie tam, gdzie tresci nie ma. Zapis addytywny z rejestrem
cofniecia `naprawy.tresc_dociag_20260917`.

    python3 baza/ladowanie/orzeczenia_dociag_tresci.py --na-sucho
    python3 baza/ladowanie/orzeczenia_dociag_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import glob
import gzip
import html
import json
import os
import re

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
ZRODLA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
BIEG = "tresc-dociag-2026-09-17"

BLOKOWE = re.compile(r"</(xText|xName|xBlock|p|div|br)\s*/?>", re.I)
ZNACZNIK = re.compile(r"<[^>]+>")
PUSTE = re.compile(r"[ \t\xa0]+")
LINIE = re.compile(r"\n{3,}")


def na_tekst(surowe: str) -> str:
    """XML Portalu Orzeczen na tekst. Znaczniki blokowe daja zlamanie wiersza."""
    t = BLOKOWE.sub("\n", surowe or "")
    t = html.unescape(ZNACZNIK.sub(" ", t))
    t = PUSTE.sub(" ", t.replace("\xa0", " "))
    return LINIE.sub("\n\n", "\n".join(w.strip() for w in t.split("\n"))).strip()


def zbierz() -> dict[int, str]:
    """Numer DanacoLex -> tresc. Przy dwoch zrodlach bierzemy dluzszy dokument."""
    wynik: dict[int, str] = {}
    for plik in glob.glob(os.path.join(ZRODLA, "portal-ms-dociag", "*.json.gz")):
        d = json.loads(gzip.open(plik, "rt", encoding="utf-8").read())
        tresc = na_tekst(d.get("tresc", ""))
        nr = int(d["nr"])
        if len(tresc) > len(wynik.get(nr, "")):
            wynik[nr] = tresc
    for plik in glob.glob(os.path.join(ZRODLA, "portal-ms-saos", "*.json.gz")):
        d = json.loads(gzip.open(plik, "rt", encoding="utf-8").read())
        tresc = na_tekst((d.get("saos") or {}).get("data", {}).get("textContent", ""))
        nr = int(d["nr"])
        if len(tresc) > len(wynik.get(nr, "")):
            wynik[nr] = tresc
    # Trzeci sklad: teksty odzyskane z wlasnego dysku (wyciag starej bazy,
    # uzupelnienia SN, HUDOC) — czysty tekst nazwany numerem DanacoLex.
    for plik in glob.glob(os.path.join(ZRODLA, "dociag-bez-tresci", "tresc", "*", "*.txt")):
        tresc = open(plik, encoding="utf-8", errors="replace").read().strip()
        nr = int(os.path.basename(plik)[:-4])
        if len(tresc) > len(wynik.get(nr, "")):
            wynik[nr] = tresc
    return {nr: t for nr, t in wynik.items() if len(t) > 200}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    teksty = zbierz()
    print(f"dokumentow na dysku z trescia: {len(teksty)}")
    with psycopg.connect(DSN, autocommit=False) as db:
        puste = {nr for (nr,) in db.execute(
            "SELECT nr FROM orzecznictwo.orzeczenie WHERE coalesce(znakow_tresci, 0) = 0")}
        do_wpisu = [(nr, t) for nr, t in teksty.items() if nr in puste]
        print(f"pustych wierszy: {len(puste)}   do uzupelnienia: {len(do_wpisu)}")
        if not w.wykonaj or not do_wpisu:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.tresc_dociag_20260917
                      (nr bigint PRIMARY KEY, bieg text, znakow_po integer)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.tresc_dociag_20260917 VALUES (%s,%s,%s) "
                            "ON CONFLICT (nr) DO NOTHING",
                            [(nr, BIEG, len(t)) for nr, t in do_wpisu])
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET tresc = %s, "
                            "znakow_tresci = length(%s) WHERE nr = %s "
                            "AND coalesce(znakow_tresci, 0) = 0",
                            [(t, t, nr) for nr, t in do_wpisu])
        db.commit()
        print(f"wpisano: {len(do_wpisu)}")


if __name__ == "__main__":
    main()
