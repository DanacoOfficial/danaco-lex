#!/usr/bin/env python3
"""W interpretacji podatkowej wystawcą jest organ, nie sąd — wiersz metryczki poprawiony.

Pliki interpretacji przeszły przez tor orzeczeń (naprawy 126, 131, 132, 134), więc noszą
metryczkę orzeczenia z wierszem `Sąd:`, w którym stoi Dyrektor Izby Skarbowej albo Szef
KAS. To nieprawda o dokumencie: interpretację wydaje organ administracji skarbowej, a nie
sąd. Wiersz zmienia nazwę na `Organ:`; wartość zostaje bez zmian, kolejność wierszy też.

Dotyczy wyłącznie gałęzi `interpretacje-podatkowe`. Plik, który wiersza `Sąd:` nie ma
(nowsze pisma KIS mają od razu `Organ:`), zostaje nietknięty.

    python-lex baza/naprawy/136_organ_w_interpretacjach.py --na-sucho
    python-lex baza/naprawy/136_organ_w_interpretacjach.py --wykonaj
"""
from __future__ import annotations

import argparse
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

INTERPRETACJE = KORZEN / "zrodla_biblioteka" / "interpretacje-podatkowe"
REJESTR = miejsca.roboczy("biblioteka") / "ORGAN-W-INTERPRETACJACH-20260921.tsv"
W_SAD = re.compile(r"^Sąd:", re.MULTILINE)


def przetworz(zadanie: tuple[str, bool]) -> tuple[Counter, list[str]]:
    katalog, wykonaj = zadanie
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".txt"):
            continue
        sciezka = Path(katalog) / nazwa
        naglowek_i_reszta = sciezka.read_text(encoding="utf-8", errors="replace")
        # Tylko metryczka na początku pliku, nie treść — stąd ograniczenie do pierwszych
        # dwóch tysięcy znaków i jednego trafienia.
        glowa, ogon = naglowek_i_reszta[:2000], naglowek_i_reszta[2000:]
        if not W_SAD.search(glowa):
            liczby["bez-wiersza-sad"] += 1
            continue
        nowa_glowa = W_SAD.sub("Organ:", glowa, count=1)
        liczby["poprawiony"] += 1
        wiersze.append(str(sciezka.relative_to(INTERPRETACJE)))
        if wykonaj:
            sciezka.write_text(nowa_glowa + ogon, encoding="utf-8")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--procesy", type=int, default=6)
    arg = a.parse_args()

    katalogi = [(k, arg.wykonaj) for k, _p, nazwy in os.walk(INTERPRETACJE)
                if any(n.endswith(".txt") for n in nazwy)]
    print(f"katalogów: {len(katalogi)}", flush=True)

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rejestr:
        rejestr.write("plik\n")
        with ProcessPoolExecutor(max_workers=arg.procesy) as pula:
            for i, (czesc, wiersze) in enumerate(pula.map(przetworz, katalogi, chunksize=2), 1):
                liczby.update(czesc)
                rejestr.writelines(w + "\n" for w in wiersze)
                if i % 20 == 0 or i == len(katalogi):
                    print(f"  {i}/{len(katalogi)}; poprawionych {liczby['poprawiony']}",
                          flush=True)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:24} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
