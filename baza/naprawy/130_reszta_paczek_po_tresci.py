#!/usr/bin/env python3
"""Reszta rekordów paczek rozstrzygnięta treścią, nie metryką.

Naprawa 126 odłożyła dwie grupy rekordów: te, z których nie dało się odczytać sygnatury,
i te, których sygnatura jest w bibliotece pod inną datą przy innej treści. Ten bieg
rozstrzyga je odciskiem treści: buduje odciski wszystkich orzeczeń biblioteki, a potem
dla każdego odłożonego rekordu sprawdza, czy jego treść już w bibliotece stoi.

  pokryty      — odcisk treści jest w bibliotece: rekord nic nie dokłada,
  bez-pokrycia — treści nie ma w bibliotece: rekord niesie materiał, którego brakuje.

Bieg wyłącznie mierzy i pisze wykaz `ewidencja/orzeczenia/PACZKI-RESZTA-20260921.tsv` —
zakładanie plików dla grupy `bez-pokrycia` wymaga rozstrzygnięcia, pod jaką nazwą mają
stanąć (nazwa pliku to sygnatura, a tych rekordów sygnatury nie mają).

    python-lex baza/naprawy/130_reszta_paczek_po_tresci.py
    python-lex baza/naprawy/130_reszta_paczek_po_tresci.py --paczka korpus
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
BIBLIOTEKA = KORZEN / "zrodla_biblioteka" / "orzeczenia"
WYKAZ = ROBOCZE / "orzeczenia" / "PACZKI-RESZTA-20260921.tsv"
DLUGOSC_ODCISKU = 400

_spec = importlib.util.spec_from_file_location(
    "n126", KORZEN / "baza" / "naprawy" / "126_paczki_orzeczen_do_biblioteki.py")
n126 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n126)

INSTANCJE = n126.INSTANCJE
PACZKI = n126.PACZKI


def odciski_tekstu(tekst: str) -> set[int]:
    """Dwa odciski: od początku treści i od 400. znaku — pierwszy bywa kartą portalu."""
    plaski = " ".join(tekst.lower().split())
    out: set[int] = set()
    for poczatek in (0, DLUGOSC_ODCISKU):
        wycinek = plaski[poczatek:poczatek + DLUGOSC_ODCISKU]
        if len(wycinek) >= 120:
            out.add(int.from_bytes(hashlib.blake2b(wycinek.encode("utf-8"), digest_size=8).digest(),
                                   "big"))
    return out


def odciski_biblioteki() -> set[int]:
    odciski: set[int] = set()
    for instancja in INSTANCJE:
        korzen = BIBLIOTEKA / instancja
        if not korzen.is_dir():
            continue
        for rok in os.scandir(korzen):
            if not rok.is_dir():
                continue
            for wpis in os.scandir(rok.path):
                try:
                    tekst = Path(wpis.path).read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                m = re.search(r"^Treść:\s*$", tekst, re.MULTILINE)
                odciski |= odciski_tekstu(tekst[m.end():] if m else tekst)
    return odciski


_ODCISKI: set[int] = set()


def _przygotuj(odciski: set[int]) -> None:
    global _ODCISKI
    _ODCISKI = odciski


def przetworz(zadanie: tuple[str, str]) -> tuple[Counter, list[str]]:
    galaz, sciezka = zadanie
    czytnik = n126.CZYTNIKI[PACZKI[galaz]]
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    for linia in n126._rekordy_pliku(Path(sciezka)):
        linia = linia.strip()
        if not linia:
            continue
        try:
            d = json.loads(linia)
        except json.JSONDecodeError:
            continue
        syg, data, _sad, _rodzaj, _teza, tekst = czytnik(d)
        if len(tekst.strip()) < 200:
            continue
        if odciski_tekstu(tekst) & _ODCISKI:
            liczby["pokryty"] += 1
            continue
        liczby["bez-pokrycia"] += 1
        wiersze.append(f"{galaz}\t{sciezka}\t{syg}\t{data}\t{len(tekst)}")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--paczka", action="append", choices=sorted(PACZKI))
    a.add_argument("--procesy", type=int, default=6)
    arg = a.parse_args()

    print("buduję odciski treści biblioteki (to najdłuższy krok)…")
    odciski = odciski_biblioteki()
    print(f"  odcisków: {len(odciski)}")

    zadania: list[tuple[str, str]] = []
    for galaz in (arg.paczka or sorted(PACZKI)):
        korzen = BIBLIOTEKA / galaz
        if not korzen.is_dir():
            continue
        for wzor in ("*.jsonl", "*.jsonl.zst"):
            zadania += [(galaz, str(p)) for p in sorted(korzen.rglob(wzor))]
    print(f"paczek: {len(zadania)}")

    liczby: Counter[str] = Counter()
    WYKAZ.parent.mkdir(parents=True, exist_ok=True)
    with WYKAZ.open("w", encoding="utf-8") as wykaz:
        wykaz.write("paczka\tplik_paczki\tsygnatura\tdata\tznakow\n")
        with ProcessPoolExecutor(max_workers=arg.procesy, initializer=_przygotuj,
                                 initargs=(odciski,)) as pula:
            for i, (czesc, wiersze) in enumerate(pula.map(przetworz, zadania), 1):
                liczby.update(czesc)
                wykaz.writelines(w + "\n" for w in wiersze)
                if i % 50 == 0 or i == len(zadania):
                    print(f"  {i}/{len(zadania)}; pokrytych {liczby['pokryty']}, "
                          f"bez pokrycia {liczby['bez-pokrycia']}")

    for klucz in sorted(liczby):
        print(f"{klucz:20} {liczby[klucz]}")
    print(f"\nwykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
