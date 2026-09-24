#!/usr/bin/env python3
"""Naprawa 159: znaki sterujące U+0080–U+009F w treści zamiast polskich liter i znaków pisarskich.

Tekst z Windows-1250 odczytany jako Latin niesie w miejscu „ś”, „ź”, „Ś”, „Ź”, półpauzy,
pauzy i cudzysłowów znaki sterujące C1 („Czere\\x9cniowa”, „pó\\x9fn. zm.”, „\\x84tekst\\x94”).
Naprawa 147 poprawiła tak metryczki aktów; tu — treść, we wszystkich gałęziach.

Znak po znaku według tablicy Windows-1250 (0x9C → ś, 0x9F → ź, 0x8C → Ś, 0x96 → –, …), ale
tylko w pliku, w którym tablica naprawdę pasuje: wyrazy z takim znakiem po zamianie muszą
w co najmniej 60 % stać w słowniku zebranym z tekstów urzędowych biblioteki
(`kontrola/slownikowosc_tresci.py`), a plik bez wyrazów z tymi znakami (same półpauzy
i cudzysłowy) musi być polskim tekstem. Pliki, w których te bajty znaczą co innego (grecki
z własnego kroju pisma w piśmiennictwie, inne kodowania krojów w PDF-ach) — zostają i idą
do wykazu z powodem. Zamiana jest jeden do jednego: długość pliku w znakach się nie zmienia.

Oryginał każdego pliku leży w katalogu zdjętych (zasada 7).

    python-lex baza/naprawy/n159_znaki_c1_tresc.py [--wykonaj] [--procesy 8]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-znaki-c1-tresc")
_spec = importlib.util.spec_from_file_location("slownikowosc", KORZEN / "kontrola" / "slownikowosc_tresci.py")
slownikowosc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(slownikowosc)

W_C1 = re.compile(r"[\x80-\x9f]")
TABLICA = {}
for _b in range(0x80, 0xA0):
    try:
        TABLICA[chr(_b)] = bytes([_b]).decode("cp1250")
    except UnicodeDecodeError:
        pass  # 0x81, 0x83, 0x88, 0x90, 0x98 — w Windows-1250 puste
# Litery Windows-1250 w obszarze C1 (Š Ś Ť Ž Ź š ś ť ž ź) i znaki pisarskie (cudzysłowy, pauzy,
# wielokropek, punktor). Bajty 0x81, 0x83, 0x88, 0x90, 0x98 w Windows-1250 nie mają znaku.
LITERY_C1 = set("\x8a\x8c\x8d\x8e\x8f\x9a\x9c\x9d\x9e\x9f")
PUSTE = set("\x81\x83\x88\x90\x98")
W_WYRAZ = re.compile(r"(?:[^\W\d_]|[\x8a\x8c\x8d\x8e\x8f\x9a\x9c\x9d\x9e\x9f])+")
# Znak pisarski wciśnięty między litery („ŚRODK\x95W”) to litera innego kodowania, nie punktor.
W_PISARSKI_W_WYRAZIE = re.compile(r"[^\W\d_][\x80-\x9f][^\W\d_]")
POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
_slownik: frozenset[str] = frozenset()
_prog_czasu = 0.0


def _zaladuj(prog_czasu: float = 0.0) -> None:
    global _slownik, _prog_czasu
    _slownik = frozenset(slownikowosc.SLOWNIK.read_text(encoding="utf-8").split("\n"))
    _prog_czasu = prog_czasu


def zamien(tekst: str) -> str:
    """Znak C1 → znak Windows-1250; bajty bez znaku w tej tablicy zostają, jak były."""
    return "".join(TABLICA.get(z, z) for z in tekst)


def ocen(sciezka: str) -> tuple[str, str, str]:
    """(ścieżka, decyzja, powód). Decyzja: zamiana | zostaje | pominiety."""
    try:
        if os.path.getmtime(sciezka) > _prog_czasu:
            return sciezka, "pominiety", "zmieniony w ostatnich 10 minutach przez inny bieg"
        tekst = Path(sciezka).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as blad:
        return sciezka, "pominiety", f"odczyt: {blad}"
    znaki = Counter(W_C1.findall(tekst))
    razem = sum(znaki.values())
    if not razem:
        return sciezka, "zostaje", "brak znaków C1"
    puste = sum(n for z, n in znaki.items() if z in PUSTE)
    if puste > 0.05 * razem:
        return sciezka, "zostaje", "bajty bez znaku w Windows-1250 — inne kodowanie"
    wtracone = [zamien(m.group()) for m in W_PISARSKI_W_WYRAZIE.finditer(tekst) if m.group()[1] not in LITERY_C1]
    wyrazy = [w.lower() for w in W_WYRAZ.findall(tekst) if any(z in LITERY_C1 for z in w)]
    wyrazy = [zamien(w) for w in wyrazy if len(w) >= 3]
    if wtracone and len(wtracone) > 0.2 * max(len(wyrazy), 1):
        return sciezka, "zostaje", f"znak pisarski w środku wyrazu ({len(wtracone)}) — inne kodowanie"
    if wyrazy:
        trafne = sum(w in _slownik for w in wyrazy) / len(wyrazy)
        if trafne < 0.6:
            return sciezka, "zostaje", f"po zamianie w słowniku tylko {trafne:.0%} z {len(wyrazy)} wyrazów"
        return sciezka, "zamiana", f"{razem} znaków, {len(wyrazy)} wyrazów, w słowniku {trafne:.0%}"
    if sum(z in POLSKIE for z in tekst) >= 20 and not any(z in LITERY_C1 for z in znaki):
        return sciezka, "zamiana", f"{razem} znaków pisarskich w polskim tekście"
    return sciezka, "zostaje", "znaki pisarskie w tekście niepolskim"


def wykonaj(sciezka: str) -> str:
    stary = Path(sciezka).read_text(encoding="utf-8")
    nowy = zamien(stary)
    assert len(nowy) == len(stary)
    wzgl = Path(sciezka).relative_to(BIBLIOTEKA)
    kopia = ZDJETE / wzgl
    kopia.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sciezka, kopia)
    tymczasowy = ZDJETE / f".{os.getpid()}.tmp"
    tymczasowy.write_text(nowy, encoding="utf-8")
    shutil.copymode(sciezka, tymczasowy)
    os.replace(tymczasowy, sciezka)
    return f"zmiana\t{wzgl}\t{kopia}\t{wzgl}\tznaki C1 → Windows-1250"


def main() -> int:
    global _prog_czasu
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--procesy", type=int, default=8)
    a.add_argument("--wykaz", type=Path, help="pliki do zbadania (domyślnie cała biblioteka)")
    arg = a.parse_args()
    if not slownikowosc.SLOWNIK.exists():
        slownikowosc.zbuduj_slownik(arg.procesy)
    _prog_czasu = time.time() - 600
    _zaladuj(_prog_czasu)
    if arg.wykaz:
        pliki = [str(BIBLIOTEKA / w.split(":")[0].removeprefix("./"))
                 for w in arg.wykaz.read_text(encoding="utf-8").split()]
    else:
        pliki = [str(p) for p in BIBLIOTEKA.rglob("*.txt")]
    ZDJETE.mkdir(parents=True, exist_ok=True)
    decyzje: Counter = Counter()
    zostaja, do_zmiany = [], []
    with ProcessPoolExecutor(arg.procesy, initializer=_zaladuj, initargs=(_prog_czasu,)) as pula:
        for sciezka, decyzja, powod in pula.map(ocen, pliki, chunksize=200):
            decyzje[decyzja] += 1
            if decyzja == "zamiana":
                do_zmiany.append(sciezka)
            elif decyzja != "zostaje" or powod != "brak znaków C1":
                zostaja.append(f"{Path(sciezka).relative_to(BIBLIOTEKA)}\t{decyzja}\t{powod}")
    (ZDJETE / ("POMINIETE.tsv" if arg.wykonaj else "POMINIETE.na-sucho.tsv")).write_text(
        "\n".join(zostaja) + "\n", encoding="utf-8")
    print("decyzje:", dict(decyzje))
    if arg.wykonaj:
        with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as f:
            for sciezka in do_zmiany:
                f.write(wykonaj(sciezka) + "\n")
        print("zmienionych:", len(do_zmiany))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
