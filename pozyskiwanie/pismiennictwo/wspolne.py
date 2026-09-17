"""Wspolne czesci pobierania pismiennictwa otwartego: zapis atomowy, sesja HTTP, dlawienie."""

from __future__ import annotations

import json
import os
import random
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex/zrodla/06-komentarze/otwarte")
UA = "danaco-lex/1.0 (biblioteka prawnicza Danaco LEX; support@danaco-group.pl)"

# Slowa kluczowe rozpoznajace publikacje prawnicze w repozytoriach bez pola dyscypliny.
SLOWA_PRAWNE = (
    "prawo",
    "prawn",
    "kodeks",
    "ustaw",
    "orzecz",
    "sąd",
    "sad ",
    "trybunał",
    "przestępstw",
    "karn",
    "cywiln",
    "administracyjn",
    "konstytucyj",
    "podatk",
    "umow",
    "zobowiązan",
    "procesow",
    "legal",
    "law",
    "jurisprud",
    "court",
    "criminal law",
    "civil law",
    "constitutional",
)

LICENCJE_OTWARTE = (
    "creativecommons.org",
    "cc-by",
    "cc by",
    "cc0",
    "publicdomain",
    "domena publiczna",
    "public domain",
    "open access",
    "otwarty dostęp",
)


def zapisz_atomowo(sciezka: Path, dane: bytes) -> None:
    """Zapisuje plik przez plik tymczasowy i os.replace, aby nie zostawic obcietego pliku."""
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    uchwyt, tymczasowy = tempfile.mkstemp(dir=str(sciezka.parent), prefix=".tmp-")
    try:
        with os.fdopen(uchwyt, "wb") as plik:
            plik.write(dane)
        os.replace(tymczasowy, sciezka)
    except BaseException:
        if os.path.exists(tymczasowy):
            os.unlink(tymczasowy)
        raise


def zapisz_json(sciezka: Path, obiekt) -> None:
    zapisz_atomowo(
        sciezka, json.dumps(obiekt, ensure_ascii=False, indent=1).encode("utf-8")
    )


def gotowy(sciezka: Path) -> bool:
    return sciezka.exists() and sciezka.stat().st_size > 0


def pobierz(
    adres: str,
    dane: bytes | None = None,
    naglowki: dict | None = None,
    prob: int = 5,
    limit_czasu: int = 120,
) -> bytes:
    """Pobiera zasob z ponawianiem; dlawienie wydawcy wydluza przerwe, nie konczy biegu."""
    naglowki = dict(naglowki or {})
    naglowki.setdefault("User-Agent", UA)
    przerwa = 3.0
    ostatni: Exception | None = None
    for _ in range(prob):
        try:
            zadanie = urllib.request.Request(adres, data=dane, headers=naglowki)
            with urllib.request.urlopen(zadanie, timeout=limit_czasu) as odpowiedz:
                return odpowiedz.read()
        except urllib.error.HTTPError as blad:
            ostatni = blad
            if blad.code in (429, 500, 502, 503, 504):
                time.sleep(przerwa + random.random() * 2)
                przerwa = min(przerwa * 2, 120)
                continue
            raise
        except Exception as blad:  # noqa: BLE001 - sieć bywa zawodna, ponawiamy
            ostatni = blad
            time.sleep(przerwa + random.random() * 2)
            przerwa = min(przerwa * 2, 60)
    raise RuntimeError(f"nie udalo sie pobrac {adres}: {ostatni}")


def pdf_na_tekst(zrodlo: Path, cel: Path) -> bool:
    """Zamienia PDF na tekst: najpierw pdftotext -layout, w razie pustki Tika."""
    try:
        wynik = subprocess.run(
            ["pdftotext", "-layout", str(zrodlo), "-"],
            capture_output=True,
            timeout=600,
            check=False,
        )
        tekst = wynik.stdout
    except Exception:  # noqa: BLE001 - brak pdftotext nie konczy biegu
        tekst = b""
    if len(tekst.strip()) < 400:
        try:
            wynik = subprocess.run(
                [
                    "java",
                    "-jar",
                    "/danaco/programy/tika/tika-app-4.0.0.jar",
                    "--text",
                    str(zrodlo),
                ],
                capture_output=True,
                timeout=900,
                check=False,
            )
            if len(wynik.stdout.strip()) > len(tekst.strip()):
                tekst = wynik.stdout
        except Exception:  # noqa: BLE001, S110 - Tika jest zapasem, nie warunkiem
            pass
    if len(tekst.strip()) < 200:
        return False
    zapisz_atomowo(cel, tekst)
    return True


def prawnicze(tekst: str) -> bool:
    maly = (tekst or "").lower()
    return any(slowo in maly for slowo in SLOWA_PRAWNE)


def licencja_otwarta(tekst: str) -> bool:
    maly = (tekst or "").lower()
    return any(slowo in maly for slowo in LICENCJE_OTWARTE)
