#!/usr/bin/env python3
"""Autotezy z doklejonym wyjściem generatora — ucięcie do samej tezy, śmieci oznaczone i wyjęte z plików składu.

Weryfikator kanałów (19.09.2026) znalazł w autotezach tekst, który model dopisał po tezie: sekcje za linią „=====”
(„XIV. OPUSZCZONE FRAGMENTY”, „IX. LISTA KONTROLNA”, „Wpisz tutaj swoją odpowiedź”, „RAMKA DO PEŁNEGO
PRZEKSZTAŁCENIA”), znaczniki formatu wyjścia (###TEZA###, ###KONIEC###), doklejone pole „PRZEPIS:” i same
instrukcje zamiast tezy. Wszystko to weszło też do sekcji „Autoteza:” plików orzeczeń.

Reguły (tylko pochodzenie autoteza-*):
  1. linia z co najmniej 10 znakami „=” — teza kończy się przed nią;
  2. „\\n\\nPRZEPIS:” po tezie — teza kończy się przed nim (przepis stoi w pliku osobno);
  3. znaczniki ###TEZA### i ###KONIEC### oraz polecenie „Jednolity akapit bez podziału na wiersze” przed tezą — wycięte;
  4. po ucięciu zostaje mniej niż 60 znaków albo tekst zaczyna się od instrukcji („[treść”, „Wpisz ”,
     „Jednolity akapit”, „Po ostatniej tezie”) — teza nie jest tezą: flaga `wyciek-generatora`, tekst bez zmian,
     plik składu jej nie pokazuje (naprawa 68 pomija tezy z tą flagą).
Stary tekst do rejestru `naprawy.autoteza_wyciek_20260919`. Pliki orzeczeń z taką autotezą: stary do
`zrodla/kwarantanna/2026-09-19-wyciek-generatora/`, nowy budowany naprawą 68 (`--nr`).

    python-lex baza/naprawy/87_autotezy_wyciek_generatora.py [--wykonaj]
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
REJESTR = "naprawy.autoteza_wyciek_20260919"
FLAGA = "wyciek-generatora"
WYKAZ = ROBOCZE / "orzeczenia" / "AUTOTEZY-WYCIEK-20260919.tsv"
SEPARATOR = re.compile(r"\n?[ \t]*={10,}")
PRZEPIS = re.compile(r"[”\"]?\s*\n\s*\n\s*PRZEPIS:")
ZNACZNIKI = re.compile(r"###(?:TEZA|KONIEC)###\s*")
INSTRUKCJA = re.compile(r"^\s*(\[treść|Wpisz |Jednolity akapit|Po ostatniej tezie)")
# Polecenie formatu przed właściwą tezą: „Jednolity akapit bez podziału na wiersze Zadośćuczynienie powinno…”.
PREFIKS = re.compile(r"^\s*Jednolity akapit bez (?:podziału|segmentacji) na wiersze\s*[.:]?\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ„])")
PODEJRZANE_SQL = r"teza ~ '={10,}' OR teza ~ '###(TEZA|KONIEC)###' OR teza ~ '\n\s*\n\s*PRZEPIS:' OR teza ~ '^\s*(\[treść|Wpisz |Jednolity akapit|Po ostatniej tezie)'"


def ocen(tekst: str) -> tuple[str, str]:
    """(nowy tekst, stan): stan = 'uciete' | 'wyciek' | 'bez-zmian'."""
    nowy = SEPARATOR.split(tekst, maxsplit=1)[0]
    nowy = PRZEPIS.split(nowy, maxsplit=1)[0]
    nowy = PREFIKS.sub("", ZNACZNIKI.sub("", nowy).strip())
    if len(nowy) < 60 or INSTRUKCJA.match(nowy):
        return tekst, "wyciek"
    return (nowy, "uciete") if nowy != tekst.strip() else (tekst, "bez-zmian")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby, wykaz, orzeczenia = Counter(), [], set()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute(f"SELECT id, orzeczenie_nr, teza, flagi FROM pismiennictwo.teza WHERE pochodzenie LIKE 'autoteza%'"
                            f" AND ({PODEJRZANE_SQL})").fetchall()
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (id bigint PRIMARY KEY, orzeczenie_nr bigint, stara_teza text,"
                      " stare_flagi text[], stan text, kiedy timestamptz NOT NULL DEFAULT now())")
        for tid, onr, tekst, flagi in wiersze:
            nowy, stan = ocen(tekst)
            liczby[stan] += 1
            if stan == "bez-zmian":
                continue
            orzeczenia.add(onr)
            wykaz.append(f"{tid}\t{onr}\t{stan}\t{len(tekst)}\t{len(nowy) if stan == 'uciete' else ''}")
            if not w.wykonaj:
                continue
            c.execute(f"INSERT INTO {REJESTR} (id, orzeczenie_nr, stara_teza, stare_flagi, stan) VALUES (%s, %s, %s, %s, %s)"
                      " ON CONFLICT DO NOTHING", (tid, onr, tekst, flagi, stan))
            if stan == "uciete":
                c.execute("UPDATE pismiennictwo.teza SET teza = %s WHERE id = %s", (nowy, tid))
            elif FLAGA not in flagi:
                c.execute("UPDATE pismiennictwo.teza SET flagi = array_append(flagi, %s) WHERE id = %s", (FLAGA, tid))
    print(dict(liczby), "orzeczeń do przebudowy pliku:", len(orzeczenia))
    if w.wykonaj:
        WYKAZ.parent.mkdir(parents=True, exist_ok=True)
        WYKAZ.write_text("id\torzeczenie_nr\tstan\tznakow_przed\tznakow_po\n" + "".join(f"{x}\n" for x in wykaz), encoding="utf-8")
        (WYKAZ.with_suffix(".orzeczenia.txt")).write_text("".join(f"{n}\n" for n in sorted(orzeczenia)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
