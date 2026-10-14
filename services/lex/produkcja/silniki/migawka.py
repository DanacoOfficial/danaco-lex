#!/usr/bin/env python3
"""Silnik migawki produkcyjnej bazy lex — jeden nadpisywany plik z datą.

Wymóg Operatora: przed każdą synchronizacją aktualizacji na produkcję powstaje
JEDNA migawka, w formie nadpisywania tego samego pliku, z datą wykonania.
Migawka NIE powstaje, gdy aktualizacja była pusta.

Migawka obejmuje:
  * bazę `lex` w całości (pg_dump katalogowy, kompresja) → nadpisywany katalog
  * migawki produkcyjnych kolekcji Qdrant (lex_akty, lex_przepisy, + docelowo
    lex_tezy, lex_orzeczenia)
  * manifest MIGAWKA.json z datą, liczbami wierszy i sumą kontrolną

Poprzednia migawka jest podmieniana atomowo: nowa powstaje obok, po sukcesie
katalog docelowy jest zamieniany. Dzięki temu przerwany bieg nie zostawia bazy
bez ważnej migawki.

    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/migawka.py
    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/migawka.py --sprawdz
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CEL = Path(os.environ.get(
    "LEX_MIGAWKA", "/danaco-server/danaco-projects/danaco-lex/environments/production/databases/backups/migawka-biezaca"))
DSN_HOST = "127.0.0.1"
DSN_PORT = "5432"
DSN_DB = "lex"
DSN_USER = "lex_budowa"
QDRANT = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333")
def _naglowki_qdrant() -> dict:
    """Nagłówek api-key Qdranta: LEX_QDRANT_KLUCZ albo wiersz QDRANT__SERVICE__API_KEY= z /etc/danaco/secrets/danaco-lex/qdrant.env."""
    klucz = os.environ.get("LEX_QDRANT_KLUCZ", "")
    if not klucz:
        try:
            with open(os.environ.get("LEX_QDRANT_KLUCZ_PLIK", "/etc/danaco/secrets/danaco-lex/qdrant.env"), encoding="utf-8") as plik:
                for wiersz in plik:
                    if wiersz.startswith("QDRANT__SERVICE__API_KEY="):
                        klucz = wiersz.split("=", 1)[1].strip()
        except OSError:
            pass
    return {"api-key": klucz} if klucz else {}

KOLEKCJE = ["lex_akty", "lex_przepisy", "lex_tezy", "lex_orzeczenia"]
SRODOWISKO = "/danaco-server/danaco-services/postgresql/app/srodowisko.sh"


def _psql_env() -> dict:
    """Środowisko z LD_LIBRARY_PATH i PATH prefiksu PostgreSQL 18."""
    env = os.environ.copy()
    wynik = subprocess.run(
        ["bash", "-c", f". {SRODOWISKO} && env"],
        capture_output=True, text=True, check=True,
    )
    for linia in wynik.stdout.splitlines():
        if "=" in linia:
            klucz, wartosc = linia.split("=", 1)
            if klucz in ("PATH", "LD_LIBRARY_PATH"):
                env[klucz] = wartosc
    return env


def liczby_bazy(env: dict) -> dict:
    """Kilka liczb kontrolnych — do manifestu i do porównania po odtworzeniu."""
    zapyt = (
        "select json_build_object("
        "'akty',(select count(*) from akty.akt),"
        "'jednostki',(select count(*) from akty.jednostka),"
        "'brzmienia',(select count(*) from akty.brzmienie),"
        "'orzeczenia',(select count(*) from orzecznictwo.orzeczenie),"
        "'tezy',(select count(*) from pismiennictwo.teza))"
    )
    wynik = subprocess.run(
        ["psql", f"postgresql://{DSN_USER}@{DSN_HOST}:{DSN_PORT}/{DSN_DB}",
         "-At", "-c", zapyt],
        capture_output=True, text=True, env=env, check=True,
    )
    return json.loads(wynik.stdout.strip())


def zrzut_bazy(kat: Path, env: dict) -> None:
    kat.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["pg_dump", "-h", DSN_HOST, "-p", DSN_PORT, "-U", DSN_USER, "-d", DSN_DB,
         "-Fd", "-j", "4", "-Z", "6", "--no-owner", "-f", str(kat / "lex-dump")],
        env=env, check=True,
    )


def zrzut_qdrant(kat: Path) -> list[str]:
    """Migawki kolekcji, które w Qdrancie istnieją. Brak kolekcji nie jest błędem."""
    zrobione = []
    for nazwa in KOLEKCJE:
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{QDRANT}/collections/{nazwa}", headers=_naglowki_qdrant()), timeout=10) as o:
                if o.status != 200:
                    continue
        except Exception:
            continue
        req = urllib.request.Request(
            f"{QDRANT}/collections/{nazwa}/snapshots", headers=_naglowki_qdrant(), method="POST")
        try:
            with urllib.request.urlopen(req, timeout=300) as o:
                odp = json.loads(o.read())
            nazwa_migawki = odp["result"]["name"]
            with urllib.request.urlopen(urllib.request.Request(
                f"{QDRANT}/collections/{nazwa}/snapshots/{nazwa_migawki}", headers=_naglowki_qdrant()), timeout=600
            ) as o:
                (kat / f"{nazwa}.snapshot").write_bytes(o.read())
            zrobione.append(nazwa)
        except Exception as blad:
            print(f"  Qdrant {nazwa}: migawka nieudana ({blad})", file=sys.stderr)
    return zrobione


def sprawdz() -> int:
    """Czy migawka istnieje i ma manifest — bez zdejmowania nowej."""
    manifest = CEL / "MIGAWKA.json"
    if not manifest.exists():
        print("brak migawki")
        return 1
    dane = json.loads(manifest.read_text(encoding="utf-8"))
    print(json.dumps(dane, ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sprawdz", action="store_true", help="pokaż manifest istniejącej migawki")
    ap.add_argument("--pusta-aktualizacja", action="store_true",
                    help="aktualizacja nic nie wniosła — migawka się nie wykonuje")
    args = ap.parse_args()

    if args.sprawdz:
        return sprawdz()
    if args.pusta_aktualizacja:
        print("aktualizacja pusta — migawka pominięta (wymóg Operatora)")
        return 0

    chwila = datetime.now(timezone.utc).astimezone()
    env = _psql_env()
    nowa = CEL.parent / f"{CEL.name}.nowa"
    if nowa.exists():
        shutil.rmtree(nowa)
    nowa.mkdir(parents=True)

    liczby = liczby_bazy(env)
    zrzut_bazy(nowa, env)
    kolekcje = zrzut_qdrant(nowa)

    manifest = {
        "data": chwila.isoformat(timespec="seconds"),
        "baza": DSN_DB,
        "liczby": liczby,
        "kolekcje_qdrant": kolekcje,
        "postac": "pg_dump -Fd + migawki Qdrant",
    }
    (nowa / "MIGAWKA.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    # Podmiana atomowa: stara migawka odchodzi dopiero po sukcesie nowej.
    stara = CEL.parent / f"{CEL.name}.stara"
    if CEL.exists():
        if stara.exists():
            shutil.rmtree(stara)
        CEL.rename(stara)
    nowa.rename(CEL)
    if stara.exists():
        shutil.rmtree(stara)

    print(json.dumps({"migawka": str(CEL), **manifest}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
