#!/usr/bin/env python3
"""Straż podów: zamyka pody, gdy ich praca jest skończona, i wstawia gotowe przekłady.

Pary paczek (NN od początku, NN+100 od końca — `druga_strona.py`) liczą się dalej po
zamknięciu sesji. Straż co minutę sprawdza, czy para ma już przekład każdego dokumentu,
i wtedy zamyka oba pody — inaczej pody liczyłyby dalej to samo i płaciłoby się za nic.
Zamyka też pod przekładu przez angielski (paczka 81), gdy ma wszystkie dokumenty, oraz
wszystkie pody, gdy saldo RunPod spadnie poniżej progu. Gdy nie ma już otwartego poda,
wstawia do biblioteki przekłady, które przeszły sprawdzian, i tytuły piśmiennictwa, po czym
kończy pracę. Najdłużej 4 godziny.

    nohup python-lex baza/tlumaczenie/straz_podow.py > straz.log 2>&1 &
"""
from __future__ import annotations

import fcntl
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import druga_strona
import pody

PROG_SALDA = 4.0
KORZEN = Path(__file__).resolve().parents[2]
PY = "/danaco/programy/bin/python-lex"


def saldo() -> float | None:
    klucz = pody.KLUCZ_API.read_text(encoding="utf-8").strip()
    zad = urllib.request.Request(
        "https://api.runpod.io/graphql", method="POST",
        data=json.dumps({"query": "query { myself { clientBalance } }"}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {klucz}", "User-Agent": pody.PODPIS})
    try:
        with urllib.request.urlopen(zad, timeout=30) as o:
            return float(json.loads(o.read().decode())["data"]["myself"]["clientBalance"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def otwarte() -> list[int]:
    return [int(n) for n, w in pody.wczytaj_stan().items() if not w.get("zamkniety")]


def postep() -> dict[int, int]:
    """Ile dokumentów ma przekład — para po parze (i paczka 81)."""
    wynik = {}
    for nr in pody.zakres("61-75"):
        wynik[nr] = len(set(druga_strona.ids(pody.KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl"))
                        | set(druga_strona.ids(pody.KATALOG / "wyniki" / f"wynik-{nr + 100:02d}.jsonl")))
    wynik[81] = len(set(druga_strona.ids(pody.KATALOG / "wyniki" / "wynik-81.jsonl")))
    return wynik


def main() -> int:
    start = time.time()
    # Przestój: para bez nowego przekładu przez 10 minut (np. bieg zatrzymany razem z sesją)
    # nie może trzymać otwartych podów — zamyka się je, żeby nie płacić za bezczynność.
    ostatni, zmiana = postep(), {n: time.time() for n in list(pody.zakres("61-75")) + [81]}
    while time.time() - start < 4 * 3600:
        try:
            druga_strona.stan(pody.zakres("61-75"), zamknij=True)
            teraz = postep()
            for nr, n in teraz.items():
                if n != ostatni.get(nr):
                    ostatni[nr], zmiana[nr] = n, time.time()
                elif time.time() - zmiana[nr] > 600:
                    stan = pody.wczytaj_stan()
                    for p in ([druga_strona.POD_PACZKI.get(nr, nr), nr + 100] if nr != 81 else [81]):
                        if str(p) in stan and not stan[str(p)].get("zamkniety"):
                            print(f"przestój paczki {nr} — zamykam pod {p}", flush=True)
                            pody.zamknij([p])
            gotowe81 = druga_strona.ids(pody.KATALOG / "wyniki" / "wynik-81.jsonl")
            if len(set(gotowe81)) >= len(druga_strona.ids(pody.KATALOG / "paczki" / "paczka-81.jsonl")) \
                    and 81 in otwarte():
                pody.zamknij([81])
            s = saldo()
            print(time.strftime("%H:%M:%S"), "saldo", s, "otwarte pody", otwarte(), flush=True)
            if s is not None and s < PROG_SALDA:
                print("saldo poniżej progu — zamykam wszystkie pody", flush=True)
                pody.zamknij(otwarte())
        except Exception as blad:  # noqa: BLE001 — straż ma trwać mimo pojedynczych błędów sieci
            print("błąd:", blad, flush=True)
        if not [n for n in otwarte() if n not in (89, 90, 92)]:
            break
        time.sleep(60)
    zamek = open(pody.KATALOG / ".straz.lock", "w")  # noqa: SIM115 — trzymany do końca procesu
    fcntl.flock(zamek, fcntl.LOCK_EX)
    for polecenie in (
        [PY, "baza/tlumaczenie/wstaw_tlumaczenia.py", "--paczki", "61-75,161-175", "--wykonaj"],
        [PY, "baza/tlumaczenie/tytuly_pismiennictwa.py", "--pody", "0", "--wykonaj"],
    ):
        print("uruchamiam:", " ".join(polecenie), flush=True)
        subprocess.run(polecenie, cwd=KORZEN, check=False)
    print("koniec straży", time.strftime("%H:%M:%S"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
