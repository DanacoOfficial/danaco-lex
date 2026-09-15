#!/usr/bin/env python3
"""Autotezy z podów Qwen3.5 → `pismiennictwo.autoteza` (bieg 15.09.2026 wieczór).

Wejście: `katalogowanie/autotezy/bieg-qwen35/wyniki/tezy-*.jsonl` — po jednym wierszu
na orzeczenie, pola generatora v3 (`danaco_id`, `jednostka_redakcyjna`, `akt_prawny`,
`teza`, `status`, `flagi`, `model`).

Zasady biegu
------------
* jedno orzeczenie — jedna autoteza: przy powtórzeniach wygrywa `status = 'gotowa'`,
  potem dłuższa teza (paczki bywały dogrywane dwóm podom);
* pomijane są orzeczenia, które mają już tezę albo autotezę w bazie — ten bieg niczego
  nie nadpisuje i nie kasuje;
* `do_publikacji` tylko dla `status = 'gotowa'` z niepustą tezą; reszta wchodzi
  oznaczona, z powodem wstrzymania (zasada z rozdz. 7.1);
* `nr` DanacoLex zostaje pusty — nadaje go blok `autoteza` z `baza/indeksy/10-numer-nadanie.sql`;
* wstawione `id` zapisuje rejestr biegu w `dzienniki/`, więc bieg cofa się jednym
  poleceniem (`--cofnij <plik rejestru>`), razem z wiązaniami norm tych autotez.

    P=/danaco/programy/srodowiska/lex/bin/python3
    $P baza/ladowanie/autotezy_qwen_wczytaj.py --na-sucho
    $P baza/ladowanie/autotezy_qwen_wczytaj.py --wykonaj --bieg 2026-09-15-qwen
    $P baza/ladowanie/autotezy_qwen_wczytaj.py --cofnij dzienniki/autotezy-qwen-2026-09-15-qwen.json
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import pathlib

import psycopg

KORZEN = pathlib.Path(__file__).resolve().parents[2]
WYNIKI = KORZEN / "katalogowanie" / "autotezy" / "bieg-qwen35" / "wyniki"
DZIENNIKI = KORZEN / "dzienniki"
DSN = (os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
       or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa")
KOLUMNY = ("orzeczenie_nr", "pozycja", "norma", "akt_prawny", "teza", "status", "model",
           "flagi", "do_publikacji", "powod_wstrzymania")


def wczytaj_wyniki(katalog: pathlib.Path) -> tuple[dict[int, dict], collections.Counter]:
    """Najlepsza autoteza na orzeczenie: gotowa przed nieczytelną, dłuższa przed krótszą."""
    licz = collections.Counter()
    najlepsze: dict[int, dict] = {}
    for plik in sorted(katalog.glob("tezy-*.jsonl")):
        for linia in plik.read_text(encoding="utf-8").splitlines():
            if not linia.strip():
                continue
            rekord = json.loads(linia)
            licz["wejscie"] += 1
            nr = rekord.get("danaco_id")
            if nr is None:
                licz["bez-danaco-id"] += 1
                continue
            waga = (rekord.get("status") == "gotowa", len(rekord.get("teza") or ""))
            poprzednia = najlepsze.get(nr)
            if poprzednia is None:
                najlepsze[nr] = rekord
            else:
                licz["powtorzenia"] += 1
                if waga > (poprzednia.get("status") == "gotowa", len(poprzednia.get("teza") or "")):
                    najlepsze[nr] = rekord
    licz["orzeczen"] = len(najlepsze)
    return najlepsze, licz


def wiersz(rekord: dict) -> dict:
    teza = rekord.get("teza")
    gotowa = rekord.get("status") == "gotowa" and bool(teza)
    return {
        "orzeczenie_nr": rekord["danaco_id"],
        "pozycja": rekord.get("pozycja"),
        "norma": rekord.get("jednostka_redakcyjna"),
        "akt_prawny": rekord.get("akt_prawny"),
        "teza": teza,
        "status": rekord.get("status"),
        "model": rekord.get("model"),
        "flagi": rekord.get("flagi") or [],
        "do_publikacji": gotowa,
        "powod_wstrzymania": None if gotowa else (
            "brak-podstawy-wg-modelu" if rekord.get("status") == "BRAK_PODSTAWY"
            else "blad-formatu-odpowiedzi-modelu"),
    }


def odsiej(pol: psycopg.Connection, najlepsze: dict[int, dict], licz: collections.Counter) -> list[dict]:
    numery = list(najlepsze)
    with pol.cursor() as kur:
        kur.execute("SELECT nr, stan_tezy FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)", (numery,))
        stany = dict(kur.fetchall())
        kur.execute("SELECT DISTINCT orzeczenie_nr FROM pismiennictwo.autoteza WHERE orzeczenie_nr = ANY(%s)",
                    (numery,))
        maja_autoteze = {w[0] for w in kur}
    wiersze = []
    for nr, rekord in sorted(najlepsze.items()):
        if nr not in stany:
            licz["pominiete-bez-orzeczenia"] += 1
            continue
        if nr in maja_autoteze:
            licz["pominiete-maja-autoteze"] += 1
            continue
        if stany[nr] == "z-teza":
            licz["pominiete-maja-teze"] += 1
            continue
        # Odmowa modelu nie jest autotezą: więz `autoteza_status_check` zna tylko `gotowa`
        # i `blad-formatu`, a wiersz bez tezy niczego nie wnosi. Ślad zostaje w plikach biegu.
        if rekord.get("status") == "BRAK_PODSTAWY":
            licz["pominiete-brak-podstawy"] += 1
            continue
        w = wiersz(rekord)
        licz[f"status-{w['status']}"] += 1
        licz["do-publikacji" if w["do_publikacji"] else "wstrzymane"] += 1
        wiersze.append(w)
    licz["do-wstawienia"] = len(wiersze)
    return wiersze


def wstaw(pol: psycopg.Connection, wiersze: list[dict], partia: int = 2000) -> list[int]:
    idki: list[int] = []
    kolumny = ", ".join(KOLUMNY)
    miejsca = ", ".join(["%s"] * len(KOLUMNY))
    with pol.cursor() as kur:
        for poczatek in range(0, len(wiersze), partia):
            for w in wiersze[poczatek:poczatek + partia]:
                kur.execute(f"INSERT INTO pismiennictwo.autoteza ({kolumny}) VALUES ({miejsca}) RETURNING id",
                            tuple(w[k] for k in KOLUMNY))
                idki.append(kur.fetchone()[0])
            pol.commit()
    return idki


def cofnij(pol: psycopg.Connection, rejestr: pathlib.Path) -> dict:
    dane = json.loads(rejestr.read_text(encoding="utf-8"))
    idki = dane["id"]
    with pol.cursor() as kur:
        kur.execute("DELETE FROM pismiennictwo.norma_tezy_jednostka j USING pismiennictwo.norma_tezy n"
                    " WHERE j.norma_tezy_id = n.id AND n.autoteza_id = ANY(%s)", (idki,))
        wiazania = kur.rowcount
        kur.execute("DELETE FROM pismiennictwo.norma_tezy WHERE autoteza_id = ANY(%s)", (idki,))
        normy = kur.rowcount
        kur.execute("DELETE FROM wspolne.indeks WHERE schemat = 'pismiennictwo' AND tabela = 'autoteza'"
                    " AND klucz = ANY(%s)", (idki,))
        rejestry = kur.rowcount
        kur.execute("DELETE FROM pismiennictwo.autoteza WHERE id = ANY(%s)", (idki,))
        autotezy = kur.rowcount
    pol.commit()
    return {"autotezy": autotezy, "normy": normy, "wiazania": wiazania, "rejestr": rejestry}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--na-sucho", action="store_true", help="policz i pokaż próbkę, nic nie zapisuj")
    ap.add_argument("--wykonaj", action="store_true", help="wstaw autotezy do bazy")
    ap.add_argument("--cofnij", type=pathlib.Path, help="plik rejestru biegu do cofnięcia")
    ap.add_argument("--bieg", default=dt.datetime.now(tz=dt.timezone.utc).date().isoformat() + "-qwen")
    ap.add_argument("--wyniki", type=pathlib.Path, default=WYNIKI,
                    help="katalog z plikami tezy-*.jsonl, gdy leżą poza projektem")
    a = ap.parse_args()

    with psycopg.connect(DSN, connect_timeout=15) as pol:
        pol.execute("SET statement_timeout = '30min'")
        if a.cofnij:
            print(json.dumps(cofnij(pol, a.cofnij), ensure_ascii=False), flush=True)
            return 0
        najlepsze, licz = wczytaj_wyniki(a.wyniki)
        wiersze = odsiej(pol, najlepsze, licz)
        print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False, indent=1), flush=True)
        if not a.wykonaj:
            for w in wiersze[:3]:
                print(json.dumps({k: (v[:160] if isinstance(v, str) else v) for k, v in w.items()},
                                 ensure_ascii=False), flush=True)
            return 0
        idki = wstaw(pol, wiersze)
    DZIENNIKI.mkdir(exist_ok=True)
    rejestr = DZIENNIKI / f"autotezy-qwen-{a.bieg}.json"
    rejestr.write_text(json.dumps({"bieg": a.bieg, "wstawionych": len(idki), "id": idki},
                                  ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"wstawionych": len(idki), "rejestr": str(rejestr)}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
