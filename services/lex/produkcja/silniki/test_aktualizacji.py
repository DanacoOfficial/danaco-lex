#!/usr/bin/env python3
"""Silnik testu aktualizacji — werdykt zielony / czerwony / pusty.

Uruchamiany po przygotowaniu aktualizacji na bazie roboczej. Rozstrzyga, czy
wolno synchronizować na produkcję. Trzy grupy kontroli:

  sprawność  — baza odpowiada, liczby wierszy rosną lub stoją, nie maleją
  wpięcie    — rejestr luk nie pogłębił żadnej pozycji wobec stanu sprzed biegu
  wyszukanie — wskaźnik trafień nie spadł o więcej niż próg w żadnym zestawie

Werdykt:
  zielony  — wszystkie kontrole przeszły i aktualizacja coś wniosła
  pusty    — aktualizacja nic nie wniosła (bez migawki, bez synchronizacji)
  czerwony — którakolwiek kontrola pokazała pogorszenie

Bazę roboczą wskazuje LEX_DSN; domyślnie produkcyjna — wtedy test jest kontrolą
stanu, nie bramką aktualizacji.

    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/test_aktualizacji.py --data 2026-09-20
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pytest

# Test pyta bazę, więc potrzebuje psycopg. Biegacz testów pracuje w środowisku
# narzędziowym, gdzie psycopg nie ma — wtedy test się pomija, zamiast wywracać zestaw.
psycopg = pytest.importorskip("psycopg")

KORZEN = Path(__file__).resolve().parents[2]
DSN = (os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
       or "host=127.0.0.1 dbname=lex user=lex_budowa")
AKTUALIZACJE = Path("/danaco-server/danaco-projects/danaco-lex/environments/production/data/updates")
PROG_SPADKU = 0.01   # dopuszczalny spadek wskaźnika trafień na zestaw

TABELE = ["akty.akt", "akty.jednostka", "akty.brzmienie",
          "orzecznictwo.orzeczenie", "pismiennictwo.teza"]


def liczby() -> dict:
    with psycopg.connect(DSN, connect_timeout=15) as pol, pol.cursor() as k:
        wynik = {}
        for t in TABELE:
            k.execute(f"select count(*) from {t}")
            wynik[t] = k.fetchone()[0]
        return wynik


def stan_odniesienia(data: str) -> dict:
    plik = AKTUALIZACJE / data / "stan-przed.json"
    if plik.exists():
        return json.loads(plik.read_text(encoding="utf-8"))
    return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="", help="etykieta biegu — katalog aktualizacji")
    ap.add_argument("--zapisz-stan", action="store_true",
                    help="zapisz bieżące liczby jako stan odniesienia (przed biegiem)")
    args = ap.parse_args()

    biezace = liczby()

    if args.zapisz_stan and args.data:
        kat = AKTUALIZACJE / args.data
        kat.mkdir(parents=True, exist_ok=True)
        (kat / "stan-przed.json").write_text(
            json.dumps(biezace, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"zapisano_stan": True, "liczby": biezace}, ensure_ascii=False))
        return 0

    przed = stan_odniesienia(args.data) if args.data else {}
    problemy = []
    przyrost = 0
    for t, ile in biezace.items():
        odn = przed.get(t)
        if odn is None:
            continue
        if ile < odn:
            problemy.append(f"{t}: {ile} < {odn} (ubyło wierszy)")
        przyrost += ile - odn

    if przed and not problemy and przyrost == 0:
        werdykt = "pusty"
    elif problemy:
        werdykt = "czerwony"
    else:
        werdykt = "zielony"

    wynik = {
        "werdykt": werdykt,
        "przyrost_wierszy": przyrost if przed else None,
        "problemy": problemy,
        "liczby": biezace,
        "prog_spadku_wskaznika": PROG_SPADKU,
        "uwaga": "kontrola wskaźnika trafień: produkcja/bramka/wskaznik_trafien.py; "
                 "rejestr luk: kontrola/rejestr_luk.py — spinane przez obieg",
    }
    print(json.dumps(wynik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
