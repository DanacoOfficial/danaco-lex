#!/usr/bin/env python3
"""Bloki znaków zastępczych U+FFFD w treści aktów — szum po grafikach i skanach, których pdftotext nie oddał tekstem.

Skan składu 19.09.2026: 3,88 mln znaków U+FFFD w 498 plikach aktów. Rozkład:
  • 2,87 mln w blokach (≥2 znaki „▒▒▒” z rzędu, także rozdzielone spacjami) — rysunki, mapy, ramki tabel; czysty szum,
  • 0,77 mln pojedynczych, ale poza słowem (obok spacji, znaku przestankowego, cyfry osobno) — utracone komórki tabel,
  • 0,27 mln pojedynczych wewnątrz wyrazu (między literami/cyframi: „dzia�alność”) — utracony pojedynczy glif.
Usuwamy szum, nie zmyślamy liter: blok i pojedynczy znak poza słowem → spacja; wiersz, z którego po tym zostaje sama
spacja, znika; pojedynczy znak między literami/cyframi ZOSTAJE jako uczciwy ślad utraty. Pliki, w których U+FFFD to
ponad 40 % znaków niebędących spacją (skonsolidowane akty UE z CELLAR — wyłącznie obraz), zostają bez zmian — ich treść
wymaga OCR obrazów, nie da się jej wydobyć z tekstu.

Stary plik do `zrodla/kwarantanna/2026-09-19-znaki-zastepcze/` (ścieżka jak pod `zrodla/akty/`), wykaz
`ewidencja/akty/ZNAKI-ZASTEPCZE-BLOKI-20260919.tsv`, ścieżki zmienionych `…-BLOKI-20260919.zmienione.txt`.
Droga odwrotu: przywróć pliki z kwarantanny i wyrównaj bazę naprawami 85/86/103/104 (skład jest źródłem tekstu bazy).

    python-lex baza/naprawy/123_znaki_zastepcze_bloki.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
AKTY = KORZEN / "zrodla" / "akty"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-znaki-zastepcze"
WYKAZ = ROBOCZE / "akty" / "ZNAKI-ZASTEPCZE-BLOKI-20260919.tsv"
ZMIENIONE = ROBOCZE / "akty" / "ZNAKI-ZASTEPCZE-BLOKI-20260919.zmienione.txt"
RG = "/danaco/programy/narzedzia/rg"
FFFD = "�"
BLOK = re.compile(FFFD + r"(?:[ \t]*" + FFFD + r")+")           # ≥2 znaki z rzędu (z ewentualnymi spacjami)
SLOWO = r"[0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]"
# pojedynczy U+FFFD poza wnętrzem wyrazu: brak litery/cyfry z którejś strony
POZA_SLOWEM = re.compile(rf"(?<!{SLOWO})�|�(?!{SLOWO})")


def czysc(tekst: str) -> tuple[str, int, int]:
    """Zwraca (tekst, usuniętych znaków FFFD, usuniętych wierszy)."""
    przed = tekst.count(FFFD)
    wiersze, usun_w = [], 0
    for w in tekst.split("\n"):
        if FFFD not in w:
            wiersze.append(w)
            continue
        nowy = BLOK.sub(" ", w)
        nowy = POZA_SLOWEM.sub(" ", nowy)
        if nowy.strip() == "" and w.strip(FFFD + " \t") == "":
            usun_w += 1          # wiersz był wyłącznie szumem — znika
            continue
        wiersze.append(nowy.rstrip())
    nowy_tekst = "\n".join(wiersze)
    return nowy_tekst, przed - nowy_tekst.count(FFFD), usun_w


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    pliki = subprocess.run([RG, "-l", FFFD, str(AKTY)], capture_output=True, text=True, check=False).stdout.split()
    liczby, wykaz, zmienione = Counter(), [], []
    for s in sorted(pliki):
        sciezka = Path(s)
        tekst = sciezka.read_text(encoding="utf-8")
        nonsp = sum(1 for c in tekst if not c.isspace())
        udzial = tekst.count(FFFD) / nonsp if nonsp else 0.0
        rel = sciezka.relative_to(KORZEN)
        if udzial > 0.4:
            liczby["przeważnie grafika — bez zmian"] += 1
            wykaz.append(f"{rel}\t{tekst.count(FFFD)}\t0\t0\tprzeważnie grafika (OCR obrazów)")
            continue
        nowy, usun_z, usun_w = czysc(tekst)
        wykaz.append(f"{rel}\t{tekst.count(FFFD)}\t{usun_z}\t{usun_w}\t")
        if nowy == tekst:
            liczby["bez zmian"] += 1
            continue
        liczby["plików"] += 1
        liczby["usuniętych znaków FFFD"] += usun_z
        liczby["usuniętych wierszy"] += usun_w
        liczby["pozostałych FFFD (w słowach)"] += nowy.count(FFFD)
        if w.wykonaj:
            cel = KWARANTANNA / sciezka.relative_to(AKTY)
            cel.parent.mkdir(parents=True, exist_ok=True)
            if not cel.exists():
                os.rename(sciezka, cel)
            sciezka.write_text(nowy, encoding="utf-8")
            zmienione.append(str(rel))
    print(dict(liczby))
    if w.wykonaj:
        WYKAZ.write_text("plik\tfffd_przed\tusuniete\tusuniete_wierszy\tuwagi\n" + "".join(f"{x}\n" for x in wykaz),
                         encoding="utf-8")
        ZMIENIONE.write_text("".join(f"{x}\n" for x in zmienione), encoding="utf-8")
        print(f"zapisano: {len(zmienione)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
