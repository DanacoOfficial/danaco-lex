#!/usr/bin/env python3
"""Wyciąg warstwy tekstowej z PDF-ów prawa miejscowego.

Czyta zrodla_biblioteka/akty-prawne/lokalne/<wojewodztwo>/<rok>/<pozycja>.pdf,
zapisuje zrodla_biblioteka/akty-prawne/lokalne-tekst/<wojewodztwo>/<rok>/<pozycja>.txt.
Bieg jest wznawialny: pliki z gotowym tekstem są pomijane.
Skrypt niczego nie kasuje — kasacja PDF-ów to osobna decyzja po sprawdzeniu.
"""

from __future__ import annotations

import argparse
import multiprocessing
import subprocess
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla_biblioteka" / "akty-prawne" / "lokalne"
CEL = KORZEN / "zrodla_biblioteka" / "akty-prawne" / "lokalne-tekst"
DZIENNIK = KORZEN / "dzienniki" / "prawo-miejscowe-wyciag.log"

# Roczniki 2022 i 2023 skasowano decyzją Operatora; bierzemy tylko pełne.
ROCZNIKI = ("2024", "2025", "2026")
# Zakres roczników można zawęzić z wiersza poleceń przełącznikiem --roczniki.

# Województwa dobierane równolegle innym biegiem — nie ruszamy ich tutaj.
POMIJANE_WOJEWODZTWA = frozenset({"mazowieckie", "kujawsko-pomorskie"})

PROCESY = 16
LIMIT_CZASU = 300
PROG_ZNAKOW = 200


def zbierz_zadania(roczniki: tuple[str, ...] = ROCZNIKI) -> list[tuple[Path, Path]]:
    """Pary (pdf, txt) do przerobienia, z pominięciem gotowych."""
    zadania: list[tuple[Path, Path]] = []
    for katalog_wojewodztwa in sorted(ZRODLO.iterdir()):
        if not katalog_wojewodztwa.is_dir():
            continue
        if katalog_wojewodztwa.name in POMIJANE_WOJEWODZTWA:
            continue
        for rok in roczniki:
            katalog_roku = katalog_wojewodztwa / rok
            if not katalog_roku.is_dir():
                continue
            katalog_wyjscia = CEL / katalog_wojewodztwa.name / rok
            for pdf in sorted(katalog_roku.glob("*.pdf")):
                txt = katalog_wyjscia / (pdf.stem + ".txt")
                if txt.exists() and txt.stat().st_size > 0:
                    continue
                zadania.append((pdf, txt))
    return zadania


def przerob(zadanie: tuple[Path, Path]) -> tuple[str, str, int]:
    """Uruchamia pdftotext na jednym pliku. Zwraca (ścieżka, stan, znaki)."""
    pdf, txt = zadanie
    txt.parent.mkdir(parents=True, exist_ok=True)
    try:
        wynik = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), str(txt)],
            capture_output=True,
            check=False,
            timeout=LIMIT_CZASU,
        )
    except subprocess.TimeoutExpired:
        return (str(pdf), "limit-czasu", 0)
    except OSError as blad:
        return (str(pdf), f"blad-uruchomienia:{blad}", 0)
    if wynik.returncode != 0 or not txt.exists():
        return (str(pdf), f"blad-pdftotext:{wynik.returncode}", 0)
    tresc = txt.read_text(encoding="utf-8", errors="replace")
    znaki = len("".join(tresc.split()))
    return (str(pdf), "ok" if znaki > PROG_ZNAKOW else "za-krotki", znaki)


def main() -> int:
    analizator = argparse.ArgumentParser(description=__doc__)
    analizator.add_argument("--procesy", type=int, default=PROCESY)
    analizator.add_argument("--roczniki", default=",".join(ROCZNIKI))
    argumenty = analizator.parse_args()

    zadania = zbierz_zadania(tuple(argumenty.roczniki.replace(",", " ").split()))
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    poczatek = time.time()
    liczniki = {"ok": 0, "za-krotki": 0, "blad": 0}

    with DZIENNIK.open("a", encoding="utf-8") as dziennik:
        def zapisz(wiersz: str) -> None:
            znacznik = time.strftime("%Y-%m-%d %H:%M:%S")
            dziennik.write(f"{znacznik} {wiersz}\n")
            dziennik.flush()

        zapisz(f"START zadan={len(zadania)} procesow={argumenty.procesy}")
        if not zadania:
            zapisz("KONIEC nic do zrobienia")
            print("Nic do zrobienia — tekst już istnieje dla wszystkich plików.")
            return 0

        with multiprocessing.Pool(argumenty.procesy) as pula:
            for numer, (sciezka, stan, znaki) in enumerate(
                pula.imap_unordered(przerob, zadania, chunksize=32), start=1
            ):
                if stan == "ok":
                    liczniki["ok"] += 1
                elif stan == "za-krotki":
                    liczniki["za-krotki"] += 1
                    zapisz(f"KROTKI znakow={znaki} {sciezka}")
                else:
                    liczniki["blad"] += 1
                    zapisz(f"BLAD {stan} {sciezka}")
                if numer % 5000 == 0:
                    uplyw = time.time() - poczatek
                    zapisz(
                        f"POSTEP {numer}/{len(zadania)} "
                        f"ok={liczniki['ok']} krotkie={liczniki['za-krotki']} "
                        f"bledy={liczniki['blad']} czas={uplyw:.0f}s"
                    )

        uplyw = time.time() - poczatek
        zapisz(
            f"KONIEC przerobiono={len(zadania)} ok={liczniki['ok']} "
            f"krotkie={liczniki['za-krotki']} bledy={liczniki['blad']} czas={uplyw:.0f}s"
        )

    print(
        f"Przerobiono {len(zadania)}: ok={liczniki['ok']}, "
        f"za krótkie={liczniki['za-krotki']}, błędy={liczniki['blad']}, "
        f"czas={uplyw:.0f}s"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
