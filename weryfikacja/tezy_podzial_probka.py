#!/usr/bin/env python3
"""Danaco LEX — sprawdzenie podzialu teza / fragment uzasadnienia w obie strony.

Heurystyka kolejki przegladu (kolejka_tez_do_przegladu.py) dzieli zbior na
pozycje podejrzane o bycie wycietym fragmentem uzasadnienia i na pozycje bez
zastrzezen. Dotad nikt nie sprawdzil, czy ten podzial trafia — ani czy
podejrzane naprawde sa cytatem, ani czy czyste naprawde nim nie sa.

Miara rozstrzygajaca jest jedna: czy tekst tezy wystepuje doslownie w tresci
orzeczenia. Liczymy udzial osmiowyrazowych ciagow tezy obecnych w tekscie
orzeczenia (pokrycie doslowne). Od 0,80 w gore to przepisany fragment, ponizej
0,30 synteza, miedzy — tekst czesciowo przepisany.

Przebieg: probka warstwowa 300 pozycji (150 podejrzanych, 150 czystych),
wyciagniecie tresci orzeczen po danaco_id, porownanie, metryka.

Uzycie: tezy_podzial_probka.py [liczebnosc] [ziarno]
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kolejka_tez_do_przegladu import powody

PROJEKT = Path("/danaco/projekty/danaco-lex")
NAPRAWA = PROJEKT / "zrodla/wyciag/naprawa"
WEJSCIA = ["tezy-zebrane.jsonl", "tezy-przywrocone-po-zdjeciu-bramki.jsonl"]
ROBOCZY = Path("/danaco/uzytkownik/danaco-root/tmp/claude-1001/"
               "-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/"
               "scratchpad")
SHINGLE = 8
PROG_FRAGMENT = 0.80
PROG_SYNTEZA = 0.30

_NIESLOWO = re.compile(r"[^0-9a-ząćęłńóśźż]+")


def slowa(t: str) -> list[str]:
    return [s for s in _NIESLOWO.split((t or "").lower()) if s]


def ciagi(w: list[str], n: int = SHINGLE) -> set[str]:
    if len(w) <= n:
        return {" ".join(w)} if w else set()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def pokrycie(teza: str, tekst: str) -> float:
    ct = ciagi(slowa(teza))
    if not ct:
        return 0.0
    co = ciagi(slowa(tekst))
    return sum(1 for c in ct if c in co) / len(ct)


def klasa_pomiarowa(p: float) -> str:
    if p >= PROG_FRAGMENT:
        return "fragment-doslowny"
    if p < PROG_SYNTEZA:
        return "synteza"
    return "czesciowo-przepisana"


def probka(ile_na_warstwe: int, ziarno: int) -> list[dict]:
    los = random.Random(ziarno)
    zbiorniki: dict[str, list[dict]] = {"podejrzana": [], "czysta": []}
    widziane = Counter()
    for nazwa in WEJSCIA:
        sciezka = NAPRAWA / nazwa
        if not sciezka.exists():
            continue
        with open(sciezka, encoding="utf-8") as r:
            for linia in r:
                if not linia.strip():
                    continue
                d = json.loads(linia)
                if not d.get("danaco_id") or not (d.get("teza") or "").strip():
                    continue
                p = powody(d.get("teza"))
                warstwa = "podejrzana" if p else "czysta"
                widziane[warstwa] += 1
                zapis = {
                    "teza_id": d.get("teza_id"), "danaco_id": d["danaco_id"],
                    "pochodzenie": d.get("pochodzenie"), "teza": d["teza"],
                    "warstwa_heurystyki": warstwa, "powody_przegladu": p,
                    "plik_zrodlowy": nazwa,
                }
                zb = zbiorniki[warstwa]
                if len(zb) < ile_na_warstwe:
                    zb.append(zapis)
                else:
                    j = los.randrange(widziane[warstwa])
                    if j < ile_na_warstwe:
                        zb[j] = zapis
    print(json.dumps({k: v for k, v in widziane.items()}, ensure_ascii=False))
    return zbiorniki["podejrzana"] + zbiorniki["czysta"]


def main() -> None:
    ile = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    ziarno = int(sys.argv[2]) if len(sys.argv) > 2 else 20260914
    poz = probka(ile // 2, ziarno)

    ids = sorted({p["danaco_id"] for p in poz})
    plik_id = ROBOCZY / "podzial-id.json"
    plik_tekst = ROBOCZY / "podzial-teksty.jsonl"
    plik_id.write_text(json.dumps(ids), encoding="utf-8")
    teksty = {}
    if plik_tekst.exists():
        with open(plik_tekst, encoding="utf-8") as r:
            for linia in r:
                d = json.loads(linia)
                teksty[d["danaco_id"]] = d["tekst"]
    pokryte = len(set(ids) & set(teksty))
    if pokryte < 0.9 * len(ids):
        subprocess.run([sys.executable,
                        str(Path(__file__).parent / "teksty_orzeczen.py"),
                        str(plik_id), str(plik_tekst),
                        str(ROBOCZY / "teksty-podzial")], check=True)
        teksty = {}
        with open(plik_tekst, encoding="utf-8") as r:
            for linia in r:
                d = json.loads(linia)
                teksty[d["danaco_id"]] = d["tekst"]

    macierz = Counter()
    wg_pochodzenia: Counter = Counter()
    stat = Counter()
    wyniki = []
    for p in poz:
        tekst = teksty.get(p["danaco_id"])
        if not tekst:
            p["pomiar"] = "brak-tresci-orzeczenia"
            stat["bez-tresci"] += 1
        else:
            pok = pokrycie(p["teza"], tekst)
            p["pokrycie_doslowne"] = round(pok, 3)
            p["pomiar"] = klasa_pomiarowa(pok)
            macierz[(p["warstwa_heurystyki"], p["pomiar"])] += 1
            wg_pochodzenia[(p["pochodzenie"], p["pomiar"])] += 1
            stat["zmierzonych"] += 1
        wyniki.append(p)

    with open(NAPRAWA / "PROBKA-podzial-teza-fragment.jsonl", "w",
              encoding="utf-8") as w:
        for p in wyniki:
            w.write(json.dumps(p, ensure_ascii=False) + "\n")

    def ile(warstwa: str, pomiar: str) -> int:
        return macierz[(warstwa, pomiar)]

    podejrzane = sum(v for (k, _), v in macierz.items() if k == "podejrzana")
    czyste = sum(v for (k, _), v in macierz.items() if k == "czysta")
    traf_podejrzanych = ile("podejrzana", "fragment-doslowny")
    traf_czystych = ile("czysta", "synteza")
    metryka = {
        "probka": len(poz),
        "ziarno": ziarno,
        "shingle_wyrazow": SHINGLE,
        "progi": {"fragment": PROG_FRAGMENT, "synteza": PROG_SYNTEZA},
        "zmierzonych": stat["zmierzonych"],
        "bez_tresci_orzeczenia": stat["bez-tresci"],
        "warstwa_podejrzana": {
            "zmierzonych": podejrzane,
            "fragment-doslowny": ile("podejrzana", "fragment-doslowny"),
            "czesciowo-przepisana": ile("podejrzana", "czesciowo-przepisana"),
            "synteza": ile("podejrzana", "synteza"),
            "trafnosc_proc": round(100 * traf_podejrzanych / podejrzane, 1)
            if podejrzane else None,
        },
        "warstwa_czysta": {
            "zmierzonych": czyste,
            "fragment-doslowny": ile("czysta", "fragment-doslowny"),
            "czesciowo-przepisana": ile("czysta", "czesciowo-przepisana"),
            "synteza": ile("czysta", "synteza"),
            "trafnosc_proc": round(100 * traf_czystych / czyste, 1) if czyste else None,
        },
        "wedlug_pochodzenia": {
            zr: {pom: v for (z2, pom), v in wg_pochodzenia.items() if z2 == zr}
            for zr in sorted({z for z, _ in wg_pochodzenia})
        },
        "plik_probki": str(NAPRAWA / "PROBKA-podzial-teza-fragment.jsonl"),
    }
    (NAPRAWA / "METRYKA-podzial-teza-fragment.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
