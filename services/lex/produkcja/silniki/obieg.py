#!/usr/bin/env python3
"""Orkiestrator obiegu aktualizacji bazy lex — łańcuch silników z drogą odwrotu.

Spina silniki w kolejność wymaganą przez Operatora:

    STOP? → aktualizacja → przygotowanie → test →
        werdykt zielony  → migawka → synchronizacja → potwierdzenie
                           (sukces → /aktualizacje/dodane; porażka → odtworzenie z migawki + /cofniete)
        werdykt czerwony → /aktualizacje/cofniete
        werdykt pusty    → bez migawki, bez synchronizacji, wiersz „bez zmian"
    → powiadomienie e-mail (zawsze, gdy coś zaszło)

Każdy krok danych jest osobnym programem (silnikiem); ten plik nimi steruje,
liczy czas, zapisuje dziennik i rozstrzyga rozgałęzienie. Kroki, których silniki
powstają w domknięciu bazy, są wskazane w KROKI i wymienne bez zmiany logiki.

    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/obieg.py --sucho
    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/obieg.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
SILNIKI = KORZEN / "produkcja" / "silniki"
PY_LEX = "/danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3"

AKTUALIZACJE = Path("/danaco-server/danaco-projects/danaco-lex/environments/production/data/updates")
STOP = AKTUALIZACJE / "STOP"
DZIENNIK = AKTUALIZACJE / "dziennik.jsonl"


def wiersz_dziennika(dane: dict) -> None:
    dane["czas"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with DZIENNIK.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dane, ensure_ascii=False) + "\n")


def krok(nazwa: str, polecenie: list[str], sucho: bool) -> dict:
    """Uruchom jeden silnik, zwróć jego kod i (jeśli JSON) sparsowane wyjście."""
    print(f"[{nazwa}] {' '.join(polecenie)}", flush=True)
    if sucho:
        return {"nazwa": nazwa, "kod": 0, "sucho": True}
    t0 = time.time()
    wynik = subprocess.run(polecenie, capture_output=True, text=True)
    dane = {"nazwa": nazwa, "kod": wynik.returncode, "sekund": round(time.time() - t0, 1)}
    ostatnia = wynik.stdout.strip().splitlines()[-1] if wynik.stdout.strip() else ""
    try:
        dane["wynik"] = json.loads(ostatnia)
    except ValueError:
        dane["ogon"] = ostatnia[:400]
    if wynik.returncode != 0:
        dane["blad"] = wynik.stderr.strip()[-400:]
    return dane


def biegi(data: str) -> dict:
    """Definicja kroków danych. Ścieżki silników domknięcia — wymienne."""
    return {
        # Silnik pobrania różnicowego ze sprawdzonych źródeł do bazy roboczej.
        "aktualizacja": [PY_LEX, str(SILNIKI / "aktualizacja.py"), "--data", data],
        # Przygotowanie: rozbiór, indeks, wektor, powiązania na bazie roboczej.
        "przygotowanie": [PY_LEX, str(SILNIKI / "przygotowanie.py"), "--data", data],
        # Test sprawności i poprawności; zwraca werdykt zielony/czerwony/pusty.
        "test": [PY_LEX, str(SILNIKI / "test_aktualizacji.py"), "--data", data],
        # Migawka produkcyjna przed synchronizacją.
        "migawka": [PY_LEX, str(SILNIKI / "migawka.py")],
        # Synchronizacja różnicy z bazy roboczej na produkcję.
        "synchronizacja": [PY_LEX, str(SILNIKI / "synchronizacja.py"), "--data", data],
        # Powiadomienie o zakresie.
        "powiadomienie": [PY_LEX, str(SILNIKI / "powiadomienie.py"),
                          "--zakres", str(AKTUALIZACJE / data / "zakres.json"),
                          "--kat", str(AKTUALIZACJE / data)],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sucho", action="store_true", help="przejdź łańcuch bez uruchamiania silników")
    ap.add_argument("--data", default="", help="etykieta biegu; domyślnie dzisiejsza data")
    args = ap.parse_args()

    if STOP.exists():
        print("wyłącznik STOP obecny — obieg wstrzymany przed pobraniem")
        wiersz_dziennika({"zdarzenie": "stop", "decyzja": "wstrzymano"})
        return 0

    data = args.data or datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    k = biegi(data)
    slad = []

    for nazwa in ("aktualizacja", "przygotowanie", "test"):
        r = krok(nazwa, k[nazwa], args.sucho)
        slad.append(r)
        if r["kod"] != 0:
            wiersz_dziennika({"data": data, "decyzja": "błąd", "krok": nazwa, "slad": slad})
            print(f"krok {nazwa} nieudany — obieg przerwany", file=sys.stderr)
            return 1

    werdykt = "zielony" if args.sucho else (
        (slad[-1].get("wynik") or {}).get("werdykt", "czerwony"))

    if werdykt == "pusty":
        wiersz_dziennika({"data": data, "decyzja": "bez zmian"})
        print("aktualizacja pusta — bez migawki i synchronizacji")
    elif werdykt == "zielony":
        for nazwa in ("migawka", "synchronizacja"):
            r = krok(nazwa, k[nazwa], args.sucho)
            slad.append(r)
            if r["kod"] != 0:
                # Synchronizacja nieudana → produkcja wraca z migawki (droga odwrotu).
                wiersz_dziennika({"data": data, "decyzja": "cofnięto po synchronizacji",
                                  "krok": nazwa, "slad": slad})
                print(f"krok {nazwa} nieudany — cofnięto do /aktualizacje/cofniete",
                      file=sys.stderr)
                _przenies(data, "cofniete", "synchronizacja nieudana")
                return 1
        _przenies(data, "dodane", "weszło")
        wiersz_dziennika({"data": data, "decyzja": "weszło", "slad": slad})
    else:
        wiersz_dziennika({"data": data, "decyzja": "cofnięto", "slad": slad})
        _przenies(data, "cofniete", "test czerwony")
        print("werdykt czerwony — aktualizacja cofnięta")

    krok("powiadomienie", k["powiadomienie"], args.sucho)
    return 0


def _przenies(data: str, dokad: str, powod: str) -> None:
    """Zaznacz w katalogu obiegu, gdzie trafiło źródło aktualizacji."""
    zrodlo = AKTUALIZACJE / data
    znacznik = zrodlo / f".{dokad}"
    zrodlo.mkdir(parents=True, exist_ok=True)
    znacznik.write_text(f"{powod}\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
