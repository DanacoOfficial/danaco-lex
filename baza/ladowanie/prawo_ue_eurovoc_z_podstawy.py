#!/usr/bin/env python3
"""Deskryptory EuroVoc dla wersji skonsolidowanych — przeniesione z aktu podstawowego.

Wydawca opisuje EuroVoc-iem akty podstawowe, nie ich wersje skonsolidowane:
w sektorze 3 deskryptory ma 90% aktów, w sektorze 2 — 99%, w sektorze 0 — żaden.
Wersja skonsolidowana jest jednak tym samym aktem w innym brzmieniu, a wydawca
sam wskazuje, którym: predykatem `act_consolidated_based_on_resource_legal`.

Przenosimy więc deskryptory po tym wskazaniu. Nie powstaje przez to żadna nasza
klasyfikacja — to ten sam zestaw pojęć EuroVoc, przypisany drogą, którą wskazał
wydawca. Osobny `bieg` trzyma pochodzenie rozłącznie i pozwala cofnąć wpis.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN",
                     "postgresql://lex_budowa@127.0.0.1:5432/lex")
SCHEMAT = "prawo_ue_budowa"
PARTIA = 2000

WSTAW = f"""
INSERT INTO {SCHEMAT}.deskryptor_eurovoc (akt_id, pojecie, bieg)
SELECT k.id, d.pojecie, %s
  FROM {SCHEMAT}.akt_ue k
  JOIN {SCHEMAT}.powiazanie_ue p
    ON p.akt_id = k.id
   AND p.predykat = 'act_consolidated_based_on_resource_legal'
  JOIN {SCHEMAT}.akt_ue b ON b.celex = p.celex_docelowy
  JOIN {SCHEMAT}.deskryptor_eurovoc d ON d.akt_id = b.id
 WHERE k.sektor = '0'
   AND k.id > %s AND k.id <= %s
ON CONFLICT DO NOTHING
"""


def main() -> int:
    bieg = sys.argv[1] if len(sys.argv) > 1 else (
        f"prawo-ue-{date.today():%Y-%m-%d}-eurovoc-z-podstawy")
    with psycopg.connect(DSN, autocommit=False) as pol:
        with pol.cursor() as k:
            k.execute(f"SELECT coalesce(max(id), 0) FROM {SCHEMAT}.akt_ue")
            koniec = k.fetchone()[0]
        wstawione = 0
        for od in range(0, koniec, PARTIA):
            with pol.cursor() as k:
                k.execute(WSTAW, (bieg, od, od + PARTIA))
                wstawione += k.rowcount
            pol.commit()
        with pol.cursor() as k:
            k.execute(
                "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec,"
                " wyjscie, metryka, wynik) VALUES ('41-prawo-ue-eurovoc',"
                " 'baza/ladowanie/prawo_ue_eurovoc_z_podstawy.py', now(), now(),"
                " %s, %s, 'ok')",
                (wstawione,
                 json.dumps({"bieg": bieg, "wstawione": wstawione,
                             "cofniecie": f"DELETE FROM {SCHEMAT}."
                                          f"deskryptor_eurovoc WHERE bieg='{bieg}'"},
                            ensure_ascii=False)))
        pol.commit()
    print(f"deskryptorow przeniesionych z aktu podstawowego: {wstawione}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
