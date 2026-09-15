#!/usr/bin/env python3
"""Rozdz. 15, kontrola czerwona: tezy odłożone mają stanąć w kolejce ręcznej.

`tezy_wczytanie.py` policzył 219 799 tez odłożonych, ale zapisał je tylko do
metryki biegu. Walidacja sprawdza równanie

    pismiennictwo.teza + wspolne.kolejka_reczna = 1 107 478

i bez tych wierszy pokazuje czerwone. Po odzysku portalowym (20 785 tez
dowiązanych po sygnaturze i dacie) do kolejki idzie 199 014 pozycji.

Powód zapisujemy dosłownie ten, którym kierował się ładowacz:
* `pozycja-interpretacyjna-poza-wykazem-orzeczen` — teza Eureki do interpretacji
  podatkowej; interpretacja nie jest orzeczeniem i nie wchodzi do sześciu
  komponentów, więc pozycja nie ma i nie będzie miała orzeczenia w bazie;
* `teza-bez-orzeczenia` — orzeczenia nie ma w wykazie, a sygnatura i data nie
  wskazały jednoznacznie żadnego istniejącego.

Kolejka jest idempotentna: bieg najpierw kasuje własne wiersze tego etapu.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/07_kolejka_tez_odlozonych.py
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
TEZY = KORZEN / "zrodla/04-tezy/tezy-zebrane.jsonl"
DSN = os.environ.get("LEX_DSN") or "postgresql://lex_budowa@127.0.0.1/lex"
ETAP = "pismiennictwo-tezy"
POWOD_EUREKA = "pozycja-interpretacyjna-poza-wykazem-orzeczen"
POWOD_BEZ = "teza-bez-orzeczenia"
BIALE = re.compile(r"\s+")


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    polacz = psycopg.connect(DSN)
    with polacz.cursor() as k:
        k.execute("SELECT teza_id FROM pismiennictwo.teza")
        w_bazie = {r[0] for r in k}
    print(f"tez w bazie: {len(w_bazie)}", flush=True)

    licz = collections.Counter()
    wiersze = []
    with TEZY.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            licz["wejscie"] += 1
            if r.get("teza_id") in w_bazie:
                continue
            powod = (POWOD_EUREKA if r.get("zrodlo_techniczne") == "eureka"
                     else POWOD_BEZ)
            licz[powod] += 1
            wiersze.append((
                ETAP, "pismiennictwo", "teza", None, powod,
                json.dumps({"teza_id": r.get("teza_id"),
                            "pochodzenie": r.get("pochodzenie"),
                            "sygnatura": r.get("sygnatura"),
                            "data": r.get("data"),
                            "zrodlo_techniczne": r.get("zrodlo_techniczne")},
                           ensure_ascii=False),
            ))
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False), flush=True)
    if na_sucho:
        return 0

    with polacz.cursor() as k:
        k.execute("DELETE FROM wspolne.kolejka_reczna WHERE etap = %s "
                  "AND tabela = 'teza'", (ETAP,))
        skasowanych = k.rowcount
        with k.copy("COPY wspolne.kolejka_reczna "
                    "(etap, schemat, tabela, klucz, powod, dane) FROM STDIN") as kopia:
            for w in wiersze:
                kopia.write_row(w)
    polacz.commit()
    with polacz.cursor() as k:
        k.execute("SELECT count(*) FROM pismiennictwo.teza")
        tez = k.fetchone()[0]
        k.execute("SELECT count(*) FROM wspolne.kolejka_reczna WHERE tabela = 'teza'")
        kolejka = k.fetchone()[0]
        k.execute("SELECT powod, count(*) FROM wspolne.kolejka_reczna "
                  "WHERE etap = %s GROUP BY 1 ORDER BY 2 DESC", (ETAP,))
        rozklad = [{"powod": p, "ile": n} for p, n in k]
    dane = {"tez_w_tablicy": tez, "w_kolejce": kolejka, "suma": tez + kolejka,
            "oczekiwane": 1107478, "zgodne": tez + kolejka == 1107478,
            "skasowanych_starych": skasowanych, "rozklad": rozklad}
    print(json.dumps(dane, ensure_ascii=False, indent=1), flush=True)
    (KORZEN / "dzienniki" / "METRYKA-kolejka-tez.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
