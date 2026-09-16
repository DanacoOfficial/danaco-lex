"""Wgląd w pody: ile paczek leży, ile wyników jest na podzie, czy karta liczy."""

import concurrent.futures
import glob
import json
import pathlib
import subprocess

TU = pathlib.Path(__file__).parent
KLUCZ = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
POLECENIE = (
    "cd /workspace/autotezy 2>/dev/null || { echo BRAK-KATALOGU; exit; }; "
    "echo paczki=$(ls paczki | grep -c 'jsonl.zst$') pliki_wynikow=$(ls wyniki | wc -l) "
    "wiersze=$(cat wyniki/*.jsonl 2>/dev/null | wc -l) "
    "gpu=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | tr '\\n' ,) "
    "ostatni=$(ls -t wyniki | head -1); tail -n 2 dzienniki/paczki.log | cut -c1-160"
)

pody = {}
for plik in sorted(glob.glob(str(TU / "stan-bieg*.json"))):
    for p in json.load(open(plik)):
        if p.get("id") and p.get("ip"):
            pody[p["id"]] = (p["nr"], p["stan"], p["ip"], p["port"], len(p["paczki"]), pathlib.Path(plik).name)


def sprawdz(pid):
    nr, stan, ip, port, lp, plik = pody[pid]
    wynik = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
         "-o", "ConnectTimeout=15", "-i", KLUCZ, "-p", str(port), f"root@{ip}", POLECENIE],
        capture_output=True, text=True, timeout=60,
    )
    tekst = (wynik.stdout + wynik.stderr).strip().replace("\n", " | ")
    return f"pod {nr:02d} {pid} [{plik}: {stan}, przydzielone {lp}] {tekst[:400]}"


def _bezpiecznie(pid):
    try:
        return sprawdz(pid)
    except Exception as blad:  # noqa: BLE001
        return f"pod {pody[pid][0]:02d} {pid} BLAD {blad}"


with concurrent.futures.ThreadPoolExecutor(20) as pula:
    for linia in sorted(pula.map(_bezpiecznie, pody)):
        print(linia, flush=True)
