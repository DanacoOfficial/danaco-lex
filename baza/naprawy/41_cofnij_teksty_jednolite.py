#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Cofnięcie przepisań wierszy, które nie są działką tego biegu.

Krok 38 wybierał wiersze `akty.akt_tekst` bez filtru po `postac`. Przepisał
więc ze składu także wiersze o postaci `tekst jednolity` — a tam pod pozycją
wydania pierwotnego leży **późniejsze wydanie scalone** i plik składu niesie
inny dokument niż wiersz. Wyjątkiem są wiersze ze znacznikiem
`tekst-z-eli-T-nie-tekst-jednolity`, gdzie etykieta postaci jest błędna,
a treść należy do tej pozycji — tych nie ruszamy.

Skrypt przywraca brzmienie sprzed przepisania z dziennika odwrotu
`baza/robocze/<bieg>/baza-przed.jsonl.zst` i zdejmuje wiersz z rejestru
cofnięcia, żeby rejestr opisywał dokładnie to, co w bazie stoi zmienione.

Tryby: probe | cofnij
"""
import json
import os
import subprocess
import sys

import psycopg
from psycopg.types.json import Jsonb

KORZEN = "/danaco/projekty/danaco-lex"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
ODWROT = f"{KORZEN}/baza/robocze/{BIEG}/baza-przed.jsonl.zst"
PARTIA = 200

DO_COFNIECIA = """
SELECT r.akt_id
  FROM naprawy.akt_tekst_przed_20260916 r
  JOIN akty.akt a ON a.id = r.akt_id
  JOIN akty.akt_tekst t ON t.akt_id = r.akt_id
 WHERE r.bieg = %s
   AND t.postac <> 'tekst ogloszony'
   AND NOT ('tekst-z-eli-T-nie-tekst-jednolity' = ANY (COALESCE(a.wady, '{}')))
"""


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    docelowe = {r[0] for r in con.execute(DO_COFNIECIA, (BIEG,))}
    print(f"wierszy do cofnięcia: {len(docelowe)}")
    if tryb != "cofnij":
        print("tryb próbny — nic nie zapisano")
        return
    if not docelowe:
        return

    cofniete, bez_zapisu = 0, 0
    partia = []
    with subprocess.Popen(["zstd", "-dc", ODWROT], stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as proces:
        for wiersz in proces.stdout:
            zapis = json.loads(wiersz)
            if zapis["akt_id"] not in docelowe:
                continue
            if not zapis["tekst"]:
                bez_zapisu += 1
                continue
            partia.append(zapis)
            if len(partia) >= PARTIA:
                cofniete += zapisz(con, partia)
                partia = []
                print(f"  cofniętych {cofniete}", flush=True)
    if partia:
        cofniete += zapisz(con, partia)

    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, now(), now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/41_cofnij_teksty_jednolite.py", len(docelowe),
         cofniete, bez_zapisu,
         Jsonb({"opis": "cofniecie przepisan wierszy o postaci innej niz "
                        "tekst ogloszony", "bez_zapisu_w_odwrocie": bez_zapisu})),
    )
    con.commit()
    print(f"\ncofniętych wierszy: {cofniete}, bez zapisu w odwrocie: {bez_zapisu}")


def zapisz(con: psycopg.Connection, partia: list[dict]) -> int:
    with con.transaction():
        for zapis in partia:
            con.execute("UPDATE akty.akt_tekst SET tekst = %s WHERE akt_id = %s",
                        (zapis["tekst"], zapis["akt_id"]))
            con.execute("DELETE FROM naprawy.akt_tekst_przed_20260916 "
                        "WHERE akt_id = %s AND bieg = %s", (zapis["akt_id"], BIEG))
    con.commit()
    return len(partia)


if __name__ == "__main__":
    main()
