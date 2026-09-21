#!/usr/bin/env python3
"""Znaczniki HTML w tezach (`pismiennictwo.teza.teza`) i treściach interpretacji — usunięte jak w naprawie 93.

1 117 tez (głównie fragmenty uzasadnień z bazy zastanej: „- <p>Sądu Rejonowego …</p>") i 7 interpretacji niesie resztki
znaczników `<p>`, `<span>`, `<td>`. Znacznik znika (blokowy staje się końcem wiersza), tekst zostaje bez zmian;
funkcja `oczysc` z naprawy 93. Rejestr `naprawy.html_w_tekstach_20260919` (tabela, klucz, stary tekst).
Orzeczenia, których pliki trzeba przebudować (tezy są w plikach orzeczeń): `ewidencja/orzeczenia/HTML-W-TEZACH-20260919.nr.txt`;
interpretacje nie mają pliku z bazy (plik składu powstał z pliku źródłowego), więc pliku nie ruszamy.

    python-lex baza/naprawy/94_html_w_tezach_i_interpretacjach.py [--wykonaj]
    python-lex baza/naprawy/94_html_w_tezach_i_interpretacjach.py --sklad [--wykonaj]   # pliki interpretacji w składzie

Pliki składu interpretacji powstały z plików źródłowych (naprawa 70), nie z bazy — dlatego osobny tryb `--sklad`:
ta sama zamiana w części „Treść:”, stary plik do `zrodla/kwarantanna/2026-09-19-html-w-interpretacjach/`.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
_spec = importlib.util.spec_from_file_location("n93", Path(__file__).with_name("93_html_w_tresci_orzeczen.py"))
n93 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n93)
REJESTR = "naprawy.html_w_tekstach_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "HTML-W-TEZACH-20260919.nr.txt"
WZOR = r"<(p|br|div|span|td|tr)[ >/]|</(p|td|tr|span|div)>"
CELE = [("pismiennictwo.teza", "id", "teza", "orzeczenie_nr"), ("interpretacje_budowa.tresc", "interpretacja_id", "tresc", None)]


def sklad(wykonaj: bool) -> None:
    import os
    import re
    import subprocess
    katalog = KORZEN / "zrodla" / "interpretacje-podatkowe"
    kwarantanna = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-html-w-interpretacjach"
    wynik = subprocess.run(["/danaco/programy/narzedzia/rg", "-l", "--no-messages", WZOR, str(katalog)],
                           capture_output=True, text=True, check=False)
    for p in map(Path, wynik.stdout.split()):
        stary = p.read_text(encoding="utf-8")
        glowa, znak, tresc = stary.partition("\nTreść:\n")
        nowy = glowa + znak + re.sub(r"\n{3,}", "\n\n", n93.oczysc(tresc)).lstrip("\n") if znak else stary
        if nowy == stary:
            continue
        print(f"{p.relative_to(KORZEN)}: {len(stary)} → {len(nowy)}")
        if wykonaj:
            kwarantanna.mkdir(parents=True, exist_ok=True)
            os.rename(p, kwarantanna / p.name)
            p.write_text(nowy, encoding="utf-8")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--sklad", action="store_true")
    w = a.parse_args()
    if w.sklad:
        sklad(w.wykonaj)
        return 0
    orzeczenia = set()
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (tabela text, klucz bigint, stary text,"
                      " kiedy timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tabela, klucz))")
        for tabela, klucz, kolumna, orz in CELE:
            kolumny = f"{klucz}, {kolumna}" + (f", {orz}" if orz else ", NULL")
            zmiany = [(k, s, n, o) for k, s, o in c.execute(f"SELECT {kolumny} FROM {tabela} WHERE {kolumna} ~ %s", (WZOR,))
                      if (n := n93.oczysc(s).strip()) != s.strip()]
            print(f"{tabela}.{kolumna}: do poprawy {len(zmiany)}")
            orzeczenia |= {o for *_, o in zmiany if o}
            if not w.wykonaj:
                continue
            with c.cursor() as k:
                k.executemany(f"INSERT INTO {REJESTR} (tabela, klucz, stary) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                              [(tabela, kl, s) for kl, s, _, _ in zmiany])
                k.executemany(f"UPDATE {tabela} SET {kolumna} = %s WHERE {klucz} = %s", [(n, kl) for kl, _, n, _ in zmiany])
                if tabela == "interpretacje_budowa.tresc":
                    k.executemany("UPDATE interpretacje_budowa.tresc SET znakow = length(tresc) WHERE interpretacja_id = %s",
                                  [(kl,) for kl, *_ in zmiany])
    if w.wykonaj:
        WYKAZ.write_text("".join(f"{n}\n" for n in sorted(orzeczenia)), encoding="utf-8")
    print(f"orzeczeń do przebudowy pliku: {len(orzeczenia)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
