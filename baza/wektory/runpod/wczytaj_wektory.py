#!/usr/bin/env python3
"""Zlozenie wektorow z podow z ladunkami punktow i zapis do Qdranta.

Pod liczy sam wektor; ladunek punktu (etykieta, adres, skrot, ELI) zostal na
serwerze. Laczymy po numerze DanacoLex i wysylamy komplet do kolekcji.

    python3 baza/wektory/runpod/wczytaj_wektory.py --czesc 00
"""
from __future__ import annotations

import argparse
import json
import pathlib

import requests

KORZEN = pathlib.Path(__file__).resolve().parents[3]
KATALOG = KORZEN / "zrodla/wyciag/wektory-v2-podzial"
QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_przepisy_v2"
WSAD = 256


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--czesc", required=True)
    ap.add_argument("--katalog", default=str(KATALOG))
    a = ap.parse_args()
    katalog = pathlib.Path(a.katalog)

    ladunki = {}
    for wiersz in katalog.joinpath(f"ladunki-{a.czesc}.jsonl").open(encoding="utf-8"):
        p = json.loads(wiersz)
        ladunki[p["id"]] = p
    plik_wektorow = katalog / f"wektory-{a.czesc}.jsonl"
    bufor, wyslane, bez_ladunku = [], 0, 0
    for wiersz in plik_wektorow.open(encoding="utf-8"):
        w = json.loads(wiersz)
        punkt = ladunki.get(w["nr"])
        if punkt is None:
            bez_ladunku += 1
            continue
        punkt = dict(punkt)
        punkt["vector"] = w["v"]
        bufor.append(punkt)
        if len(bufor) >= WSAD:
            odp = requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=false",
                               json={"points": bufor}, timeout=180)
            if odp.status_code != 200:
                raise SystemExit(f"Qdrant odmowil: {odp.status_code} {odp.text[:200]}")
            wyslane += len(bufor)
            bufor = []
    if bufor:
        odp = requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=true",
                           json={"points": bufor}, timeout=180)
        if odp.status_code != 200:
            raise SystemExit(f"Qdrant odmowil: {odp.status_code} {odp.text[:200]}")
        wyslane += len(bufor)
    print(json.dumps({"czesc": a.czesc, "wyslanych": wyslane,
                      "bez_ladunku": bez_ladunku}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
