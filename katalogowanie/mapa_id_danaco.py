#!/usr/bin/env python3
"""Buduje mapę stare `id` -> `danaco_id` z wykazu orzeczeń (strumieniowo).

Klucze obce w powiązaniach (N14-v1/powiazania-v2) i w grafie cytowań to STARE
`id` z bazy zastanej, nie `danaco_id`. Wiersze bez któregoś z pól (np. nowe
pozycje N12 bez starego `id`) są pomijane. Wynik: TSV `id<TAB>danaco_id`,
zapisywany najpierw do pliku tymczasowego, a po zakończeniu przemianowany.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
WYCIAG = KORZEN / "zrodla" / "wyciag"
WEJSCIE = WYCIAG / "orzeczenia-wykaz-v3.jsonl"
WYJSCIE = WYCIAG / "mapa-id-danaco.tsv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wejscie", type=Path, default=WEJSCIE)
    parser.add_argument("--wyjscie", type=Path, default=WYJSCIE)
    args = parser.parse_args()

    if not args.wejscie.exists():
        sys.exit(f"Brak pliku wejściowego: {args.wejscie}")

    tymczasowy = args.wyjscie.with_suffix(".tsv.czesc")
    wierszy = par = bez_id = bez_danaco = 0
    with args.wejscie.open("rb") as zrodlo, tymczasowy.open("w", encoding="utf-8") as cel:
        cel.write("id\tdanaco_id\n")
        for linia in zrodlo:
            wierszy += 1
            if b'"id":' not in linia:
                bez_id += 1
                continue
            rekord = json.loads(linia)
            stare = rekord.get("id")
            nowe = rekord.get("danaco_id")
            if stare is None:
                bez_id += 1
                continue
            if nowe is None:
                bez_danaco += 1
                continue
            cel.write(f"{stare}\t{nowe}\n")
            par += 1
            if par % 500_000 == 0:
                print(f"  ... {par} par / {wierszy} wierszy", flush=True)
    tymczasowy.replace(args.wyjscie)
    print(
        f"Gotowe: {args.wyjscie}\n"
        f"  wierszy wejścia: {wierszy}\n"
        f"  par id->danaco_id: {par}\n"
        f"  pominięte bez id: {bez_id}\n"
        f"  pominięte bez danaco_id: {bez_danaco}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
