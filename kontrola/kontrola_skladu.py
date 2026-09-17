#!/usr/bin/env python3
"""Kontrola składu tekstowego aktów prawnych.

Sprawdza reguły, na których stoi repozytorium: jeden akt w jednym wydaniu to
jeden plik w jednym miejscu, nazwany oznaczeniem publikacyjnym wydawcy, bez
dowiązań, bez plików obcych i bez pustych treści.

Kod wyjścia 1, gdy cokolwiek narusza regułę — nadaje się do biegu kontrolnego.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
PROG_ZNAKOW = 200

WZORY = {
    "DzU": re.compile(r"^DzU_\d{4}_\d+\.txt$"),
    "MP": re.compile(r"^MP_\d{4}_\d+\.txt$"),
    # Do 2011 r. dzienniki wojewódzkie ogłaszano zeszytami, więc oznaczenie
    # pozycji ma postać <zeszyt>-<pozycja>; od 2012 sama pozycja.
    "DzUrzWoj": re.compile(r"^DzUrzWoj-[a-z-]+_\d{4}_\d+(-\d+)?\.txt$"),
    # Prawo UE: nazwa to sygnatura CELEX wydawcy. Ukośnik, którego nie przyjmuje
    # system plików (11957E/TXT), zapisujemy podkreśleniem: 11957E_TXT.txt.
    # Sygnatura CELEX: sektory 1-9 zaczynaja sie cyfra (32020R0852), sektory 4 i E
    # — konwencje miedzy panstwami czlonkowskimi oraz akty EOG — litera (E2020G0917(03)).
    "DzUrzUE": re.compile(r"^[0-9A-Z][0-9]{4}[A-Z][A-Z0-9_()-]*\.txt$"),
    # Dzienniki resortowe: katalog publikatora jak w DzUrzWoj, w nazwie pliku
    # skrót urzędowy publikatora (DzUrzMin-mz_2024_00001.txt).
    "DzUrzMin": re.compile(r"^DzUrzMin-[a-z0-9-]+_\d{4}_\d+\.txt$"),
    "DzUrzCentr": re.compile(r"^DzUrzCentr-[a-z0-9-]+_\d{4}_\d+\.txt$"),
    # Akty samorządów zawodowych. Publikatora nie ma — te samorządy nie wydają
    # dziennika urzędowego, więc gałąź nosi skrót zbioru, a samorząd jest
    # podkatalogiem, wzorem DzUrzWoj/<wojewodztwo>. W nazwie pliku samorząd
    # i organ, który akt podjął: SamorzadZaw-nra-kza_2025_44.txt to uchwała
    # nr 44 Krajowego Zjazdu Adwokatury z 2025 r.
    "SamorzadZaw": re.compile(r"^SamorzadZaw-[a-z0-9-]+_\d{4}_\d+[a-z]?\.txt$"),
}
# Pliki krótsze niż próg, dla których materiał wydawcy sprawdzono ponownie
# (`pozyskiwanie/akty-lokalne/dociag_krotkie_woj.py`) i okazał się dokładnie tak
# krótki: strony-przekładki dziennika, metryki załączników, tabele bez warstwy
# tekstowej, których OCR nie czyta. Krótkość jest tu własnością dokumentu
# wydawcy, nie wadą składu — wykaz trzyma je poza naruszeniami.
POTWIERDZONE_KROTKIE = {
    w.strip() for w in
    (Path(__file__).resolve().parents[1] / "kontrola"
     / "krotkie-potwierdzone-u-wydawcy.txt").read_text(encoding="utf-8").split()
} if (Path(__file__).resolve().parents[1] / "kontrola"
      / "krotkie-potwierdzone-u-wydawcy.txt").exists() else set()

TOWARZYSZACE = {"CZYTAJ-TO.md", "POCHODZENIE.tsv", "POCHODZENIE-v2.tsv",
                "KWARANTANNA.tsv", "CZYSZCZENIE.tsv"}


def main() -> int:
    wady: list[str] = []
    plikow = 0

    for sciezka in SKLAD.rglob("*"):
        if sciezka.is_dir():
            continue
        wzgledna = sciezka.relative_to(SKLAD)
        if sciezka.name in TOWARZYSZACE or wzgledna.parts[0] in TOWARZYSZACE:
            continue
        if sciezka.is_symlink():
            wady.append(f"dowiazanie symboliczne: {wzgledna}")
            continue
        if sciezka.suffix != ".txt":
            # Plik tymczasowy biegu, który właśnie pisze — nie jest wadą składu.
            if ".tmp" in sciezka.name or sciezka.name.endswith(".part"):
                continue
            wady.append(f"plik obcy w skladzie: {wzgledna}")
            continue
        plikow += 1
        if sciezka.stat().st_nlink > 1:
            wady.append(f"dowiazanie twarde: {wzgledna}")
        if sciezka.stat().st_size < PROG_ZNAKOW and str(wzgledna) not in POTWIERDZONE_KROTKIE:
            wady.append(f"tresc ponizej {PROG_ZNAKOW} B: {wzgledna}")
        galaz = wzgledna.parts[0]
        wzor = WZORY.get(galaz)
        if wzor and not wzor.match(sciezka.name):
            wady.append(f"nazwa niezgodna z konwencja {galaz}: {wzgledna}")

    print(f"Skład: {plikow} plików w {SKLAD}")
    for galaz in sorted(k.name for k in SKLAD.iterdir() if k.is_dir()):
        ile = sum(1 for _ in (SKLAD / galaz).rglob("*.txt"))
        print(f"  {galaz}: {ile}")

    if wady:
        from collections import Counter

        rodzaje = Counter(w.split(":", 1)[0] for w in wady)
        print(f"\nNARUSZENIA: {len(wady)}")
        for rodzaj, ile in rodzaje.most_common():
            print(f"  {ile:>7}  {rodzaj}")
        print("\nPrzykłady:")
        for w in wady[:10]:
            print(f"  {w}")
        wykaz = KORZEN / "kontrola" / "naruszenia-skladu.txt"
        wykaz.write_text("\n".join(wady), encoding="utf-8")
        print(f"\nPełny wykaz: {wykaz}")
        return 1

    print("\nCzysto — reguły składu zachowane.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
