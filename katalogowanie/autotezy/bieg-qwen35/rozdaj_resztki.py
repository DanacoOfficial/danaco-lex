#!/usr/bin/env python3
"""Rozdaje paczki z `RESZTKI.txt` działającym podom z generatorem w czuwaniu.

Dla każdego poda RUNNING sprawdza przez SSH, że generator pracuje z `--czuwaj` (tylko taki
sam podejmie dograne pliki), po czym dogrywa mu kolejne paczki z listy: plik tymczasowy,
zgodność sumy z MANIFEST, przemianowanie. Wyniki ściąga proces sterujący danego poda razem
z resztą katalogu `wyniki/`. Rozdane numery trafiają do `ROZDANE.json`; nierozdane zostają
w `RESZTKI.txt`.

    python3 katalogowanie/autotezy/bieg-qwen35/rozdaj_resztki.py --na-pod 10
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import pathlib
import subprocess
import urllib.request

TU = pathlib.Path(__file__).resolve().parent
KORZEN = TU.parents[2]
PACZKI = KORZEN / "zrodla" / "wyciag" / "tezy-paczki-v2"
KLUCZ_API = KORZEN / "bazy-danych" / "sekrety" / "produkcja" / "DANACO_RUNPOD_API_KEY"
KLUCZ_SSH = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
OPCJE = ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
         "-o", "ConnectTimeout=15", "-i", KLUCZ_SSH]


def dzialajace() -> list[dict]:
    zapytanie = urllib.request.Request(
        "https://rest.runpod.io/v1/pods",
        headers={"Authorization": f"Bearer {KLUCZ_API.read_text().strip()}", "User-Agent": "danaco-lex/1.0"})
    with urllib.request.urlopen(zapytanie, timeout=60) as odp:
        pody = json.loads(odp.read())
    return [{"nazwa": p["name"], "ip": p["publicIp"], "port": int(p["portMappings"]["22"])}
            for p in pody if p.get("desiredStatus") == "RUNNING" and p.get("publicIp")
            and (p.get("portMappings") or {}).get("22")]


def ssh(pod: dict, polecenie: str) -> subprocess.CompletedProcess:
    return subprocess.run(["ssh", "-n", *OPCJE, "-p", str(pod["port"]), f"root@{pod['ip']}", polecenie],
                          capture_output=True, text=True, timeout=90, check=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--na-pod", type=int, default=10)
    a = ap.parse_args()
    kolejka = [w.strip() for w in (TU / "RESZTKI.txt").read_text().splitlines() if w.strip()]
    manifest = {f"{json.loads(w)['paczka']:04d}": json.loads(w)["sha256"]
                for w in (PACZKI / "MANIFEST.jsonl").read_text().splitlines()}
    rozdane = json.loads((TU / "ROZDANE.json").read_text()) if (TU / "ROZDANE.json").exists() else {}
    pody = dzialajace()
    # Każdy pod dostaje z góry własny wycinek kolejki, więc pody obsługiwane są równolegle.
    przydzial = {p["nazwa"]: kolejka[i * a.na_pod:(i + 1) * a.na_pod] for i, p in enumerate(pody)}

    def obsluz(pod: dict) -> list[str]:
        numery = przydzial[pod["nazwa"]]
        if not numery:
            return []
        # Na RTX PRO 6000 Blackwell silnik vLLM 0.29 nie wstaje — paczki trafiałyby do martwego generatora.
        if ssh(pod, "nvidia-smi --query-gpu=name --format=csv,noheader | grep -q Blackwell").returncode == 0:
            print(f"{pod['nazwa']}: karta Blackwell - pomijam", flush=True)
            return []
        if ssh(pod, "pgrep -af '[g]eneruj_autotezy.py' | grep -q -- --czuwaj").returncode:
            print(f"{pod['nazwa']}: bez generatora w czuwaniu - pomijam", flush=True)
            return []
        dane = []
        for nr in numery:
            wyslanie = subprocess.run(["scp", "-q", *OPCJE, "-P", str(pod["port"]), str(PACZKI / f"paczka-{nr}.jsonl.zst"),
                                       f"root@{pod['ip']}:/workspace/autotezy/paczki/.paczka-{nr}.part"],
                                      capture_output=True, text=True, timeout=300, check=False)
            przyjecie = ssh(pod, f"cd /workspace/autotezy/paczki && echo '{manifest[nr]}  .paczka-{nr}.part' | "
                                 f"sha256sum -c --quiet && mv .paczka-{nr}.part paczka-{nr}.jsonl.zst")
            if wyslanie.returncode or przyjecie.returncode:
                print(f"{pod['nazwa']}: blad paczki {nr}: {(wyslanie.stderr + przyjecie.stderr).strip()[:160]}", flush=True)
                break
            dane.append(nr)
        if dane:
            print(f"{pod['nazwa']}: dograne resztki {dane[0]}-{dane[-1]} ({len(dane)})", flush=True)
        return dane

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(pody))) as pula:
        wyniki = dict(zip([p["nazwa"] for p in pody], pula.map(obsluz, pody)))
    for nazwa, dane in wyniki.items():
        if dane:
            rozdane.setdefault(nazwa, []).extend(dane)
    wydane = {nr for dane in wyniki.values() for nr in dane}
    kolejka = [nr for nr in kolejka if nr not in wydane]
    (TU / "RESZTKI.txt").write_text("".join(f"{nr}\n" for nr in kolejka), encoding="utf-8")
    (TU / "ROZDANE.json").write_text(json.dumps(rozdane, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"nierozdane": len(kolejka), "rozdane": sum(len(v) for v in rozdane.values())}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
