#!/usr/bin/env python3
"""Silnik bazy roboczej lex_robocza — klon schematu produkcji do aktualizacji.

Krok pierwszy obiegu: aktualizacja nigdy nie idzie wprost na produkcję, tylko do
bazy roboczej. Baza robocza powstaje jako klon SCHEMATU produkcji (bez danych),
odtwarzana przed każdym biegiem, żeby test mierzył dokładnie ten kształt, który
wejdzie na produkcję. Same dane wnosi silnik aktualizacji.

Wariant „schemat" jest szybki i lekki; wariant „pelny" (z danymi) używany tam,
gdzie synchronizacja liczy różnicę wobec pełnego stanu — wtedy odtwarzany z
ostatniej migawki, nie z żywej produkcji.

    /danaco/programy/srodowiska/lex/bin/python3 produkcja/silniki/baza_robocza.py --zaloz-schemat
    /danaco/programy/srodowiska/lex/bin/python3 produkcja/silniki/baza_robocza.py --sprawdz
    /danaco/programy/srodowiska/lex/bin/python3 produkcja/silniki/baza_robocza.py --usun
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

ZRODLO = os.environ.get("LEX_BAZA", "lex")
ROBOCZA = os.environ.get("LEX_BAZA_ROBOCZA", "lex_robocza")
HOST, PORT, USER = "127.0.0.1", "5432", "lex_budowa"
SRODOWISKO = "/danaco/programy/postgresql-18/srodowisko.sh"


def _env() -> dict:
    env = os.environ.copy()
    wynik = subprocess.run(["bash", "-c", f". {SRODOWISKO} && env"],
                           capture_output=True, text=True, check=True)
    for linia in wynik.stdout.splitlines():
        if "=" in linia:
            k, v = linia.split("=", 1)
            if k in ("PATH", "LD_LIBRARY_PATH"):
                env[k] = v
    return env


def _psql(env: dict, baza: str, sql: str) -> str:
    r = subprocess.run(
        ["psql", f"postgresql://{USER}@{HOST}:{PORT}/{baza}", "-At", "-c", sql],
        capture_output=True, text=True, env=env, check=True)
    return r.stdout.strip()


def istnieje(env: dict) -> bool:
    out = _psql(env, "postgres",
                f"select 1 from pg_database where datname = '{ROBOCZA}'")
    return out == "1"


def zaloz_schemat(env: dict) -> None:
    if istnieje(env):
        _psql(env, "postgres", f'drop database "{ROBOCZA}"')
    _psql(env, "postgres", f'create database "{ROBOCZA}" owner "{USER}"')
    # Schemat bez danych, przez potok pg_dump | psql — bez pliku pośredniego.
    dump = subprocess.Popen(
        ["pg_dump", "-h", HOST, "-p", PORT, "-U", USER, "-d", ZRODLO,
         "--schema-only", "--no-owner"],
        stdout=subprocess.PIPE, env=env)
    wgraj = subprocess.Popen(
        ["psql", f"postgresql://{USER}@{HOST}:{PORT}/{ROBOCZA}", "-q"],
        stdin=dump.stdout, stdout=subprocess.DEVNULL, env=env)
    dump.stdout.close()
    wgraj.communicate()
    if wgraj.returncode != 0 or dump.wait() != 0:
        raise RuntimeError("klon schematu nieudany")


def sprawdz(env: dict) -> int:
    if not istnieje(env):
        print(f"{ROBOCZA}: brak")
        return 1
    tab_zrodlo = _psql(env, ZRODLO,
        "select count(*) from information_schema.tables "
        "where table_schema not in ('pg_catalog','information_schema')")
    tab_robocza = _psql(env, ROBOCZA,
        "select count(*) from information_schema.tables "
        "where table_schema not in ('pg_catalog','information_schema')")
    print(f"{ROBOCZA}: istnieje · tablic {tab_robocza} (produkcja {tab_zrodlo})")
    return 0 if tab_robocza == tab_zrodlo else 2


def usun(env: dict) -> None:
    if istnieje(env):
        _psql(env, "postgres", f'drop database "{ROBOCZA}"')
        print(f"{ROBOCZA}: usunięto")
    else:
        print(f"{ROBOCZA}: brak")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zaloz-schemat", action="store_true")
    ap.add_argument("--sprawdz", action="store_true")
    ap.add_argument("--usun", action="store_true")
    a = ap.parse_args()
    env = _env()
    if a.usun:
        usun(env); return 0
    if a.zaloz_schemat:
        zaloz_schemat(env)
        return sprawdz(env)
    if a.sprawdz:
        return sprawdz(env)
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
