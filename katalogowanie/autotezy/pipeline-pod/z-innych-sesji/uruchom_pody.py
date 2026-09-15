#!/usr/bin/env python3
"""Tworzy pody RunPod (sterownik CUDA 13), wgrywa po SSH skrypty i paczki, uruchamia autotezy.

Uzycie: python uruchom_pody.py 6:0013,0014 7:0015,0016 ...
Klucz API w zmiennej DANACO_RUNPOD_API_KEY_OPERATOR. Wynik: jeden wiersz JSON na pod.
Tworzenie ponawiane przy bledzie 500 RunPod; sterownik CUDA 13 wymagany, bo vLLM 0.29 nie
startuje na sterownikach 570 (CUDA 12.8).
"""
import json, os, subprocess, sys, threading, time, urllib.request

K = os.environ["DANACO_RUNPOD_API_KEY_OPERATOR"]
H = {"Authorization": "Bearer " + K, "User-Agent": "curl/8.5.0", "Content-Type": "application/json"}
KL = "/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod"
O = ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=15", "-i", KL]
P = "/danaco/projekty/danaco-lex/zrodla/wyciag/autotezy-paczki"
TU = os.path.dirname(os.path.abspath(__file__))
zamek = threading.Lock()


def req(url, method="GET", body=None):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, method=method, headers=H)
    t = urllib.request.urlopen(r, timeout=90).read()
    return json.loads(t) if t.strip() else {}


def jeden(nr, paczki):
    pub = open(KL + ".pub").read().strip()
    body = {"name": f"danaco-autotezy-{nr}", "imageName": "runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404",
            "gpuTypeIds": ["NVIDIA A40", "NVIDIA L40S", "NVIDIA RTX 6000 Ada Generation", "NVIDIA RTX A6000"], "gpuCount": 1,
            "containerDiskInGb": 40, "volumeInGb": 60, "volumeMountPath": "/workspace", "ports": ["22/tcp"],
            "supportPublicIp": True, "allowedCudaVersions": ["13.0"], "env": {"PUBLIC_KEY": pub}}
    d = None
    for proba in range(15):
        try:
            d = req("https://rest.runpod.io/v1/pods", "POST", body); break
        except Exception as e:
            print(json.dumps({"nr": nr, "blad_tworzenia": str(e), "proba": proba}), flush=True); time.sleep(20)
    pid = d["id"]
    for _ in range(90):
        d = req(f"https://rest.runpod.io/v1/pods/{pid}")
        if d.get("publicIp") and (d.get("portMappings") or {}).get("22"):
            break
        time.sleep(10)
    ip, port = d["publicIp"], str(d["portMappings"]["22"])
    for _ in range(30):
        if subprocess.run(["ssh", "-n"] + O + ["-p", port, f"root@{ip}", "mkdir -p /workspace/autotezy/paczki /workspace/autotezy/dzienniki"], capture_output=True).returncode == 0:
            break
        time.sleep(10)
    subprocess.run(["scp", "-q"] + O + ["-P", port] + [os.path.join(TU, f) for f in ("start_pod_szybki.sh", "generuj_autotezy.py", "prompt_systemowy.txt")] + [f"root@{ip}:/workspace/autotezy/"], check=True)
    subprocess.run(["scp", "-q"] + O + ["-P", port] + [f"{P}/paczka-{p}.jsonl.zst" for p in paczki] + [f"root@{ip}:/workspace/autotezy/paczki/"], check=True)
    r = subprocess.run(["ssh", "-n"] + O + ["-p", port, f"root@{ip}",
        f"cd /workspace/autotezy && (setsid nohup bash start_pod_szybki.sh {' '.join(paczki)} > dzienniki/biegi.log 2>&1 < /dev/null &); nvidia-smi --query-gpu=name,driver_version --format=csv,noheader"],
        capture_output=True, text=True)
    with zamek:
        print(json.dumps({"nr": nr, "id": pid, "ip": ip, "port": port, "paczki": paczki, "gpu": r.stdout.strip(), "start": time.strftime("%H:%M:%S")}), flush=True)


watki = []
for arg in sys.argv[1:]:
    nr, pk = arg.split(":")
    watki.append(threading.Thread(target=jeden, args=(int(nr), pk.split(","))))
[w.start() for w in watki]
[w.join() for w in watki]
print("WSZYSTKIE-URUCHOMIONE", flush=True)
