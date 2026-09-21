#!/usr/bin/env python3
"""Czy każdy plik biblioteki trzyma umowę: metryczka, treść, jeden dokument w jednym pliku.

`kontrola/kontrola_skladu.py` pilnuje nazw i układu gałęzi `akty`. Ta kontrola sprawdza
to, co dotyczy **każdego** pliku biblioteki, w siedmiu gałęziach:

  * rozszerzenie `.txt`, bez dowiązań (biblioteka nie niesie kopii ani skrótów),
  * pierwszy wiersz to metryczka (`Klucz: wartość`) — plik mówi, czym jest, zanim się go
    przeczyta,
  * jest wiersz `Treść:` albo `Teza:` — wiadomo, gdzie kończy się metryka, a zaczyna
    dokument; pliki tezowe bez treści niosą `Teza:` i jawne zdanie o braku treści,
    a gałąź `pismiennictwo` jest z tego wymogu wyjęta: niesie zbiory o własnej postaci
    (teksty otwarte wyjęte z PDF-ów, zrzuty autotez, biuletyny) i umowa mówi o niej
    „wedle zbioru", nie „wedle metryczki",
  * plik nie jest pusty (próg 200 B),
  * nazwa pliku trzyma wzór gałęzi: dla orzeczeń i interpretacji
    `<sygnatura>_<data>[_<DanacoLex>].txt` albo `bez-sygnatury_<data>_<odcisk>.txt`
    (nazwy aktów sprawdza `kontrola/kontrola_skladu.py`, co do publikatora).

Pomiar, nie naprawa: wypisuje liczby i wykaz do katalogu biegów (`baza/miejsca.py`).
Kod wyjścia 1, gdy którakolwiek wada jest niezerowa.

    python-lex kontrola/umowa_biblioteki.py
    python-lex kontrola/umowa_biblioteki.py --galaz orzeczenia --galaz pismiennictwo
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
# Gałęzie, w których każdy plik jest dokumentem prawnym z metryczką. `pismiennictwo`
# celowo poza: tam stoją zbiory o własnej postaci (patrz opis biblioteki).
GALEZIE_Z_METRYCZKA = ("akty", "orzeczenia", "interpretacje-podatkowe", "komentarze",
                       "linie-orzecznicze", "wzory-pism")
WYKAZ = miejsca.roboczy("biblioteka") / "UMOWA-BIBLIOTEKI.tsv"
PROG_ZNAKOW = 200

W_METRYCZKA = re.compile(r"^[A-ZĄĆĘŁŃÓŚŹŻ][^:\n]{1,40}:")
# Nazwa pliku orzeczenia i interpretacji: sygnatura (ukośniki jako podkreślenia),
# data i — gdy baza zna pozycję — numer DanacoLex. Pozycja bez sygnatury ma odcisk treści.
# Data bywa nieznana — wtedy w jej miejscu stoi „bez-daty"; to postać dopuszczona,
# bo mówi prawdę zamiast zmyślać dzień.
W_NAZWA_SYGNATURY = re.compile(
    # Po dacie może stać numer DanacoLex albo odcisk treści: ośmioznakowy (zbieg nazw)
    # albo szesnastoznakowy (zbieg rozstrzygnięty odciskiem z całej treści).
    r"^(?:[0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż_.()-]+_(?:\d{4}-\d{2}-\d{2}|bez-daty)"
    # `odc-` przed odciskiem, gdy odcisk złożyłby się z samych cyfr — inaczej nazwa
    # udawałaby numer DanacoLex (naprawa 140).
    r"(?:_(?:odc-)?[0-9a-f]{8}(?:-[0-9a-f]{8})?|_(?:odc-)?[0-9a-f]{16}"
    r"|_eureka-\d+_\d+|_\d+)?"
    # Pozycja bez sygnatury: odcisk treści albo identyfikator zbioru źródłowego
    # (`eureka-<id>`), gdy tylko po nim można ją odnaleźć u wydawcy.
    # Dwa odciski po dywizie znaczą, że zbieg nazw rozstrzygnięto dwa razy.
    r"|bez-sygnatury_(?:\d{4}-\d{2}-\d{2}|bez-daty)"
    r"_(?:[0-9a-f]{8}(?:-[0-9a-f]{8})?|eureka-\d+)(?:_\d+)?)\.txt$")
GALEZIE_Z_SYGNATURA = ("orzeczenia", "interpretacje-podatkowe")
W_TRESC = re.compile(r"^(Treść|Teza|Autoteza):", re.MULTILINE)


def zbadaj(katalog: str) -> tuple[Counter, list[str]]:
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    for nazwa in sorted(os.listdir(katalog)):
        sciezka = Path(katalog) / nazwa
        if sciezka.is_dir():
            continue
        wzgledna = sciezka.relative_to(BIBLIOTEKA)
        liczby["plikow"] += 1
        if sciezka.is_symlink():
            liczby["dowiazanie"] += 1
            wiersze.append(f"{wzgledna}\tdowiazanie")
            continue
        if sciezka.suffix != ".txt":
            liczby["plik-obcy"] += 1
            wiersze.append(f"{wzgledna}\tplik-obcy")
            continue
        stat = sciezka.stat()
        if stat.st_nlink > 1:
            liczby["dowiazanie-twarde"] += 1
            wiersze.append(f"{wzgledna}\tdowiazanie-twarde")
        if stat.st_size < PROG_ZNAKOW:
            liczby["za-krotki"] += 1
            wiersze.append(f"{wzgledna}\tza-krotki")
        if wzgledna.parts[0] not in GALEZIE_Z_METRYCZKA:
            continue
        with sciezka.open(encoding="utf-8", errors="replace") as plik:
            poczatek = plik.read(4096)
        if not W_METRYCZKA.match(poczatek):
            liczby["bez-metryczki"] += 1
            wiersze.append(f"{wzgledna}\tbez-metryczki")
        if not W_TRESC.search(poczatek):
            liczby["bez-znacznika-tresci"] += 1
            wiersze.append(f"{wzgledna}\tbez-znacznika-tresci")
        if wzgledna.parts[0] in GALEZIE_Z_SYGNATURA and not W_NAZWA_SYGNATURY.match(nazwa):
            liczby["nazwa-poza-wzorem"] += 1
            wiersze.append(f"{wzgledna}\tnazwa-poza-wzorem")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--galaz", action="append", help="gałąź biblioteki (domyślnie wszystkie)")
    a.add_argument("--procesy", type=int, default=6)
    a.add_argument("--wykaz", type=Path, default=WYKAZ)
    arg = a.parse_args()

    galezie = arg.galaz or sorted(p.name for p in BIBLIOTEKA.iterdir() if p.is_dir())
    katalogi = [k for galaz in galezie for k, _p, nazwy in os.walk(BIBLIOTEKA / galaz) if nazwy]
    print(f"katalogów: {len(katalogi)}", flush=True)

    suma: Counter[str] = Counter()
    arg.wykaz.parent.mkdir(parents=True, exist_ok=True)
    with arg.wykaz.open("w", encoding="utf-8") as out:
        out.write("plik\twada\n")
        with ProcessPoolExecutor(max_workers=arg.procesy) as pula:
            for i, (liczby, wiersze) in enumerate(pula.map(zbadaj, katalogi, chunksize=8), 1):
                suma.update(liczby)
                out.writelines(w + "\n" for w in wiersze)
                if i % 2000 == 0:
                    wad = sum(v for k, v in suma.items() if k != "plikow")
                    print(f"  {i}/{len(katalogi)}; plików {suma['plikow']}, wad {wad}", flush=True)

    for klucz in sorted(suma):
        print(f"{klucz:24} {suma[klucz]}")
    print(f"wykaz: {arg.wykaz}")
    return 1 if any(v for k, v in suma.items() if k != "plikow") else 0


if __name__ == "__main__":
    raise SystemExit(main())
