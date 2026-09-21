#!/usr/bin/env python3
"""Kody pól Worda („[pic]", „HYPERLINK "http://…"") w treści orzeczeń — w plikach składu i w bazie.

Pliki orzeczeń budowane z bazy (68) przejęły artefakty, które wcześniej zdjęto tylko z plików źródłowych. Wzorce
są te same co w `baza/czyszczenie/artefakty_w_tresci.py`, ale zdejmowany jest wyłącznie sam kod pola: białe
znaki łączą się tylko w miejscu wycięcia, reszta układu tekstu zostaje nietknięta (tamto narzędzie łączyło
podwójne spacje w całym pliku). Stary plik idzie do kwarantanny, stara treść z bazy do rejestru
`naprawy.artefakty_worda_20260919`. Po zapisie treść pliku po „Treść:" jest równa nowej treści w bazie.

    python-lex baza/naprawy/81_artefakty_worda_orzeczenia.py LISTA_PLIKÓW [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "czyszczenie"))
from artefakty_w_tresci import WZORCE

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.artefakty_worda_20260919"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-artefakty-worda"
ZNAK = "\x00"
RX_NR = re.compile(r"_(\d+)\.txt$")


def oczysc(tekst: str) -> str:
    for wzor in WZORCE:
        tekst = wzor.sub(ZNAK, tekst)
    tekst = re.sub(rf"(?m)^[ \t]*{ZNAK}+[ \t]*$", "", tekst)
    return re.sub(rf"[ \t]*{ZNAK}+[ \t]*", " ", tekst)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    pliki = [KORZEN / x for x in w.lista.read_text(encoding="utf-8").split()]
    nry = {int(RX_NR.search(p.name).group(1)): p for p in pliki}
    zmienione = zgodne = 0
    with psycopg.connect(DSN) as c:
        if w.wykonaj:
            c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_tresc text,
                          zapisano timestamptz NOT NULL DEFAULT now())""")
        wiersze = c.execute("SELECT nr, tresc FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)", (list(nry),)).fetchall()
        for nr, tresc in wiersze:
            nowa = oczysc(tresc or "")
            plik = nry[nr]
            stary_plik = plik.read_text(encoding="utf-8")
            nowy_plik = oczysc(stary_plik)
            if nowa == tresc and nowy_plik == stary_plik:
                continue
            zmienione += 1
            zgodne += nowy_plik.partition("\nTreść:\n")[2].strip() == nowa.strip()
            if not w.wykonaj:
                continue
            if nowa != tresc:
                c.execute(f"INSERT INTO {REJESTR} (nr, stara_tresc) VALUES (%s, %s) ON CONFLICT (nr) DO NOTHING", (nr, tresc))
                c.execute("UPDATE orzecznictwo.orzeczenie SET tresc = %s, znakow_tresci = length(%s) WHERE nr = %s", (nowa, nowa, nr))
            cel = KWARANTANNA / plik.relative_to(KORZEN / "zrodla")
            cel.parent.mkdir(parents=True, exist_ok=True)
            os.rename(plik, cel)
            plik.write_text(nowy_plik, encoding="utf-8")
    print(f"orzeczeń z artefaktami: {zmienione}; plik po „Treść:” równy nowej treści w bazie: {zgodne}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
