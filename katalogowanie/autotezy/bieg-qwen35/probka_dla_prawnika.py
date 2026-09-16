#!/usr/bin/env python3
"""Próbka tez do oceny prawnika — warstwowana po szczeblu sądu, z fragmentem uzasadnienia.

Losuje po 10 tez z każdego szczebla (rejonowy, okręgowy, apelacyjny, SN) i 8 odmów
„brak podstawy”, dokleja początek rozważań prawnych z paczki, żeby prawnik mógł ocenić
trafność przepisu i brak halucynacji bez szukania orzeczenia. Pisze
`PROBKA-DO-OCENY-PRAWNIKA.md` z polem oceny przy każdej pozycji. Ziarno w argumencie
pozwala odtworzyć tę samą próbkę.

    python3 katalogowanie/autotezy/bieg-qwen35/probka_dla_prawnika.py --ziarno 20260915
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import random
import re
import subprocess

TU = pathlib.Path(__file__).resolve().parent
PACZKI = TU.parents[2] / "zrodla" / "wyciag" / "tezy-paczki-v2"
WYJSCIE = TU / "PROBKA-DO-OCENY-PRAWNIKA.md"
SZCZEBLE = {"rejonowy": "Sąd rejonowy", "okregowy": "Sąd okręgowy", "apelacyjny": "Sąd apelacyjny",
            "najwyzszy": "Sąd Najwyższy"}
ROZWAZANIA = re.compile(r"(zważył[,:]?|Rozważania|Ocena prawna|U\s*Z\s*A\s*S\s*A\s*D\s*N\s*I\s*E\s*N\s*I\s*E)", re.IGNORECASE)


def wczytaj_paczki(numery: set[int]) -> dict[int, dict]:
    wynik = {}
    for nr in sorted(numery):
        tekst = subprocess.run(["zstd", "-dc", str(PACZKI / f"paczka-{nr:04d}.jsonl.zst")],
                               capture_output=True, check=True).stdout.decode("utf-8")
        for linia in tekst.splitlines():
            r = json.loads(linia)
            wynik[r["danaco_id"]] = r
    return wynik


def fragment(tekst: str, dlugosc: int = 900) -> str:
    m = ROZWAZANIA.search(tekst)
    poczatek = m.end() if m else max(0, len(tekst) // 3)
    return re.sub(r"\s+", " ", tekst[poczatek:poczatek + dlugosc]).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ziarno", type=int, default=20260915)
    ap.add_argument("--na-szczebel", type=int, default=10)
    ap.add_argument("--odmow", type=int, default=8)
    a = ap.parse_args()

    rekordy = [json.loads(linia) for plik in sorted((TU / "wyniki").glob("tezy-*.jsonl"))
               for linia in plik.read_text(encoding="utf-8").splitlines() if linia.strip()]
    paczki = wczytaj_paczki({r["paczka"] for r in rekordy})
    los = random.Random(a.ziarno)
    wg_szczebla = collections.defaultdict(list)
    for r in rekordy:
        if r["status"] == "gotowa" and r["danaco_id"] in paczki:
            wg_szczebla[paczki[r["danaco_id"]]["szczebel"]].append(r)
    odmowy = [r for r in rekordy if r["status"] == "BRAK_PODSTAWY" and r["danaco_id"] in paczki]

    linie = ["# Próbka tez do oceny prawnika", "",
             (f"Losowanie z {len(rekordy)} wyników (ziarno {a.ziarno}). Przy każdej pozycji: ocena "
             "(dobra / do poprawy / zła) i uwaga — czy przepis jest właściwy, czy teza nie dopowiada treści, "
             "czy nie przepisuje uzasadnienia."), ""]
    numer = 0
    for klucz, nazwa in SZCZEBLE.items():
        linie += [f"## {nazwa}", ""]
        for r in los.sample(wg_szczebla[klucz], min(a.na_szczebel, len(wg_szczebla[klucz]))):
            numer += 1
            p = paczki[r["danaco_id"]]
            linie += [f"### {numer}. {p['sygnatura']} — {p['sad']}, {p['data_wyroku']}, {p['rodzaj']}", "",
                      f"**{r.get('jednostka_redakcyjna')} — {r.get('akt_prawny')}**", "", r.get("teza") or "", "",
                      f"> Fragment uzasadnienia: {fragment(p['tekst'])} …", "",
                      "Ocena: ______ Uwaga: ______", ""]
    linie += ["## Odmowy „brak podstawy”", ""]
    for r in los.sample(odmowy, min(a.odmow, len(odmowy))):
        numer += 1
        p = paczki[r["danaco_id"]]
        linie += [f"### {numer}. {p['sygnatura']} — {p['sad']}, {p['data_wyroku']}, {p['rodzaj']}", "",
                  f"**Powód odmowy:** {r.get('powod') or ''}", "",
                  f"> Fragment uzasadnienia: {fragment(p['tekst'])} …", "",
                  "Czy odmowa słuszna: ______", ""]
    WYJSCIE.write_text("\n".join(linie) + "\n", encoding="utf-8")
    print(WYJSCIE, numer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
