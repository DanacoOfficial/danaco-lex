#!/usr/bin/env python3
"""Poprawny switch starych podow na v3+250/50.

Poprzedni przelacz uzywal `pkill -f generuj_autotezy.py` / `pkill -f bieg_kolejny.sh` — wzorce
te pasowaly do wlasnej linii polecenia powloki ssh, wiec pierwszy pkill zabijal wlasny shell,
nic dalej sie nie wykonywalo (ani zabicie generuj, ani znacznik). Tu uzywamy sztuczki z nawiasem
`[g]eneruj`, ktora nie pasuje do wlasnej linii polecenia, a pasuje do faktycznego procesu.

Dla kazdego starego poda (nr poza 1201-1220 i != 0): zabij stara generacje, dopisz BIEGI-ZAKONCZONE.
Fixed feeder (dokarmiaj_pody.py) w nastepnym cyklu wgra v3 prompt + paczke 250/50 i wystartuje.
"""
import concurrent.futures as cf
import json, os, subprocess, time

TU = os.path.dirname(os.path.abspath(__file__))
KL = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
O = ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=30", "-i", KL]
LOG = os.path.join(TU, "dzienniki", "przelaczanie2.log")
CMD = ("pkill -f '[b]ieg_kolejny.sh'; pkill -f '[s]tart_pod_szybki'; pkill -f '[b]iegi.sh'; "
       "pkill -f '[g]eneruj_autotezy'; sleep 6; pkill -9 -f '[g]eneruj_autotezy'; "
       "echo BIEGI-ZAKONCZONE >> /workspace/autotezy/dzienniki/biegi.log; "
       "echo GOT=$(tail -1 /workspace/autotezy/dzienniki/biegi.log); "
       "echo GEN=$(pgrep -fc '[g]eneruj_autotezy' 2>/dev/null || echo 0)")


def log(*a):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S") + " " + " ".join(map(str, a)) + "\n")


def jeden(p):
    for pr in range(3):
        r = subprocess.run(["timeout", "50", "ssh", "-n"] + O + ["-p", p["port"], f"root@{p['ip']}", CMD],
                           capture_output=True, text=True)
        if "GOT=BIEGI-ZAKONCZONE" in r.stdout:
            log("pod", p["nr"], "PRZELACZONY", [x for x in r.stdout.split() if x.startswith("GEN=")])
            return True
        time.sleep(4)
    log("pod", p["nr"], "NIEUDANE rc", r.returncode, "err", (r.stderr or "")[:120].replace("\n", " "))
    return False


def main():
    w = {}
    for l in open(os.path.join(TU, "dzienniki", "pody-rejestr.jsonl")):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except (json.JSONDecodeError, ValueError):
            continue
        if r.get("ip") and r.get("port"):
            w[r["nr"]] = r
    stare = [p for nr, p in w.items() if nr != 0 and not (1201 <= nr <= 1220)]
    log("start switch2", len(stare), "starych podow")
    ok = 0
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        for res in ex.map(jeden, stare):
            ok += 1 if res else 0
    log("koniec switch2 — przelaczonych", ok, "z", len(stare))


if __name__ == "__main__":
    main()
