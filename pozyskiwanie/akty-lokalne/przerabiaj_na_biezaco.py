#!/usr/bin/env python3
"""Przerabianie pobranych PDF-ow na tekst w trakcie biegu, nie po nim.

Co ODSTEP sekund uruchamia lokalne_do_skladu.py, a nastepnie dopisuje do listy
do usuniecia te PDF-y, ktore maja juz potwierdzony tekst w skladzie. Sam niczego
nie kasuje - kasowaniem zajmuje sie koordynator z jednego miejsca.
Konczy prace, gdy bieg pobierania przestaje dzialac.
"""
import subprocess
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla" / "01-akty-prawne" / "lokalne"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "DzUrzWoj"
LISTA = KORZEN / "dzienniki" / "prawo-miejscowe-pdf-do-usuniecia.txt"
DZIENNIK = KORZEN / "dzienniki" / "prawo-miejscowe-archiwum.log"
NARZEDZIE = KORZEN / "baza" / "segmentacja" / "lokalne_do_skladu.py"
ODSTEP = 240
POMIJANE = {"mazowieckie", "kujawsko-pomorskie"}
WOJEWODZTWA = (
    "dolnoslaskie", "lubelskie", "lubuskie", "lodzkie", "malopolskie", "opolskie",
    "podkarpackie", "podlaskie", "pomorskie", "slaskie", "swietokrzyskie",
    "warminsko-mazurskie", "wielkopolskie", "zachodniopomorskie",
)


def zapisz(wiersz: str) -> None:
    with DZIENNIK.open("a", encoding="utf-8") as d:
        d.write(f"{time.strftime('%F %T')} {wiersz}\n")


def bieg_trwa() -> bool:
    return subprocess.run(["pgrep", "-f", "bieg_archiwalny.sh"],
                          capture_output=True).returncode == 0


def dopisz_gotowe(znane: set[str]) -> int:
    """Dopisuje PDF-y z potwierdzonym tekstem w skladzie. Zwraca liczbe nowych."""
    nowe = []
    for woj in WOJEWODZTWA:
        kat_woj = ZRODLO / woj
        if not kat_woj.is_dir():
            continue
        for kat_rok in sorted(p for p in kat_woj.iterdir() if p.is_dir()):
            for pdf in kat_rok.glob("*.pdf"):
                sciezka = str(pdf)
                if sciezka in znane:
                    continue
                tekst = SKLAD / woj / kat_rok.name / f"DzUrzWoj-{woj}_{kat_rok.name}_{pdf.stem}.txt"
                if tekst.exists() and tekst.stat().st_size > 0:
                    nowe.append(sciezka)
                    znane.add(sciezka)
    if nowe:
        with LISTA.open("a", encoding="utf-8") as f:
            f.write("".join(s + "\n" for s in nowe))
    return len(nowe)


def main() -> int:
    znane = set()
    if LISTA.exists():
        znane = {w.strip() for w in LISTA.read_text(encoding="utf-8").splitlines() if w.strip()}
    zapisz(f"PRZERABIACZ start, odstep={ODSTEP}s, na liscie juz {len(znane)}")
    while True:
        trwa = bieg_trwa()
        wynik = subprocess.run([sys.executable, str(NARZEDZIE)], capture_output=True, text=True)
        ostatni = [w for w in wynik.stdout.splitlines() if w.startswith(tuple("0123456789"))]
        nowe = dopisz_gotowe(znane)
        zapisz(f"PRZERABIACZ przebieg: {ostatni[-1] if ostatni else 'brak zadan'}; "
               f"do listy dopisano {nowe}, lacznie {len(znane)}")
        if not trwa:
            zapisz("PRZERABIACZ koniec - bieg pobierania zakonczony")
            return 0
        time.sleep(ODSTEP)


if __name__ == "__main__":
    sys.exit(main())
