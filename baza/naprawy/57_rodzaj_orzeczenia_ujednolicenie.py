#!/usr/bin/env python3
"""Ujednolicenie nazw rodzajow orzeczen.

Kolumna `rodzaj` niesie trzy slowniki naraz: polski (`wyrok`, `postanowienie`),
angielski z SAOS (`sentence, reason`, `DECISION`) i mieszany z dopiskiem organu
(`postanowienie SN`, `wyrok SN`). Prawnik filtrujacy po „postanowienie" traci
przez to 120 317 postanowien SN i 33 tys. zapisanych po angielsku.

Slownik SAOS: SENTENCE = wyrok, DECISION = postanowienie, RESOLUTION = uchwala,
REGULATION = zarzadzenie, REASON(S) = uzasadnienie. Zapis zlozony („sentence,
reason") znaczy dokument zawierajacy **sentencje i uzasadnienie** — rodzajem
jest wtedy orzeczenie, nie uzasadnienie, wiec bierzemy czlon rozstrzygajacy
w kolejnosci: wyrok > postanowienie > uchwala > zarzadzenie > uzasadnienie.

Zapis addytywny, rejestr cofniecia `naprawy.rodzaj_ujednolicenie_20260917`
trzyma poprzednia nazwe, wiec podzial na postanowienia SN i reszte da sie
odtworzyc.

    python3 baza/naprawy/57_rodzaj_orzeczenia_ujednolicenie.py --na-sucho
    python3 baza/naprawy/57_rodzaj_orzeczenia_ujednolicenie.py --wykonaj
"""
from __future__ import annotations

import argparse
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "rodzaj-ujednolicenie-2026-09-17"
# Kolejnosc ma znaczenie: czlon rozstrzygajacy wygrywa z uzasadnieniem.
CZLONY = [("wyrok", ("sentence", "wyrok")),
          ("postanowienie", ("decision", "postanowienie")),
          ("uchwała", ("resolution", "uchwała", "uchwala")),
          ("zarządzenie", ("regulation", "zarządzenie", "zarzadzenie")),
          ("uzasadnienie", ("reason", "uzasadnienie"))]
# `sentencja` i `sentencja z uzasadnieniem` zostaja nietkniete: mowia, co
# dokument zawiera, a nie jakiego jest rodzaju — wyrok i postanowienie maja
# sentencje tak samo. Sprowadzenie ich do „uzasadnienia" zmienialoby znaczenie.


def ujednolic(rodzaj: str) -> str | None:
    r = (rodzaj or "").lower()
    # Zdjecie z reguly przed dopasowaniem, nie po: „sentencja z uzasadnieniem"
    # zawiera slowo „uzasadnienie" i bez tego wyjatku trafialaby do uzasadnien.
    if r.startswith("sentencja"):
        return None
    for nazwa, slowa in CZLONY:
        if any(s in r for s in slowa):
            return nazwa if nazwa != rodzaj else None
    return None


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        db.execute("SET statement_timeout = '900s'")
        wiersze = db.execute("SELECT rodzaj, count(*) FROM orzecznictwo.orzeczenie "
                             "WHERE rodzaj IS NOT NULL GROUP BY 1").fetchall()
        zmiany = [(r, ujednolic(r), n) for r, n in wiersze]
        zmiany = [(r, nowy, n) for r, nowy, n in zmiany if nowy and nowy != r]
        print(f"nazw do ujednolicenia: {len(zmiany)}   "
              f"wierszy: {sum(n for _, _, n in zmiany)}")
        for r, nowy, n in sorted(zmiany, key=lambda x: -x[2])[:8]:
            print(f"  {r!r} -> {nowy!r}  ({n})")
        if not w.wykonaj or not zmiany:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.rodzaj_ujednolicenie_20260917
                      (nr bigint PRIMARY KEY, rodzaj_przed text, rodzaj_po text, bieg text)""")
        for stary, nowy, _ in zmiany:
            db.execute("""INSERT INTO naprawy.rodzaj_ujednolicenie_20260917
                          SELECT nr, rodzaj, %s, %s FROM orzecznictwo.orzeczenie
                          WHERE rodzaj = %s ON CONFLICT (nr) DO NOTHING""",
                       (nowy, BIEG, stary))
            db.execute("UPDATE orzecznictwo.orzeczenie SET rodzaj = %s WHERE rodzaj = %s",
                       (nowy, stary))
        db.commit()
        print("ujednolicone")


if __name__ == "__main__":
    main()
