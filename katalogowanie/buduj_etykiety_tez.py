#!/usr/bin/env python3
"""Etykiety wektorów dla tez — wejście do kolekcji `lex_tezy`.

Po co
-----
Wyszukiwanie po znaczeniu obejmuje dziś jednostki i akty. Tezy stoją poza nim
w komplecie (908 464 pozycje), a to one niosą myśl orzeczniczą: prawnik pyta
o problem, nie o numer artykułu. Tor adresowy ma już swoją drogę do orzeczeń —
`pismiennictwo.norma_tezy` wiąże tezę z jednostką aktu. Wektor odpowiada na
pytanie, na które adres nie odpowiada: „co sąd o tym powiedział”.

Postać etykiety
---------------
Etykietą jest **sama teza**, bez normy i bez sygnatury. Norma prowadzi już do
tezy torem adresowym, a doklejona do etykiety zabierałaby okno wektora treści
— przy oknie 128 tokenów każdy człon porządkowy kosztuje fragment myśli.
To ta sama zasada, co przy przepisach: wektor krótki, reszta w ładunku punktu.

Ładunek punktu niesie `nr`, `orzeczenie_nr`, `sygnatura`, `norma`, `dziedzina`,
`pochodzenie` i `publikowalna` — tyle, żeby wynik dało się pokazać i odfiltrować
bez wracania do bazy.

Tezy wstrzymane (`do_ponownej_ekstrakcji`, decyzja 35) i oznaczone jako duplikat
nie wchodzą: punkt w kolekcji jest obietnicą, że wynik wolno pokazać.

    /danaco/programy/srodowiska/lex/bin/python3 katalogowanie/buduj_etykiety_tez.py --sucho
    /danaco/programy/srodowiska/lex/bin/python3 katalogowanie/buduj_etykiety_tez.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[1]
WYJSCIE = KORZEN / "zrodla" / "wyciag" / "wektory" / "etykiety-tezy-v2.jsonl"
METRYKA = KORZEN / "zrodla" / "wyciag" / "wektory" / "METRYKA-etykiety-tez.json"
DSN = (os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
       or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa")

# Okno modelu to 128 tokenów; 600 znaków z zapasem je wypełnia, a dłuższy napis
# i tak zostałby ucięty przez tokenizator — lepiej uciąć na granicy zdania tutaj.
LIMIT_ZNAKOW = 600
MIN_ZNAKOW = 40

ZAPYTANIE = """
    SELECT t.nr, t.orzeczenie_nr, t.teza, t.norma, t.sygnatura, t.dziedzina,
           t.pochodzenie, t.postac, t.duplikat_do, t.flagi
      FROM pismiennictwo.teza t
     WHERE t.teza IS NOT NULL AND length(btrim(t.teza)) >= %s
     ORDER BY t.nr
"""


def skroc(tekst: str) -> str:
    """Skraca do limitu na granicy zdania, a gdy jej nie ma — na granicy wyrazu."""
    tekst = re.sub(r"\s+", " ", tekst).strip()
    if len(tekst) <= LIMIT_ZNAKOW:
        return tekst
    uciety = tekst[:LIMIT_ZNAKOW]
    kropka = uciety.rfind(". ")
    if kropka > LIMIT_ZNAKOW // 2:
        return uciety[: kropka + 1]
    spacja = uciety.rfind(" ")
    return uciety[:spacja] if spacja > 0 else uciety


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sucho", action="store_true", help="policz, nic nie zapisuj")
    a = ap.parse_args()

    licz = {"czytanych": 0, "pominietych_duplikat": 0, "pominietych_wstrzymanych": 0,
            "zapisanych": 0, "skroconych": 0}
    WYJSCIE.parent.mkdir(parents=True, exist_ok=True)
    wy = None if a.sucho else WYJSCIE.open("w", encoding="utf-8")
    try:
        with psycopg.connect(DSN, connect_timeout=15) as pol:
            with pol.cursor(name="tezy") as kur:
                kur.itersize = 50_000
                kur.execute(ZAPYTANIE, (MIN_ZNAKOW,))
                for (nr, orzeczenie_nr, teza, norma, sygnatura, dziedzina,
                     pochodzenie, postac, duplikat_do, flagi) in kur:
                    licz["czytanych"] += 1
                    if duplikat_do:
                        licz["pominietych_duplikat"] += 1
                        continue
                    if "do_ponownej_ekstrakcji" in (flagi or []):
                        licz["pominietych_wstrzymanych"] += 1
                        continue
                    etykieta = skroc(teza)
                    if len(etykieta) < len(re.sub(r"\s+", " ", teza).strip()):
                        licz["skroconych"] += 1
                    licz["zapisanych"] += 1
                    if wy is not None:
                        wy.write(json.dumps({
                            "nr": nr, "orzeczenie_nr": orzeczenie_nr,
                            "etykieta": etykieta, "znakow": len(etykieta),
                            "norma": norma or "", "sygnatura": sygnatura or "",
                            "dziedzina": dziedzina or "", "pochodzenie": pochodzenie,
                            "postac": postac or "",
                        }, ensure_ascii=False) + "\n")
    finally:
        if wy is not None:
            wy.close()

    if not a.sucho:
        METRYKA.write_text(json.dumps(licz, ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8")
    print(json.dumps(licz, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
