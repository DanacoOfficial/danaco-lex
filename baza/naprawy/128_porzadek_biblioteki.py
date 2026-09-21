#!/usr/bin/env python3
"""Porządek katalogu `zrodla_biblioteka`: w bibliotece zostają wyłącznie dokumenty.

Biblioteka ma trzymać dokumenty źródłowe w plikach `.txt`, pogrupowane wedle repozytorium
wydawcy. Wszystko inne wychodzi obok, do katalogów o jednym zadaniu:

  `kwarantanna/`          — pliki odłożone przy naprawach (były w bibliotece),
  `material-odniesienia/` — surowiec starej bazy i paczki pobrań (nie są dokumentem),
  `ewidencja/`            — wykazy, metryki, indeksy (`.jsonl`, `.tsv`, `.json`).

Przenosi całe katalogi, nie pliki po pliku — jedna operacja na gałąź, odwracalna
przemianowaniem. Rejestr: `ewidencja/PORZADEK-BIBLIOTEKI-20260921.tsv`.

    python-lex baza/naprawy/128_porzadek_biblioteki.py --na-sucho
    python-lex baza/naprawy/128_porzadek_biblioteki.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import shutil
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
REJESTR = ROBOCZE / "PORZADEK-BIBLIOTEKI-20260921.tsv"

# (co przenieść, gdzie, dlaczego)
PRZENOSINY = [
    (BIBLIOTEKA / "kwarantanna", KORZEN / "kwarantanna" / "z-biblioteki",
     "pliki odłożone przy naprawach — nie są dokumentem biblioteki"),
    (BIBLIOTEKA / "poza-baza", KORZEN / "material-odniesienia" / "poza-baza",
     "półprodukty i teksty ujednolicone — materiał odniesienia, nie dokument"),
    (BIBLIOTEKA / "orzeczenia" / "portal-ms-indeks", ROBOCZE / "orzeczenia" / "portal-ms-indeks",
     "indeks Portalu MS bez treści — wykaz, miejsce w ewidencji"),
    (BIBLIOTEKA / "orzeczenia" / "wykaz", ROBOCZE / "orzeczenia" / "wykaz-kanalu",
     "wykaz orzeczeń — miejsce w ewidencji"),
    (BIBLIOTEKA / "orzeczenia" / "naprawy", ROBOCZE / "orzeczenia" / "naprawy-kanalu",
     "ślad biegu naprawczego — miejsce w ewidencji"),
    (BIBLIOTEKA / "orzeczenia" / "sn-biuletyny", BIBLIOTEKA / "pismiennictwo" / "biuletyny-sn",
     "biuletyny Izb SN to publikacje, nie pojedyncze orzeczenia"),
    (BIBLIOTEKA / "pismiennictwo" / "komentarze" / "otwarte", BIBLIOTEKA / "pismiennictwo" / "otwarte",
     "piśmiennictwo otwarte osobno od komentarzy — inny rodzaj publikacji"),
    (BIBLIOTEKA / "orzeczenia" / "tk-eli-t", KORZEN / "material-odniesienia" / "teksty-ujednolicone-tk",
     "teksty ujednolicone Kancelarii Sejmu — opracowanie, nie wydanie (reguła składu 4)"),
    (BIBLIOTEKA / "pismiennictwo" / "komentarze" / "zrodlowe",
     BIBLIOTEKA / "pismiennictwo" / "komentarze-zrodlowe",
     "źródłowe wydania komentarzy — obok rozbioru na artykuły w `komentarze/`"),
]


# Resztki gałęzi kanałowych: pliki, z których naprawa 124 nie odczytała metryki.
# Zostają wypisane i wyprowadzone — w bibliotece mają stać wyłącznie dokumenty z metryką.
for _galaz in ("archiwum-rtf-danaco", "bez-pliku-zrodlowego", "dociag-bez-tresci", "etpcz-hudoc",
               "kio-uzp", "portal-ms-dociag", "portal-ms-saos", "standardyprawa-z-bazy",
               "tsue-cellar", "cbosa", "tk-ipo"):
    PRZENOSINY.append((BIBLIOTEKA / "orzeczenia" / _galaz,
                       KORZEN / "material-odniesienia" / "kanaly-do-obejrzenia" / _galaz,
                       "resztka kanału bez czytelnej metryki — do obejrzenia"))


def ile_plikow(sciezka: Path) -> int:
    return sum(1 for p in sciezka.rglob("*") if p.is_file()) if sciezka.is_dir() else 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()

    nowy = not REJESTR.exists() or REJESTR.stat().st_size == 0
    with REJESTR.open("a", encoding="utf-8") as rejestr:
        if nowy:
            rejestr.write("skad\tdokad\tplikow\tpowod\n")
        for zrodlo, cel, powod in PRZENOSINY:
            if not zrodlo.exists():
                print(f"  — nie ma {zrodlo.relative_to(KORZEN)}, pomijam")
                continue
            ile = ile_plikow(zrodlo)
            print(f"{zrodlo.relative_to(KORZEN)} → {cel.relative_to(KORZEN)}  ({ile} plików)")
            print(f"    {powod}")
            if arg.wykonaj:
                cel.parent.mkdir(parents=True, exist_ok=True)
                if cel.exists():
                    # Cel istnieje: wsuwamy zawartość, nie nadpisujemy katalogu.
                    for wpis in zrodlo.iterdir():
                        docelowy = cel / wpis.name
                        if docelowy.exists():
                            docelowy = cel / f"{wpis.name}-z-biblioteki"
                        shutil.move(str(wpis), str(docelowy))
                    zrodlo.rmdir()
                else:
                    shutil.move(str(zrodlo), str(cel))
            rejestr.write(f"{zrodlo.relative_to(KORZEN)}\t{cel.relative_to(KORZEN)}\t{ile}\t{powod}\n")

    # Puste katalogi po przenosinach — sprzątamy, żeby nie zostawały ślady.
    if arg.wykonaj:
        for katalog in sorted(BIBLIOTEKA.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if katalog.is_dir() and not any(katalog.iterdir()):
                katalog.rmdir()
                print(f"  zdjęty pusty katalog {katalog.relative_to(KORZEN)}")

    print("\nna sucho" if not arg.wykonaj else "\nwykonane")
    print(f"rejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
