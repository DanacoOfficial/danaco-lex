"""Wspólne ustawienia testów rozdz. 10 i 11 — dołożenie katalogu z kodem do ścieżki."""
import sys
from pathlib import Path

INDEKSY = Path(__file__).resolve().parents[1]
if str(INDEKSY) not in sys.path:
    sys.path.insert(0, str(INDEKSY))
KATALOGOWANIE = INDEKSY.parents[1] / "baza" / "segmentacja"
if str(KATALOGOWANIE) not in sys.path:
    sys.path.insert(0, str(KATALOGOWANIE))
