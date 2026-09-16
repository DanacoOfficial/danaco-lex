#!/usr/bin/env python3
"""Pobranie roczników sprzed 2012, ogłaszanych zeszytami.

Do 31 grudnia 2011 r. dzienniki urzędowe wychodziły zeszytami i wydawca nie
wystawia dla tych roczników warstwy tekstowej: `api/eli/acts/…/text.html`
oddaje 404, a `GetActPdf.ashx` oddaje cały zeszyt zamiast jednego aktu.

Droga, która daje pojedynczy akt, prowadzi przez wykaz miesięczny:
  `api/positions?year=&month=&isList=true` → pole `Oid` każdej pozycji,
  `GetFileXml.ashx?signature=true&id=<Oid>` → PDF jednego aktu (mimo nazwy).

PDF ma warstwę tekstową, więc OCR nie jest potrzebny — wyciąg robi `pdftotext`.
PDF jest plikiem roboczym: po wyciągnięciu tekstu znika, w składzie zostaje
wyłącznie `.txt`, tak jak w całym repozytorium.

Użycie:
    pobierz_zeszyty.py --publikatory kgp,uke --do-roku 2011
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import (  # noqa: E402
    GALEZIE,
    PROG_ZNAKOW,
    WYKAZY,
    czytaj_rejestr,
    klucz,
    pobierz,
    sciezka_aktu,
)

DZIENNIK = Path(__file__).resolve().parents[2] / "dzienniki" / "dzienniki-resortowe-zeszyty.log"
WATKI = 16
LIMIT_CZASU_PDF = 120


def pozycje_miesiaca(host: str, rok: int, miesiac: int) -> list[dict]:
    """Wykaz miesięczny — druga droga adresowania, z kluczem `Oid`."""
    adres = f"https://{host}/api/positions?year={rok}&month={miesiac}&isList=true"
    dane = json.loads(pobierz(adres).decode("utf-8", errors="replace"))
    if not isinstance(dane, dict):
        return []
    for nazwa, wartosc in dane.items():
        if nazwa.lower() == "positions" and isinstance(wartosc, list):
            return wartosc
    return []


def tekst_z_pdf(surowy: bytes) -> str:
    """Warstwa tekstowa PDF-a. Plik roboczy ginie razem z katalogiem tymczasowym."""
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "akt.pdf"
        plik.write_bytes(surowy)
        wynik = subprocess.run(
            ["pdftotext", "-layout", str(plik), "-"],
            capture_output=True,
            timeout=LIMIT_CZASU_PDF,
        )
    return wynik.stdout.decode("utf-8", errors="replace").strip()


def jeden_akt(host: str, galaz: str, katalog: str, skrot: str, wpis: dict) -> tuple[str, int]:
    rok = int(klucz(wpis, "year"))
    poz = klucz(wpis, "position")
    oid = klucz(wpis, "oid")
    if not poz.isdigit() or int(poz) <= 0 or not oid.isdigit():
        return "bez_adresu", 0
    cel = sciezka_aktu(galaz, katalog, skrot, rok, poz)
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", cel.stat().st_size
    tekst = tekst_z_pdf(pobierz(f"https://{host}/GetFileXml.ashx?signature=true&id={oid}"))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", len(tekst)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", len(tekst)


def dopisz_wykaz(katalog: str, rok: int, pozycje: list[dict]) -> None:
    """Metryka rocznika — poza składem, w układzie tego samego pobierania."""
    cel = WYKAZY / katalog / f"{rok}.tsv"
    cel.parent.mkdir(parents=True, exist_ok=True)
    wiersze = ["eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul"]
    for wpis in sorted(pozycje, key=lambda w: int(klucz(w, "position") or 0)):
        poz = klucz(wpis, "position")
        zeszyt = klucz(wpis, "journalNumber")
        wiersze.append(
            "\t".join(
                pole.replace("\t", " ").replace("\n", " ")
                for pole in (
                    "",
                    str(rok),
                    poz,
                    klucz(wpis, "legalActType"),
                    "",
                    f"Nr {zeszyt}, poz. {poz}" if zeszyt else "",
                    klucz(wpis, "publicationDate")[:10],
                    klucz(wpis, "title") or klucz(wpis, "subject"),
                )
            )
        )
    cel.write_text("\n".join(wiersze) + "\n", encoding="utf-8")


def bieg(wybrane: set[str] | None, od_roku: int, do_roku: int) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for publikator in czytaj_rejestr():
        skrot, host = publikator["skrot"], publikator["host"]
        if wybrane and skrot not in wybrane:
            continue
        galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
        for rok in range(od_roku, do_roku + 1):
            pozycje: list[dict] = []
            for miesiac in range(1, 13):
                try:
                    pozycje.extend(pozycje_miesiaca(host, rok, miesiac))
                except Exception as blad:
                    zapisz(f"{skrot} {rok}-{miesiac:02d} BLAD wykazu: {blad}")
            if not pozycje:
                continue
            dopisz_wykaz(katalog, rok, pozycje)
            licznik = {"nowy": 0, "byl": 0, "pusty": 0, "bez_adresu": 0, "blad": 0}
            with ThreadPoolExecutor(max_workers=WATKI) as pula:
                zlecenia = [
                    pula.submit(jeden_akt, host, galaz, katalog, skrot, wpis) for wpis in pozycje
                ]
                for zlecenie in as_completed(zlecenia):
                    try:
                        licznik[zlecenie.result()[0]] += 1
                    except Exception:
                        licznik["blad"] += 1
            zapisz(
                f"{skrot} {rok} deklarowane={len(pozycje)} nowe={licznik['nowy']} "
                f"byly={licznik['byl']} puste={licznik['pusty']} bledy={licznik['blad']}"
            )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", help="skróty po przecinku")
    parser.add_argument("--od-roku", type=int, default=1995)
    parser.add_argument("--do-roku", type=int, default=2011)
    args = parser.parse_args()
    wybrane = {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else None
    bieg(wybrane, args.od_roku, args.do_roku)
    return 0


if __name__ == "__main__":
    sys.exit(main())
