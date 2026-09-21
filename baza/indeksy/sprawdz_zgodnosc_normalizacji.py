#!/usr/bin/env python3
"""Zgodność normalizacji numeru między Pythonem a bazą, na prawdziwych oznaczeniach.

`baza/indeksy/normalizacja.py` i `wspolne.numer_doslowny` w bazie muszą dawać ten
sam wynik — inaczej tor dosłowny w PostgreSQL zwróci co innego niż plik
`indeks-doslowny.json`, który zastępuje, i nikt tego nie zauważy do zapytania
użytkownika. Testy jednostkowe sprawdzają obie strony osobno; ten skrypt porównuje
je na wszystkich oznaczeniach z pliku etykiet przepisów z katalogu roboczego (`baza/miejsca.py`).

Działa na dowolnej bazie z wczytanym `00-funkcje.sql` — także na klastrze suchej
próby. Niczego nie zmienia: zakłada tabelę tymczasową w swojej sesji.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import normalizacja as norm
import polaczenie as pol

ETYKIETY = pol.KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory" / "etykiety-przepisy.jsonl"


def wczytaj_oznaczenia(ile: int | None) -> list[tuple[str, str]]:
    """(oznaczenie, wynik normalizacji w Pythonie) — puste oznaczenia pomijane."""
    if not ETYKIETY.exists():
        raise SystemExit(f"Brak {ETYKIETY}")
    pary: list[tuple[str, str]] = []
    with ETYKIETY.open(encoding="utf-8") as zrodlo:
        for linia in zrodlo:
            if not linia.strip():
                continue
            oznaczenie = (json.loads(linia).get("oznaczenie") or "").strip()
            if not oznaczenie or "\t" in oznaczenie or "\n" in oznaczenie:
                continue
            pary.append((oznaczenie, norm.numer_z_oznaczenia(oznaczenie) or ""))
            if ile and len(pary) >= ile:
                break
    return pary


def porownaj(pary: list[tuple[str, str]]) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", encoding="utf-8",
                                     delete=False) as plik:
        for oznaczenie, wynik in pary:
            plik.write(f"{oznaczenie}\t{wynik}\n")
        sciezka = Path(plik.name)
    try:
        wyjscie = pol.wykonaj(
            "CREATE TEMP TABLE proba (oznaczenie text, python text);\n"
            f"\\copy proba FROM '{sciezka}' WITH (FORMAT text)\n"
            "SELECT count(*) FILTER (WHERE coalesce(wspolne.numer_z_oznaczenia(oznaczenie), '')"
            "                        IS DISTINCT FROM python) AS niezgodnych,\n"
            "       count(*) AS wszystkich FROM proba;\n"
            "SELECT oznaczenie, python, coalesce(wspolne.numer_z_oznaczenia(oznaczenie), '') AS baza\n"
            "  FROM proba\n"
            " WHERE coalesce(wspolne.numer_z_oznaczenia(oznaczenie), '') IS DISTINCT FROM python\n"
            " LIMIT 20;", timeout=1800)
    finally:
        sciezka.unlink(missing_ok=True)

    linie = [w for w in wyjscie.splitlines() if w.strip()]
    niezgodnych, wszystkich = (int(x) for x in linie[0].split("|"))
    pol.pisz(f"oznaczeń sprawdzonych: {wszystkich}")
    pol.pisz(f"niezgodnych Python ↔ baza: {niezgodnych}")
    for linia in linie[1:]:
        pol.pisz(f"  {linia}")
    return niezgodnych == 0


def main() -> int:
    p = argparse.ArgumentParser(description="Normalizacja numeru: Python wobec bazy.")
    p.add_argument("--ile", type=int, help="ogranicz próbę do pierwszych N oznaczeń")
    a = p.parse_args()

    if not pol.serwer_odpowiada():
        pol.pisz(f"serwer nie odpowiada na {pol.DSN}")
        return 2
    pary = wczytaj_oznaczenia(a.ile)
    pol.pisz(f"{ETYKIETY.name}: {len(pary)} oznaczeń do porównania")
    zdane = porownaj(pary)
    pol.pisz("WYNIK: normalizacja zgodna" if zdane else "WYNIK: NORMALIZACJA SIĘ ROZJEŻDŻA")
    return 0 if zdane else 1


if __name__ == "__main__":
    sys.exit(main())
