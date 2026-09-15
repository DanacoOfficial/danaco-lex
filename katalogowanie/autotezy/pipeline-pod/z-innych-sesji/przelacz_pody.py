#!/usr/bin/env python3
"""Przelaczenie wszystkich podow na nowy prompt i paczki 250/50 w chwili zapisu wyniku czesciowego.

Dla kazdego poda: czekamy, az zapisze kolejna porcje (nowy skrypt) albo skonczy paczke (stary),
wtedy przerywamy generacje i oznaczamy bieg jako zakonczony. Dokarmianie (tryb 250) wgrywa nowy
prompt i daje paczke z puli. Pod bez postepu przez 30 min przelaczany i tak — porcja w toku przepada.
"""
import json, os, subprocess, threading, time

TU = os.path.dirname(os.path.abspath(__file__))
KL = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
O = ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=15", "-i", KL]
LOG = os.path.join(TU, "dzienniki", "przelaczanie.log")
zamek = threading.Lock()


def ssh(p, cmd):
    return subprocess.run(["timeout", "60", "ssh", "-n"] + O + ["-p", p["port"], f"root@{p['ip']}", cmd], capture_output=True, text=True)


def log(*a):
    with zamek, open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S") + " " + " ".join(map(str, a)) + "\n")


def liczba_wynikow(p):
    r = ssh(p, "ls /workspace/autotezy/wyniki | grep -vc test")
    return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip().isdigit() else None


def jeden(p):
    start = liczba_wynikow(p)
    if start is None:
        log("pod", p["nr"], "niedostepny — pomijam")
        return
    t0 = time.time()
    while True:
        n = liczba_wynikow(p)
        if n is not None and n > start:
            break
        if time.time() - t0 > 1800:
            log("pod", p["nr"], "30 min bez zapisu — przelaczam mimo porcji w toku")
            break
        time.sleep(30)
    subprocess.run(["timeout", "300", "rsync", "-a", "-e", "ssh " + " ".join(O) + f" -p {p['port']}",
                    f"root@{p['ip']}:/workspace/autotezy/wyniki/", os.path.join(TU, "wyniki") + "/"], capture_output=True)
    ssh(p, "pkill -f bieg_kolejny.sh; pkill -f biegi.sh; pkill -f start_pod_szybki.sh; pkill -f generuj_autotezy.py; sleep 8; "
           "pkill -9 -f generuj_autotezy.py; echo BIEGI-ZAKONCZONE >> /workspace/autotezy/dzienniki/biegi.log")
    log("pod", p["nr"], "przerwany po zapisie, wynikow", n, "— czeka na paczke 250")


def main():
    usun = os.path.join(TU, "dzienniki", "pody-usuniete.jsonl")
    usuniete = {json.loads(l)["nr"] for l in open(usun)} if os.path.exists(usun) else set()
    pody = [json.loads(l) for l in open(os.path.join(TU, "dzienniki", "pody-rejestr.jsonl")) if l.strip()]
    pody = [p for p in pody if p["nr"] not in usuniete]
    json.dump({str(p["nr"]): 1000 for p in pody}, open(os.path.join(TU, "dzienniki", "dokarm-dozwolone.json"), "w"))
    open(os.path.join(TU, "dzienniki", "tryb-250.flag"), "w").write("1")
    log("start przelaczania", len(pody), "podow")
    t = [threading.Thread(target=jeden, args=(p,)) for p in pody]
    [x.start() for x in t]
    [x.join() for x in t]
    log("wszystkie przelaczone")


if __name__ == "__main__":
    main()
