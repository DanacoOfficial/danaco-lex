#!/usr/bin/env python3
"""Danaco LEX — dowiazanie tez do orzeczen i uzupelnienie metryki.

Dwa braki zostaly po zebraniu tez. Tezy z Portalu Orzeczen nios sygnature, ale
nie identyfikator naszego orzeczenia — bez niego teza nie wyswietli sie przy
wyroku. Tezy z maszyn GPU maja identyfikator, ale nie maja sadu ani daty, bo
plik wynikowy ich nie zawieral. Oba braki domykamy z indeksu orzeczen.

Sygnatura nie jest kluczem jednoznacznym: ta sama sygnatura wraca w roznych
sadach, bo kazdy sad numeruje sprawy od poczatku roku. Dlatego przy kilku
kandydatach rozstrzyga data orzeczenia, a gdy i ona nie rozstrzyga — pozycja
dostaje status wieloznaczny z liczba kandydatow, nie losowy identyfikator.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

NAPRAWA = Path("/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa")
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")


def main() -> None:
    con = sqlite3.connect(f"file:{ROBOCZY / 'idx-orz.sqlite'}?mode=ro", uri=True)
    kur = con.cursor()
    stat = Counter()
    zrodlo = NAPRAWA / "tezy-zebrane.jsonl"
    cel = NAPRAWA / "tezy-zebrane.tmp.jsonl"

    # metryka orzeczen dla tez, ktore maja identyfikator, ale nie maja sadu
    with open(zrodlo, encoding="utf-8") as r, open(cel, "w", encoding="utf-8") as w:
        for linia in r:
            d = json.loads(linia)
            if d.get("danaco_id") and not d.get("sad"):
                wiersz = kur.execute(
                    "SELECT sad_norm, data_wyroku, rodzaj, dziedzina FROM orz"
                    " WHERE danaco_id = ?", (d["danaco_id"],)).fetchone()
                if wiersz:
                    d["sad"], d["data"], d["rodzaj"], d["dziedzina"] = wiersz
                    stat["uzupelniona-metryka"] += 1
            elif d.get("danaco_id") is None and d.get("sygnatura"):
                syg = " ".join(d["sygnatura"].split()).upper()
                kand = kur.execute(
                    "SELECT danaco_id, data_wyroku, sad_norm, dziedzina FROM orz"
                    " WHERE sygnatura_norm = ?", (syg,)).fetchall()
                if not kand:
                    d["dowiazanie"] = "brak"
                    d["powod_dowiazania"] = (
                        "sygnatury nie ma w zbiorze 3 181 383 orzeczen — "
                        "orzeczenie z Portalu nie zostalo jeszcze pobrane")
                    stat["bez-dowiazania"] += 1
                else:
                    pasuje = [k for k in kand if k[1] == d.get("data")] or kand
                    if len(pasuje) == 1:
                        d["danaco_id"] = pasuje[0][0]
                        d["sad"] = pasuje[0][2]
                        d["dziedzina"] = pasuje[0][3]
                        d["dowiazanie"] = ("sygnatura i data" if len(kand) > 1
                                           else "sygnatura")
                        stat["dowiazane"] += 1
                    else:
                        d["dowiazanie"] = "wieloznaczne"
                        d["powod_dowiazania"] = (
                            f"sygnature '{d['sygnatura']}' nosi {len(kand)} "
                            f"orzeczen, data nie rozstrzyga")
                        d["kandydatow"] = len(kand)
                        stat["wieloznaczne"] += 1
            w.write(json.dumps(d, ensure_ascii=False) + "\n")
    cel.replace(zrodlo)
    print(json.dumps(dict(stat), ensure_ascii=False, indent=2))
    (ROBOCZY / "stat-dowiazanie.json").write_text(
        json.dumps(dict(stat), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
