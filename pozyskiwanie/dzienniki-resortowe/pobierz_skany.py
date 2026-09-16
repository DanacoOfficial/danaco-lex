#!/usr/bin/env python3
"""Pobranie skanów aktów, dla których wydawca nie ma warstwy tekstowej.

Dziennik Urzędowy GDDKiA jest ogłaszany skanami: punkt `text.html` oddaje
wprawdzie 200, ale w treści są same znaki zastępcze, bo font PDF-a nie niesie
mapowania na znaki. Tekst da się z tego wydobyć wyłącznie OCR-em.

Ten skrypt robi pierwszy krok — sprowadza obrazy. Skany idą POZA skład
tekstowy, do `zrodla/01-akty-prawne/dzienniki-resortowe-skany/<katalog>/<rok>/`,
bo skład trzyma wyłącznie tekst. Obraz zostaje na dysku: to jedyny egzemplarz,
z którego OCR może być powtórzony.

Krok drugi — OCR i wpisanie tekstu do składu — robi osobny bieg.

Użycie:
    pobierz_skany.py --publikatory gddkia
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import czytaj_rejestr, klucz, pobierz, wykaz_rocznika  # noqa: E402

KORZEN = Path(__file__).resolve().parents[2]
SKANY = KORZEN / "zrodla" / "01-akty-prawne" / "dzienniki-resortowe-skany"
DZIENNIK = KORZEN / "dzienniki" / "dzienniki-resortowe-skany.log"
WATKI = 12
MIN_WOLNE_GIB = 40


def wolne_gib() -> int:
    statystyka = __import__("os").statvfs(KORZEN)
    return statystyka.f_bavail * statystyka.f_frsize // (1024**3)


def jeden_skan(host: str, kod: str, katalog: str, rok: int, poz: str) -> tuple[str, int]:
    cel = SKANY / katalog / str(rok) / f"{int(poz):05d}.pdf"
    if cel.exists() and cel.stat().st_size > 1024:
        return "byl", cel.stat().st_size
    surowy = pobierz(f"https://{host}/api/eli/acts/{kod}/{rok}/{poz}/text.pdf")
    if not surowy.startswith(b"%PDF"):
        return "nie_pdf", len(surowy)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_bytes(surowy)
    return "nowy", len(surowy)


def lata_publikatora(host: str, kod: str) -> list[int]:
    import re

    dane = json.loads(pobierz(f"https://{host}/api/eli/acts").decode("utf-8", errors="replace"))
    for wpis in dane:
        if klucz(wpis, "code") == kod:
            return [int(r) for r in re.findall(r"\d{4}", klucz(wpis, "years"))]
    return []


def bieg(wybrane: set[str]) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for publikator in czytaj_rejestr():
        skrot = publikator["skrot"]
        if skrot not in wybrane:
            continue
        kod, host, katalog = publikator["kod"], publikator["host"], publikator["katalog"]
        for rok in lata_publikatora(host, kod):
            if wolne_gib() < MIN_WOLNE_GIB:
                zapisz(f"STOP: wolne miejsce ponizej {MIN_WOLNE_GIB} GiB")
                dziennik.close()
                return
            try:
                pozycje = wykaz_rocznika(host, kod, rok)
            except Exception as blad:
                zapisz(f"{skrot} {rok} BLAD wykazu: {blad}")
                continue
            licznik = {"nowy": 0, "byl": 0, "nie_pdf": 0, "blad": 0}
            with ThreadPoolExecutor(max_workers=WATKI) as pula:
                zlecenia = [
                    pula.submit(jeden_skan, host, kod, katalog, rok, klucz(wpis, "pos"))
                    for wpis in pozycje
                    if klucz(wpis, "pos").isdigit() and int(klucz(wpis, "pos")) > 0
                ]
                for zlecenie in as_completed(zlecenia):
                    try:
                        licznik[zlecenie.result()[0]] += 1
                    except Exception:
                        licznik["blad"] += 1
            zapisz(
                f"{skrot} {rok} deklarowane={len(pozycje)} nowe={licznik['nowy']} "
                f"byly={licznik['byl']} nie_pdf={licznik['nie_pdf']} bledy={licznik['blad']}"
            )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", required=True, help="skróty po przecinku")
    args = parser.parse_args()
    bieg({s.strip().lower() for s in args.publikatory.split(",")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
