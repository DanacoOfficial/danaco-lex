#!/usr/bin/env python3
"""Odzyskanie dziennika resortowego z Internet Archive — wprost z wykazu CDX.

Droga jest krótsza niż w `pobierz_mrpit_archiwum.py`, gdzie wykaz aktów czytamy
z migawek stron roczników: tutaj pytamy CDX wprost o wszystkie zarchiwizowane
PDF-y witryny i bierzemy je po kolei. Adres publikacyjny (rok i pozycję) czytamy
z nagłówka ogłoszenia, bo tylko on pochodzi od wydawcy — nazwa pliku bywa dowolna.

Dzięki temu ten sam pobieracz obsługuje każdy publikator, którego witryna zgasła
albo odcina nasz adres; różni je wyłącznie nazwa hosta i miejsce zapisu.

Bieg jest wznawialny: pliki już zapisane są pomijane. Archiwum dławi ruch, więc
idziemy dwoma wątkami z przerwą — wolniej znaczy tu szybciej.

Użycie:
    pobierz_archiwum.py --witryna dziennikurzedowy.miir.gov.pl \\
        --skrot miir --katalog ministra-inwestycji-i-rozwoju
    pobierz_archiwum.py --witryna ... --licz      # sam wykaz migawek
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import PROG_ZNAKOW, sciezka_aktu  # noqa: E402
from pobierz_html import (  # noqa: E402
    adres_z_tekstu,
    pobierz_zasob,
    tekst_z_pdf,
    zapisz_wykaz,
)

ARCHIWUM = "https://web.archive.org/web/{}id_/{}"
CDX = (
    "http://web.archive.org/cdx/search/cdx?url={}&fl=original,timestamp"
    "&filter=statuscode:200&filter=mimetype:application/pdf&collapse=urlkey&limit=20000"
)
WATKI = 2
PROBY_ARCHIWUM = 6
PRZERWA = 2.0


def wiersze_cdx(wzorzec: str) -> list[tuple[str, str]]:
    """Archiwum bywa chwilowo wyłączone i oddaje wtedy stronę HTML zamiast
    wykazu — ponawiamy, dopóki nie przyjdą wiersze CDX."""
    for proba in range(PROBY_ARCHIWUM):
        try:
            tresc = pobierz_zasob(CDX.format(quote(wzorzec, safe=""))).decode(
                "utf-8", errors="replace"
            )
        except RuntimeError:  # 503 znaczy tu przerwę w pracy archiwum, nie brak zasobu
            tresc = "<html>"
        if "<html" not in tresc.lower():
            return [tuple(w.split(" ")[:2]) for w in tresc.splitlines() if w.strip()]
        time.sleep(15 * (proba + 1))
    raise RuntimeError("archiwum nie oddaje wykazu migawek")


def zalaczniki(witryna: str) -> list[str]:
    """Najświeższa migawka każdego PDF-u witryny."""
    najnowsze: dict[str, tuple[str, str]] = {}
    for oryginal, stempel in wiersze_cdx(f"{witryna}*"):
        if oryginal in najnowsze and stempel <= najnowsze[oryginal][1]:
            continue
        najnowsze[oryginal] = (oryginal, stempel)
    return [ARCHIWUM.format(stempel, oryginal) for oryginal, stempel in najnowsze.values()]


def jeden_akt(galaz: str, katalog: str, skrot: str, adres: str) -> tuple[str, dict]:
    time.sleep(PRZERWA)  # archiwum dławi ruch — przerwa jest tańsza niż ponowienie
    tekst = tekst_z_pdf(pobierz_zasob(adres))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", {}
    rok, poz = adres_z_tekstu(tekst)
    if not rok or not poz:
        return "bez_adresu", {}
    cel = sciezka_aktu(galaz, katalog, skrot, rok, str(poz))
    metryka = {"rok": rok, "poz": poz, "tytul": "", "ogloszenie": ""}
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", metryka
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", metryka


def bieg(witryna: str, galaz: str, katalog: str, skrot: str, tylko_licz: bool) -> int:
    pliki = zalaczniki(witryna)
    print(f"{skrot}: PDF-ow w archiwum: {len(pliki)}", flush=True)
    if tylko_licz:
        return 0

    metryki: list[dict] = []
    licznik = {"nowy": 0, "byl": 0, "pusty": 0, "bez_adresu": 0, "blad": 0}
    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        zlecenia = [pula.submit(jeden_akt, galaz, katalog, skrot, a) for a in pliki]
        for zlecenie in as_completed(zlecenia):
            try:
                stan, metryka = zlecenie.result()
            except Exception:  # migawka bywa niedostępna — liczymy i idziemy dalej
                licznik["blad"] += 1
                continue
            licznik[stan] += 1
            if metryka:
                metryki.append(metryka)
    for rok in sorted({m["rok"] for m in metryki}):
        zapisz_wykaz(katalog, rok, [m for m in metryki if m["rok"] == rok])
    print(f"{skrot} {licznik}", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--witryna", required=True, help="host publikatora, np. dziennikurzedowy.miir.gov.pl"
    )
    parser.add_argument("--skrot", required=True, help="skrót publikatora w nazwach plików")
    parser.add_argument("--katalog", required=True, help="katalog publikatora w składzie")
    parser.add_argument("--galaz", default="DzUrzMin", choices=["DzUrzMin", "DzUrzCentr"])
    parser.add_argument("--licz", action="store_true", help="policz migawki, nie pobieraj")
    args = parser.parse_args()
    return bieg(args.witryna, args.galaz, args.katalog, args.skrot, args.licz)


if __name__ == "__main__":
    sys.exit(main())
