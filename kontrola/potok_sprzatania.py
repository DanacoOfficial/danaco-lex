#!/usr/bin/env python3
"""Ciągłe sprzątanie PDF-ów, których tekst jest już w składzie.

Repozytorium trzyma wyłącznie tekst. PDF jest postacią przejściową: gdy akt ma
w składzie plik tekstowy z treścią, PDF przestaje być potrzebny. Pętla chodzi co
kilka minut, żeby pobieranie nie piętrzyło plików na dysku.
"""
from __future__ import annotations

import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
ZRODLO = KORZEN / "zrodla_biblioteka" / "akty-prawne" / "lokalne"
SKLAD = KORZEN / "zrodla_biblioteka" / "teksty" / "DzUrzWoj"
WYKAZ = KORZEN / "dzienniki" / "usuniete-pdf-20260916.tsv"
ODSTEP = 240
PROG_ZNAKOW = 500


def przebieg() -> tuple[int, int]:
    usuniete = bajty = 0
    with WYKAZ.open("a", encoding="utf-8") as wykaz:
        for woj in sorted(ZRODLO.iterdir()):
            if not woj.is_dir():
                continue
            for rok in sorted(woj.iterdir()):
                if not rok.is_dir():
                    continue
                for pdf in list(rok.glob("*.pdf")):
                    cel = SKLAD / woj.name / rok.name / f"DzUrzWoj-{woj.name}_{rok.name}_{pdf.stem}.txt"
                    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
                        rozmiar = pdf.stat().st_size
                        wykaz.write(f"{pdf.relative_to(KORZEN)}\t{rozmiar}\t{cel.relative_to(KORZEN)}\t{cel.stat().st_size}\n")
                        pdf.unlink()
                        usuniete += 1
                        bajty += rozmiar
    return usuniete, bajty


def main() -> int:
    while True:
        usuniete, bajty = przebieg()
        print(f"{time.strftime('%F %T')} usuniete={usuniete} odzyskane_GB={bajty/2**30:.1f}", flush=True)
        time.sleep(ODSTEP)


if __name__ == "__main__":
    raise SystemExit(main())
