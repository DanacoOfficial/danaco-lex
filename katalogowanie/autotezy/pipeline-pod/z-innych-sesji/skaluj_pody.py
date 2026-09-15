#!/usr/bin/env python3
"""Skalowanie do 50 podow: kolejne 5 dopiero, gdy kazdy pod z ostatniej piatki generuje tezy.

Pelna praca = w dzienniku paczki jest pasek „Processed prompts” z niezerowym postepem.
Paczki rezerwowane z kolejki wspolnej z dokarmianiem (dzienniki/kolejka-nastepna.txt).
Pod, ktory 20 minut po starcie nie generuje, jest pomijany w warunku i odnotowany w dzienniku.
"""
import json, os, re, subprocess, time

TU = os.path.dirname(os.path.abspath(__file__))
DZ = os.path.join(TU, "dzienniki")
KL = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
O = ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=15", "-i", KL]
LIMIT, OSTATNIA = 50, 311


def pracuje(p):
    cmd = "tail -c 400 $(ls -t /workspace/autotezy/dzienniki/paczka-*.log | head -1) | tr '\\r' '\\n' | grep 'Processed prompts' | tail -1"
    r = subprocess.run(["timeout", "40", "ssh", "-n"] + O + ["-p", p["port"], f"root@{p['ip']}", cmd], capture_output=True, text=True)
    m = re.search(r"\|\s*(\d+)/(\d+)", r.stdout)
    return bool(m and int(m.group(1)) > 0)


def main():
    ostatnia_piatka = [json.loads(l) for l in open(os.path.join(DZ, "pody-rejestr.jsonl"))][-5:]
    start_piatki = time.time()
    while True:
        rejestr = [json.loads(l) for l in open(os.path.join(DZ, "pody-rejestr.jsonl"))]
        if len(rejestr) >= LIMIT:
            print(time.strftime("%H:%M:%S"), "osiagnieto", len(rejestr), "podow — koniec skalowania", flush=True)
            return
        stan = {p["nr"]: pracuje(p) for p in ostatnia_piatka}
        zwloka = time.time() - start_piatki > 1200
        print(time.strftime("%H:%M:%S"), "piatka", stan, "podow", len(rejestr), flush=True)
        if not (all(stan.values()) or (zwloka and any(stan.values()))):
            time.sleep(60)
            continue
        if zwloka and not all(stan.values()):
            print("  nie generuja po 20 min:", [k for k, v in stan.items() if not v], flush=True)
        ile = min(5, LIMIT - len(rejestr))
        kol = os.path.join(DZ, "kolejka-nastepna.txt")
        n = int(open(kol).read().strip())
        if n > OSTATNIA:
            print("kolejka pusta — koniec", flush=True)
            return
        open(kol, "w").write(str(n + 2 * ile))
        nr0 = max(p["nr"] for p in rejestr) + 1
        args = [f"{nr0 + i}:" + ",".join(f"{x:04d}" for x in range(n + 2 * i, n + 2 * i + 2) if x <= OSTATNIA) for i in range(ile)]
        log = os.path.join(DZ, f"pody-{nr0}-{nr0 + ile - 1}.log")
        subprocess.run(["python3", "-u", os.path.join(TU, "uruchom_pody.py")] + args, stdout=open(log, "w"), stderr=subprocess.STDOUT)
        nowe = []
        for l in open(log):
            if '"ip"' in l:
                p = json.loads(l)
                nowe.append({"nr": p["nr"], "ip": p["ip"], "port": p["port"]})
        with open(os.path.join(DZ, "pody-rejestr.jsonl"), "a") as f:
            for p in nowe:
                f.write(json.dumps(p) + "\n")
        print(time.strftime("%H:%M:%S"), "uruchomiono", args, flush=True)
        ostatnia_piatka, start_piatki = nowe, time.time()


if __name__ == "__main__":
    main()
