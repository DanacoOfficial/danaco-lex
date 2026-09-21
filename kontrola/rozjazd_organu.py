#!/usr/bin/env python3
"""Orzeczenie stoi w gałęzi jednej instancji, a jego metryczka nazywa inną.

Pomiar, nie naprawa. Rozjazd wzięliśmy pod lupę 21.09.2026 i wyszło, że w takich parach
myli się **metryczka**, nie katalog: „III Ca 1713/19" to sygnatura Sądu Okręgowego,
a w metryczce stoi „Trybunał Konstytucyjny", bo kolumna `organ` w bazie zastanej jest
dla tych wierszy błędna. Dlatego plików nie przenosimy — przenoszenie pogorszyłoby stan.

Liczba z tej kontroli jest wartością wejściową do budowy bazy od nowa: instancję
rozstrzyga wtedy kod repertorium z sygnatury (`baza/segmentacja/kody-repertorium-galezie.json`),
a nie kolumna `organ`.

Wynik: wykaz par (plik, instancja z katalogu, instancja z metryczki) w katalogu biegów
(`baza/miejsca.py`). Kod wyjścia 1, gdy rozjazd jest niezerowy.

    python-lex kontrola/rozjazd_organu.py
    python-lex kontrola/rozjazd_organu.py --galaz sady-okregowe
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

ORZECZENIA = KORZEN / "zrodla_biblioteka" / "orzeczenia"
WYKAZ = miejsca.roboczy("orzeczenia") / "ROZJAZD-ORGANU.tsv"

# Kolejność ma znaczenie: „Naczelny Sąd Administracyjny" zawiera „Sąd Administracyjny".
SADY = (
    ("Naczelny Sąd Administracyjny", "naczelny-sad-administracyjny"),
    ("Wojewódzki Sąd Administracyjny", "wojewodzkie-sady-administracyjne"),
    ("Sąd Najwyższy", "sad-najwyzszy"),
    ("Sąd Apelacyjny", "sady-apelacyjne"),
    ("Sąd Okręgowy", "sady-okregowe"),
    ("Sąd Rejonowy", "sady-rejonowe"),
    ("Trybunał Konstytucyjny", "trybunal-konstytucyjny"),
    ("Trybunał Sprawiedliwości", "trybunal-sprawiedliwosci-ue"),
    ("Europejski Trybunał Praw Człowieka", "europejski-trybunal-praw-czlowieka"),
    ("Krajowa Izba Odwoławcza", "krajowa-izba-odwolawcza"),
)
W_SAD = re.compile(r"^Sąd:\s*(.*)$", re.MULTILINE)
OGOLNE = {"sąd powszechny", "sąd", "nieustalony", ""}


def zbadaj(katalog: str) -> tuple[Counter, list[str]]:
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    biezaca = Path(katalog).relative_to(ORZECZENIA).parts[0]
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".txt"):
            continue
        sciezka = os.path.join(katalog, nazwa)
        with open(sciezka, encoding="utf-8", errors="replace") as plik:
            naglowek = plik.read(2000)
        m = W_SAD.search(naglowek)
        if not m or m.group(1).strip().lower() in OGOLNE:
            liczby["bez-nazwy-sadu"] += 1
            continue
        sad = m.group(1).strip()
        for wzor, galaz in SADY:
            if wzor in sad:
                if galaz == biezaca:
                    liczby["zgodne"] += 1
                else:
                    liczby["rozjazd"] += 1
                    wiersze.append(f"{sciezka}\t{biezaca}\t{galaz}\t{sad}")
                break
        else:
            liczby["organ-poza-wykazem-sadow"] += 1
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--galaz", action="append", help="gałąź instancji (domyślnie wszystkie)")
    a.add_argument("--procesy", type=int, default=6)
    a.add_argument("--wykaz", type=Path, default=WYKAZ)
    arg = a.parse_args()

    galezie = arg.galaz or sorted(p.name for p in ORZECZENIA.iterdir() if p.is_dir())
    katalogi = [k for galaz in galezie for k, _p, nazwy in os.walk(ORZECZENIA / galaz)
                if any(n.endswith(".txt") for n in nazwy)]
    print(f"katalogów: {len(katalogi)}", flush=True)

    suma: Counter[str] = Counter()
    arg.wykaz.parent.mkdir(parents=True, exist_ok=True)
    with arg.wykaz.open("w", encoding="utf-8") as out:
        out.write("plik\tgalaz_katalogu\tgalaz_z_metryczki\tsad_z_metryczki\n")
        with ProcessPoolExecutor(max_workers=arg.procesy) as pula:
            for i, (liczby, wiersze) in enumerate(pula.map(zbadaj, katalogi, chunksize=4), 1):
                suma.update(liczby)
                out.writelines(w + "\n" for w in wiersze)
                if i % 500 == 0:
                    print(f"  {i}/{len(katalogi)}; rozjazdów {suma['rozjazd']}", flush=True)

    for klucz in sorted(suma):
        print(f"{klucz:26} {suma[klucz]}")
    print(f"wykaz: {arg.wykaz}")
    return 1 if suma["rozjazd"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
