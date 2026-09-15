#!/usr/bin/env python3
"""Nakładka na walidator rozdz. 15.

Kod właściwy leży w `kontrola/walidacja_budowy.py` — tak nazywa go plan
(`dokumentacja/PLAN-BUDOWY-I-INDEKSACJI.md`, rozdz. 15, wiersz „Walidacja").
Ten plik istnieje, bo zlecenie i część notatek zespołu wskazują ścieżkę
`baza/walidacja/waliduj.py`; obie prowadzą do tego samego biegu.

    python3 baza/walidacja/waliduj.py [te same argumenty]
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

WALIDATOR = Path(__file__).resolve().parents[2] / "kontrola" / "walidacja_budowy.py"

if __name__ == "__main__":
    if not WALIDATOR.exists():
        sys.exit(f"Brak walidatora: {WALIDATOR}")
    sys.argv[0] = str(WALIDATOR)
    runpy.run_path(str(WALIDATOR), run_name="__main__")
