#!/usr/bin/env python3
"""Wyciąg tekstu z PDF-ów prawa miejscowego wprost do składu jednolitego.

Poprzedni wyciąg zapisywał do lokalne-tekst, a skład stoi w 00-tekst-jednolity.
Po przeniesieniu składu tamten katalog jest pusty, więc stary skrypt przerabiał
wszystko od nowa i tworzył drugą kopię tekstu. Ten pisze od razu tam, gdzie
tekst ma leżeć, i pomija akty, które w składzie już są.
"""
from __future__ import annotations

import multiprocessing
import subprocess
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla" / "01-akty-prawne" / "lokalne"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "DzUrzWoj"

KODY = {
    "dolnoslaskie": "DS", "kujawsko-pomorskie": "KP", "lubelskie": "LU",
    "lubuskie": "LB", "lodzkie": "LD", "malopolskie": "MA", "mazowieckie": "MZ",
    "opolskie": "OP", "podkarpackie": "PK", "podlaskie": "PD", "pomorskie": "PM",
    "slaskie": "SL", "swietokrzyskie": "SW", "warminsko-mazurskie": "WM",
    "wielkopolskie": "WP", "zachodniopomorskie": "ZP",
}
PROG_ZNAKOW = 500


def zadania() -> list[tuple[Path, Path]]:
    pary: list[tuple[Path, Path]] = []
    for kat_woj in sorted(ZRODLO.iterdir()):
        if not kat_woj.is_dir():
            continue
        kod = KODY.get(kat_woj.name)
        if kod is None:
            continue
        for kat_rok in sorted(kat_woj.iterdir()):
            if not kat_rok.is_dir():
                continue
            for pdf in kat_rok.glob("*.pdf"):
                cel = SKLAD / kat_woj.name / kat_rok.name / f"DzUrzWoj-{kat_woj.name}_{kat_rok.name}_{pdf.stem}.txt"
                if not cel.exists():
                    pary.append((pdf, cel))
    return pary


def przerob(para: tuple[Path, Path]) -> tuple[str, str, str]:
    """Zwraca (wynik, ścieżka pdf, powód) — nazwa odrzuconego pliku musi
    trafić do dziennika. Bieg z 17.09 podał samo „blad=167" i nie było wiadomo,
    które akty odpadły; znalazły się dopiero przy ręcznym przeglądzie."""
    pdf, cel = para
    cel.parent.mkdir(parents=True, exist_ok=True)
    tymczasowy = cel.with_suffix(".txt.roboczy")
    try:
        subprocess.run(
            ["pdftotext", "-q", str(pdf), str(tymczasowy)],
            check=True, timeout=300, capture_output=True,
        )
        tresc = tymczasowy.read_text(encoding="utf-8", errors="replace")
        if len(tresc.strip()) < PROG_ZNAKOW:
            tymczasowy.unlink(missing_ok=True)
            return "krotki", str(pdf), f"tekst ponizej {PROG_ZNAKOW} znakow"
        tymczasowy.replace(cel)
        return "ok", str(pdf), ""
    except Exception as blad:
        tymczasowy.unlink(missing_ok=True)
        return "blad", str(pdf), f"{type(blad).__name__}: {blad}"


def main() -> int:
    pary = zadania()
    print(f"{time.strftime('%F %T')} START zadan={len(pary)}", flush=True)
    if not pary:
        return 0
    liczniki = {"ok": 0, "krotki": 0, "blad": 0}
    odrzuty = KORZEN / "kontrola" / "lokalne-do-skladu-odrzuty.tsv"
    odrzuty.parent.mkdir(parents=True, exist_ok=True)
    rejestr = odrzuty.open("w", encoding="utf-8")
    rejestr.write("plik\twynik\tpowod\n")
    start = time.time()
    with multiprocessing.Pool(12) as pula:
        for i, (wynik, plik, powod) in enumerate(
                pula.imap_unordered(przerob, pary, chunksize=32), 1):
            liczniki[wynik] += 1
            if wynik != "ok":
                rejestr.write(f"{plik}\t{wynik}\t{powod}\n")
            if i % 5000 == 0:
                print(f"{time.strftime('%F %T')} POSTEP {i}/{len(pary)} "
                      f"ok={liczniki['ok']} krotkie={liczniki['krotki']} "
                      f"bledy={liczniki['blad']} czas={int(time.time()-start)}s", flush=True)
    rejestr.close()
    print(f"{time.strftime('%F %T')} KONIEC {liczniki}", flush=True)
    print(f"wykaz odrzutow: {odrzuty}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
