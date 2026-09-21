#!/usr/bin/env python3
"""Numer DanacoLex przy orzeczeniach w plikach linii orzeczniczych — po naprawie powiązań (77).

Sekcja „Orzeczenia w linii:" zapisuje orzeczenie jako „N. <sygnatura> (numer <nr wydawcy>)". Gdy pozycja N linii ma
w `pismiennictwo.linia_orzeczenie` orzeczenie o tej samej sygnaturze, wiersz dostaje dopisek „ — DanacoLex <nr>".
Reszta pliku bez zmian. Stary plik idzie do kwarantanny, nowy ma tę samą nazwę.

    python-lex baza/naprawy/78_linie_dopiski_danacolex.py --na-sucho
    python-lex baza/naprawy/78_linie_dopiski_danacolex.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
import re
from collections import defaultdict
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "linie-orzecznicze"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-linie-przed-dopiskami"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
RX_NR_LINII = re.compile(r"_(\d+)\.txt$")
RX_POZYCJA = re.compile(r"^(\d+)\. (.+?) \(numer [^)]*\)$")


def klucz(syg: str) -> str:
    return re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]", "", syg or "").upper()


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    powiazania: dict[int, dict[int, tuple[int, str]]] = defaultdict(dict)
    with psycopg.connect(DSN) as c:
        for nr_linii, pozycja, nr_orz, syg in c.execute("""
                SELECT l.nr, lo.pozycja, lo.orzeczenie_nr, o.sygnatura FROM pismiennictwo.linia l
                JOIN pismiennictwo.linia_orzeczenie lo ON lo.linia_id = l.id
                JOIN orzecznictwo.orzeczenie o ON o.nr = lo.orzeczenie_nr WHERE l.rodzaj = 'zrodlowa'"""):
            powiazania[nr_linii][pozycja] = (nr_orz, syg)
    plikow = zmienionych = dopiskow = 0
    for plik in sorted(SKLAD.rglob("*.txt")):
        plikow += 1
        tekst = plik.read_text(encoding="utf-8")
        glowa, znacznik, tresc = tekst.partition("\nTreść:\n")
        mapa = powiazania.get(int(RX_NR_LINII.search(plik.name).group(1)), {})
        nowe, ile = [], 0
        for wiersz in glowa.split("\n"):
            m = RX_POZYCJA.match(wiersz)
            if m and " — DanacoLex " not in wiersz and int(m.group(1)) in mapa:
                nr_orz, syg = mapa[int(m.group(1))]
                if klucz(syg) == klucz(m.group(2)):
                    wiersz += f" — DanacoLex {nr_orz}"
                    ile += 1
            nowe.append(wiersz)
        if not ile:
            continue
        zmienionych += 1
        dopiskow += ile
        if w.wykonaj:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            cel = KWARANTANNA / plik.relative_to(SKLAD)
            cel.parent.mkdir(parents=True, exist_ok=True)
            os.rename(plik, cel)
            plik.write_text("\n".join(nowe) + znacznik + tresc, encoding="utf-8")
    print(f"plików: {plikow}, z dopiskami: {zmienionych}, dopisków: {dopiskow}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
