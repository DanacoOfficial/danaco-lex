#!/usr/bin/env python3
"""Zakłada kolekcje lex_przepisy i lex_akty w Qdrant i zasila je wektorami BGE-M3.

Wejście: zrodla/wyciag/wektory/etykiety-{przepisy,akty}.jsonl + wektory-{...}.f32
(float32, 1024 wymiary, znormalizowane). Ładunek punktu wg planu rozdz. 12.2.
Idempotentny: ponowne uruchomienie nadpisuje punkty o tych samych identyfikatorach.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import requests

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla" / "wyciag" / "wektory"
QDRANT = "http://127.0.0.1:6333"
WYMIAR = 1024


def zaloz(nazwa: str) -> None:
    r = requests.put(f"{QDRANT}/collections/{nazwa}", json={
        "vectors": {"size": WYMIAR, "distance": "Cosine"},
        "optimizers_config": {"default_segment_number": 4},
        "hnsw_config": {"m": 16, "ef_construct": 128},
    }, timeout=60)
    if r.status_code not in (200, 409):
        sys.exit(f"Qdrant odmówił założenia {nazwa}: {r.status_code} {r.text[:200]}")
    print(f"kolekcja {nazwa}: gotowa")


def zasil(nazwa: str, etykiety: Path, wektory: Path, wsad: int = 256) -> int:
    meta = [json.loads(l) for l in etykiety.open(encoding="utf-8") if l.strip()]
    surowe = np.fromfile(wektory, dtype=np.float32)
    n = surowe.size // WYMIAR
    if n < len(meta):
        print(f"UWAGA {nazwa}: wektorów {n}, etykiet {len(meta)} — zasilam tyle, ile policzone")
    v = surowe[: n * WYMIAR].reshape(n, WYMIAR)
    wyslane = 0
    for i in range(0, n, wsad):
        punkty = []
        for j in range(i, min(i + wsad, n)):
            m = meta[j]
            ladunek = {"etykieta": m["etykieta"], "znakow": m.get("znakow")}
            if nazwa == "lex_przepisy":
                ladunek |= {"akt": m.get("akt"), "oznaczenie": m.get("oznaczenie"),
                            "numer_kanon": m.get("numer_kanon"), "uchylony": m.get("uchylony")}
                pid = int(m["id"])
            else:
                ladunek |= {"eli": m.get("eli"), "typ": m.get("typ"), "rok": m.get("rok"),
                            "w_mocy": m.get("w_mocy")}
                pid = j + 1
            punkty.append({"id": pid, "vector": v[j].tolist(), "payload": ladunek})
        r = requests.put(f"{QDRANT}/collections/{nazwa}/points?wait=false",
                         json={"points": punkty}, timeout=120)
        if r.status_code != 200:
            sys.exit(f"Qdrant odmówił zapisu do {nazwa}: {r.status_code} {r.text[:200]}")
        wyslane += len(punkty)
        if (i // wsad) % 40 == 0:
            print(f"  {nazwa}: {wyslane}/{n}", flush=True)
    return wyslane


def main() -> int:
    p = argparse.ArgumentParser(description="Zakłada i zasila kolekcje wektorów LEX.")
    p.add_argument("--tylko", choices=["przepisy", "akty"], help="zasil jedną kolekcję")
    # v2 = etykiety z pełnym rozwinięciem nazwy aktu (katalogowanie/buduj_etykiety_v2.py);
    # inne pliki wejściowe, te same kolekcje — punkty nadpisują się po identyfikatorze
    p.add_argument("--v2", action="store_true",
                   help="bierz etykiety-*-v2.jsonl i wektory-*-v2.f32")
    a = p.parse_args()
    przyrostek = "-v2" if a.v2 else ""
    wynik = {}
    for krotka, kolekcja in (("przepisy", "lex_przepisy"), ("akty", "lex_akty")):
        if a.tylko and a.tylko != krotka:
            continue
        et = W / f"etykiety-{krotka}{przyrostek}.jsonl"
        wek = W / f"wektory-{krotka}{przyrostek}.f32"
        if not wek.exists():
            print(f"pomijam {kolekcja}: brak {wek.name} (wektory jeszcze się liczą)")
            continue
        zaloz(kolekcja)
        wynik[kolekcja] = zasil(kolekcja, et, wek)
    print(json.dumps(wynik, ensure_ascii=False))
    for k in wynik:
        r = requests.get(f"{QDRANT}/collections/{k}", timeout=30).json()
        print(k, "points_count =", r["result"]["points_count"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
