#!/usr/bin/env python3
"""Wzory pism w bazie wedle składu `.txt` — dopisanie brakujących i dopełnienie urwanych.

CO SIĘ STAŁO
`wzory_pism_wczytaj.py` ciął książkę EPUB i gubił wzory, które wydawca rozłożył na dwa pliki xhtml:
w `wzory_budowa.wzor` brakowało wzorów 9, 25 i 62, a 45 i 80 kończyły się w połowie objaśnień. Jego wyrażenie
podstawy prawnej myliło też „k.k.w." z „k.k.". Skład `zrodla/wzory-pism/` ma wszystkie 95 wzorów w całości.

REGUŁA
Pierwowzorem jest plik składu: metryczka (Tytuł, Podstawa prawna, Nr) i tekst po „Treść:". Wiersz bazy różny od
pliku (tytuł, podstawa albo treść po ujednoliceniu białych znaków) dostaje wartości z pliku; wzór bez wiersza
jest dopisywany. Rejestr `naprawy.wzory_ze_skladu_20260919` trzyma stare wartości i znacznik dopisania.

    python-lex baza/naprawy/76_wzory_baza_ze_skladu.py --na-sucho
    python-lex baza/naprawy/76_wzory_baza_ze_skladu.py --wykonaj
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "wzory-pism"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.wzory_ze_skladu_20260919"
BIEG = "wzory-ze-skladu-20260919"


def czytaj(plik: Path) -> dict:
    tekst = plik.read_text(encoding="utf-8")
    metryka, _, tresc = tekst.partition("\nTreść:\n")
    pola = dict(w.split(": ", 1) for w in metryka.splitlines() if ": " in w)
    return {"numer": int(pola["Nr"]), "tytul": pola.get("Tytuł", ""), "podstawa": pola.get("Podstawa prawna") or None,
            "tresc": tresc.strip(), "plik": str(plik.relative_to(KORZEN)), "zbior_katalog": plik.parent.name}


def rowne(a: str | None, b: str | None) -> bool:
    return " ".join((a or "").split()) == " ".join((b or "").split())


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    pliki = [czytaj(p) for p in sorted(SKLAD.rglob("*.txt"))]
    with psycopg.connect(DSN) as c:
        baza = {r[1]: r for r in c.execute("SELECT id, numer, tytul, podstawa, tresc, plik, zbior FROM wzory_budowa.wzor")}
        zbior = next(iter(baza.values()))[6] if baza else pliki[0]["zbior_katalog"]
        dopisac = [p for p in pliki if p["numer"] not in baza]
        zmienic = [p for p in pliki if p["numer"] in baza and not (
            rowne(baza[p["numer"]][2], p["tytul"]) and rowne(baza[p["numer"]][3], p["podstawa"]) and rowne(baza[p["numer"]][4], p["tresc"]))]
        print(f"plików w składzie: {len(pliki)}, wierszy w bazie: {len(baza)}; dopisać: {[p['numer'] for p in dopisac]}")
        for p in zmienic:
            b = baza[p["numer"]]
            co = [n for n, x, y in (("tytuł", b[2], p["tytul"]), ("podstawa", b[3], p["podstawa"]), ("treść", b[4], p["tresc"])) if not rowne(x, y)]
            print(f"  zmienić {p['numer']}: {', '.join(co)} (treść {len(b[4] or '')} → {len(p['tresc'])} zn.)")
        if not w.wykonaj:
            return 0
        c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (numer integer PRIMARY KEY, dopisany boolean NOT NULL,
                      stary_tytul text, stara_podstawa text, stara_tresc text, stary_plik text,
                      zapisano timestamptz NOT NULL DEFAULT now())""")
        for p in zmienic:
            b = baza[p["numer"]]
            c.execute(f"INSERT INTO {REJESTR} (numer, dopisany, stary_tytul, stara_podstawa, stara_tresc, stary_plik) VALUES (%s, false, %s, %s, %s, %s)",
                      (p["numer"], b[2], b[3], b[4], b[5]))
            c.execute("UPDATE wzory_budowa.wzor SET tytul = %s, podstawa = %s, tresc = %s, znakow = %s, plik = %s WHERE id = %s",
                      (p["tytul"], p["podstawa"], p["tresc"], len(p["tresc"]), p["plik"], b[0]))
        for p in dopisac:
            c.execute(f"INSERT INTO {REJESTR} (numer, dopisany) VALUES (%s, true)", (p["numer"],))
            c.execute("""INSERT INTO wzory_budowa.wzor (numer, tytul, podstawa, tresc, znakow, zbior, plik, bieg)
                         VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                      (p["numer"], p["tytul"], p["podstawa"], p["tresc"], len(p["tresc"]), zbior, p["plik"], BIEG))
        print(f"zmienionych: {len(zmienic)}, dopisanych: {len(dopisac)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
