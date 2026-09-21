#!/usr/bin/env python3
"""Sygnatura orzeczenia wedle wiersza metryki wydawcy na początku treści (Portal MS, CBOSA).

19.09.2026: w ok. 64 tys. orzeczeń (SA 15,6 tys., SO 14,7 tys., WSA 33,6 tys.) sygnatura w bazie różni się od tej,
którą wydawca podał w wierszu metryki na początku treści („postanowienie Sąd Apelacyjny w Warszawie 2012-11-23
I ACz 1840/12”). Przyczyny: przy wczytaniu wzięto sygnaturę sprawy z pierwszej instancji cytowaną w tekście
(„IX Gc 566/12” zamiast „I ACz 1840/12”, „VIII K 244/13” zamiast „VI Ka 29/14”), sygnaturę NSA z uzasadnienia WSA,
śmieci przy sygnaturze („: I ACz 1545/ 13”, „II SA/Rz 279/10)”) albo zapis bez polskiej litery („I SA/Ld” zamiast
„I SA/Łd”). Sygnatura jest w nazwie pliku składu i w jego metryczce, więc błąd szedł dalej.
Reguła: wiersz metryki `<rodzaj> <sąd> <RRRR-MM-DD> <sygnatura>` na początku treści, data w nim równa dacie w bazie,
sygnatura w nim ma postać sygnatury (numer wydziału rzymski albo cyfra, repertorium, numer/rok) — wtedy wchodzi ona
do `sygnatura`, a jej postać wersalikami ze zwężonymi odstępami do `sygnatura_norm`. Rejestr cofnięcia
`naprawy.sygnatura_z_naglowka_20260919`; numery orzeczeń do przebudowy plików (nazwa się zmienia):
`ewidencja/orzeczenia/SYGNATURA-Z-NAGLOWKA-20260919.nr.txt`.

    python-lex baza/naprawy/96_sygnatura_z_naglowka.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
REJESTR = "naprawy.sygnatura_z_naglowka_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "SYGNATURA-Z-NAGLOWKA-20260919.nr.txt"
RX_NAGLOWEK = re.compile(r"^\s*(?:\S+ )?(?:Wojewódzki Sąd Administracyjny[^\n]*?|Naczelny Sąd Administracyjny|"
                         r"Sąd (?:Apelacyjny|Okręgowy|Rejonowy)[^\n]*?)\s+(\d{4}-\d{2}-\d{2})\s+([^\n]+?)\s*\n")
RX_SYGNATURA = re.compile(r"^(?:[IVXL]+|\d+)?\s*[A-ZŁŚŻ][A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż./ -]{0,20}?\s*\d{1,6}/\d{2,4}$")


def norm(s: str) -> str:
    return " ".join(s.upper().split())


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby, zmiany = Counter(), []
    with psycopg.connect(DSN) as c:
        with c.cursor(name="syg") as k:
            k.itersize = 5000
            k.execute("""SELECT nr, organ, sygnatura, sygnatura_norm, data_orzeczenia, left(tresc, 400)
                         FROM orzecznictwo.orzeczenie WHERE organ IN ('WSA', 'NSA', 'SA', 'SO', 'SR')""")
            for nr, organ, syg, sn, data, poczatek in k:
                m = RX_NAGLOWEK.match(poczatek or "")
                if not m or " ".join(m[2].split()) == " ".join((syg or "").split()):
                    continue
                nowa = " ".join(m[2].split())
                if str(data) != m[1]:
                    liczby["data-inna"] += 1
                    continue
                if not RX_SYGNATURA.match(nowa):
                    liczby["naglowek-nie-sygnatura"] += 1
                    continue
                rodzaj = ("ogonki" if norm(nowa).replace("Ł", "L") == (sn or "").replace("Ł", "L") else
                          "zapis" if re.sub(r"[^0-9A-ZĄĆĘŁŃÓŚŹŻ]", "", nowa.upper()) ==
                          re.sub(r"[^0-9A-ZĄĆĘŁŃÓŚŹŻ]", "", (syg or "").upper()) else "inna-sprawa")
                liczby[(organ, rodzaj)] += 1
                zmiany.append((nr, syg, sn, nowa, norm(nowa)))
        print(dict(liczby), f"zmian: {len(zmiany)}", flush=True)
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_sygnatura text, stara_norm text,"
                  " nowa_sygnatura text, kiedy timestamptz NOT NULL DEFAULT now())")
        for i in range(0, len(zmiany), 5000):
            kawalek = zmiany[i:i + 5000]
            with c.cursor() as k:
                k.executemany(f"INSERT INTO {REJESTR} (nr, stara_sygnatura, stara_norm, nowa_sygnatura) VALUES (%s, %s, %s, %s)"
                              " ON CONFLICT DO NOTHING", [(n, s, sn, nw) for n, s, sn, nw, _ in kawalek])
                k.executemany("UPDATE orzecznictwo.orzeczenie SET sygnatura = %s, sygnatura_norm = %s WHERE nr = %s",
                              [(nw, nn, n) for n, _, _, nw, nn in kawalek])
            c.commit()
    WYKAZ.write_text("".join(f"{n}\n" for n, *_ in zmiany), encoding="utf-8")
    print(f"zapisano; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
