#!/usr/bin/env python3
"""Data orzeczenia odczytana z tresci tam, gdzie kolumna stoi pusta.

15 358 orzeczen nie ma daty, a 15 313 z nich ma tresc — data stoi w naglowku
dokumentu, tylko nikt jej stamtad nie wzial. Trzy ksztalty pokrywaja caly
zbior: zapis wydawcy `… 2010-08-31 II SA/Rz 190/10`, formula sadu `Dnia
5 kwietnia 2023 r.` oraz `z dnia 5 kwietnia 2023 r.`.

Bierzemy **pierwsze** trafienie z pierwszych 2 000 znakow i sprawdzamy je
rocznikiem z sygnatury (`IV Ka 389/25` → 2025): rok z daty musi zgadzac sie
z rocznikiem sygnatury albo byc o rok pozniejszy (sprawa wszczeta w grudniu,
orzeczenie w styczniu). Data, ktora tego nie przechodzi, nie jest wpisywana —
lepsza jawna luka niz zla data w metryce.

Zapis addytywny, rejestr cofniecia `naprawy.data_orzeczenia_20260917`.

    python3 baza/naprawy/52_daty_orzeczen_z_tresci.py --na-sucho
    python3 baza/naprawy/52_daty_orzeczen_z_tresci.py --wykonaj
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "data-orzeczenia-2026-09-17"
MIESIACE = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
            "sierpnia", "wrzesnia", "pazdziernika", "listopada", "grudnia"]
WZ_ISO = re.compile(r"\b(19|20)(\d{2})-(\d{2})-(\d{2})\b")
WZ_SLOWNY = re.compile(r"\b(\d{1,2})\s+(" + "|".join(MIESIACE) + r")\s+((?:19|20)\d{2})",
                       re.IGNORECASE)
WZ_ROK_SYG = re.compile(r"/(\d{2,4})\s*$")


def _bez_ogonkow(s: str) -> str:
    return (s.lower().replace("ś", "s").replace("ź", "z").replace("ż", "z")
            .replace("ó", "o").replace("ł", "l").replace("ą", "a").replace("ę", "e")
            .replace("ć", "c").replace("ń", "n"))


def data_z_tresci(tresc: str) -> dt.date | None:
    glowa = _bez_ogonkow(tresc[:2000])
    m = WZ_ISO.search(glowa)
    if m:
        try:
            return dt.date(int(m.group(1) + m.group(2)), int(m.group(3)), int(m.group(4)))
        except ValueError:
            pass
    m = WZ_SLOWNY.search(glowa)
    if m:
        try:
            return dt.date(int(m.group(3)), MIESIACE.index(m.group(2).lower()) + 1,
                           int(m.group(1)))
        except ValueError:
            pass
    return None


def rok_sygnatury(sygnatura: str) -> int | None:
    m = WZ_ROK_SYG.search(sygnatura or "")
    if not m:
        return None
    r = int(m.group(1))
    if r < 100:
        r += 2000 if r <= dt.date.today().year % 100 else 1900
    return r if 1918 <= r <= dt.date.today().year + 1 else None


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        wiersze = db.execute(
            "SELECT nr, sygnatura, organ, left(tresc, 2000) FROM orzecznictwo.orzeczenie "
            "WHERE data_orzeczenia IS NULL AND coalesce(znakow_tresci, 0) > 0").fetchall()
        dobre, odrzucone, bez_daty = [], 0, 0
        for nr, sygnatura, organ, tresc in wiersze:
            d = data_z_tresci(tresc or "")
            if not d:
                bez_daty += 1
                continue
            rok = rok_sygnatury(sygnatura)
            if rok is not None:
                dobra = d.year >= rok if organ in ("TSUE", "ETPCz") \
                    else d.year in (rok, rok + 1)
                if not dobra:
                    odrzucone += 1
                    continue
            dobre.append((nr, d))
        print(f"bez daty z trescia: {len(wiersze)}   odczytane: {len(dobre)}   "
              f"odrzucone rocznikiem: {odrzucone}   bez daty w tresci: {bez_daty}")
        if not w.wykonaj or not dobre:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.data_orzeczenia_20260917
                      (nr bigint PRIMARY KEY, data_po date, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.data_orzeczenia_20260917 VALUES (%s,%s,%s) "
                            "ON CONFLICT (nr) DO NOTHING",
                            [(nr, d, BIEG) for nr, d in dobre])
            kur.executemany("UPDATE orzecznictwo.orzeczenie SET data_orzeczenia = %s, "
                            "data_pewna = false, data_zrodlo = 'naglowek-tresci' "
                            "WHERE nr = %s AND data_orzeczenia IS NULL",
                            [(d, nr) for nr, d in dobre])
        db.commit()
        print(f"wpisano: {len(dobre)}")


if __name__ == "__main__":
    main()
