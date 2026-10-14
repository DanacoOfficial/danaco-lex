#!/usr/bin/env python3
"""Gdzie narzędzia piszą wyniki, odkąd `ewidencja/` nie istnieje.

Śladu zmian nie trzyma już katalog w projekcie — trzyma go git i `CHANGELOG.md`
(decyzja Operatora z 21.09.2026). W projekcie zostają wyłącznie: biblioteka źródeł,
kod, dokumentacja i warstwa produkcyjna.

  OPISY    — opisy stanu, które mają sens trwale (drzewo biblioteki, metryka bazy);
             idą do `dokumentacja/`, więc wchodzą do gita jak każdy opis,
  ROBOCZE  — wykazy biegów: plik po pliku, setki MB; odtwarzalne, nie są opisem
             stanu, więc poza gitem. Od przeprowadzki katalogów (05.10.2026, decyzja
             SYS-05 A) leżą w `biegi/` projektu, nie w `$TMPDIR` konta. Inną ścieżkę
             można podać zmienną `DANACO_LEX_WORK_DIR` (pełna ścieżka katalogu).
"""
from __future__ import annotations

import os
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
OPISY = KORZEN / "dokumentacja"
# Dawniej `$TMPDIR/danaco-lex-biegi` — usługa uruchamiana przez systemd (bez TMPDIR)
# pisała wtedy do /tmp, a narzędzia konta admin do jego katalogu tymczasowego.
ROBOCZE = Path(os.environ.get("DANACO_LEX_WORK_DIR") or (KORZEN.parents[1] / "environments" / "production" / "data" / "biegi"))


ROBOCZE.mkdir(parents=True, exist_ok=True)


def roboczy(*czesci: str) -> Path:
    """Ścieżka **pliku** wykazu biegu; katalog nad nim powstaje przy pierwszym użyciu."""
    cel = ROBOCZE.joinpath(*czesci)
    cel.parent.mkdir(parents=True, exist_ok=True)
    return cel


def katalog_roboczy(*czesci: str) -> Path:
    """Ścieżka **katalogu** biegu; sam katalog powstaje przy pierwszym użyciu.

    Różnica wobec `roboczy` jest w tym, co powstaje: tam katalog nad plikiem, tu sam
    katalog. Bez tego bieg, który dopiero układa nazwy plików, przewracał się na
    nieistniejącym katalogu.
    """
    cel = ROBOCZE.joinpath(*czesci)
    cel.mkdir(parents=True, exist_ok=True)
    return cel
