#!/usr/bin/env python3
"""Dokończenie przekładu rdzenia prawnego po biegu głównym — bez udziału sesji.

Gdy pary paczek 61–75 / 161–175 mają przekład każdego dokumentu (albo po 45 minutach):
1. sprawdzian wszystkich przekładów (`wstaw_tlumaczenia.py` na sucho) → wykaz do ponowienia;
2. paczki poprawek 201–203 (`poprawki.py przygotuj`): tylko wadliwe fragmenty, tabele liczb
   bez modelu, tekst w kawałkach do 4 500 znaków;
3. trzy szybkie pody (H200/H100), bieg poprawek, zamknięcie podów;
4. scalenie poprawek i wstawienie do biblioteki wszystkiego, co przeszło sprawdzian;
5. przekład przez angielski 29 orzeczeń ETPCz w językach trzecich (paczki 81 → 82) i wstawienie.
Pody zamyka bieg (`--zamknij-po`); na koniec zamyka też każdy pod, który został otwarty.

    setsid nohup python-lex baza/tlumaczenie/dokonczenie.py > dokonczenie.log 2>&1 &
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import druga_strona
import pody

KORZEN = Path(__file__).resolve().parents[2]
PY = "/danaco/programy/bin/python-lex"
SZYBKIE = "NVIDIA H200,NVIDIA H100 80GB HBM3,NVIDIA H100 NVL,NVIDIA H100 PCIe,NVIDIA A100-SXM4-80GB,NVIDIA A100 80GB PCIe"
BIELIK = "speakleash/Bielik-11B-v2.3-Instruct"


def uruchom(*argumenty: str) -> int:
    print(time.strftime("%H:%M:%S"), "uruchamiam:", " ".join(argumenty), flush=True)
    return subprocess.run([PY, *argumenty], cwd=KORZEN, check=False).returncode


def brakuje() -> int:
    razem = 0
    for nr in pody.zakres("61-75"):
        wszystkie = set(druga_strona.ids(pody.KATALOG / "paczki" / f"paczka-{nr:02d}.jsonl"))
        a = set(druga_strona.ids(pody.KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl"))
        b = set(druga_strona.ids(pody.KATALOG / "wyniki" / f"wynik-{nr + 100:02d}.jsonl"))
        razem += len(wszystkie - a - b)
    return razem


def zaloz(nr: int) -> bool:
    for chmura in ("COMMUNITY", "SECURE"):
        if uruchom("baza/tlumaczenie/pody.py", "zaloz", "--paczki", str(nr), "--chmura", chmura,
                   "--model", BIELIK, "--gpu", SZYBKIE) == 0 and str(nr) in pody.wczytaj_stan():
            return True
    return False


def main() -> int:
    start = time.time()
    while brakuje() and time.time() - start < 45 * 60:
        time.sleep(30)
    print(time.strftime("%H:%M:%S"), "bez przekładu:", brakuje(), flush=True)
    uruchom("baza/tlumaczenie/wstaw_tlumaczenia.py", "--paczki", "61-75,161-175")
    uruchom("baza/tlumaczenie/poprawki.py", "przygotuj", "--od", "201", "--na", "3")
    biegi = []
    for nr in (201, 202, 203):
        if zaloz(nr):
            biegi.append(subprocess.Popen(
                [PY, "baza/tlumaczenie/tlumacz_paczke.py", "--paczka", str(nr), "--rownolegle", "56"],
                cwd=KORZEN))
    # Przekład przez angielski: krok angielski liczy pod 81; polski — pierwszy szybki pod poprawek.
    if len(set(druga_strona.ids(pody.KATALOG / "wyniki" / "wynik-81.jsonl"))) and biegi:
        uruchom("baza/tlumaczenie/przez_angielski.py", "paczka", "--z", "81", "--do", "82")
        biegi.append(subprocess.Popen(
            [PY, "baza/tlumaczenie/tlumacz_paczke.py", "--paczka", "82", "--pod", "201", "--rownolegle", "32"],
            cwd=KORZEN))
    for b in biegi:
        b.wait()
    pody.zamknij([int(n) for n, w in pody.wczytaj_stan().items() if not w.get("zamkniety")])
    uruchom("baza/tlumaczenie/poprawki.py", "scal")
    uruchom("baza/tlumaczenie/wstaw_tlumaczenia.py", "--paczki", "61-75,161-175", "--wykonaj")
    uruchom("baza/tlumaczenie/przez_angielski.py", "wstaw", "--z", "81", "--do", "82", "--wykonaj")
    print(time.strftime("%H:%M:%S"), "koniec dokończenia", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
