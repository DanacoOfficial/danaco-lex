#!/usr/bin/env python3
"""Rozpoznanie tekstu ze skanow aktow prawa miedzynarodowego, ktore nie maja warstwy tekstowej.

Dla czesci starych pozycji Dziennika Ustaw rejestr ELI oddaje wylacznie skan bez
warstwy tekstowej - pdftotext zwraca z nich niemal nic. Te pozycje przechodza przez
tesseract z ustawieniami przyjetymi w projekcie (300 dpi, odcienie szarosci, jezyk polski).

PDF jest wylacznie posrednikiem: po rozpoznaniu tekstu plik jest kasowany,
bo repozytorium trzyma tylko pliki tekstowe.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
CEL = os.environ.get("CEL", f"{KORZEN}/zrodla/01-akty-prawne/eli-umowy-ocr-20260916")
BAZA = "https://api.sejm.gov.pl/eli/acts"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "6"))
MAX_STRON = int(os.environ.get("MAX_STRON", "60"))

BLOKADA = threading.Lock()
L = {"ocr": 0, "pominieto": 0, "brak-pdf": 0, "blad": 0}
os.environ["OMP_THREAD_LIMIT"] = "1"


def log(*a):
    with BLOKADA:
        print(time.strftime("%T"), *a, flush=True)


def stron(pdf):
    w = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True)
    for wiersz in w.stdout.splitlines():
        if wiersz.startswith("Pages:"):
            return int(wiersz.split()[1])
    return 0


def rozpoznaj(pdf):
    czesci = []
    n = min(stron(pdf), MAX_STRON)
    with tempfile.TemporaryDirectory() as tmp:
        for s in range(1, n + 1):
            baza = f"{tmp}/s{s}"
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-f", str(s), "-l", str(s),
                            "-singlefile", pdf, baza], check=True, capture_output=True)
            w = subprocess.run(["tesseract", baza + ".png", "-", "-l", "pol", "--psm", "1"],
                               capture_output=True, text=True)
            czesci.append(w.stdout)
            os.remove(baza + ".png")
    return "\n".join(czesci)


def jeden(eli):
    pub, rok, poz = eli.split("/")
    kat = f"{CEL}/{pub}/{rok}"
    os.makedirs(kat, exist_ok=True)
    cel = f"{kat}/{poz}.txt"
    if os.path.exists(cel):
        L["pominieto"] += 1
        return
    pdf = f"{kat}/{poz}.pdf"
    try:
        zad = urllib.request.Request(f"{BAZA}/{eli}/text.pdf", headers={"User-Agent": UA})
        with urllib.request.urlopen(zad, timeout=180) as o:
            dane = o.read()
        if dane[:4] != b"%PDF":
            L["brak-pdf"] += 1
            return
        open(pdf, "wb").write(dane)
        tekst = rozpoznaj(pdf)
        with open(cel, "w", encoding="utf-8") as f:
            f.write(tekst.strip() + "\n")
        L["ocr"] += 1
        log(eli, "znakow", len(tekst))
    except Exception as e:
        L["blad"] += 1
        log(eli, "BLAD", e)
    finally:
        if os.path.exists(pdf):
            os.remove(pdf)


def main():
    wykaz = [w.strip() for w in open(sys.argv[1], encoding="utf-8") if w.strip()]
    with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        list(pula.map(jeden, wykaz))
    print("KONIEC", L, flush=True)


if __name__ == "__main__":
    main()
