#!/usr/bin/env python3
"""Etap 0 — wycinek wykazu dla WSA i NSA oraz spis stanu przed usunięciem.

Wykaz ma 2,5 GB i 3 mln wierszy wszystkich organów. Kolejne etapy potrzebują tylko
pozycji WSA i NSA, więc raz je wycinamy (pełne wiersze, bajt w bajt) i liczymy stan
wyjściowy: organ wykazu × katalog pliku treści. Ten spis jest punktem odniesienia
rachunku „przed = po + usunięte", dlatego powstaje przed jakąkolwiek zmianą.
"""

import json
import sys
from collections import Counter

sys.path.insert(0, __import__("os").path.dirname(__file__))
from wspolne_dup import ORGANY, ROBOCZE, WYKAZ, wiersze_pliku  # noqa: E402


def main():
    # przyrostek: "" dla stanu przed usunięciem, "-po" dla kontroli końcowej
    przyrostek = sys.argv[1] if len(sys.argv) > 1 else ""
    licz = Counter()
    organ_plik = Counter()
    sady = Counter()
    dupl = Counter()
    wiersze_wykazu = 0
    with open(f"{ROBOCZE}/wykaz-WSA-NSA{przyrostek}.jsonl", "wb") as wy:
        for w in wiersze_pliku(WYKAZ):
            wiersze_wykazu += 1
            if not w.strip():
                licz["pustych_wierszy"] += 1
                continue
            # Szybki filtr bajtowy przed parsowaniem: organ albo katalog pliku.
            if not (b'"WSA' in w or b'"NSA' in w):
                continue
            r = json.loads(w)
            organ = r.get("organ")
            katalog = (r.get("plik") or "").split("/", 1)[0]
            if organ not in ORGANY and katalog not in ORGANY:
                continue
            organ_plik[f"{organ}|{katalog}"] += 1
            licz[f"rocznik_pliku|{r.get('plik')}"] += 1
            if organ in ORGANY:
                sady[f"{organ}|{r.get('sad')}"] += 1
                dupl[f"{organ}|{r.get('rodzaj_duplikatu')}"] += 1
                if r.get("danaco_id") is None:
                    licz[f"{organ}_bez_danaco_id"] += 1
            wy.write(w + b"\n")
    wynik = {
        "wierszy_wykazu": wiersze_wykazu,
        "organ_wykazu|katalog_pliku": dict(organ_plik.most_common()),
        "rodzaj_duplikatu": dict(dupl.most_common()),
        "liczniki": dict(licz),
        "sady_najczestsze": dict(sady.most_common(80)),
        "sadow_roznych": len(sady),
    }
    with open(f"{ROBOCZE}/etap0-spis{przyrostek}.json", "w", encoding="utf-8") as f:
        json.dump(wynik, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in wynik.items() if k != "sady_najczestsze"},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
