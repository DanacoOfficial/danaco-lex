"""Sucha próba całej drogi rozdz. 10 i 11 na jednorazowym klastrze PostgreSQL.

Test stawia własny klaster (osobny katalog danych, wolny port wysoki, nigdy 5432),
więc nie rusza klastra budowy. Trwa około pół minuty i wymaga binariów PostgreSQL,
dlatego nie wchodzi do zwykłego biegu testów. Włącza się zmienną:

    DANACO_LEX_SUCHA_PROBA=1 pytest baza/indeksy/testy/test_sucha_proba.py
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

import polaczenie as pol

INDEKSY = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    os.environ.get("DANACO_LEX_SUCHA_PROBA") != "1",
    reason="sucha próba stawia klaster PostgreSQL — włącz DANACO_LEX_SUCHA_PROBA=1")


def test_cala_droga_przechodzi(tmp_path):
    srodowisko = dict(os.environ, DANACO_LEX_PROBA=str(tmp_path / "klaster"))
    wynik = subprocess.run([sys.executable, str(INDEKSY / "sucha_proba.py")],
                           env=srodowisko, cwd=str(INDEKSY), capture_output=True,
                           text=True, timeout=1800, check=False)
    assert wynik.returncode == 0, wynik.stdout[-4000:] + wynik.stderr[-2000:]
    assert "SUCHA PRÓBA PRZESZŁA" in wynik.stdout
    for oczekiwane in ("zdane: 7 rodzajów bytów, zero sierot",
                       "zdane: [DanacoLex nr 0000922791]",
                       "zdane: wszystkie indeksy obecne",
                       "WYNIK: normalizacja zgodna"):
        assert oczekiwane in wynik.stdout, f"brak w wyjściu: {oczekiwane}"


def test_binaria_postgresa_sa_na_miejscu():
    assert (pol.PG_BIN / "psql").exists(), f"brak psql w {pol.PG_BIN}"
    assert (pol.PG_BIN / "initdb").exists()
