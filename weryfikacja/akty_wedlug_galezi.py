#!/usr/bin/env python3
"""Danaco LEX — ktore akty powoluja orzeczenia kazdej galezi.

Drugi poziom slownika ma byc wyprowadzony z danych, a nie z podrecznika.
Najmocniejszy slad tego, o czym sprawa naprawde jest, niesie przepis, ktory sad
w niej stosuje: 17,4 mln powiazan orzeczenie-przepis to zapis tego, co sady
rzeczywiscie powoluja, a nie to, co ktos uwaza za wazne. Ten skrypt liczy
rozklad powolanych aktow w kazdej galezi; dziedziny powstaja potem z grup
aktow, ktore w tym rozkladzie stoja obok siebie.

Wynik: rozklad-aktow-galezie.json — na galaz lista aktow z liczba powolan
i liczba roznych orzeczen, ktore je powoluja.
"""
from __future__ import annotations

import glob
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

PROJEKT = Path("/danaco/projekty/danaco-lex")
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")


def main() -> None:
    # galaz per orzeczenie trzymamy w liscie indeksowanej identyfikatorem,
    # bo slownik na 3,18 mln kluczy to kilkaset megabajtow bez potrzeby
    kody: dict[str, int] = {}
    nazwy: list[str] = []
    galaz_po_id: list[int] = [0] * 3_200_000
    proc = subprocess.Popen(
        ["zstd", "-dc", str(PROJEKT / "zrodla/03-orzecznictwo/pomocnicze/galezie-orzeczen.jsonl.zst")],
        stdout=subprocess.PIPE)
    for surowa in proc.stdout:
        if not surowa.strip():
            continue
        d = json.loads(surowa.decode("utf-8"))
        g = d.get("galaz") or "_nieprzypisane"
        if g not in kody:
            kody[g] = len(nazwy) + 1
            nazwy.append(g)
        if d["id"] < len(galaz_po_id):
            galaz_po_id[d["id"]] = kody[g]
    proc.stdout.close()
    proc.wait()
    print(f"galezi: {len(nazwy)}", flush=True)

    powolania: dict[int, Counter] = defaultdict(Counter)
    orzeczen: dict[int, set] = defaultdict(set)
    n = 0
    for plik in sorted(glob.glob(str(
            PROJEKT / "zrodla/03-orzecznictwo/powiazania/orzeczenie_przepisy.*.jsonl.zst"))):
        proc = subprocess.Popen(["zstd", "-dc", plik], stdout=subprocess.PIPE)
        for surowa in proc.stdout:
            if not surowa.strip():
                continue
            d = json.loads(surowa.decode("utf-8"))
            n += 1
            oid = d.get("orzeczenie_id")
            skrot = d.get("akt_skrot")
            if not skrot or oid is None or oid >= len(galaz_po_id):
                continue
            g = galaz_po_id[oid]
            if not g:
                continue
            powolania[g][skrot] += 1
            orzeczen[g].add((skrot, oid))
    print(f"powiazan przeczytanych: {n}", flush=True)

    # liczba roznych orzeczen powolujacych dany akt liczy sie inaczej niz liczba
    # powolan: jedno orzeczenie potrafi powolac ten sam artykul dwadziescia razy
    rozne: dict[int, Counter] = defaultdict(Counter)
    for g, pary in orzeczen.items():
        for skrot, _oid in pary:
            rozne[g][skrot] += 1

    wynik = {}
    for g, licznik in powolania.items():
        nazwa = nazwy[g - 1]
        wynik[nazwa] = [
            {"akt_skrot": s, "powolan": ile, "orzeczen": rozne[g][s]}
            for s, ile in licznik.most_common(150)
        ]
    (ROBOCZY / "rozklad-aktow-galezie.json").write_text(
        json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    print("gotowe", flush=True)


if __name__ == "__main__":
    main()
