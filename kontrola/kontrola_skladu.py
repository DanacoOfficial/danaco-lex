#!/usr/bin/env python3
"""Kontrola składu tekstowego aktów prawnych — nazwy, układ, konwencja pozycji.

Dotyczy wyłącznie gałęzi `akty`. Umowy wspólnej dla całej biblioteki (metryczka,
znacznik treści, brak dowiązań, próg długości) pilnuje `kontrola/umowa_biblioteki.py`.

Sprawdza reguły, na których stoi repozytorium: jeden akt w jednym wydaniu to
jeden plik w jednym miejscu, nazwany oznaczeniem publikacyjnym wydawcy, bez
dowiązań, bez plików obcych i bez pustych treści.

Kod wyjścia 1, gdy cokolwiek narusza regułę — nadaje się do biegu kontrolnego.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("nazwy", KORZEN / "baza" / "nazwy_galezi.py")
nazwy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nazwy)
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
SKLAD = KORZEN / "zrodla_biblioteka" / "akty"
PROG_ZNAKOW = 200

WZORY = {
    "DzU": re.compile(r"^DzU_\d{4}_\d+\.txt$"),
    "MP": re.compile(r"^MP_\d{4}_\d+\.txt$"),
    # Do 2011 r. dzienniki wojewódzkie ogłaszano zeszytami, więc oznaczenie
    # pozycji ma postać <zeszyt>-<pozycja>; od 2012 sama pozycja.
    "DzUrzWoj": re.compile(r"^DzUrzWoj-[a-z-]+_\d{4}_\d+(-\d+)?\.txt$"),
    # Prawo UE: w miejscu pozycji sygnatura CELEX wydawcy (DzUrzUE_2016_32016R0679.txt,
    # jeden schemat nazw od 19.09.2026). Ukośnik, którego nie przyjmuje system plików
    # (11957E/TXT), zapisujemy podkreśleniem. Sygnatura CELEX: sektory 1-9 zaczynaja sie
    # cyfra (32020R0852), sektory 4 i E — konwencje miedzy panstwami czlonkowskimi
    # oraz akty EOG — litera (E2020G0917(03)).
    "DzUrzUE": re.compile(r"^DzUrzUE_\d{4}_[0-9A-Z][0-9]{4}[A-Z][A-Z0-9_()-]*\.txt$"),
    # Dzienniki resortowe: katalog publikatora jak w DzUrzWoj, w nazwie pliku
    # skrót urzędowy publikatora (DzUrzMin-mz_2024_1.txt).
    "DzUrzMin": re.compile(r"^DzUrzMin-[a-z0-9-]+_\d{4}_\d+\.txt$"),
    "DzUrzCentr": re.compile(r"^DzUrzCentr-[a-z0-9-]+_\d{4}_\d+\.txt$"),
    # Akty samorządów zawodowych. Publikatora nie ma — te samorządy nie wydają
    # dziennika urzędowego, więc gałąź nosi skrót zbioru, a samorząd jest
    # podkatalogiem, wzorem DzUrzWoj/<wojewodztwo>. W nazwie pliku samorząd
    # i organ, który akt podjął: SamorzadZaw-nra-kza_2025_44.txt to uchwała
    # nr 44 Krajowego Zjazdu Adwokatury z 2025 r.
    "SamorzadZaw": re.compile(r"^SamorzadZaw-[a-z0-9-]+_\d{4}_\d+[a-z]?\.txt$"),
}
# Zero wiodące to nasze dopełnienie numeru — poza siedmiocyfrowym oznaczeniem ELI wydawcy (numer dziennika i pozycja,
# gdy pozycja w roczniku nie jest jednoznaczna: MP/1946/0480091, MP/2000/0230469).
ZERO_WIODACE = re.compile(r"_\d{4}_0\d{1,5}(?=[.-])")
# Pliki krótsze niż próg, dla których materiał wydawcy sprawdzono ponownie
# (`pozyskiwanie/akty-lokalne/dociag_krotkie_woj.py`) i okazał się dokładnie tak
# krótki: strony-przekładki dziennika, metryki załączników, tabele bez warstwy
# tekstowej, których OCR nie czyta. Krótkość jest tu własnością dokumentu
# wydawcy, nie wadą składu — wykaz trzyma je poza naruszeniami.
# Wykaz leży w ewidencji składu (19.09.2026: wykazy poza zrodla/ i poza kodem): ścieżki względem zrodla_biblioteka/akty.
WYKAZ_KROTKICH = miejsca.roboczy("KROTKIE-POTWIERDZONE-U-WYDAWCY.txt")
POTWIERDZONE_KROTKIE = {
    w.split("\t")[0].strip() for w in WYKAZ_KROTKICH.read_text(encoding="utf-8").splitlines()
    if w.strip() and not w.startswith("#")
} if WYKAZ_KROTKICH.exists() else set()

TOWARZYSZACE = {"README.md", "CZYTAJ-TO.md", "POCHODZENIE.tsv", "POCHODZENIE-v2.tsv",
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
        # Katalog gałęzi nosi pełną nazwę publikatora, a wzór nazwy pliku stoi pod skrótem.
        galaz = nazwy.skrot(wzgledna.parts[0])
        wzor = WZORY.get(galaz)
        if wzor is None:
            wady.append(f"galaz spoza konwencji: {wzgledna}")
        elif not wzor.match(sciezka.name):
            wady.append(f"nazwa niezgodna z konwencja {galaz}: {wzgledna}")
        elif galaz != "DzUrzUE" and ZERO_WIODACE.search(sciezka.name):
            # Jeden schemat nazw od 19.09.2026: numer pozycji bez zer wiodących.
            wady.append(f"pozycja z zerem wiodacym: {wzgledna}")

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
        wykaz = miejsca.roboczy("naruszenia-skladu.txt")
        wykaz.write_text("\n".join(wady), encoding="utf-8")
        print(f"\nPełny wykaz: {wykaz}")
        return 1

    print("\nCzysto — reguły składu zachowane.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
