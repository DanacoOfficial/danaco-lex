#!/usr/bin/env python3
"""Czy treść pliku da się przeczytać — udział wyrazów słownikowych, plik po pliku.

Tekst ze złego rozpoznania skanu („MonHor Polski NT 100 … Jozeta, 3J. :Rozmarynowicz”)
przechodzi kontrole postaci i tożsamości, a czytać się go nie da. Miarą jest udział
wyrazów (co najmniej trzy litery), które występują w słowniku zebranym z samej biblioteki:
z roczników Dziennika Ustaw 2010–2025 i orzeczeń Sądu Najwyższego 2015–2025 (tekst
urzędowy, bez skanów). Słownik budowany przy pierwszym biegu, zapisywany w katalogu biegów.

Progi: poniżej 60 % — tekst nieczytelny, 60–80 % — tekst z wyraźnymi usterkami. Liczy się
pierwsze 20 000 znaków treści. Gałąź `pismiennictwo` i pliki bez treści pominięte.

    python-lex kontrola/slownikowosc_tresci.py
    python-lex kontrola/slownikowosc_tresci.py --galaz akty
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALEZIE = ("akty", "orzeczenia", "interpretacje-podatkowe", "komentarze", "linie-orzecznicze",
           "wzory-pism")
WYNIKI = miejsca.katalog_roboczy("slownikowosc")
SLOWNIK = WYNIKI / "SLOWNIK.txt"
W_WYRAZ = re.compile(r"[a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ]{3,}")
GLOWA = 20_000
PROGI = ((0.6, "ponizej-60%"), (0.8, "60-80%"))

_slownik: frozenset[str] = frozenset()


def tresc(sciezka: str) -> str:
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        tekst = f.read()
    poz = tekst.find("\nTreść:")
    return tekst[poz + 7:poz + 7 + GLOWA] if poz >= 0 else tekst[:GLOWA]


def zlicz_katalog(katalog: str) -> Counter:
    licz: Counter = Counter()
    for wpis in os.scandir(katalog):
        if wpis.name.endswith(".txt"):
            licz.update({w.lower() for w in W_WYRAZ.findall(tresc(wpis.path))})
    return licz


def zbuduj_slownik(procesy: int) -> None:
    katalogi = [str(BIBLIOTEKA / "akty" / "dziennik-ustaw" / str(r)) for r in range(2010, 2026)]
    katalogi += [str(BIBLIOTEKA / "orzeczenia" / "sad-najwyzszy" / str(r)) for r in range(2015, 2026)]
    razem: Counter = Counter()
    with ProcessPoolExecutor(procesy) as pula:
        for licz in pula.map(zlicz_katalog, [k for k in katalogi if os.path.isdir(k)]):
            razem.update(licz)
    # Wyraz, który stoi w co najmniej trzech dokumentach, nie jest usterką rozpoznania.
    SLOWNIK.write_text("\n".join(sorted(w for w, n in razem.items() if n >= 3)), encoding="utf-8")


def _zaladuj() -> None:
    global _slownik
    _slownik = frozenset(SLOWNIK.read_text(encoding="utf-8").split("\n"))


def zbadaj_katalog(katalog: str) -> tuple[dict, list[str]]:
    liczby: dict[str, Counter] = defaultdict(Counter)
    wiersze = []
    for wpis in os.scandir(katalog):
        if not wpis.name.endswith(".txt"):
            continue
        czesci = os.path.relpath(wpis.path, BIBLIOTEKA).split(os.sep)
        kat = f"{czesci[0]}/{czesci[1]}" if czesci[0] in ("akty", "orzeczenia") else czesci[0]
        t = tresc(wpis.path)
        if t.lstrip().startswith("Treści nie ma u źródła"):
            continue
        wyrazy = [w.lower() for w in W_WYRAZ.findall(t)]
        if len(wyrazy) < 30:
            liczby[kat]["za-malo-wyrazow"] += 1
            continue
        udzial = sum(1 for w in wyrazy if w in _slownik) / len(wyrazy)
        liczby[kat]["zbadanych"] += 1
        for prog, nazwa in PROGI:
            if udzial < prog:
                liczby[kat][nazwa] += 1
                wiersze.append(f"{'/'.join(czesci)}\t{nazwa}\t{udzial:.2f}")
                break
    return {k: dict(v) for k, v in liczby.items()}, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--galaz", action="append", choices=GALEZIE)
    a.add_argument("--procesy", type=int, default=16)
    arg = a.parse_args()
    if not SLOWNIK.exists():
        zbuduj_slownik(arg.procesy)
    galezie = tuple(arg.galaz or GALEZIE)
    katalogi = [k for g in galezie for k, _, pliki in os.walk(BIBLIOTEKA / g) if pliki]
    razem: dict[str, Counter] = defaultdict(Counter)
    przyrostek = "" if not arg.galaz else "-" + "-".join(galezie)
    with open(WYNIKI / f"WYKAZ{przyrostek}.tsv", "w", encoding="utf-8") as fw, \
            ProcessPoolExecutor(arg.procesy, initializer=_zaladuj) as pula:
        for z in as_completed([pula.submit(zbadaj_katalog, k) for k in katalogi]):
            liczby, wiersze = z.result()
            for kat, c in liczby.items():
                razem[kat].update(c)
            if wiersze:
                fw.write("\n".join(wiersze) + "\n")
    wynik = {k: dict(c) for k, c in sorted(razem.items())}
    (WYNIKI / f"PODSUMOWANIE{przyrostek}.json").write_text(
        json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    for kat, c in wynik.items():
        print(f"{kat}: zbadanych {c.get('zbadanych', 0)}, poniżej 60 % {c.get('ponizej-60%', 0)}, "
              f"60–80 % {c.get('60-80%', 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
