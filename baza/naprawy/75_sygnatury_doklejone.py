#!/usr/bin/env python3
"""Sygnatura orzeczenia z doklejonym słowem („I C 459/13apelację") — poprawka w bazie i w składzie.

CO SIĘ STAŁO
Przy wczytaniu część sygnatur przejęła słowo stojące w źródle tuż za numerem (apelację, skargę, udziale,
zażalenia…). Słowo trafiło do nazwy pliku orzeczenia i do jego metryczki.

REGUŁA
Z końca sygnatury zdejmowany jest ciąg co najmniej trzech małych liter doklejony do cyfry. Wyjątek: „upr"
(postępowanie uproszczone) jest częścią sygnatury i zostaje — „…/13uprapelację" traci tylko „apelację".
Ta sama końcówka zapisana wersalikami schodzi z `sygnatura_norm`. Rejestr
`naprawy.sygnatura_doklejona_20260919` trzyma stare wartości. Plik orzeczenia o starej nazwie idzie do
kwarantanny, nowy powstaje narzędziem 68; nowe położenia → `ewidencja/orzeczenia/pliki-poprawki-20260919.tsv`.

    python-lex baza/naprawy/75_sygnatury_doklejone.py --na-sucho
    python-lex baza/naprawy/75_sygnatury_doklejone.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.sygnatura_doklejona_20260919"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-sygnatura-doklejona"
WYKAZ_NOWY = ROBOCZE / "orzeczenia" / "pliki-poprawki-20260919.tsv"
RX_KONCOWKA = re.compile(r"(?<=[0-9])(upr)?([a-ząćęłńóśźż]{3,})\s*$")


def popraw(syg: str) -> str | None:
    m = RX_KONCOWKA.search(syg)
    if not m or (m.group(1) is None and m.group(2) == "upr"):
        return None
    if m.group(1) and not m.group(2):
        return None
    return syg[:m.start()] + (m.group(1) or "")


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute(r"""SELECT nr, sygnatura, sygnatura_norm, duplikat_do FROM orzecznictwo.orzeczenie
                                WHERE sygnatura ~ '[0-9][a-ząćęłńóśźż]{3,}\s*$'""").fetchall()
        zmiany = []
        for nr, syg, norm, dublet in wiersze:
            nowa = popraw(syg)
            if nowa is None or nowa == syg:
                continue
            slowo = syg[len(nowa):].strip()
            nowa_norm = norm[: -len(slowo)].rstrip() if norm and norm.upper().endswith(slowo.upper()) else norm
            zmiany.append((nr, syg, norm, nowa, nowa_norm, dublet))
        print(f"sygnatur do poprawy: {len(zmiany)} (w tym dubletów bez pliku: {sum(1 for z in zmiany if z[5])})")
        for z in zmiany[:6]:
            print(f"  {z[0]}: „{z[1]}” → „{z[3]}”; norm „{z[2]}” → „{z[4]}”")
        if not w.wykonaj:
            return 0
        c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_sygnatura text,
                      stara_norm text, nowa_sygnatura text, nowa_norm text, zapisano timestamptz NOT NULL DEFAULT now())""")
        with c.cursor().copy(f"COPY {REJESTR} (nr, stara_sygnatura, stara_norm, nowa_sygnatura, nowa_norm) FROM STDIN") as k:
            for nr, syg, norm, nowa, nowa_norm, _ in zmiany:
                k.write_row((nr, syg, norm, nowa, nowa_norm))
        n = c.execute(f"""UPDATE orzecznictwo.orzeczenie o SET sygnatura = r.nowa_sygnatura, sygnatura_norm = r.nowa_norm
                          FROM {REJESTR} r WHERE o.nr = r.nr""").rowcount
        print(f"baza: poprawiono {n} sygnatur")
    pliki = {z[0] for z in zmiany if not z[5]}
    stare = {}
    for wykaz in sorted((ROBOCZE / "orzeczenia").glob("pliki-czesc-*.tsv")):
        for linia in wykaz.open(encoding="utf-8"):
            nr, sciezka, _ = linia.rstrip("\n").split("\t")
            if int(nr) in pliki:
                stare[int(nr)] = KORZEN / sciezka
    KWARANTANNA.mkdir(parents=True, exist_ok=True)
    for sciezka in stare.values():
        if sciezka.exists():
            os.rename(sciezka, KWARANTANNA / sciezka.name)
    spec = importlib.util.spec_from_file_location("orz", Path(__file__).with_name("68_orzeczenia_do_skladu.py"))
    orz = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(orz)
    orz.wczytaj_slowniki()
    nowe = orz.partia(sorted(pliki))
    with WYKAZ_NOWY.open("a", encoding="utf-8") as f:
        f.writelines(f"{nr}\t{p}\t{z}\tpoprawiona sygnatura (75)\n" for nr, p, z in nowe)
    print(f"pliki: starych do kwarantanny {len(stare)}, nowych zapisanych {len(nowe)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
