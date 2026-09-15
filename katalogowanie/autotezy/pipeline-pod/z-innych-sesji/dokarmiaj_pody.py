#!/usr/bin/env python3
"""Dokarmianie podow: gdy pod skonczy swoje paczki, dostaje dwie kolejne z kolejki; wyniki
wszystkich podow sciagane co cykl do wyniki/.

Rejestr podow: dzienniki/pody-rejestr.jsonl (nr, ip, port). Kolejka: dzienniki/kolejka-nastepna.txt
(numer nastepnej paczki). Pod skonczony = w biegi.log jest BIEGI-ZAKONCZONE i nie dziala generuj_autotezy.
Srodowisko i model na podzie juz sa, wiec nowy bieg to samo generowanie (model laduje sie 1-3 min).
"""
import json, os, subprocess, time

TU = os.path.dirname(os.path.abspath(__file__))
KL = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
O = ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=15", "-i", KL]
P = "/danaco/projekty/danaco-lex/zrodla/wyciag/autotezy-paczki"
OSTATNIA = 311
BIEG = """#!/bin/bash
export PATH=/root/venv/bin:$PATH
cd /workspace/autotezy
for p in "$@"; do
  echo "START paczka $p $(date -u +%T)"
  python -u generuj_autotezy.py --paczka paczki/paczka-$p.jsonl.zst --porcje 1-10 --okno 32768 > dzienniki/paczka-$p.log 2>&1
  echo "KONIEC paczka $p rc=$? $(date -u +%T)"
done
echo BIEGI-ZAKONCZONE
"""


def ssh(p, cmd, timeout=60):
    return subprocess.run(["timeout", str(timeout), "ssh", "-n"] + O + ["-p", p["port"], f"root@{p['ip']}", cmd], capture_output=True, text=True)


def main():
    rej = os.path.join(TU, "dzienniki", "pody-rejestr.jsonl")
    kol = os.path.join(TU, "dzienniki", "kolejka-nastepna.txt")
    open(os.path.join(TU, "bieg_kolejny.sh"), "w").write(BIEG)
    while True:
        pody = [json.loads(l) for l in open(rej) if l.strip()]
        for p in pody:
            subprocess.run(["timeout", "300", "rsync", "-a", "-e", "ssh " + " ".join(O) + f" -p {p['port']}",
                            f"root@{p['ip']}:/workspace/autotezy/wyniki/", os.path.join(TU, "wyniki") + "/"], capture_output=True)
            r = ssh(p, "tail -1 /workspace/autotezy/dzienniki/biegi.log; pgrep -fc '[g]eneruj_autotezy'")
            if r.returncode != 0 or "BIEGI-ZAKONCZONE" not in r.stdout or not r.stdout.strip().endswith("0"):
                continue
            nast = int(open(kol).read().strip())
            if nast > OSTATNIA:
                print(time.strftime("%H:%M:%S"), "kolejka pusta, pod", p["nr"], "bezczynny", flush=True)
                continue
            paczki = [f"{n:04d}" for n in range(nast, min(nast + 2, OSTATNIA + 1))]
            open(kol, "w").write(str(nast + len(paczki)))
            subprocess.run(["timeout", "300", "scp", "-q"] + O + ["-P", p["port"], os.path.join(TU, "generuj_autotezy.py"),
                            os.path.join(TU, "bieg_kolejny.sh"), f"root@{p['ip']}:/workspace/autotezy/"], check=True)
            subprocess.run(["timeout", "300", "scp", "-q"] + O + ["-P", p["port"]] + [f"{P}/paczka-{x}.jsonl.zst" for x in paczki]
                           + [f"root@{p['ip']}:/workspace/autotezy/paczki/"], check=True)
            ssh(p, f"cd /workspace/autotezy && (setsid nohup bash bieg_kolejny.sh {' '.join(paczki)} > dzienniki/biegi.log 2>&1 < /dev/null &)")
            print(time.strftime("%H:%M:%S"), "pod", p["nr"], "dostal paczki", paczki, flush=True)
        time.sleep(120)


if __name__ == "__main__":
    main()
