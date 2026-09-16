#!/usr/bin/env python3
"""Sterowanie biegiem tez na wielu podach RunPod — od założenia do usunięcia.

Każdy pod dostaje kolejne paczki v2, generator z próby (`--bez-myslenia --bez-obrazow`)
i prompt v3. Program co minutę obchodzi pody: czeka na SSH, wgrywa pliki i startuje
bieg, ściąga wyniki, a po znaczniku `BIEGI-ZAKONCZONE` sprawdza komplet (dwie porcje
po 50 wierszy na paczkę) i dopiero wtedy usuwa poda. Pod, który przekroczy limit
czasu, jest usuwany po ostatnim ściągnięciu wyników — braki trafiają do stanu.
Pody są bez woluminu, więc po usunięciu nic nie zostaje na koncie.

Stan w `stan.json`, dziennik zdarzeń na standardowym wyjściu.

    python3 orkestracja.py --sucho
    nohup python3 orkestracja.py --podow 10 --paczek-na-pod 5 --od 2 > dziennik.log 2>&1 &
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import time
import urllib.error
import urllib.request

TU = pathlib.Path(__file__).resolve().parent
KORZEN = TU.parents[2]
PACZKI = KORZEN / "zrodla" / "wyciag" / "tezy-paczki-v2"
KLUCZ_API = KORZEN / "bazy-danych" / "sekrety" / "produkcja" / "DANACO_RUNPOD_API_KEY"
KLUCZ_SSH = pathlib.Path("/danaco/uzytkownik/danaco-root/.ssh/id_ed25519_runpod")
STAN = TU / "stan.json"
WYNIKI = TU / "wyniki"
PLIKI = ["start_bieg.sh", "generuj_autotezy.py", "prompt_systemowy.txt"]
API = "https://rest.runpod.io/v1"
KARTY = ["NVIDIA A100 80GB PCIe", "NVIDIA A100-SXM4-80GB", "NVIDIA H100 PCIe", "NVIDIA H100 NVL"]
LIMIT_STARTU_MIN = 30
OSTATNIA_PACZKA = int(os.environ.get("DANACO_OSTATNIA_PACZKA", "2000"))
MIN_SALDO_USD = 5.0


def teraz() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S")


def zdarzenie(tekst: str) -> None:
    print(f"{teraz()} {tekst}", flush=True)


def api(metoda: str, sciezka: str, dane: dict | None = None) -> dict:
    klucz = KLUCZ_API.read_text().strip()
    zapytanie = urllib.request.Request(
        API + sciezka, method=metoda, data=json.dumps(dane).encode() if dane is not None else None,
        headers={"Authorization": f"Bearer {klucz}", "Content-Type": "application/json",
                 "User-Agent": "danaco-lex/1.0"})
    try:
        with urllib.request.urlopen(zapytanie, timeout=60) as odp:
            tresc = odp.read().decode()
            return json.loads(tresc) if tresc.strip() else {}
    except urllib.error.HTTPError as blad:
        return {"blad": blad.code, "tresc": blad.read().decode()[:400]}
    except (urllib.error.URLError, TimeoutError) as blad:
        return {"blad": "siec", "tresc": str(blad)}


def saldo() -> float:
    klucz = KLUCZ_API.read_text().strip()
    zapytanie = urllib.request.Request(
        f"https://api.runpod.io/graphql?api_key={klucz}", method="POST",
        data=json.dumps({"query": "query { myself { clientBalance } }"}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "danaco-lex/1.0"})
    with urllib.request.urlopen(zapytanie, timeout=60) as odp:
        return float(json.loads(odp.read())["data"]["myself"]["clientBalance"])


def ssh_opcje(port: int) -> list[str]:
    return ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
            "-o", "ConnectTimeout=15", "-i", str(KLUCZ_SSH), "-p", str(port)]


def ssh(pod: dict, polecenie: str, limit: int = 90) -> subprocess.CompletedProcess:
    return subprocess.run(["ssh", "-n", *ssh_opcje(pod["port"]), f"root@{pod['ip']}", polecenie],
                          capture_output=True, text=True, timeout=limit, check=False)


def zaloz(nr: int, paczki: list[str]) -> dict:
    cialo = {"name": f"danaco-lex-tezy-{nr:02d}", "imageName": "runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404",
             # vLLM 0.29 ciągnie PyTorch na CUDA 13 — maszyna ze starszym sterownikiem nie uruchomi silnika.
             "gpuTypeIds": KARTY, "gpuCount": 1, "allowedCudaVersions": ["13.0"],
             "containerDiskInGb": 90, "volumeInGb": 0,
             "ports": ["22/tcp"], "supportPublicIp": True,
             "env": {"PUBLIC_KEY": (KLUCZ_SSH.with_suffix(".pub")).read_text().strip()}}
    for chmura in ("COMMUNITY", "SECURE"):
        odp = api("POST", "/pods", {**cialo, "cloudType": chmura})
        if odp.get("id"):
            zdarzenie(f"pod {nr:02d} zalozony {odp['id']} {chmura} {odp.get('machine', {}).get('gpuTypeId')} "
                      f"{odp.get('costPerHr')} USD/h paczki {paczki[0]}-{paczki[-1]}")
            return {"nr": nr, "id": odp["id"], "paczki": paczki, "stan": "zalozony", "chmura": chmura,
                    "koszt_h": odp.get("costPerHr"), "zalozony": time.time()}
        zdarzenie(f"pod {nr:02d} odmowa {chmura}: {odp.get('blad')} {odp.get('tresc', '')[:160]}")
    return {"nr": nr, "id": None, "paczki": paczki, "stan": "nie-zalozony"}


def wgraj_i_uruchom(pod: dict) -> bool:
    sumy = "".join(f"{json.loads(w)['sha256']}  paczka-{json.loads(w)['paczka']:04d}.jsonl.zst\n"
                   for w in (PACZKI / "MANIFEST.jsonl").read_text().splitlines()
                   if f"{json.loads(w)['paczka']:04d}" in pod["paczki"])
    plik_sum = TU / f"SUMY-pod-{pod['nr']:02d}.sha256"
    plik_sum.write_text(sumy)
    if ssh(pod, "mkdir -p /workspace/autotezy/paczki /workspace/autotezy/dzienniki").returncode:
        return False
    cel = f"root@{pod['ip']}:/workspace/autotezy/"
    kroki = [[*[str(TU / p) for p in PLIKI], cel],
             [*[str(PACZKI / f"paczka-{p}.jsonl.zst") for p in pod["paczki"]], cel + "paczki/"],
             [str(plik_sum), cel + "paczki/SUMY.sha256"]]
    for krok in kroki:
        wynik = subprocess.run(["scp", "-q", *ssh_opcje(pod["port"])[:-2], "-P", str(pod["port"]), *krok],
                               capture_output=True, text=True, timeout=300, check=False)
        if wynik.returncode:
            zdarzenie(f"pod {pod['nr']:02d} blad scp: {wynik.stderr.strip()[:200]}")
            return False
    # Samo polecenie w tle, nie cała lista `cd && …` — inaczej powłoka w tle trzyma kanał SSH.
    # Bieg ruszył wtedy i tylko wtedy, gdy istnieje jego dziennik; pgrep trafiałby we własną linię polecenia.
    start = ("cd /workspace/autotezy || exit 1; test -e dzienniki/bieg.log || { setsid nohup bash start_bieg.sh "
             + " ".join(pod["paczki"]) + " > dzienniki/bieg.log 2>&1 < /dev/null & }; sleep 3; head -3 dzienniki/bieg.log")
    wynik = ssh(pod, start)
    zdarzenie(f"pod {pod['nr']:02d} uruchomiony: {' | '.join(wynik.stdout.split(chr(10))[:2])}")
    return "SUMY-NIEZGODNE" not in wynik.stdout


def sciagnij(pod: dict) -> None:
    WYNIKI.mkdir(exist_ok=True)
    (TU / "dzienniki-podow" / f"pod-{pod['nr']:02d}").mkdir(parents=True, exist_ok=True)
    ssh_e = "ssh " + " ".join(ssh_opcje(pod["port"]))
    for zrodlo, cel in (("wyniki/", WYNIKI), ("dzienniki/", TU / "dzienniki-podow" / f"pod-{pod['nr']:02d}")):
        subprocess.run(["rsync", "-a", "--exclude", "*.part", "-e", ssh_e,
                        f"root@{pod['ip']}:/workspace/autotezy/{zrodlo}", f"{cel}/"],
                       capture_output=True, timeout=300, check=False)


def braki(pod: dict) -> list[str]:
    brak = []
    for paczka in pod["paczki"]:
        for porcja in (1, 2):
            plik = WYNIKI / f"tezy-{paczka}-{porcja:02d}.jsonl"
            if not plik.exists() or len(plik.read_text(encoding="utf-8").splitlines()) != 50:
                brak.append(plik.name)
    return brak


def usun(pod: dict, powod: str) -> None:
    odp = api("DELETE", f"/pods/{pod['id']}")
    pod["stan"] = powod if "blad" not in odp else "blad-usuwania"
    pod["zakonczony"] = time.time()
    pod["minut"] = round((pod["zakonczony"] - pod["zalozony"]) / 60, 1)
    zdarzenie(f"pod {pod['nr']:02d} usuniety ({powod}) po {pod['minut']} min, braki: {braki(pod) or 'brak'}"
              + (f" BLAD USUWANIA {odp}" if "blad" in odp else ""))


def obchod(pod: dict) -> None:
    if pod["stan"] == "zalozony":
        info = api("GET", f"/pods/{pod['id']}")
        port = (info.get("portMappings") or {}).get("22")
        if info.get("publicIp") and port:
            pod.update(ip=info["publicIp"], port=int(port), stan="czeka-ssh")
            zdarzenie(f"pod {pod['nr']:02d} adres {pod['ip']}:{pod['port']}")
    if pod["stan"] == "czeka-ssh":
        try:
            if ssh(pod, "true", limit=30).returncode == 0:
                juz = ssh(pod, "test -s /workspace/autotezy/dzienniki/bieg.log", limit=30).returncode == 0
                if juz:
                    zdarzenie(f"pod {pod['nr']:02d} bieg juz trwa - bez ponownego wgrywania")
                pod["stan"] = "pracuje" if juz or wgraj_i_uruchom(pod) else "czeka-ssh"
        except subprocess.TimeoutExpired:
            pass
    if pod["stan"] == "pracuje":
        try:
            log = ssh(pod, "cat /workspace/autotezy/dzienniki/bieg.log").stdout
        except subprocess.TimeoutExpired:
            log = ""
        for linia in log.splitlines():
            if linia.startswith(("KONIEC pacz", "GOTOWE", "SUMY-NIEZGODNE")) and linia not in pod.setdefault("zgloszone", []):
                pod["zgloszone"].append(linia)
                zdarzenie(f"pod {pod['nr']:02d} {linia}")
        sciagnij(pod)
        # Pod po robocie zostaje włączony: z modelem w pamięci (generator czuwa) albo bez
        # (stary generator zakończył się) — wtedy dogranie paczek uruchomi go ponownie.
        if "BIEGI-ZAKONCZONE" in log:
            pod["stan"] = "czeka-bez-modelu"
            zdarzenie(f"pod {pod['nr']:02d} czeka bez modelu, braki: {braki(pod) or 'brak'}")
        elif not braki(pod) and ssh(pod, "test -e /workspace/autotezy/CZUWA", limit=30).returncode == 0:
            pod["stan"] = "czeka"
            zdarzenie(f"pod {pod['nr']:02d} czeka z modelem, gotowe paczki {pod['paczki'][0]}-{pod['paczki'][-1]}")
    if pod["stan"] in ("zalozony", "czeka-ssh") and time.time() - pod["zalozony"] > LIMIT_STARTU_MIN * 60:
        usun(pod, "nie-ruszyl")


def dolej(pod: dict, numery: list[str]) -> None:
    """Dogrywa paczki na włączonego poda; generator w czuwaniu podejmuje je sam."""
    if not numery:
        return
    manifest = {f"{json.loads(w)['paczka']:04d}": json.loads(w)["sha256"]
                for w in (PACZKI / "MANIFEST.jsonl").read_text().splitlines()}
    for nr in numery:
        wynik = subprocess.run(["scp", "-q", *ssh_opcje(pod["port"])[:-2], "-P", str(pod["port"]),
                                str(PACZKI / f"paczka-{nr}.jsonl.zst"),
                                f"root@{pod['ip']}:/workspace/autotezy/paczki/.paczka-{nr}.part"],
                               capture_output=True, text=True, timeout=300, check=False)
        sprawdz = ssh(pod, f"cd /workspace/autotezy/paczki && echo '{manifest[nr]}  .paczka-{nr}.part' | sha256sum -c --quiet"
                           f" && mv .paczka-{nr}.part paczka-{nr}.jsonl.zst")
        if wynik.returncode or sprawdz.returncode:
            zdarzenie(f"pod {pod['nr']:02d} blad dogrania paczki {nr}: {(wynik.stderr + sprawdz.stdout + sprawdz.stderr).strip()[:200]}")
            continue
        pod["paczki"].append(nr)
    if pod["stan"] == "czeka-bez-modelu":
        for plik in PLIKI:
            subprocess.run(["scp", "-q", *ssh_opcje(pod["port"])[:-2], "-P", str(pod["port"]), str(TU / plik),
                            f"root@{pod['ip']}:/workspace/autotezy/"], capture_output=True, timeout=120, check=False)
        # Drugi generator na tej samej karcie skończyłby się brakiem pamięci — start tylko, gdy żaden nie działa.
        ssh(pod, "cd /workspace/autotezy || exit 1; pgrep -f '[g]eneruj_autotezy.py --paczka' > /dev/null || "
                 "{ mv dzienniki/bieg.log dzienniki/bieg-$(date +%s).log; "
                 "setsid nohup bash start_bieg.sh > dzienniki/bieg.log 2>&1 < /dev/null & }; sleep 2")
        pod["zgloszone"] = []
    pod["stan"] = "pracuje"
    zdarzenie(f"pod {pod['nr']:02d} dograne paczki {numery[0]}-{numery[-1]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--podow", type=int, default=10)
    ap.add_argument("--paczek-na-pod", type=int, default=5)
    ap.add_argument("--od", type=int, default=2, help="numer pierwszej paczki")
    ap.add_argument("--sucho", action="store_true", help="pokaż przydział i saldo, niczego nie zakładaj")
    ap.add_argument("--wznow", action="store_true", help="przejmij pody z pliku stanu zamiast zakładać nowe")
    ap.add_argument("--stan", default="stan.json", help="plik stanu — osobny dla równoległego biegu")
    ap.add_argument("--nr-od", type=int, default=1, help="numer pierwszego poda w nazwach i dziennikach")
    ap.add_argument("--auto-dolej", type=int, default=0,
                    help="czekającemu podowi dogrywaj samoczynnie tyle kolejnych paczek (0 = tylko plik DOLEJ)")
    ap.add_argument("--saldo-dolewania", type=float, default=12.0,
                    help="poniżej tego salda nie dogrywaj paczek; poniżej MIN_SALDO_USD wyłącz pody")
    ap.add_argument("--karty", default="", help="lista typów kart po przecinku zamiast domyślnej")
    a = ap.parse_args()
    if a.karty:
        KARTY[:] = [k.strip() for k in a.karty.split(",") if k.strip()]

    przydzial = [[f"{a.od + i * a.paczek_na_pod + j:04d}" for j in range(a.paczek_na_pod)] for i in range(a.podow)]
    stan_konta = saldo()
    zdarzenie(f"saldo {stan_konta:.2f} USD; przydzial: " + "; ".join(f"{i + 1:02d}: {p[0]}-{p[-1]}" for i, p in enumerate(przydzial)))
    brak_plikow = [p for grupa in przydzial for p in grupa if not (PACZKI / f"paczka-{p}.jsonl.zst").exists()]
    if brak_plikow or any(not (TU / p).exists() for p in PLIKI):
        zdarzenie(f"brak plikow: paczki {brak_plikow}, pliki {[p for p in PLIKI if not (TU / p).exists()]}")
        return 2
    if a.sucho:
        return 0
    if not a.wznow and stan_konta < MIN_SALDO_USD:
        zdarzenie(f"saldo ponizej {MIN_SALDO_USD} USD - nie zakladam podow")
        return 3

    if a.wznow:
        pody = json.loads((TU / a.stan).read_text())
        for pod in pody:
            if pod.get("id") and pod["stan"] in ("czeka-ssh", "pracuje", "czeka"):
                pod["stan"] = "zalozony"
        zdarzenie("wznowienie: " + ", ".join(f"{p['nr']:02d}={p['stan']}" for p in pody))
    else:
        pody = [zaloz(i + a.nr_od, paczki) for i, paczki in enumerate(przydzial)]
    (TU / a.stan).write_text(json.dumps(pody, ensure_ascii=False, indent=1))
    aktywne = ("zalozony", "czeka-ssh", "pracuje", "czeka", "czeka-bez-modelu")
    while any(p["stan"] in aktywne for p in pody):
        # Polecenia z serwera: plik DOLEJ z liczbą paczek na poda, plik ZAKONCZ wyłącza wszystkie pody.
        if (TU / "ZAKONCZ").exists():
            (TU / "ZAKONCZ").unlink()
            for pod in pody:
                if pod["stan"] in aktywne and pod.get("id"):
                    if pod.get("ip"):
                        ssh(pod, "touch /workspace/autotezy/paczki/STOP", limit=30)
                        sciagnij(pod)
                    usun(pod, "zakonczony-na-polecenie")
            break
        czekajace = [p for p in pody if p["stan"] in ("czeka", "czeka-bez-modelu") and p.get("ip")]
        if (TU / "DOLEJ").exists() or (a.auto_dolej and czekajace):
            ile, adresaci = a.auto_dolej, czekajace
            if (TU / "DOLEJ").exists():
                ile = int((TU / "DOLEJ").read_text().strip() or "0")
                (TU / "DOLEJ").unlink()
                adresaci = [p for p in pody if p["stan"] in ("czeka", "czeka-bez-modelu", "pracuje") and p.get("ip")]
            stan_konta = saldo()
            if stan_konta < MIN_SALDO_USD:
                zdarzenie(f"saldo {stan_konta:.2f} USD ponizej {MIN_SALDO_USD} - wylaczam pody")
                (TU / "ZAKONCZ").touch()
                continue
            # Numeracja wspólna dla równoległych biegów: najwyższa paczka ze wszystkich plików stanu
            # i z rezerwacji (paczki obiecane biegowi, którego proces liczy numery po swojemu).
            przydzielone = [int(n) for p in pody for n in p["paczki"]]
            for plik in TU.glob("stan*.json"):
                przydzielone += [int(n) for p in json.loads(plik.read_text()) for n in p.get("paczki", [])]
            rezerwacja = TU / "ZAREZERWOWANE-DO"
            if rezerwacja.exists():
                przydzielone.append(int(rezerwacja.read_text().strip()))
            nastepna = 1 + max(przydzielone)
            if stan_konta < a.saldo_dolewania or nastepna > OSTATNIA_PACZKA:
                if not getattr(main, "zgloszono_wstrzymanie", False):
                    zdarzenie(f"dolewanie wstrzymane: saldo {stan_konta:.2f} USD, nastepna paczka {nastepna}")
                    main.zgloszono_wstrzymanie = True
            else:
                for pod in adresaci:
                    if nastepna > OSTATNIA_PACZKA:
                        break
                    numery = [f"{n:04d}" for n in range(nastepna, min(nastepna + ile, OSTATNIA_PACZKA + 1))]
                    nastepna += len(numery)
                    dolej(pod, numery)
        for pod in pody:
            try:
                obchod(pod)
            except Exception as blad:  # noqa: BLE001 — jeden pod nie może zatrzymać obchodu pozostałych
                zdarzenie(f"pod {pod['nr']:02d} wyjatek {type(blad).__name__}: {blad}")
        (TU / a.stan).write_text(json.dumps(pody, ensure_ascii=False, indent=1))
        time.sleep(60)
    zdarzenie("KONIEC-ORKESTRACJI " + json.dumps({p["nr"]: p["stan"] for p in pody}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
