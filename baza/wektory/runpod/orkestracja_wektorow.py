#!/usr/bin/env python3
"""Liczenie wektorow `lex_przepisy_v2` na podach RunPod — zalozenie, bieg, sprzatanie.

Kazdy pod dostaje jedna czesc etykiet (`etykiety-NN.jsonl`), liczy BGE-M3 na karcie
i oddaje `wektory-NN.jsonl`. Wektory laczy z ladunkami i zasila Qdranta juz serwer
(`wczytaj_wektory.py`) — pod nie dostaje dostepu do bazy ani do skladu.

Wzorzec sterowania (API, SSH, usuwanie podow po odbiorze wyniku) wziety z biegu
tez `katalogowanie/autotezy/bieg-qwen35/orkestracja.py`, ktory te droge przeszedl.

    python3 baza/wektory/runpod/orkestracja_wektorow.py --sucho
    nohup python3 baza/wektory/runpod/orkestracja_wektorow.py --podow 10 > dziennik.log 2>&1 &
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time

TU = pathlib.Path(__file__).resolve().parent
KORZEN = TU.parents[2]
sys.path.insert(0, str(KORZEN / "katalogowanie/autotezy/bieg-qwen35"))
import orkestracja as O  # noqa: E402  — api(), saldo(), ssh_opcje(), zdarzenie()

CZESCI = KORZEN / "zrodla/wyciag/wektory-v2-podzial"
OBRAZ = "runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404"
KARTY = ["NVIDIA GeForce RTX 4090", "NVIDIA RTX A5000", "NVIDIA A40",
         "NVIDIA A100 80GB PCIe", "NVIDIA L40S"]
MIN_SALDO = 5.0


def zdarzenie(tekst: str) -> None:
    print(f"{dt.datetime.now().isoformat(timespec='seconds')} {tekst}", flush=True)


def zaloz(nr: int) -> dict:
    cialo = {"name": f"danaco-lex-wektory-{nr:02d}", "imageName": OBRAZ,
             "gpuTypeIds": KARTY, "gpuCount": 1,
             "containerDiskInGb": 40, "volumeInGb": 0,
             "ports": ["22/tcp"], "supportPublicIp": True,
             "env": {"PUBLIC_KEY": O.KLUCZ_SSH.with_suffix(".pub").read_text().strip()}}
    for chmura in ("COMMUNITY", "SECURE"):
        odp = O.api("POST", "/pods", {**cialo, "cloudType": chmura})
        if odp.get("id"):
            zdarzenie(f"pod {nr:02d} zalozony {odp['id']} {chmura} "
                      f"{odp.get('machine', {}).get('gpuTypeId')} {odp.get('costPerHr')} USD/h")
            return {"nr": nr, "id": odp["id"], "stan": "zalozony", "zalozony": time.time()}
        zdarzenie(f"pod {nr:02d} odmowa {chmura}: {odp.get('blad')} {str(odp.get('tresc'))[:160]}")
    return {"nr": nr, "id": None, "stan": "nie-zalozony"}


def ssh(pod: dict, polecenie: str, limit: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(["ssh", "-n", *O.ssh_opcje(pod["port"]), f"root@{pod['ip']}", polecenie],
                          capture_output=True, text=True, timeout=limit, check=False)


def scp(pod: dict, zrodla: list[str], cel: str, limit: int = 900) -> bool:
    wynik = subprocess.run(["scp", "-q", *O.ssh_opcje(pod["port"])[:-2], "-P", str(pod["port"]),
                            *zrodla, f"root@{pod['ip']}:{cel}"],
                           capture_output=True, text=True, timeout=limit, check=False)
    if wynik.returncode:
        zdarzenie(f"pod {pod['nr']:02d} blad scp: {wynik.stderr.strip()[:200]}")
    return wynik.returncode == 0


def uruchom(pod: dict) -> bool:
    czesc = f"{pod['nr']:02d}"
    if ssh(pod, "mkdir -p /workspace/wektory").returncode:
        return False
    if not scp(pod, [str(TU / "pod_licz_wektory.py"),
                     str(CZESCI / f"etykiety-{czesc}.jsonl")], "/workspace/wektory/"):
        return False
    start = ("cd /workspace/wektory || exit 1; "
             "test -e bieg.log || { setsid nohup bash -lc "
             # ten sam interpreter do instalacji i do biegu — w obrazie RunPoda `python3`
             # z powloki logowania bywa inny niz ten, ktory ma torch
             "'P=$(command -v python || command -v python3); "
             # obraz RunPoda ma srodowisko „externally managed" — bez tej flagi pip odmawia
             "$P -m pip install -q --break-system-packages transformers; "
             f"$P pod_licz_wektory.py etykiety-{czesc}.jsonl wektory-{czesc}.jsonl 256' "
             "> bieg.log 2>&1 < /dev/null & }; sleep 5; tail -2 bieg.log")
    wynik = ssh(pod, start)
    zdarzenie(f"pod {pod['nr']:02d} uruchomiony: {wynik.stdout.strip()[:160]}")
    return True


def gotowe(pod: dict) -> bool:
    czesc = f"{pod['nr']:02d}"
    return "KONIEC" in ssh(pod, f"grep -c KONIEC /workspace/wektory/bieg.log || true").stdout \
        or ssh(pod, f"tail -1 /workspace/wektory/bieg.log").stdout.startswith("KONIEC")


def sciagnij(pod: dict) -> bool:
    czesc = f"{pod['nr']:02d}"
    ssh_e = "ssh " + " ".join(O.ssh_opcje(pod["port"]))
    wynik = subprocess.run(["rsync", "-a", "-e", ssh_e,
                            f"root@{pod['ip']}:/workspace/wektory/wektory-{czesc}.jsonl",
                            f"{CZESCI}/"], capture_output=True, timeout=900, check=False)
    plik = CZESCI / f"wektory-{czesc}.jsonl"
    return wynik.returncode == 0 and plik.exists() and plik.stat().st_size > 0


def usun(pod: dict, powod: str) -> None:
    odp = O.api("DELETE", f"/pods/{pod['id']}")
    pod["stan"] = powod
    zdarzenie(f"pod {pod['nr']:02d} usuniety ({powod}) po "
              f"{(time.time() - pod['zalozony']) / 60:.1f} min"
              + (f" BLAD USUWANIA {odp}" if "blad" in odp else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--podow", type=int, default=10)
    ap.add_argument("--sucho", action="store_true")
    ap.add_argument("--limit-minut", type=int, default=90)
    a = ap.parse_args()

    czesci = sorted(CZESCI.glob("etykiety-*.jsonl"))
    zdarzenie(f"czesci etykiet: {len(czesci)}; saldo {O.saldo():.2f} USD")
    if a.sucho:
        for p in czesci:
            zdarzenie(f"  {p.name}: {sum(1 for _ in p.open(encoding='utf-8'))} etykiet")
        return 0
    if O.saldo() < MIN_SALDO:
        zdarzenie("saldo ponizej progu — nie zakladam podow")
        return 1

    pody = [zaloz(i) for i in range(min(a.podow, len(czesci)))]
    start = time.time()
    while any(p["stan"] not in ("gotowy", "nie-zalozony", "limit-czasu") for p in pody):
        for pod in pody:
            if pod["stan"] in ("gotowy", "nie-zalozony", "limit-czasu"):
                continue
            if pod["stan"] == "zalozony":
                info = O.api("GET", f"/pods/{pod['id']}")
                port = (info.get("portMappings") or {}).get("22")
                if info.get("publicIp") and port:
                    pod.update(ip=info["publicIp"], port=int(port), stan="czeka-ssh")
                    zdarzenie(f"pod {pod['nr']:02d} adres {pod['ip']}:{pod['port']}")
            elif pod["stan"] == "czeka-ssh":
                if ssh(pod, "true", limit=30).returncode == 0:
                    pod["stan"] = "uruchamiam" if uruchom(pod) else "czeka-ssh"
            elif pod["stan"] == "uruchamiam":
                if gotowe(pod):
                    if sciagnij(pod):
                        usun(pod, "gotowy")
                    else:
                        zdarzenie(f"pod {pod['nr']:02d} wynik nie doszedl — probuje dalej")
            if time.time() - pod["zalozony"] > a.limit_minut * 60 and pod["stan"] != "gotowy":
                sciagnij(pod)
                usun(pod, "limit-czasu")
        time.sleep(30)
    zdarzenie(f"koniec po {(time.time() - start) / 60:.1f} min; "
              f"stan: {json.dumps({p['nr']: p['stan'] for p in pody})}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
