#!/usr/bin/env python3
"""Usuwa zdublowane punkty przepisów — ten sam akt pod dwoma zapisami skrótu.

Pomiar 15.09.2026: 5 616 nadmiarowych punktów z 62 358 (9 %). To ten sam przepis
(ten sam ELI i numer) wpisany raz pod skrótem kodeksowym („UDIP"), raz pod nazwą
rozwiniętą („USTAWA-O-DOSTEPIE-DO-INFORMACJI-PUBLICZNEJ"). W wynikach dawało to
podwojone trafienia. Zostaje wpis o krótszym skrócie; nadmiarowe punkty znikają
z Qdranta, a plik etykiet i indeks dosłowny są przebudowywane.
"""
import json
import sys
from pathlib import Path

import requests

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla" / "wyciag" / "wektory"
Q = "http://127.0.0.1:6333"
PLIK = W / "etykiety-przepisy.jsonl"


def main() -> int:
    rek = [json.loads(l) for l in PLIK.open(encoding="utf-8") if l.strip()]
    grupy: dict[str, list] = {}
    for r in rek:
        grupy.setdefault(r["etykieta"].lower(), []).append(r)
    zostaw, usun = [], []
    for wpisy in grupy.values():
        if len(wpisy) == 1:
            zostaw.append(wpisy[0])
            continue
        # krótszy skrót aktu jest kanoniczny; przy remisie niższy identyfikator
        wpisy.sort(key=lambda r: (len(r.get("akt") or ""), r["id"]))
        zostaw.append(wpisy[0])
        usun += [r["id"] for r in wpisy[1:]]
    print(f"etykiet przed: {len(rek)}, zostaje: {len(zostaw)}, usuwanych punktów: {len(usun)}")
    if not usun:
        return 0
    kopia = PLIK.with_suffix(".jsonl.przed-dedup")
    if not kopia.exists():
        kopia.write_text(PLIK.read_text(encoding="utf-8"), encoding="utf-8")
    with PLIK.open("w", encoding="utf-8") as f:
        for r in zostaw:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for a in range(0, len(usun), 2000):
        r = requests.post(f"{Q}/collections/lex_przepisy/points/delete?wait=true",
                          json={"points": [int(x) for x in usun[a:a + 2000]]}, timeout=180)
        if r.status_code != 200:
            sys.exit(f"Qdrant odmówił usunięcia: {r.status_code} {r.text[:200]}")
        print(f"  usunięte {min(a + 2000, len(usun))}/{len(usun)}", flush=True)
    stan = requests.get(f"{Q}/collections/lex_przepisy", timeout=30).json()["result"]
    print(f"lex_przepisy po dedup: {stan['points_count']} punktów, status {stan['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
