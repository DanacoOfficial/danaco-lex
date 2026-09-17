#!/usr/bin/env python3
"""Dociągnięcie luk pozycji w dziennikach resortowych na platformie Legislator.

Wejście: plik TSV `skrot<TAB>rok<TAB>pozycja` z pozycjami, których nie ma w bazie,
a które mieszczą się w ciągu numeracji rocznika danego wydawcy. Dla każdej pozycji
pobierany jest punkt `api/eli/acts/<kod>/<rok>/<poz>/text.html`. Odpowiedź 404
oznacza lukę prawdziwą u wydawcy — pozycja nigdy nie została ogłoszona albo ją
wycofano; takie pozycje są liczone osobno, nie jako błąd biegu.

Zapis idzie tam, gdzie reszta zbioru: zrodla/00-tekst-jednolity/<galaz>/<katalog>/
<rok>/<galaz>-<skrot>_<rok>_<poz>.txt
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import urllib.request

from pobierz import (
    GALEZIE,
    KONTEKST,
    NAGLOWKI,
    PROG_ZNAKOW,
    czytaj_rejestr,
    na_tekst,
    sciezka_aktu,
)

LIMIT_CZASU = 45


def jedna_pozycja(publikator: dict, rok: int, poz: int) -> tuple[str, str]:
    galaz = GALEZIE[publikator["grupa"]]
    cel = sciezka_aktu(galaz, publikator["katalog"], publikator["skrot"], rok, str(poz))
    etykieta = f"{publikator['skrot']} {rok}/{poz}"
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", etykieta
    adres = (
        f"https://{publikator['host']}/api/eli/acts/"
        f"{publikator['kod']}/{rok}/{poz}/text.html"
    )
    try:
        zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
        with urllib.request.urlopen(
            zadanie, timeout=LIMIT_CZASU, context=KONTEKST
        ) as odp:
            surowy = odp.read()
    except urllib.error.HTTPError as blad:
        return ("404" if blad.code == 404 else f"blad{blad.code}"), etykieta
    except Exception as blad:  # noqa: BLE001 — bieg ma przeżyć pojedynczy serwer
        return "blad", f"{etykieta} {blad}"
    tekst = na_tekst(surowy)
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", etykieta
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", etykieta


def bieg(plik: Path, watki: int) -> None:
    po_skrocie = {
        p["skrot"]: p for p in czytaj_rejestr() if not p["kod"].startswith("GOVPL_")
    }
    zadania = []
    for wiersz in plik.read_text(encoding="utf-8").splitlines():
        pola = wiersz.split("\t")
        if len(pola) != 3 or pola[0] not in po_skrocie:
            continue
        zadania.append((po_skrocie[pola[0]], int(pola[1]), int(pola[2])))
    licznik: dict[str, int] = {}
    with ThreadPoolExecutor(max_workers=watki) as pula:
        zlecenia = [pula.submit(jedna_pozycja, *z) for z in zadania]
        for gotowe in as_completed(zlecenia):
            stan, etykieta = gotowe.result()
            licznik[stan] = licznik.get(stan, 0) + 1
            print(f"{stan}\t{etykieta}", flush=True)
    print(
        "PODSUMOWANIE " + " ".join(f"{k}={w}" for k, w in sorted(licznik.items())),
        flush=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--luki", required=True, help="TSV: skrot, rok, pozycja")
    parser.add_argument("--watki", type=int, default=16)
    args = parser.parse_args()
    bieg(Path(args.luki), args.watki)
    return 0


if __name__ == "__main__":
    sys.exit(main())
