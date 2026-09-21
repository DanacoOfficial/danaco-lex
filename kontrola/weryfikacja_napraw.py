#!/usr/bin/env python3
"""Czy naprawy z 16–19.09 poprawiły pliki: kwarantanna wobec dzisiejszej biblioteki.

W `kwarantanna/z-biblioteki/<data>-<naprawa>/` leżą pliki sprzed naprawy. Ten bieg dla
każdego z nich znajduje dzisiejszy plik biblioteki i mierzy trzy rzeczy:

  * **słownikowość** — udział wyrazów rozpoznanych jako polskie słowa (`baza/narzedzia-tekstu/slownik.pkl`);
    rośnie, gdy naprawa odczytała kodowanie albo szyfr kroju,
  * **znaki zastępcze** — liczba `U+FFFD`; ma spadać,
  * **zawarcie** — ile treści starego pliku niesie nowy; pokazuje, czy naprawa nie urwała tekstu.

Ocena pary:
  lepszy      — słownikowość wzrosła albo znaki zastępcze spadły,
  bez-zmiany  — miary równe (naprawa dotyczyła nazwy, nie treści),
  gorszy      — słownikowość spadła, znaki zastępcze wzrosły albo tekst zniknął bez powodu,
  krotszy-celowo — nowy plik jest wycinkiem starego (cięcie zeszytu na pozycje), zawarcie < 1,
  brak-pary   — nie ma dzisiejszego pliku (orzeczenie stało się dubletem, plik zmienił nazwę).

    python-lex kontrola/weryfikacja_napraw.py                 # próba 400 plików na naprawę
    python-lex kontrola/weryfikacja_napraw.py --proba 2000
    python-lex kontrola/weryfikacja_napraw.py --naprawa 2026-09-19-kodowanie-cp1250 --pelne
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import pickle
import random
import re
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
KWARANTANNA = KORZEN / "kwarantanna"
SLOWNIK_PLIK = KORZEN / "baza" / "narzedzia-tekstu" / "slownik.pkl"
WYNIK_TSV = ROBOCZE / "WERYFIKACJA-NAPRAW-20260921.tsv"
WYNIK_MD = ROBOCZE / "WERYFIKACJA-NAPRAW-20260921.md"
PROG_SLOWNIKOWOSCI = 0.02
GONT = 8
W_WYRAZ = re.compile(r"[a-ząćęłńóśźż]{3,}")
# Naprawy, w których nowy plik z założenia jest wycinkiem starego.
CIECIE = ("wspolne-pliki", "wspolne-strony", "zeszyt-zamiast-pozycji", "zle-ciecie-zeszytow")
# Naprawy, w których nowy plik jest z założenia innym dokumentem: wydaniem ogłoszonym
# w miejsce tekstu ujednoliconego, przepisaniem w miejsce OCR, pełną treścią w miejsce
# karty portalu. Różnica treści jest tu zamierzona, więc sama nie świadczy o wadzie.
WYMIANA = ("tekst-ujednolicony", "przepisane-zamiast-ocr", "wymienione-uszkodzone",
           "kanaly-uszkodzone", "tekst-z-bazy-lepszy", "uzupelnienie-tresci", "paczki")


def slownikowosc(tekst: str, slownik: set[str]) -> float:
    wyrazy = W_WYRAZ.findall(tekst.lower())
    if not wyrazy:
        return 0.0
    return sum(1 for w in wyrazy if w in slownik) / len(wyrazy)


def gonty(tekst: str) -> set[str]:
    slowa = tekst.lower().split()
    if len(slowa) < GONT:
        return {" ".join(slowa)} if slowa else set()
    return {" ".join(slowa[i:i + GONT]) for i in range(len(slowa) - GONT + 1)}


def bez_ogonkow(t: str) -> str:
    rozlozone = unicodedata.normalize("NFD", t.replace("ł", "l").replace("Ł", "L"))
    return "".join(z for z in rozlozone if unicodedata.category(z) != "Mn")


def indeks_biblioteki() -> tuple[dict[str, str], dict[str, str]]:
    """Dwa indeksy plików biblioteki: po nazwie i po numerze DanacoLex z nazwy."""
    po_nazwie: dict[str, str] = {}
    po_numerze: dict[str, str] = {}
    for korzen, _katalogi, pliki in os.walk(BIBLIOTEKA):
        for nazwa in pliki:
            if not nazwa.endswith(".txt"):
                continue
            po_nazwie.setdefault(nazwa, os.path.join(korzen, nazwa))
            ogon = nazwa.removesuffix(".txt").rsplit("_", 1)[-1]
            if ogon.isdigit():
                po_numerze.setdefault(ogon, os.path.join(korzen, nazwa))
    return po_nazwie, po_numerze


_SLOWNIK: set[str] = set()
_PO_NAZWIE: dict[str, str] = {}
_PO_NUMERZE: dict[str, str] = {}


def _przygotuj(slownik: set[str], po_nazwie: dict[str, str], po_numerze: dict[str, str]) -> None:
    global _SLOWNIK, _PO_NAZWIE, _PO_NUMERZE
    _SLOWNIK, _PO_NAZWIE, _PO_NUMERZE = slownik, po_nazwie, po_numerze


def tresc_pliku(tekst: str) -> str:
    """Sama treść — bez metryczki, żeby porównanie nie liczyło dzisiejszych nagłówków."""
    m = re.search(r"^Treść:\s*$", tekst, re.MULTILINE)
    return tekst[m.end():] if m else tekst


def oceń(zadanie: tuple[str, str]) -> tuple[str, str]:
    naprawa, stary_txt = zadanie
    stary = Path(stary_txt)
    nazwa = stary.name
    nowy_txt = _PO_NAZWIE.get(nazwa)
    if nowy_txt is None:
        ogon = nazwa.removesuffix(".txt").rsplit("_", 1)[-1]
        if ogon.isdigit():
            nowy_txt = _PO_NUMERZE.get(ogon)
    if nowy_txt is None:
        return "brak-pary", f"{naprawa}\t{nazwa}\tbrak-pary\t\t\t\t\t"
    stara_tresc = tresc_pliku(stary.read_text(encoding="utf-8", errors="replace"))
    nowa_tresc = tresc_pliku(Path(nowy_txt).read_text(encoding="utf-8", errors="replace"))
    s_stara, s_nowa = slownikowosc(stara_tresc, _SLOWNIK), slownikowosc(nowa_tresc, _SLOWNIK)
    z_stare, z_nowe = stara_tresc.count("�"), nowa_tresc.count("�")
    stare_gonty, nowe_gonty = gonty(stara_tresc), gonty(nowa_tresc)
    wspolne = stare_gonty & nowe_gonty
    zawarcie = len(wspolne) / len(stare_gonty) if stare_gonty else 1.0
    # Ile nowego niesie stary: przy cięciu zeszytu na pozycje nowy plik jest wycinkiem starego,
    # więc ta miara zostaje wysoka, choć plik jest wielokrotnie krótszy.
    wycinek = len(wspolne) / len(nowe_gonty) if nowe_gonty else 1.0
    ciecie = any(znacznik in naprawa for znacznik in CIECIE) or wycinek >= 0.9

    wymiana = any(znacznik in naprawa for znacznik in WYMIANA)
    pelniejszy = zawarcie >= 0.9 and len(nowa_tresc) >= len(stara_tresc)
    if wymiana and (pelniejszy or len(nowa_tresc) >= 0.9 * len(stara_tresc)):
        # Wydanie ogłoszone, przepisanie ze skanu albo pełna treść w miejsce karty:
        # tekst jest inny, ale nie krótszy — to zamierzona wymiana dokumentu.
        ocena = "wymiana-celowa"
    elif s_nowa - s_stara >= PROG_SLOWNIKOWOSCI or z_nowe < z_stare:
        ocena = "lepszy"
    elif pelniejszy:
        ocena = "pelniejszy"
    elif ciecie and zawarcie < 0.999:
        ocena = "krotszy-celowo"
    elif (s_stara - s_nowa >= PROG_SLOWNIKOWOSCI or z_nowe > z_stare
          or (len(nowa_tresc) < 0.5 * len(stara_tresc) and not ciecie and not wymiana)):
        ocena = "gorszy"
    else:
        ocena = "bez-zmiany"
    wiersz = (f"{naprawa}\t{nazwa}\t{ocena}\t{s_stara:.3f}\t{s_nowa:.3f}\t{z_stare}\t{z_nowe}\t"
              f"{zawarcie:.3f}\t{wycinek:.3f}\t{len(stara_tresc)}\t{len(nowa_tresc)}\t{nowy_txt}")
    return ocena, wiersz


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--proba", type=int, default=400)
    a.add_argument("--pelne", action="store_true")
    a.add_argument("--naprawa", action="append")
    a.add_argument("--procesy", type=int, default=10)
    arg = a.parse_args()

    with SLOWNIK_PLIK.open("rb") as f:
        slownik = pickle.load(f)
    print(f"słownik: {len(slownik)} słów")
    print("buduję indeks biblioteki…")
    po_nazwie, po_numerze = indeks_biblioteki()
    print(f"  plików w bibliotece: {len(po_nazwie)}")

    katalogi = []
    for korzen in (KWARANTANNA / "z-biblioteki", KWARANTANNA):
        if not korzen.is_dir():
            continue
        for wpis in sorted(os.scandir(korzen), key=lambda e: e.name):
            if wpis.is_dir() and wpis.name != "z-biblioteki":
                katalogi.append(Path(wpis.path))
    if arg.naprawa:
        katalogi = [k for k in katalogi if k.name in set(arg.naprawa)]

    losowanie = random.Random(11)
    zadania: list[tuple[str, str]] = []
    wielkosc: dict[str, int] = {}
    for katalog in katalogi:
        pliki = [str(p) for p in katalog.rglob("*.txt")]
        wielkosc[katalog.name] = len(pliki)
        if not arg.pelne and len(pliki) > arg.proba:
            pliki = losowanie.sample(pliki, arg.proba)
        zadania += [(katalog.name, p) for p in pliki]
    print(f"napraw: {len(katalogi)}, plików do oceny: {len(zadania)}")

    liczby: Counter[str] = Counter()
    with WYNIK_TSV.open("w", encoding="utf-8") as wynik:
        wynik.write("naprawa\tplik\tocena\tslownikowosc_stara\tslownikowosc_nowa\t"
                    "znaki_zastepcze_stare\tznaki_zastepcze_nowe\tzawarcie_starego_w_nowym\t"
                    "zawarcie_nowego_w_starym\tznakow_stare\tznakow_nowe\tplik_biblioteki\n")
        with ProcessPoolExecutor(max_workers=arg.procesy, initializer=_przygotuj,
                                 initargs=(slownik, po_nazwie, po_numerze)) as pula:
            for i, (ocena, wiersz) in enumerate(pula.map(oceń, zadania, chunksize=50), 1):
                liczby[ocena] += 1
                liczby[f"{wiersz.split(chr(9))[0]}|{ocena}"] += 1
                wynik.write(wiersz + "\n")
                if i % 5000 == 0:
                    print(f"  {i}/{len(zadania)}")

    wiersze_md = ["# Weryfikacja napraw 16–19.09.2026", "",
                  "Pomiar: `kontrola/weryfikacja_napraw.py`. Dla każdej naprawy porównano plik "
                  "z kwarantanny z dzisiejszym plikiem biblioteki.", "",
                  "| Naprawa | Plików | Sprawdzono | Lepszy | Pełniejszy | Wymiana celowa | "
                  "Bez zmiany | Krótszy celowo | Gorszy | Brak pary |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for katalog in katalogi:
        n = katalog.name
        oceny = ("lepszy", "pelniejszy", "wymiana-celowa", "bez-zmiany", "krotszy-celowo",
                 "gorszy", "brak-pary")
        sprawdzono = sum(liczby[f"{n}|{o}"] for o in oceny)
        wiersze_md.append(
            f"| {n} | {wielkosc.get(n, 0)} | {sprawdzono} | {liczby[f'{n}|lepszy']} | "
            f"{liczby[f'{n}|pelniejszy']} | {liczby[f'{n}|wymiana-celowa']} | "
            f"{liczby[f'{n}|bez-zmiany']} | {liczby[f'{n}|krotszy-celowo']} | "
            f"{liczby[f'{n}|gorszy']} | {liczby[f'{n}|brak-pary']} |")
    wiersze_md += ["", f"Razem: lepszy {liczby['lepszy']}, pełniejszy {liczby['pelniejszy']}, "
                       f"wymiana celowa {liczby['wymiana-celowa']}, bez zmiany {liczby['bez-zmiany']}, "
                       f"krótszy celowo {liczby['krotszy-celowo']}, gorszy {liczby['gorszy']}, "
                       f"brak pary {liczby['brak-pary']}.", "",
                   f"Wykaz plik po pliku: `{WYNIK_TSV.relative_to(KORZEN)}`."]
    WYNIK_MD.write_text("\n".join(wiersze_md) + "\n", encoding="utf-8")

    print("\n" + "\n".join(wiersze_md[4:]))
    return 0 if liczby["gorszy"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
