#!/usr/bin/env python3
"""Ponowne pobranie pozycji, ktorych PDF przyszedl urwany.

366 plikow lezy w kwarantannie: pobranie zerwalo sie w polowie, plik zaczyna
sie prawidlowo (`%PDF-1.7`) i konczy w srodku strumienia, bez tablicy
odsylaczy. `pdftotext` konczy sie bledem, `qpdf --check` mowi „file is
damaged". Pobieraczka pomija pozycje, ktorej plik juz jest na dysku, wiec
uszkodzony plik blokowal ponowienie w nieskonczonosc — stad przeniesienie.

Nazwa pliku niesie adres u wydawcy: `<wojewodztwo>-<rok>-<pozycja>.pdf`.
Bierzemy pozycje od nowa, sprawdzamy, czy plik jest caly (`qpdf --check`),
wyciagamy tekst i dopiero wtedy kasujemy egzemplarz z kwarantanny.

    python3 pozyskiwanie/akty-lokalne/pobierz_z_kwarantanny.py --na-sucho
    python3 pozyskiwanie/akty-lokalne/pobierz_z_kwarantanny.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

KWARANTANNA = "/danaco/projekty/danaco-lex/zrodla/kwarantanna/2026-09-17-pdf-uszkodzone"
CEL = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne"
WZ = re.compile(r"^([a-z-]+)-(\d{4})-(\d+)\.pdf$")
UA = {"User-Agent": "Mozilla/5.0 (DanacoLEX; archiwizacja zrodel publicznych)"}
ODSTEP = float(os.environ.get("ODSTEP", "0.5"))


def wydawca(woj: str) -> tuple[str, str] | None:
    """Adres serwisu i kod publikatora — z pliku zapisanego przy pierwszym biegu."""
    plik = os.path.join(CEL, woj, "_wydawcy.json")
    if not os.path.exists(plik):
        return None
    d = json.load(open(plik, encoding="utf-8"))
    kod = d[0]["code"]
    dom = d[0].get("_domena") or {"mazowieckie": "edziennik.mazowieckie.pl"}.get(woj)
    return (dom, kod) if dom else None


def caly_pdf(sciezka: str) -> bool:
    w = subprocess.run(["qpdf", "--check", sciezka], capture_output=True)
    return w.returncode == 0


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    licznik = {"pobrane": 0, "wciaz_uszkodzone": 0, "bez_wydawcy": 0, "blad": 0}
    for nazwa in sorted(os.listdir(KWARANTANNA)):
        m = WZ.match(nazwa)
        if not m:
            continue
        woj, rok, pozycja = m.group(1), m.group(2), int(m.group(3))
        adres = wydawca(woj)
        if not adres:
            licznik["bez_wydawcy"] += 1
            continue
        dom, kod = adres
        if not w.wykonaj:
            continue
        kat = os.path.join(CEL, woj, rok)
        os.makedirs(kat, exist_ok=True)
        cel = os.path.join(kat, f"{pozycja:05d}.pdf")
        url = f"https://{dom}/api/eli/acts/{kod}/{rok}/{pozycja}/text.pdf"
        try:
            time.sleep(ODSTEP)
            with urllib.request.urlopen(
                    urllib.request.Request(url, headers=UA), timeout=120) as r:
                dane = r.read()
        except Exception as e:
            licznik["blad"] += 1
            print(f"{nazwa}: {type(e).__name__} {str(e)[:60]}", flush=True)
            continue
        if not dane.startswith(b"%PDF"):
            licznik["blad"] += 1
            continue
        with open(cel + ".part", "wb") as f:
            f.write(dane)
        os.replace(cel + ".part", cel)
        if not caly_pdf(cel):
            licznik["wciaz_uszkodzone"] += 1
            continue
        subprocess.run(["pdftotext", "-layout", cel, cel[:-4] + ".txt"], capture_output=True)
        os.remove(os.path.join(KWARANTANNA, nazwa))   # egzemplarz z kwarantanny znika
        licznik["pobrane"] += 1
        if licznik["pobrane"] % 25 == 0:
            print(licznik, flush=True)
    print("KONIEC", licznik, flush=True)


if __name__ == "__main__":
    sys.exit(main())
