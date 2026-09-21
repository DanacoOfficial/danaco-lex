#!/usr/bin/env python3
"""Pisma organów podatkowych wyprowadzone z gałęzi orzeczeń do interpretacji.

Naprawa 126 i 131 czytały paczki starej bazy gałąź po gałęzi. Paczka `korpus`
niesie obok wyroków także interpretacje indywidualne i wiążące informacje
stawkowe; organu wystawiającego nie ma w wykazie sądów, więc trafiały do
`orzeczenia/sady-powszechne-szczebel-nieustalony/`. Interpretacja nie jest
orzeczeniem sądu i w gałęzi orzeczeń stać nie może.

Rozstrzyga metryczka samego pliku — wiersz `Sąd:` (organ) i `Rodzaj:`. Plik
idzie do `interpretacje-podatkowe/<rok>/` pod swoją nazwą; przy zbiegu nazw
nazwa dostaje odcisk treści. Nic nie jest nadpisywane ani kasowane.

    python-lex baza/naprawy/132_interpretacje_z_orzeczen.py --na-sucho
    python-lex baza/naprawy/132_interpretacje_z_orzeczen.py --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
ORZECZENIA = BIBLIOTEKA / "orzeczenia"
INTERPRETACJE = BIBLIOTEKA / "interpretacje-podatkowe"
REJESTR = miejsca.roboczy("orzeczenia") / "INTERPRETACJE-Z-ORZECZEN-20260921.tsv"

# Organ podatkowy w wierszu `Sąd:` — zbiór zamknięty nazw, jakimi podpisują się
# wystawcy interpretacji. Sąd administracyjny, który bada interpretację, nazywa
# się inaczej („Wojewódzki Sąd Administracyjny…”) i tu nie wchodzi.
W_ORGAN = re.compile(
    r"^Sąd:\s*(Dyrektor\s+(Izby\s+Skarbowej|Krajowej\s+Informacji\s+Skarbowej|"
    r"Izby\s+Celnej|Krajowej\s+Administracji\s+Skarbowej)"
    r"|Minister(?:stwo)?\s+Finansów|Naczelnik\s+(Urzędu|Pierwszego)"
    r"|Izba\s+Skarbowa|Urząd\s+Skarbowy)", re.IGNORECASE)
W_RODZAJ = re.compile(
    r"^Rodzaj:\s*(Interpretacja|Wiążąca\s+informacja|Informacja\s+stawkowa|"
    r"Postanowienie\s+w\s+sprawie\s+interpretacji|Decyzja\s+w\s+sprawie\s+interpretacji)",
    re.IGNORECASE)
W_DATA = re.compile(r"^Data:\s*(\d{4})-\d{2}-\d{2}", re.MULTILINE)


def rozstrzygnij(sciezka: str) -> tuple[str, str] | None:
    """Zwraca (rok, powód), gdy plik jest pismem organu podatkowego."""
    with open(sciezka, encoding="utf-8", errors="replace") as plik:
        naglowek = plik.read(4000)
    organ = rodzaj = False
    for wiersz in naglowek.splitlines()[:12]:
        if W_ORGAN.match(wiersz):
            organ = True
        elif W_RODZAJ.match(wiersz):
            rodzaj = True
    if not (organ or rodzaj):
        return None
    m = W_DATA.search(naglowek)
    return (m.group(1) if m else "rok-nieustalony", "organ" if organ else "rodzaj")


def przetworz(zadanie: tuple[str, bool]) -> tuple[Counter, list[str]]:
    katalog, wykonaj = zadanie
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".txt"):
            continue
        zrodlo = os.path.join(katalog, nazwa)
        wynik = rozstrzygnij(zrodlo)
        if wynik is None:
            liczby["zostaje-orzeczeniem"] += 1
            continue
        rok, powod = wynik
        cel_kat = INTERPRETACJE / rok
        cel = cel_kat / nazwa
        if wykonaj:
            cel_kat.mkdir(parents=True, exist_ok=True)
            if cel.exists():
                tresc = Path(zrodlo).read_bytes()
                if cel.read_bytes() == tresc:
                    os.remove(zrodlo)
                    liczby["byl-juz-w-interpretacjach"] += 1
                    wiersze.append(f"{zrodlo}\t{cel}\tpowtorzenie")
                    continue
                odcisk = hashlib.blake2b(tresc[:2000], digest_size=4).hexdigest()
                cel = cel_kat / f"{nazwa[:-4]}_{odcisk}.txt"
            os.replace(zrodlo, cel)
        liczby[f"przeniesiony-{powod}"] += 1
        wiersze.append(f"{zrodlo}\t{cel}\t{powod}")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--galaz", action="append",
                   help="gałąź instancji do przejrzenia (domyślnie wszystkie)")
    a.add_argument("--procesy", type=int, default=6)
    arg = a.parse_args()

    galezie = arg.galaz or sorted(p.name for p in ORZECZENIA.iterdir() if p.is_dir())
    katalogi: list[tuple[str, bool]] = []
    for galaz in galezie:
        for korzen, _kat, nazwy in os.walk(ORZECZENIA / galaz):
            if any(n.endswith(".txt") for n in nazwy):
                katalogi.append((korzen, arg.wykonaj))
    print(f"katalogów: {len(katalogi)}", flush=True)

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rejestr:
        rejestr.write("plik_zrodlowy\tplik_docelowy\tpowod\n")
        with ProcessPoolExecutor(max_workers=arg.procesy) as pula:
            for i, (czesc, wiersze) in enumerate(pula.map(przetworz, katalogi, chunksize=4), 1):
                liczby.update(czesc)
                rejestr.writelines(w + "\n" for w in wiersze)
                if i % 500 == 0 or i == len(katalogi):
                    print(f"  {i}/{len(katalogi)}; do przeniesienia "
                          f"{sum(v for k, v in liczby.items() if k.startswith('przeniesiony'))}",
                          flush=True)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:28} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
