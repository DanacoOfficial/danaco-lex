#!/usr/bin/env python3
"""Pismo organu podatkowego wychodzi z gałęzi orzeczeń; rozjazd organów — zmierzony.

Dwie rzeczy w jednym biegu, bo obie czyta się z tej samej metryczki:

1. **Przenosi** pisma organów podatkowych, których naprawa 132 nie znała (Szef KAS,
   Dyrektor Izby Administracji Skarbowej). Przeniesienie wymaga potwierdzenia w treści
   („INTERPRETACJA INDYWIDUALNA", „WIĄŻĄCA INFORMACJA…"), nie samej nazwy organu.

2. **Mierzy rozjazd organu**: plik stoi w gałęzi jednej instancji, a wiersz `Sąd:`
   nazywa inną. Takich plików jest ~21 tys. i **nie są przenoszone**: próba z 21.09.2026
   pokazała, że myli się tam metryczka, nie katalog — „III Ca 1713/19" (sygnatura Sądu
   Okręgowego) ma w metryczce „Trybunał Konstytucyjny", bo kolumna `organ` w bazie
   zastanej jest dla tych wierszy błędna. Przeniesienie pogorszyłoby stan. Rozjazd idzie
   do wykazu jako wada do rozstrzygnięcia przy budowie bazy od nowa — wtedy instancję
   rozstrzyga sygnatura z kodem repertorium, nie kolumna `organ`.

    python-lex baza/naprawy/134_instancja_wedle_metryczki.py --na-sucho
    python-lex baza/naprawy/134_instancja_wedle_metryczki.py --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
ORZECZENIA = BIBLIOTEKA / "orzeczenia"
INTERPRETACJE = BIBLIOTEKA / "interpretacje-podatkowe"
REJESTR = miejsca.roboczy("orzeczenia") / "INSTANCJA-WEDLE-METRYCZKI-20260921.tsv"

# Kolejność ma znaczenie: „Naczelny Sąd Administracyjny" zawiera „Sąd Administracyjny",
# a „Sąd Apelacyjny w Warszawie" nie jest Sądem Najwyższym.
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
# Organ podatkowy: pismo nie jest orzeczeniem sądu (naprawa 132 wzięła resztę).
W_ORGAN_PODATKOWY = re.compile(
    r"(Szef\s+Krajowej\s+Administracji\s+Skarbowej|Dyrektor\s+Izby\s+Administracji\s+Skarbowej"
    r"|Dyrektor\s+Krajowej\s+Informacji\s+Skarbowej|Dyrektor\s+Izby\s+(Skarbowej|Celnej)"
    r"|Minister(?:stwo)?\s+Finansów|Naczelnik\s+Urzędu)", re.IGNORECASE)
W_SAD = re.compile(r"^Sąd:\s*(.*)$", re.MULTILINE)
# Treść potwierdza, że to pismo organu, a nie wyrok sądu w sprawie interpretacji.
W_TRESC_PISMA = re.compile(
    r"(INTERPRETACJA\s+INDYWIDUALNA|WIĄŻĄCA\s+INFORMACJA|Na\s+podstawie\s+art\.\s*14b"
    r"|zmian[ay]\s+interpretacji\s+indywidualnej)", re.IGNORECASE)
W_DATA = re.compile(r"^Data:\s*(\d{4})-\d{2}-\d{2}", re.MULTILINE)


def instancja_pliku(naglowek: str) -> tuple[str, str] | None:
    """(gałąź docelowa, powód) z metryczki albo None, gdy nie ma czego rozstrzygać.

    Powód `organ-podatkowy` znaczy „przenieś"; `rozjazd-organu` znaczy „zapisz w wykazie,
    nie ruszaj" — wtedy gałąź docelowa jest tą, którą *nazywa metryczka*, a nie tą,
    do której plik ma iść.
    """
    m = W_SAD.search(naglowek)
    if not m:
        return None
    sad = m.group(1).strip()
    if not sad or sad.lower() in {"sąd powszechny", "sąd", "nieustalony"}:
        return None
    if W_ORGAN_PODATKOWY.search(sad):
        if not W_TRESC_PISMA.search(naglowek):
            return ("interpretacje-podatkowe", "organ-bez-potwierdzenia-w-tresci")
        return ("interpretacje-podatkowe", "organ-podatkowy")
    for wzor, galaz in SADY:
        if wzor in sad:
            return (galaz, "rozjazd-organu")
    return None


def przetworz(zadanie: tuple[str, bool]) -> tuple[Counter, list[str]]:
    katalog, wykonaj = zadanie
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    czesci = Path(katalog).relative_to(ORZECZENIA).parts
    biezaca = czesci[0]
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".txt"):
            continue
        zrodlo = Path(katalog) / nazwa
        with zrodlo.open(encoding="utf-8", errors="replace") as plik:
            naglowek = plik.read(3000)
        wynik = instancja_pliku(naglowek)
        if wynik is None:
            liczby["bez-rozstrzygniecia"] += 1
            continue
        galaz, powod = wynik
        if galaz == biezaca:
            liczby["na-swoim-miejscu"] += 1
            continue
        if powod != "organ-podatkowy":
            # Rozjazd organu i organ bez potwierdzenia w treści tylko się zapisuje.
            liczby[powod] += 1
            wiersze.append(f"{zrodlo}\t{galaz}\t{powod}")
            continue
        rok_m = W_DATA.search(naglowek)
        rok = rok_m.group(1) if rok_m else (czesci[1] if len(czesci) > 1 else "rok-nieustalony")
        cel_kat = (INTERPRETACJE / rok) if galaz == "interpretacje-podatkowe" else (
            ORZECZENIA / galaz / rok)
        cel = cel_kat / nazwa
        if wykonaj:
            cel_kat.mkdir(parents=True, exist_ok=True)
            if cel.exists():
                tresc = zrodlo.read_bytes()
                if cel.read_bytes() == tresc:
                    os.remove(zrodlo)
                    liczby["powtorzenie"] += 1
                    wiersze.append(f"{zrodlo}\t{cel}\tpowtorzenie")
                    continue
                odcisk = hashlib.blake2b(tresc[:2000], digest_size=4).hexdigest()
                cel = cel_kat / f"{nazwa[:-4]}_{odcisk}.txt"
            os.replace(zrodlo, cel)
        liczby[f"przeniesiony-{powod}"] += 1
        wiersze.append(f"{zrodlo}\t{cel}\t{powod}")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--galaz", action="append", help="gałąź instancji (domyślnie wszystkie)")
    a.add_argument("--procesy", type=int, default=6)
    arg = a.parse_args()

    galezie = arg.galaz or sorted(p.name for p in ORZECZENIA.iterdir() if p.is_dir())
    katalogi = [(k, arg.wykonaj) for galaz in galezie
                for k, _p, nazwy in os.walk(ORZECZENIA / galaz)
                if any(n.endswith(".txt") for n in nazwy)]
    print(f"katalogów: {len(katalogi)}", flush=True)

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rejestr:
        rejestr.write("plik_zrodlowy\tplik_docelowy\tpowod\n")
        with ProcessPoolExecutor(max_workers=arg.procesy) as pula:
            for i, (czesc, wiersze) in enumerate(pula.map(przetworz, katalogi, chunksize=4), 1):
                liczby.update(czesc)
                rejestr.writelines(w + "\n" for w in wiersze)
                if i % 500 == 0 or i == len(katalogi):
                    przeniesione = sum(v for k, v in liczby.items() if k.startswith("przeniesiony"))
                    print(f"  {i}/{len(katalogi)}; do przeniesienia {przeniesione}", flush=True)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:28} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
