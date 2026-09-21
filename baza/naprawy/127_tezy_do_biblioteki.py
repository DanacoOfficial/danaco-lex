#!/usr/bin/env python3
"""Tezy i pisma urzędowe z gałęzi piśmiennictwa do właściwych gałęzi biblioteki.

Dwa wejścia:

1. `pismiennictwo/tezy/tezy-urzedowe/<rok>/*.txt` — mieszanka: pisma organów podatkowych
   (Dyrektor Izby Skarbowej, Minister Finansów, Naczelnik US) oraz tezy urzędowe sądów.
   Pisma podatkowe idą do `interpretacje-podatkowe/<rok>/`, tezy sądów — do pliku
   orzeczenia.
2. `pismiennictwo/tezy/tezy-zebrane.jsonl` — tezy redakcyjne i urzędowe z metryką.

Dla tezy sądowej:
  dopisana   — plik orzeczenia w bibliotece jest, a tezy w nim nie ma: teza wchodzi
               do sekcji `Teza:`,
  juz-jest   — teza już stoi w pliku orzeczenia,
  zalozone   — orzeczenia w bibliotece nie ma: powstaje plik z metryczką i tezą,
               z treścią oznaczoną jako niedostępną u źródła (bo źródłem jest teza).

Nic nie jest kasowane: kopia pliku przed dopisaniem idzie do
`kwarantanna/2026-09-21-tezy/`, plik pisma podatkowego jest przenoszony, nie kopiowany.
Rejestr: `ewidencja/orzeczenia/TEZY-WYKONANIE-20260921.tsv`.

    python-lex baza/naprawy/127_tezy_do_biblioteki.py --zakres urzedowe
    python-lex baza/naprawy/127_tezy_do_biblioteki.py --zakres urzedowe --wykonaj
    python-lex baza/naprawy/127_tezy_do_biblioteki.py --zakres zebrane --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
ORZECZENIA = BIBLIOTEKA / "orzeczenia"
INTERPRETACJE = BIBLIOTEKA / "interpretacje-podatkowe"
TEZY_URZEDOWE = BIBLIOTEKA / "pismiennictwo" / "tezy" / "tezy-urzedowe"
TEZY_ZEBRANE = BIBLIOTEKA / "pismiennictwo" / "tezy" / "tezy-zebrane.jsonl"
KWARANTANNA = miejsca.ROBOCZE / "kopie-przed-zmiana" / "2026-09-21-tezy"
REJESTR = ROBOCZE / "orzeczenia" / "TEZY-WYKONANIE-20260921.tsv"

INSTANCJE = (
    "wojewodzkie-sady-administracyjne", "naczelny-sad-administracyjny", "sady-okregowe",
    "sad-najwyzszy", "sady-rejonowe", "sady-apelacyjne", "krajowa-izba-odwolawcza",
    "trybunal-sprawiedliwosci-ue", "trybunal-konstytucyjny", "europejski-trybunal-praw-czlowieka",
    "sady-powszechne-szczebel-nieustalony", "inne-organy",
)
ORGANY_PODATKOWE = ("Dyrektor Izby Skarbowej", "Minister Finansów", "Naczelnik",
                    "Izba Skarbowa", "Dyrektor Krajowej Informacji Skarbowej",
                    "Krajowa Informacja Skarbowa", "Ministerstwo Finansów")
SADY = (
    ("Naczelny Sąd Administracyjny", "naczelny-sad-administracyjny"),
    ("Wojewódzki Sąd Administracyjny", "wojewodzkie-sady-administracyjne"),
    ("Sąd Najwyższy", "sad-najwyzszy"),
    ("Sąd Apelacyjny", "sady-apelacyjne"),
    ("Sąd Okręgowy", "sady-okregowe"),
    ("Sąd Rejonowy", "sady-rejonowe"),
    ("Trybunał Konstytucyjny", "trybunal-konstytucyjny"),
    ("Krajowa Izba Odwoławcza", "krajowa-izba-odwolawcza"),
)
BRAK_TRESCI = "Treści nie ma u źródła — źródłem tej pozycji jest teza."


def klucz_sygnatury(syg: str) -> str:
    s = syg.upper().replace("–", "-")
    s = re.sub(r"[^A-Z0-9/\-\s.ĄĆĘŁŃÓŚŹŻ]", " ", s)
    s = re.sub(r"[\s/.]+", "_", s.strip())
    return re.sub(r"_+", "_", s).strip("_")


def indeks_orzeczen() -> dict[str, str]:
    indeks: dict[str, str] = {}
    for instancja in INSTANCJE:
        korzen = ORZECZENIA / instancja
        if not korzen.is_dir():
            continue
        for rok in os.scandir(korzen):
            if not rok.is_dir():
                continue
            for wpis in os.scandir(rok.path):
                czesci = wpis.name.removesuffix(".txt").rsplit("_", 2)
                if len(czesci) != 3:
                    continue
                syg, data, _nr = czesci
                indeks.setdefault(f"{klucz_sygnatury(syg)}|{data}", wpis.path)
    return indeks


def instancja_z_sadu(sad: str) -> str:
    for wzor, instancja in SADY:
        if wzor in sad:
            return instancja
    return "sady-powszechne-szczebel-nieustalony"


def wolna_sciezka(katalog: Path, nazwa: str) -> Path:
    cel = katalog / nazwa
    if not cel.exists():
        return cel
    trzon, kropka, ogon = nazwa.rpartition(".")
    for i in range(2, 60):
        cel = katalog / f"{trzon}-{i}{kropka}{ogon}"
        if not cel.exists():
            return cel
    raise RuntimeError(f"nie ma wolnej nazwy dla {nazwa}")


def scal_teze(plik: Path, teza: str, wykonaj: bool) -> str:
    """Wstawia tezę do pliku orzeczenia. Oddaje: juz-jest albo dopisana."""
    if not plik.is_file():
        # Bieg na sucho: plik dopiero by powstał, więc nie ma czego czytać.
        return "dopisana"
    tekst = plik.read_text(encoding="utf-8", errors="replace")
    proba = " ".join(teza.split())[:180]
    if proba and proba in " ".join(tekst.split()):
        return "juz-jest"
    m = re.search(r"^Teza:\s*$", tekst, re.MULTILINE)
    if m:
        nowy = tekst[:m.end()] + "\n" + teza.strip() + "\n" + tekst[m.end():].lstrip("\n")
    else:
        t = re.search(r"^Treść:\s*$", tekst, re.MULTILINE)
        wstawka = f"Teza:\n{teza.strip()}\n\n"
        nowy = (tekst[:t.start()] + wstawka + tekst[t.start():]) if t else (
            tekst.rstrip("\n") + "\n\n" + wstawka)
    if wykonaj:
        KWARANTANNA.mkdir(parents=True, exist_ok=True)
        shutil.copy2(plik, wolna_sciezka(KWARANTANNA, plik.name))
        plik.write_text(nowy, encoding="utf-8")
    return "dopisana"


def zaloz_orzeczenie(syg: str, data: str, sad: str, rodzaj: str, teza: str,
                     zrodlo: str, wykonaj: bool) -> str:
    instancja = instancja_z_sadu(sad)
    katalog = ORZECZENIA / instancja / data[:4]
    nazwa = re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż_.-]", "", re.sub(r"[\s/]+", "_", syg.strip()))
    cel = wolna_sciezka(katalog, f"{nazwa}_{data}.txt")
    tresc = (f"Sygnatura: {syg}\nSąd: {sad}\nRodzaj: {rodzaj}\nData: {data}\n"
             f"Gałąź: \nDanacoLex: \nŹródło: {zrodlo}\n\n"
             f"Teza:\n{teza.strip()}\n\nTreść:\n{BRAK_TRESCI}\n")
    if wykonaj:
        katalog.mkdir(parents=True, exist_ok=True)
        cel.write_text(tresc, encoding="utf-8")
    return str(cel)


def pola_pliku(tekst: str) -> dict[str, str]:
    pola: dict[str, str] = {}
    for linia in tekst.split("\n")[:12]:
        m = re.match(r"^(Sygnatura|Sad|Sąd|Rodzaj|Data|Danaco ID|Zrodlo|Źródło):\s*(.*)$", linia)
        if m:
            pola[m.group(1)] = m.group(2).strip()
    return pola


def urzedowe(indeks: dict[str, str], wykonaj: bool, rejestr, liczby: Counter) -> None:
    for plik in sorted(TEZY_URZEDOWE.rglob("*.txt")):
        tekst = plik.read_text(encoding="utf-8", errors="replace")
        pola = pola_pliku(tekst)
        syg = pola.get("Sygnatura", "")
        data = pola.get("Data", "")[:10]
        organ = pola.get("Sad") or pola.get("Sąd") or ""
        if not syg or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
            liczby["urzedowe-bez-metryki"] += 1
            rejestr.write(f"urzedowe\t{plik}\t{syg}\t{data}\todlozony\t\tbrak sygnatury albo daty\n")
            continue
        if any(o in organ for o in ORGANY_PODATKOWE):
            katalog = INTERPRETACJE / data[:4]
            cel = wolna_sciezka(katalog, plik.name)
            if wykonaj:
                katalog.mkdir(parents=True, exist_ok=True)
                shutil.move(str(plik), str(cel))
            liczby["do-interpretacji"] += 1
            rejestr.write(f"urzedowe\t{plik}\t{syg}\t{data}\tprzeniesiony\t{cel}\torgan podatkowy\n")
            continue
        m = re.search(r"^TEZA\s*$\n-*\n?(.*)", tekst, re.MULTILINE | re.DOTALL)
        teza = (m.group(1) if m else "").strip()
        if not teza:
            liczby["urzedowe-bez-tezy"] += 1
            rejestr.write(f"urzedowe\t{plik}\t{syg}\t{data}\todlozony\t\tplik bez sekcji TEZA\n")
            continue
        klucz = f"{klucz_sygnatury(syg)}|{data}"
        cel_pliku = indeks.get(klucz)
        if cel_pliku:
            wynik = scal_teze(Path(cel_pliku), teza, wykonaj)
            liczby[f"sad-{wynik}"] += 1
            rejestr.write(f"urzedowe\t{plik}\t{syg}\t{data}\t{wynik}\t{cel_pliku}\t\n")
            if wykonaj and wynik in {"dopisana", "juz-jest"}:
                cel = KORZEN / "material-odniesienia" / "tezy-urzedowe-wykorzystane" / plik.name
                cel.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(plik), str(wolna_sciezka(cel.parent, cel.name)))
        else:
            cel = zaloz_orzeczenie(syg, data, organ, pola.get("Rodzaj", ""), teza,
                                   pola.get("Zrodlo") or pola.get("Źródło") or "teza-urzedowa", wykonaj)
            indeks[klucz] = cel
            liczby["sad-zalozone"] += 1
            rejestr.write(f"urzedowe\t{plik}\t{syg}\t{data}\tzalozone\t{cel}\t\n")
            if wykonaj:
                docelowy = KORZEN / "material-odniesienia" / "tezy-urzedowe-wykorzystane" / plik.name
                docelowy.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(plik), str(wolna_sciezka(docelowy.parent, docelowy.name)))


def zebrane(indeks: dict[str, str], wykonaj: bool, rejestr, liczby: Counter, limit: int | None) -> None:
    with TEZY_ZEBRANE.open(encoding="utf-8", errors="replace") as f:
        for numer, linia in enumerate(f, 1):
            if limit and numer > limit:
                break
            try:
                d = json.loads(linia)
            except json.JSONDecodeError:
                liczby["zebrane-nieczytelne"] += 1
                continue
            syg, data = (d.get("sygnatura") or ""), (d.get("data") or "")[:10]
            teza = (d.get("teza") or "").strip()
            if not syg or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data) or len(teza) < 40:
                liczby["zebrane-bez-metryki-albo-tezy"] += 1
                continue
            klucz = f"{klucz_sygnatury(syg)}|{data}"
            cel_pliku = indeks.get(klucz)
            if cel_pliku:
                wynik = scal_teze(Path(cel_pliku), teza, wykonaj)
                liczby[f"zebrane-{wynik}"] += 1
                if wynik == "dopisana":
                    rejestr.write(f"zebrane\t{d.get('teza_id')}\t{syg}\t{data}\tdopisana\t{cel_pliku}\t\n")
            else:
                cel = zaloz_orzeczenie(syg, data, d.get("sad") or "", d.get("rodzaj") or "", teza,
                                       d.get("pochodzenie") or "tezy-zebrane", wykonaj)
                indeks[klucz] = cel
                liczby["zebrane-zalozone"] += 1
                rejestr.write(f"zebrane\t{d.get('teza_id')}\t{syg}\t{data}\tzalozone\t{cel}\t\n")
            if numer % 100000 == 0:
                print(f"  tezy-zebrane: {numer}; dopisanych {liczby['zebrane-dopisana']}, "
                      f"założonych {liczby['zebrane-zalozone']}")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--zakres", choices=("urzedowe", "zebrane"), required=True)
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--limit", type=int)
    arg = a.parse_args()

    print("buduję indeks orzeczeń biblioteki…")
    indeks = indeks_orzeczen()
    print(f"  orzeczeń: {len(indeks)}")
    liczby: Counter[str] = Counter()
    nowy = not REJESTR.exists() or REJESTR.stat().st_size == 0
    with REJESTR.open("a", encoding="utf-8") as rejestr:
        if nowy:
            rejestr.write("zakres\tzrodlo\tsygnatura\tdata\tco_zrobiono\tplik_biblioteki\tuwaga\n")
        if arg.zakres == "urzedowe":
            urzedowe(indeks, arg.wykonaj, rejestr, liczby)
        else:
            zebrane(indeks, arg.wykonaj, rejestr, liczby, arg.limit)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:34} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
