#!/usr/bin/env python3
"""OCR skanów dzienników resortowych — z bramką jakości przed wejściem do składu.

Część wydawców ogłasza akty skanami. Najdalej poszedł Dziennik Urzędowy GDDKiA:
punkt `text.html` oddaje wprawdzie 200, ale w treści są same znaki zastępcze, bo
font PDF-a nie niesie mapowania na znaki. Tekst da się stamtąd wydobyć wyłącznie
własnym OCR-em.

Miary jakości i progi biorę z `pozyskiwanie/korporacje/ocr_skanow.py` — zostały
tam dobrane pomiarem i nie ma powodu mieć drugiego zdania w tej samej sprawie.
Rozstrzyga udział polskich znaków diakrytycznych: polski tekst prawny bez nich
nie istnieje, więc ich brak znaczy, że OCR się nie udał.

Tekst, który nie przeszedł bramki, NIE wchodzi do składu. Idzie do kwarantanny
`zrodla/kwarantanna/ocr-dzienniki-resortowe/` razem z powodem odrzucenia —
skorupa w składzie jest gorsza niż brak, bo udaje pokrycie i blokuje ponowne
pobranie.

Skany PDF zostają na dysku. To jedyny egzemplarz obrazu, a lepszy model OCR da
kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa.

Bieg jest wznawialny: akty, których tekst już leży w składzie, są pomijane.

Użycie:
    ocr_skanow.py --publikator gddkia
    ocr_skanow.py --publikator gddkia --procesy 6
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import GALEZIE, czytaj_rejestr, sciezka_aktu  # noqa: E402

# Miary jakości bierzemy z biegu samorządów zawodowych — progi zostały tam
# dobrane pomiarem i nie ma powodu mieć drugiego zdania w tej samej sprawie.
_samorzady = importlib.util.spec_from_file_location(
    "ocr_samorzady", Path(__file__).resolve().parents[1] / "korporacje" / "ocr_skanow.py"
)
_modul = importlib.util.module_from_spec(_samorzady)
_samorzady.loader.exec_module(_modul)
ocena = _modul.ocena

KORZEN = Path(__file__).resolve().parents[2]
SKANY = KORZEN / "zrodla" / "01-akty-prawne" / "dzienniki-resortowe-skany"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "ocr-dzienniki-resortowe"
DZIENNIK = KORZEN / "dzienniki" / "dzienniki-resortowe-ocr.log"

ROZDZIELCZOSC = 300
# Maszyna dzieli rdzenie z ładowaniem prawa miejscowego i rozbiorem aktów
# centralnych. Sześć procesów to granica uzgodniona dla tego biegu.
PROCESY = 6
LIMIT_CZASU = 900


def ocr(pdf: Path) -> str:
    """Skan → tekst. Strony renderowane osobno, żeby nie trzymać całości w pamięci."""
    with tempfile.TemporaryDirectory(prefix="ocr-res-") as tymczasowy:
        wzor = Path(tymczasowy) / "str"
        subprocess.run(
            ["pdftoppm", "-r", str(ROZDZIELCZOSC), "-gray", "-png", str(pdf), str(wzor)],
            capture_output=True,
            timeout=LIMIT_CZASU,
            check=False,
        )
        czesci = []
        for obraz in sorted(Path(tymczasowy).glob("str-*.png")):
            # --psm 3, nie 1: przy układzie dwuszpaltowym „1" skleja szpalty.
            # OMP_THREAD_LIMIT=1, bo tesseract sam rozkłada stronę na wszystkie
            # rdzenie — bez tego pula N procesów zajmuje wielokrotność N rdzeni.
            wynik = subprocess.run(
                ["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                capture_output=True,
                timeout=LIMIT_CZASU,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
            czesci.append(wynik.stdout.decode("utf-8", errors="replace"))
    return "\n".join(czesci).replace("\x00", "").strip()


def przerob(zadanie: tuple[str, str, str, int, int]) -> dict:
    """Uruchamiane w osobnym procesie: sam OCR i pomiar, bez zapisu."""
    skan, galaz, katalog, rok, pozycja = zadanie
    try:
        tekst = ocr(Path(skan))
    except Exception as blad:
        return {"skan": skan, "stan": "blad", "powod": f"{type(blad).__name__}: {blad}"}
    dobry, powod, pomiar = ocena(tekst)
    return {
        "skan": skan,
        "galaz": galaz,
        "katalog": katalog,
        "rok": rok,
        "pozycja": pozycja,
        "stan": "dobry" if dobry else "odrzucony",
        "powod": powod,
        "tekst": tekst,
        "pomiar": pomiar,
    }


def zadania(skrot: str) -> list[tuple[str, str, str, int, int]]:
    publikator = next((p for p in czytaj_rejestr() if p["skrot"] == skrot), None)
    if publikator is None:
        raise SystemExit(f"nieznany publikator: {skrot}")
    galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
    zebrane = []
    for skan in sorted((SKANY / katalog).rglob("*.pdf")):
        rok = int(skan.parent.name)
        pozycja = int(skan.stem)
        cel = sciezka_aktu(galaz, katalog, skrot, rok, str(pozycja))
        if cel.exists() and cel.stat().st_size > 200:
            continue
        zebrane.append((str(skan), galaz, katalog, rok, pozycja))
    return zebrane


def bieg(skrot: str, procesy: int) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    lista = zadania(skrot)
    zapisz(f"{skrot}: skanow do przerobienia {len(lista)}, procesow {procesy}")
    licznik = {"dobry": 0, "odrzucony": 0, "blad": 0}
    odrzucone: list[str] = []

    with ProcessPoolExecutor(max_workers=procesy) as pula:
        zlecenia = [pula.submit(przerob, z) for z in lista]
        for gotowe, zlecenie in enumerate(as_completed(zlecenia), 1):
            wynik = zlecenie.result()
            licznik[wynik["stan"]] += 1
            if wynik["stan"] == "dobry":
                cel = sciezka_aktu(
                    wynik["galaz"], wynik["katalog"], skrot, wynik["rok"], str(wynik["pozycja"])
                )
                cel.parent.mkdir(parents=True, exist_ok=True)
                cel.write_text(wynik["tekst"] + "\n", encoding="utf-8")
            elif wynik["stan"] == "odrzucony":
                odrzucone.append(
                    f"{wynik['skan']}\t{wynik['powod']}\t"
                    f"znakow={wynik['pomiar'].get('znakow')}\t"
                    f"liter={wynik['pomiar'].get('udzial_liter'):.3f}\t"
                    f"diakrytyki={wynik['pomiar'].get('udzial_diakrytyki'):.3f}"
                )
            if gotowe % 25 == 0:
                zapisz(
                    f"{skrot}: {gotowe}/{len(lista)} dobre={licznik['dobry']} "
                    f"odrzucone={licznik['odrzucony']} bledy={licznik['blad']}"
                )

    if odrzucone:
        KWARANTANNA.mkdir(parents=True, exist_ok=True)
        wykaz = KWARANTANNA / f"{skrot}-odrzucone.tsv"
        wykaz.write_text(
            "skan\tpowod\tznakow\tudzial_liter\tudzial_diakrytyki\n" + "\n".join(odrzucone) + "\n",
            encoding="utf-8",
        )
        zapisz(f"{skrot}: wykaz odrzuconych w {wykaz.relative_to(KORZEN)}")

    zapisz(
        f"{skrot} KONIEC: dobre={licznik['dobry']} odrzucone={licznik['odrzucony']} "
        f"bledy={licznik['blad']}"
    )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikator", required=True)
    parser.add_argument("--procesy", type=int, default=PROCESY)
    args = parser.parse_args()
    bieg(args.publikator.strip().lower(), min(args.procesy, PROCESY))
    return 0


if __name__ == "__main__":
    sys.exit(main())
