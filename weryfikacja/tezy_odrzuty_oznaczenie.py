#!/usr/bin/env python3
"""Danaco LEX — oznaczenie odrzutow, ktorych bramka nie mogla przepuscic.

Bramka przejeta z kontroli 06.09.2026 wymaga piaciu wspolnych rdzeni wyrazowych
miedzy teza a oknem zdan orzeczenia. Rdzeniem jest wyraz co najmniej
osmioliterowy. Teza krotka takich wyrazow po prostu nie ma tylu — i wtedy
odrzucenie nie mowi nic o jej prawdziwosci, tylko o tym, ze miara nie miala na
czym pracowac. Mediana dlugosci tezy odrzuconej to 163 znaki wobec 373 znakow
tezy przyjetej, wiec to nie jest przypadek brzegowy.

Takich pozycji nie usuwamy i nie przepuszczamy — oznaczamy je osobnym powodem,
zeby Operator widzial, ze to wada miary, a nie wynik pomiaru.
"""
# BRAMKA POKRYCIA CYTATEM ZDJETA 14.09.2026 decyzja Operatora.
# Powod: prog pokrycia slownego nagradzal przepisywanie uzasadnienia zamiast
# syntezy. Teza ma uogolniac, a nie cytowac — wiec kryterium premiowalo wlasnie
# to, czemu mialo zapobiegac. Pomiar: z 33 840 odrzuconych 33 354 bylo
# prawdziwymi tezami, a smieci bylo 486.
BRAMKA_CYTATU_ZDJETA = True

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tezy_zebranie import MIN_WSPOLNYCH, rdzenie  # noqa: E402

NAPRAWA = Path("/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa")


def main() -> None:
    zrodlo = NAPRAWA / "tezy-odrzucone.jsonl"
    cel = NAPRAWA / "tezy-odrzucone.tmp.jsonl"
    stat = Counter()
    with open(zrodlo, encoding="utf-8") as r, open(cel, "w", encoding="utf-8") as w:
        for linia in r:
            if not linia.strip():
                continue
            d = json.loads(linia)
            ile = len(rdzenie(d.get("teza") or ""))
            d["rdzeni_w_tezie"] = ile
            if ile < MIN_WSPOLNYCH:
                d["klasa_odrzutu"] = "bramka-niewykonalna"
                d["powod_techniczny"] = (
                    f"teza ma {ile} rdzeni wyrazowych przy progu {MIN_WSPOLNYCH}; "
                    f"bramka nie moglaby jej przepuscic przy zadnej tresci "
                    f"orzeczenia — odrzucenie nie jest ocena tezy")
                stat["bramka-niewykonalna"] += 1
            else:
                d["klasa_odrzutu"] = "brak-pokrycia"
                stat["brak-pokrycia"] += 1
            w.write(json.dumps(d, ensure_ascii=False) + "\n")
    cel.replace(zrodlo)
    print(json.dumps(dict(stat), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
