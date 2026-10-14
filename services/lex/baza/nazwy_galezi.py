#!/usr/bin/env python3
"""Nazwy katalogów gałęzi biblioteki — pełne, nie skróty.

Katalogi w `zrodla_biblioteka/akty/` noszą pełne nazwy publikatorów
(`dziennik-ustaw`, `monitor-polski`, …). Skrót publikatora zostaje tam, gdzie jest
oznaczeniem wydawcy: w nazwie pliku (`DzU_1997_553.txt`) i w bazie.

Ten moduł jest jedynym miejscem, w którym stoi to przełożenie. Narzędzia trzymające
u siebie skróty (dawne naprawy 24–123) po zmianie nazw katalogów muszą wołać `katalog()`
— dopóki tego nie robią, ich ponowne uruchomienie nie znajdzie składu.
"""
from __future__ import annotations

KATALOG = {
    "DzU": "dziennik-ustaw",
    "MP": "monitor-polski",
    "DzUrzWoj": "dzienniki-urzedowe-wojewodztw",
    "DzUrzUE": "dziennik-urzedowy-unii-europejskiej",
    "DzUrzMin": "dzienniki-urzedowe-ministrow",
    "DzUrzCentr": "dzienniki-urzedowe-urzedow-centralnych",
    "SamorzadZaw": "samorzady-zawodowe",
}
SKROT = {pelna: skrot for skrot, pelna in KATALOG.items()}


def katalog(galaz: str) -> str:
    """Nazwa katalogu dla skrótu publikatora; pełną nazwę oddaje bez zmian."""
    return KATALOG.get(galaz, galaz)


def skrot(nazwa_katalogu: str) -> str:
    """Skrót publikatora dla nazwy katalogu; skrót oddaje bez zmian."""
    return SKROT.get(nazwa_katalogu, nazwa_katalogu)
