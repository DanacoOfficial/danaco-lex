#!/usr/bin/env python3
"""Paczki bez kompletu wyników na podach, których już nie ma albo są zatrzymane.

Łączy trzy źródła: przydział paczek z plików `stan*.json`, stan podów z API RunPod
(RUNNING, EXITED albo brak na koncie) i komplet wyników w `wyniki/` (dwie porcje po 50).
Pisze `RESZTKI.txt` — po jednym numerze paczki w wierszu — oraz `RESZTKI.json`
z rozbiciem na pody. Paczki podów działających nie są resztkami, nawet gdy nieskończone.
Nic nie zmienia na podach ani w plikach stanu.

    python3 katalogowanie/autotezy/bieg-qwen35/resztki.py
"""
from __future__ import annotations

import json
import pathlib
import urllib.request

TU = pathlib.Path(__file__).resolve().parent
KLUCZ_API = TU.parents[2] / "bazy-danych" / "sekrety" / "produkcja" / "DANACO_RUNPOD_API_KEY"
WYNIKI = TU / "wyniki"


def pody_na_koncie() -> dict[str, str]:
    zapytanie = urllib.request.Request(
        "https://rest.runpod.io/v1/pods",
        headers={"Authorization": f"Bearer {KLUCZ_API.read_text().strip()}", "User-Agent": "danaco-lex/1.0"})
    with urllib.request.urlopen(zapytanie, timeout=60) as odp:
        return {p["id"]: p.get("desiredStatus", "") for p in json.loads(odp.read())}


def komplet(paczka: str) -> bool:
    for porcja in (1, 2):
        plik = WYNIKI / f"tezy-{paczka}-{porcja:02d}.jsonl"
        if not plik.exists() or len(plik.read_text(encoding="utf-8").splitlines()) != 50:
            return False
    return True


def main() -> int:
    na_koncie = pody_na_koncie()
    wg_poda, resztki, zrobione, na_dzialajacych = {}, set(), set(), set()
    for plik in sorted(TU.glob("stan*.json")):
        for pod in json.loads(plik.read_text()):
            for paczka in pod.get("paczki", []):
                if komplet(paczka):
                    zrobione.add(paczka)
            if not pod.get("id"):
                status = "nie-zalozony"
            else:
                status = na_koncie.get(pod["id"], "BRAK-NA-KONCIE")
            if status == "RUNNING":
                na_dzialajacych.update(pod.get("paczki", []))
                continue
            brak = [p for p in pod.get("paczki", []) if not komplet(p)]
            if brak:
                wg_poda[f"{pod['nr']:02d}"] = {"status": status, "paczki": brak}
                resztki.update(brak)
    resztki -= zrobione | na_dzialajacych
    for pod in wg_poda.values():
        pod["paczki"] = [p for p in pod["paczki"] if p in resztki]
    (TU / "RESZTKI.txt").write_text("".join(f"{p}\n" for p in sorted(resztki)), encoding="utf-8")
    (TU / "RESZTKI.json").write_text(json.dumps(wg_poda, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"resztek": len(resztki), "podow": len(wg_poda)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
