#!/usr/bin/env python3
"""Tekst aktu prawa miejscowego i aktu nadzoru w bazie wyrównany do pliku składu po zmianie pliku.

19.09.2026 naprawy 64, 65 i 66 dołożyły i wymieniły pliki dzienników wojewódzkich (dociągnięte pozycje, wycięte
z zeszytu, wymienione uszkodzone). Baza niesie tekst sprzed zmiany albo nie ma go wcale, a dla nietkniętych pozycji
tekst w bazie jest co do bajtu tekstem pliku składu. Tu: `prawo_miejscowe_budowa.tekst_aktu` (tekst, liczba znaków,
źródło) i `nadzor_budowa.tresc` tej samej pozycji — z pliku składu; stary wiersz do rejestru
`naprawy.tekst_miejscowy_ze_skladu_20260919`. Brak wiersza tekstu przy istniejącym akcie → wstawienie (w rejestrze
stary tekst pusty). Jednostek redakcyjnych nie przelicza — to robota przebudowy bazy.

    python-lex baza/naprawy/86_tekst_miejscowy_ze_skladu.py LISTA [--wykonaj]

LISTA: ścieżki plików składu względem katalogu projektu (zrodla/akty/DzUrzWoj/<woj>/<rok>/<plik>.txt).
"""
from __future__ import annotations

import argparse
import os
import re
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
REJESTR = "naprawy.tekst_miejscowy_ze_skladu_20260919"
ZRODLO = "sklad 2026-09-19"
RX = re.compile(r"_(\d{4})_(?:\d+-)?(\d+)\.txt$")
POLSKIE = {"dolnoslaskie": "dolnośląskie", "lodzkie": "łódzkie", "malopolskie": "małopolskie", "slaskie": "śląskie",
           "swietokrzyskie": "świętokrzyskie", "warminsko-mazurskie": "warmińsko-mazurskie"}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby = Counter()
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (tabela text, akt_id bigint, stary_tekst text,"
                      " stary_zrodlo text, plik text, kiedy timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tabela, akt_id))")
        for rel in sorted(set(w.lista.read_text(encoding="utf-8").split())):
            plik = KORZEN / rel
            if not plik.exists():
                liczby["plik-nie-istnieje"] += 1
                continue
            woj = plik.parts[-3]
            m = RX.search(plik.name)
            rok, poz = int(m[1]), int(m[2])
            nowy = plik.read_text(encoding="utf-8")
            akt = c.execute("SELECT a.id, t.tekst, t.zrodlo FROM prawo_miejscowe_budowa.akt_miejscowy a LEFT JOIN"
                            " prawo_miejscowe_budowa.tekst_aktu t ON t.akt_id = a.id WHERE a.wojewodztwo = %s AND a.rok = %s"
                            " AND a.pozycja = %s", (POLSKIE.get(woj, woj), rok, poz)).fetchone()
            if akt is None:
                liczby["pm-brak-aktu"] += 1
            elif akt[1] == nowy:
                liczby["pm-zgodny"] += 1
            else:
                liczby["pm-wstawienie" if akt[1] is None else "pm-wymiana"] += 1
                if w.wykonaj:
                    c.execute(f"INSERT INTO {REJESTR} VALUES ('prawo_miejscowe_budowa.tekst_aktu', %s, %s, %s, %s)"
                              " ON CONFLICT DO NOTHING", (akt[0], akt[1], akt[2], rel))
                    c.execute("""INSERT INTO prawo_miejscowe_budowa.tekst_aktu (akt_id, tekst, liczba_znakow, zrodlo, bieg)
                                 VALUES (%s, %s, %s, %s, %s) ON CONFLICT (akt_id) DO UPDATE SET tekst = EXCLUDED.tekst,
                                 liczba_znakow = EXCLUDED.liczba_znakow, zrodlo = EXCLUDED.zrodlo""",
                              (akt[0], nowy, len(nowy), ZRODLO, "86_tekst_miejscowy_ze_skladu"))
            nadzor = c.execute("SELECT a.id, t.tekst FROM nadzor_budowa.akt_nadzoru a LEFT JOIN nadzor_budowa.tresc t"
                               " ON t.akt_id = a.id WHERE a.wojewodztwo = %s AND a.rok = %s AND a.pozycja = %s",
                               (woj, rok, poz)).fetchone()
            if nadzor is None or nadzor[1] == nowy:
                liczby["nadzor-brak" if nadzor is None else "nadzor-zgodny"] += 1
                continue
            liczby["nadzor-wstawienie" if nadzor[1] is None else "nadzor-wymiana"] += 1
            if w.wykonaj:
                c.execute(f"INSERT INTO {REJESTR} VALUES ('nadzor_budowa.tresc', %s, %s, NULL, %s) ON CONFLICT DO NOTHING",
                          (nadzor[0], nadzor[1], rel))
                if c.execute("UPDATE nadzor_budowa.tresc SET tekst = %s WHERE akt_id = %s", (nowy, nadzor[0])).rowcount == 0:
                    c.execute("INSERT INTO nadzor_budowa.tresc (akt_id, tekst) VALUES (%s, %s)", (nadzor[0], nowy))
                c.execute("UPDATE nadzor_budowa.akt_nadzoru SET plik_zrodlowy = %s, znakow_tresci = %s WHERE id = %s",
                          (str(plik), len(nowy), nadzor[0]))
    print(dict(liczby))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
