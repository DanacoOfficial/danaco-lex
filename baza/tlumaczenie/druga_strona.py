#!/usr/bin/env python3
"""Druga strona paczki: szybsze pody tłumaczą te same paczki od końca, pierwsze — od początku.

Bieg paczki idzie dokument po dokumencie od początku pliku. Żeby go przyspieszyć bez
zatrzymywania, drugi pod dostaje paczkę lustrzaną: dokumenty jeszcze nieprzetłumaczone,
w odwrotnej kolejności (paczka NN → NN+100). Gdy oba biegi się spotkają, każdy dokument ma
przekład w jednym z dwóch wyników — oba pody można wtedy zamknąć. `wstaw_tlumaczenia.py`
czyta oba wyniki; dokument przetłumaczony dwa razy wchodzi raz.

    python-lex baza/tlumaczenie/druga_strona.py paczki --z 61-75
    python-lex baza/tlumaczenie/druga_strona.py stan --z 61-75
    python-lex baza/tlumaczenie/druga_strona.py zamknij --z 61-75   # pary, które mają już wszystko
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody

LUSTRO = 100
# Paczka 75 idzie na podzie założonym dla próby modelu (91), nie na własnym.
POD_PACZKI = {75: 91}


def ids(plik: Path) -> list[str]:
    if not plik.exists():
        return []
    return [json.loads(w)["id"] for w in plik.read_text(encoding="utf-8").splitlines() if w.strip()]


def paczki(zakres: list[int]) -> None:
    for nr in zakres:
        gotowe = set(ids(pody.KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl"))
        wiersze = [w for w in (pody.KATALOG / "paczki" / f"paczka-{nr:02d}.jsonl").read_text(
            encoding="utf-8").splitlines() if w.strip() and json.loads(w)["id"] not in gotowe]
        (pody.KATALOG / "paczki" / f"paczka-{nr + LUSTRO:02d}.jsonl").write_text(
            "\n".join(reversed(wiersze)) + "\n", encoding="utf-8")
        print(f"paczka {nr + LUSTRO}: {len(wiersze)} dokumentów od końca paczki {nr}")


def stan(zakres: list[int], zamknij: bool) -> None:
    stan_podow = pody.wczytaj_stan()
    for nr in zakres:
        wszystkie = ids(pody.KATALOG / "paczki" / f"paczka-{nr:02d}.jsonl")
        a = set(ids(pody.KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl"))
        b = set(ids(pody.KATALOG / "wyniki" / f"wynik-{nr + LUSTRO:02d}.jsonl"))
        brakujace = set(wszystkie) - a - b
        # Dokument, którego bieg nie przetłumaczył (bledy-NN.jsonl), nie przyjdzie już z tej pary —
        # idzie do poprawek (poprawki.py); para z samymi takimi brakami jest skończona.
        bledy = set(ids(pody.KATALOG / "wyniki" / f"bledy-{nr:02d}.jsonl")) | set(
            ids(pody.KATALOG / "wyniki" / f"bledy-{nr + LUSTRO:02d}.jsonl"))
        brak = len(brakujace)
        print(f"paczka {nr}: {len(wszystkie)} dok., od początku {len(a)}, od końca {len(b)}, "
              f"wspólnych {len(a & b)}, brak {brak}")
        if zamknij and brakujace <= bledy:
            for p in (POD_PACZKI.get(nr, nr), nr + LUSTRO):
                if str(p) in stan_podow and not stan_podow[str(p)].get("zamkniety"):
                    pody.zamknij([p])


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("polecenie", choices=["paczki", "stan", "zamknij"])
    a.add_argument("--z", default="61-75")
    arg = a.parse_args()
    zakres = pody.zakres(arg.z)
    if arg.polecenie == "paczki":
        paczki(zakres)
    else:
        stan(zakres, arg.polecenie == "zamknij")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
