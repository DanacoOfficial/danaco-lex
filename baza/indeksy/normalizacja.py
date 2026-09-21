#!/usr/bin/env python3
"""Normalizacja numeru przepisu — wspólna dla toru dosłownego poza bazą i w bazie.

Tor dosłowny działa dziś na pliku pliku indeksu dosłownego z katalogu roboczego (`baza/miejsca.py`)
(55 164 klucze, zapytania adresowane 4/4). Indeks w PostgreSQL ma go zastąpić,
więc obie strony muszą normalizować numer tak samo — inaczej wyniki się rozjadą.

Wzorcem jest `baza/segmentacja/tor_doslowny.py`:
  · małe litery, obcięte białe znaki, usunięte spacje wewnątrz,
  · indeks górny → podkreślnik i cyfra: `398⁹` → `398_9`,
  · obcięta kropka na końcu.

Tutaj jest ta sama reguła w Pythonie, a w `00-funkcje.sql` jej odpowiednik jako
funkcja `wspolne.numer_doslowny` (IMMUTABLE, więc nadaje się na indeks funkcyjny).
Zgodność obu postaci sprawdza `testy/test_normalizacja.py` (Python) oraz
`sprawdz_zgodnosc_normalizacji.py` (Python wobec bazy).
"""
from __future__ import annotations

import re

INDEKSY_GORNE = "⁰¹²³⁴⁵⁶⁷⁸⁹"
CYFRY = "0123456789"

# Wyjęcie numeru z oznaczenia („art. 415 § 1” → „415”) — odpowiednik RX_NUM z toru dosłownego.
RX_NUMER = re.compile(
    r"(?:art\.?|§)\s*([0-9]+[a-z]*(?:\s*[⁰¹²³⁴⁵⁶⁷⁸⁹]|\^\d+|_\d+)?)", re.IGNORECASE)

# Rozbiór zapytania adresowanego („art. 415 kc”) — odpowiednik RX_ZAP.
RX_ZAPYTANIE = re.compile(
    r"^\s*(?:art\.?|§)\s*([\w.]+?)\s*(?:§\s*(\w+))?\s+([\w.]+)\s*$", re.IGNORECASE)

SKROTY = {
    "kc": "KC", "kpc": "KPC", "kk": "KK", "kpk": "KPK", "kp": "KP", "kro": "KRO",
    "ksh": "KSH", "kw": "KW", "kpa": "KPA", "kkw": "KKW", "kks": "KKS", "kpw": "KPW",
    "op": "OP", "usp": "USP", "prbank": "PrBank", "prbud": "PrBud",
}


def numer_doslowny(s: str | None) -> str:
    """Postać numeru używana jako klucz dosłowny. Wzorzec: tor_doslowny.norm_numer."""
    s = (s or "").strip().lower().replace(" ", "")
    for znak, cyfra in zip(INDEKSY_GORNE, CYFRY, strict=True):
        s = s.replace(znak, "_" + cyfra)
    return re.sub(r"[.\s]+$", "", s)


def numer_z_oznaczenia(oznaczenie: str | None) -> str | None:
    """Numer artykułu wyjęty z oznaczenia jednostki; None, gdy oznaczenie go nie niesie."""
    trafienie = RX_NUMER.search(oznaczenie or "")
    return numer_doslowny(trafienie.group(1)) if trafienie else None


def rozbierz_zapytanie(zapytanie: str) -> tuple[str, str] | None:
    """(skrót aktu, numer dosłowny) dla zapytania adresowanego; None dla opisowego."""
    trafienie = RX_ZAPYTANIE.match(zapytanie or "")
    if not trafienie:
        return None
    skrot = trafienie.group(3).lower().replace(".", "")
    return SKROTY.get(skrot, skrot), numer_doslowny(trafienie.group(1))


def klucz_doslowny(skrot_aktu: str, numer: str) -> str:
    """Klucz w postaci, jakiej używa indeks poza bazą: `kc|415`."""
    return f"{(skrot_aktu or '').strip().lower()}|{numer_doslowny(numer)}"
