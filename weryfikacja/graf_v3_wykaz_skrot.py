#!/usr/bin/env python3
"""Krok 2 naprawy N16: skrot metadanych wykazu orzeczen do rozstrzygania niejednoznacznosci.

Wykaz v2 ma 2,2 GB i jest czytany wylacznie do odczytu. Zapisuje plik rozdzielany znakiem
tabulacji: danaco_id, organ, sad, wydzial, rodzaj, data_wyroku, galaz, sygnatura_norm.
Kolejne kroki wczytuja go do pamieci — jest o rzad wielkosci mniejszy od wykazu.
"""
import json
import os

WYKAZ = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus-wykaz-v2.jsonl"
ROBOCZY = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/n16"
POLA = ("organ", "sad", "wydzial", "rodzaj", "data_wyroku", "galaz", "sygnatura_norm")


def main():
    os.makedirs(ROBOCZY, exist_ok=True)
    wierszy = 0
    with open(WYKAZ, "r", encoding="utf-8") as we, open(os.path.join(ROBOCZY, "wykaz-skrot.tsv"), "w", encoding="utf-8") as wy:
        for w in we:
            if not w.strip():
                continue
            r = json.loads(w)
            wartosci = [str(r.get("danaco_id"))]
            for p in POLA:
                v = r.get(p)
                wartosci.append("" if v is None else str(v).replace("\t", " ").replace("\n", " "))
            wy.write("\t".join(wartosci) + "\n")
            wierszy += 1
    print(json.dumps({"rekordow_wykazu": wierszy}, ensure_ascii=False))


if __name__ == "__main__":
    main()
