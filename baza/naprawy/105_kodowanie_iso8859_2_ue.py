#!/usr/bin/env python3
"""Prawo UE: tekst w ISO-8859-2 odczytany jako Latin-1 („odnosz±ce siê”, „okre¶lonych”, „poni¿ej”) — plik i baza.

Trzecia odmiana pomyłki strony kodowej (po naprawach 83 i 84): w kilkunastu umowach i aktach UE z lat 2004–2012
polskie litery stoją jako znaki Latin-1 o tych samych bajtach co w ISO-8859-2 (± = ą, ¶ = ś, ¼ = ź, ¿ = ż, ³ = ł,
ê = ę, æ = ć, ñ = ń oraz wielkie ¡ £ ¦ ¬ ¯ Æ Ê Ñ). Zamiana tylko tych szesnastu znaków (reszta Latin-1 zgadza się
z ISO-8859-2, a litery czeskie czy francuskie zostają) i tylko w tekstach z pewną pomyłką: co najmniej trzy typowe
słowa w wersji zepsutej („siê”, „¿e”, „±c…”, „w³a…”). Pojedyncze rozstrzelone cyfry („ograniczaj 1 siê”) — naprawa 102.
Plik oryginalny do `zrodla/kwarantanna/2026-09-19-kodowanie-iso8859-2/`, baza: `prawo_ue_budowa.tekst_aktu`,
rejestr `naprawy.kodowanie_iso8859_2_20260919`.

    python-lex baza/naprawy/105_kodowanie_iso8859_2_ue.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzUE"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-kodowanie-iso8859-2"
REJESTR = "naprawy.kodowanie_iso8859_2_20260919"
MAPA = str.maketrans("±³¶¼¿êæñ¡£¦¬¯ÆÊÑ", "ąłśźżęćńĄŁŚŹŻĆĘŃ")
RX_TYPOWE = re.compile(r"\bsiê\b|\b¿e\b|±c[aey]\b|\bw³a|\bnale¿|\bokre¶l|\bodnosz±")


def z_pomylka(t: str) -> bool:
    return len(RX_TYPOWE.findall(t)) >= 3


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    wynik = subprocess.run(["/danaco/programy/narzedzia/rg", "-l", "--no-messages", r"\bsiê\b|odnosz±|okre¶l", str(SKLAD)],
                           capture_output=True, text=True, check=False)
    pliki = [Path(p) for p in wynik.stdout.split()]
    zmienione = []
    for p in pliki:
        stary = p.read_text(encoding="utf-8")
        if not z_pomylka(stary):
            continue
        nowy = stary.translate(MAPA)
        zmienione.append(p)
        print(f"{p.name}: {sum(a != b for a, b in zip(stary, nowy))} znaków")
        if w.wykonaj:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            if not (KWARANTANNA / p.name).exists():
                os.rename(p, KWARANTANNA / p.name)
            p.write_text(nowy, encoding="utf-8")
    print(f"plików z pewną pomyłką: {len(zmienione)} z {len(pliki)} trafionych")
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (akt_id bigint PRIMARY KEY, stara_tresc text,"
                      " kiedy timestamptz NOT NULL DEFAULT now())")
        n = 0
        for akt_id, tresc in c.execute("SELECT akt_id, tresc FROM prawo_ue_budowa.tekst_aktu WHERE tresc ~ 'siê|odnosz±|okre¶l'").fetchall():
            if not z_pomylka(tresc):
                continue
            n += 1
            if w.wykonaj:
                nowy = tresc.translate(MAPA)
                c.execute(f"INSERT INTO {REJESTR} VALUES (%s, %s) ON CONFLICT DO NOTHING", (akt_id, tresc))
                c.execute("UPDATE prawo_ue_budowa.tekst_aktu SET tresc = %s, znakow = %s WHERE akt_id = %s",
                          (nowy, len(nowy), akt_id))
        print(f"wierszy bazy z pewną pomyłką: {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
