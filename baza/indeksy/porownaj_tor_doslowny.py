#!/usr/bin/env python3
"""Porównanie toru dosłownego w bazie z torem dosłownym poza bazą.

Poza bazą tor stoi na `zrodla/wyciag/wektory/indeks-doslowny.json` (55 164 klucze,
zapytania adresowane 4/4). Indeks w PostgreSQL ma go zastąpić, więc zbiór kluczy
`skrót_aktu|numer` ma się zgadzać — przy tej samej normalizacji numeru
(`398⁹` → `398_9`).

Ten skrypt nie zmienia niczego w bazie ani w `zrodla/`. Wypisuje trzy liczby:
klucze wspólne, klucze tylko w pliku, klucze tylko w bazie — i po kilkadziesiąt
przykładów z każdej rozbieżności, żeby dało się rozstrzygnąć, po czyjej stronie
jest brak.

Użycie:
    porownaj_tor_doslowny.py --bez-bazy      # sam plik: ile kluczy, czy znormalizowane
    porownaj_tor_doslowny.py                 # plik wobec bazy
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

import normalizacja as norm
import polaczenie as pol

INDEKSY = Path(__file__).resolve().parent
PLIK_INDEKSU = pol.KORZEN / "zrodla" / "wyciag" / "wektory" / "indeks-doslowny.json"
PRZYKLADOW = 30


def wczytaj_plik() -> dict[str, int]:
    if not PLIK_INDEKSU.exists():
        raise SystemExit(f"Brak {PLIK_INDEKSU} — tor dosłowny poza bazą nie jest zbudowany.")
    surowe = json.loads(PLIK_INDEKSU.read_text(encoding="utf-8"))
    return {klucz: len(wartosc) for klucz, wartosc in surowe.items()}


def sprawdz_normalizacje(klucze: dict[str, int]) -> list[str]:
    """Klucze pliku mają już być znormalizowane — inaczej porównanie nic nie znaczy."""
    niezgodne = []
    for klucz in klucze:
        skrot, _, numer = klucz.partition("|")
        if norm.klucz_doslowny(skrot, numer) != klucz:
            niezgodne.append(klucz)
    return niezgodne


def wczytaj_baze() -> dict[str, int]:
    blok = pol.bloki(INDEKSY / "11-tor-doslowny.sql")["wykaz-kluczy"]
    tekst = pol.wykonaj(blok, timeout=3600)
    czytnik = csv.DictReader(io.StringIO(tekst))
    return {w["klucz"]: int(w["jednostek"]) for w in czytnik}


def raport(plik: dict[str, int], baza: dict[str, int]) -> bool:
    kp, kb = set(plik), set(baza)
    wspolne, tylko_plik, tylko_baza = kp & kb, kp - kb, kb - kp

    pol.pisz(f"klucze w pliku:  {len(kp)}")
    pol.pisz(f"klucze w bazie:  {len(kb)}")
    pol.pisz(f"wspólne:         {len(wspolne)}  ({100 * len(wspolne) / max(len(kp), 1):.2f} % pliku)")
    pol.pisz(f"tylko w pliku:   {len(tylko_plik)}")
    pol.pisz(f"tylko w bazie:   {len(tylko_baza)}")

    rozne = [k for k in sorted(wspolne) if plik[k] != baza[k]]
    pol.pisz(f"wspólne o innej liczbie jednostek: {len(rozne)}")

    if tylko_plik:
        pol.pisz("przykłady kluczy, których baza nie ma (brak aktu w oznaczeniach "
                 "albo brak jednostki):")
        for k in sorted(tylko_plik)[:PRZYKLADOW]:
            pol.pisz(f"  {k}  (plik: {plik[k]} jednostek)")
    if tylko_baza:
        pol.pisz("przykłady kluczy nadmiarowych w bazie (baza zna więcej aktów niż wyciąg):")
        for k in sorted(tylko_baza)[:PRZYKLADOW]:
            pol.pisz(f"  {k}  (baza: {baza[k]} jednostek)")
    if rozne:
        pol.pisz("przykłady różnic w liczbie jednostek pod kluczem:")
        for k in rozne[:PRZYKLADOW]:
            pol.pisz(f"  {k}  plik {plik[k]} ≠ baza {baza[k]}")

    zdane = not tylko_plik
    pol.pisz("WYNIK: baza pokrywa cały tor dosłowny poza bazą" if zdane else
             "WYNIK: baza nie pokrywa całego toru dosłownego poza bazą — wykaz wyżej")
    (pol.DZIENNIKI / "tor-doslowny-porownanie.json").write_text(json.dumps({
        "kluczy_plik": len(kp), "kluczy_baza": len(kb), "wspolnych": len(wspolne),
        "tylko_plik": sorted(tylko_plik)[:500], "tylko_baza": sorted(tylko_baza)[:500],
        "rozna_licznosc": rozne[:500], "zdane": zdane,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    return zdane


def main() -> int:
    p = argparse.ArgumentParser(description="Tor dosłowny: plik wobec bazy.")
    p.add_argument("--bez-bazy", action="store_true", help="sam plik, bez łączenia z bazą")
    a = p.parse_args()

    plik = wczytaj_plik()
    pol.pisz(f"{PLIK_INDEKSU.name}: {len(plik)} kluczy, "
             f"{sum(plik.values())} jednostek pod nimi")
    niezgodne = sprawdz_normalizacje(plik)
    if niezgodne:
        pol.pisz(f"UWAGA: {len(niezgodne)} kluczy pliku nie jest w postaci znormalizowanej, "
                 f"np. {niezgodne[:5]}")
    else:
        pol.pisz("normalizacja kluczy pliku zgodna z baza/indeksy/normalizacja.py")

    with_gorne = [k for k in plik if "_" in k.partition("|")[2]]
    pol.pisz(f"kluczy z indeksem górnym (postać `_cyfra`): {len(with_gorne)}"
             + (f", np. {sorted(with_gorne)[:3]}" if with_gorne else ""))

    if a.bez_bazy:
        return 0
    if not pol.serwer_odpowiada():
        pol.pisz(f"serwer nie odpowiada na {pol.DSN} — porównania nie wykonuję")
        return 2
    return 0 if raport(plik, wczytaj_baze()) else 1


if __name__ == "__main__":
    sys.exit(main())
