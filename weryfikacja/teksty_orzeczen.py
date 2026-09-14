#!/usr/bin/env python3
"""Danaco LEX — wyciagniecie tresci orzeczen dla wskazanych identyfikatorow.

Bramka cytatu porownuje teze z trescia orzeczenia, wiec tresc musi byc pod reka.
Trzymanie w pamieci calego wyciagu (9,5 GB spakowane) jest niewykonalne, a
czytanie go osobno dla kazdej tezy — kilkadziesiat tysiecy przebiegow. Dlatego
raz przechodzimy po wyciagu i zapisujemy tylko te orzeczenia, ktorych dotycza
tezy poddawane bramce.

Uzycie: teksty_orzeczen.py <plik-z-id.json> <plik-wyjsciowy.jsonl> [katalog]
"""
from __future__ import annotations

import glob
import json
import multiprocessing as mp
import subprocess
import sys
from pathlib import Path

WYCIAG_ORZ = Path("/danaco/projekty/danaco-lex/zrodla/wyciag/orzeczenia")
ZBIOR: set[int] = set()


def start(ids: set[int]) -> None:
    global ZBIOR
    ZBIOR = ids


def przetworz(zadanie: tuple[str, int, str]) -> int:
    plik, nr, katalog = zadanie
    ile = 0
    with open(Path(katalog) / f"tekst-{nr:04d}.jsonl", "w", encoding="utf-8") as w:
        proc = subprocess.Popen(["zstd", "-dc", plik], stdout=subprocess.PIPE)
        for surowa in proc.stdout:
            if not surowa.strip():
                continue
            d = json.loads(surowa.decode("utf-8"))
            if d.get("danaco_id") in ZBIOR and d.get("tekst"):
                ile += 1
                w.write(json.dumps({
                    "danaco_id": d["danaco_id"], "sygnatura": d.get("sygnatura"),
                    "sad_norm": d.get("sad_norm"), "rodzaj": d.get("rodzaj"),
                    "data_wyroku": d.get("data_wyroku"), "tekst": d["tekst"],
                }, ensure_ascii=False) + "\n")
        proc.stdout.close()
        proc.wait()
    return ile


def main() -> None:
    ids = set(json.loads(Path(sys.argv[1]).read_text()))
    cel = Path(sys.argv[2])
    rob = Path(sys.argv[3] if len(sys.argv) > 3 else "/tmp/danaco-teksty")
    rob.mkdir(parents=True, exist_ok=True)
    pliki = sorted(glob.glob(str(WYCIAG_ORZ / "*" / "*.jsonl.zst")))
    zadania = [(p, i, str(rob)) for i, p in enumerate(pliki)]
    razem = 0
    with mp.Pool(8, initializer=start, initargs=(ids,)) as pula:
        for ile in pula.imap_unordered(przetworz, zadania):
            razem += ile
    with open(cel, "w", encoding="utf-8") as w:
        for czesc in sorted(rob.glob("tekst-[0-9]*.jsonl")):
            with open(czesc, encoding="utf-8") as r:
                for linia in r:
                    w.write(linia)
            czesc.unlink()
    print(f"zadanych id: {len(ids)}, znalezionych tresci: {razem}", flush=True)


if __name__ == "__main__":
    main()
