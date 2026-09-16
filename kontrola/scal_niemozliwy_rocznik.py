#!/usr/bin/env python3
"""Scalenie plikow skladu lezacych pod niemozliwym rocznikiem.

W skladzie stoi 101 plikow w katalogach rocznikowych spoza zakresu 1918-2026:
`DzU/9500`, `MP/9980` i podobnych. Rocznik jest przekrecony wedle stalej reguly
`19XY -> 9XY0` — plik `DzU_9500_335.txt` niesie w tresci „Dz.U. 1950 Nr 36 poz. 335".

To lamie dwie zasady naraz: nazwa pliku ma byc oznaczeniem publikacyjnym wydawcy,
a jeden akt w jednym wydaniu ma stac w jednym miejscu. Prawdziwy adres odczytujemy
z tresci pliku, bo wydawca drukuje go w naglowku.

Rozstrzygniecie przy kolizji: **zostaje tekst dluzszy**. Krotszy bywa urwany przy
wydobyciu, a zaden z tych plikow nie jest tozsamy ze swoim odpowiednikiem — sprawdzone
md5 na calosci (95 par, zero tozsamych).

Zapis addytywny: plik zastapiony trafia do katalogu cofniecia wraz z rejestrem.

    python3 kontrola/scal_niemozliwy_rocznik.py --na-sucho
    python3 kontrola/scal_niemozliwy_rocznik.py --wykonaj
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
BIEG = "scalenie-niemozliwy-rocznik-20260916"
COFNIECIE = KORZEN / "baza" / "robocze" / BIEG
REJESTR = KORZEN / "dzienniki" / f"{BIEG}.tsv"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / BIEG

R_ADRES = re.compile(r"(Dz\.?\s?U\.?|M\.?\s?P\.?)\s+(\d{4})\s+(?:Nr\s+\d+\s+)?poz\.\s*(\d+)", re.I)


def adres_z_tresci(f: Path) -> tuple[str, int] | None:
    t = f.read_text(encoding="utf-8", errors="replace")[:3000]
    m = R_ADRES.search(t)
    return (m.group(2), int(m.group(3))) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--na-sucho", action="store_true")
    a = ap.parse_args()
    if not (a.wykonaj or a.na_sucho):
        ap.error("podaj --wykonaj albo --na-sucho")

    liczniki = {"zastapiony-dluzszym": 0, "zostaje-cel": 0, "przeniesiony-na-wolne": 0,
                "do-kwarantanny-bez-adresu": 0}
    wiersze = []

    for galaz in ("DzU", "MP"):
        for kat in sorted((SKLAD / galaz).glob("9*")):
            if not kat.is_dir():
                continue
            for plik in sorted(kat.glob("*.txt")):
                adres = adres_z_tresci(plik)
                if adres is None:
                    liczniki["do-kwarantanny-bez-adresu"] += 1
                    wiersze.append((str(plik.relative_to(KORZEN)), "", "kwarantanna",
                                    "adresu nie ma w tresci"))
                    if a.wykonaj:
                        KWARANTANNA.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(plik), str(KWARANTANNA / plik.name))
                    continue
                rok, poz = adres
                cel = SKLAD / galaz / rok / f"{galaz}_{rok}_{poz}.txt"
                if not cel.exists():
                    liczniki["przeniesiony-na-wolne"] += 1
                    wiersze.append((str(plik.relative_to(KORZEN)),
                                    str(cel.relative_to(KORZEN)), "przeniesiony",
                                    "miejsce docelowe bylo wolne"))
                    if a.wykonaj:
                        cel.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(plik), str(cel))
                    continue
                dl_plik = len(re.sub(r"\s", "", plik.read_text(encoding="utf-8", errors="replace")))
                dl_cel = len(re.sub(r"\s", "", cel.read_text(encoding="utf-8", errors="replace")))
                if dl_plik > dl_cel:
                    liczniki["zastapiony-dluzszym"] += 1
                    wiersze.append((str(plik.relative_to(KORZEN)),
                                    str(cel.relative_to(KORZEN)), "zastapiony",
                                    f"{dl_cel} -> {dl_plik} znakow"))
                    if a.wykonaj:
                        zapas = COFNIECIE / cel.relative_to(SKLAD)
                        zapas.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(cel, zapas)
                        shutil.move(str(plik), str(cel))
                else:
                    liczniki["zostaje-cel"] += 1
                    wiersze.append((str(plik.relative_to(KORZEN)),
                                    str(cel.relative_to(KORZEN)), "kwarantanna",
                                    f"cel dluzszy: {dl_cel} >= {dl_plik}"))
                    if a.wykonaj:
                        KWARANTANNA.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(plik), str(KWARANTANNA / plik.name))

    print(time.strftime("%H:%M:%S"), liczniki, flush=True)
    if a.wykonaj:
        COFNIECIE.mkdir(parents=True, exist_ok=True)
        REJESTR.write_text("plik\tcel\trozstrzygniecie\tpowod\n"
                           + "".join("\t".join(w) + "\n" for w in wiersze), encoding="utf-8")
        for galaz in ("DzU", "MP"):
            for kat in sorted((SKLAD / galaz).glob("9*")):
                if kat.is_dir() and not any(kat.iterdir()):
                    kat.rmdir()
        print(time.strftime("%H:%M:%S"), f"rejestr: {REJESTR}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
