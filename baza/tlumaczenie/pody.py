#!/usr/bin/env python3
"""Pody RunPod do tłumaczenia paczek: założenie, stan, gotowość serwera modelu, zamknięcie.

Każda paczka dostaje własny pod z serwerem vLLM (zgodnym z API OpenAI) i własnym kluczem
dostępu. Klucz API RunPod: `bazy-danych/sekrety/DANACO_RUNPOD_API_KEY`. Stan podów (paczka → id,
klucz serwera, czas założenia, czas gotowości) w `PODY.json` katalogu tłumaczeń — z niego czyta
program wysyłający paczki i z niego zamyka się pody.

    python-lex baza/tlumaczenie/pody.py zaloz --paczki 1-15 [--gpu "NVIDIA A40"]
    python-lex baza/tlumaczenie/pody.py stan
    python-lex baza/tlumaczenie/pody.py czekaj --paczki 1-15 [--limit 300]
    python-lex baza/tlumaczenie/pody.py zamknij --paczki 1-15
"""
from __future__ import annotations

import argparse
import json
import secrets
import time
import urllib.error
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
KLUCZ_API = KORZEN / "bazy-danych" / "sekrety" / "DANACO_RUNPOD_API_KEY"
KATALOG = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/tlumaczenia")
STAN = KATALOG / "PODY.json"
API = "https://rest.runpod.io/v1"
OBRAZ = "vllm/vllm-openai:v0.30.0"
MODEL = "Qwen/Qwen3-32B-AWQ"
NAZWA_MODELU = "tlumacz"
# Cloudflare przed API RunPod i pośrednikiem podów odrzuca domyślny podpis Pythona (błąd 1010).
PODPIS = "danaco-lex-tlumaczenie/1.0"


def _api(metoda: str, sciezka: str, cialo: dict | None = None) -> dict:
    klucz = KLUCZ_API.read_text(encoding="utf-8").strip()
    zadanie = urllib.request.Request(
        API + sciezka, method=metoda,
        data=json.dumps(cialo).encode("utf-8") if cialo is not None else None,
        headers={"Authorization": f"Bearer {klucz}", "Content-Type": "application/json",
                 "User-Agent": PODPIS})
    try:
        with urllib.request.urlopen(zadanie, timeout=60) as odp:
            tresc = odp.read().decode("utf-8")
            return json.loads(tresc) if tresc.strip() else {}
    except urllib.error.HTTPError as blad:
        raise RuntimeError(f"RunPod {metoda} {sciezka}: {blad.code} {blad.read().decode()[:500]}") from None


def wczytaj_stan() -> dict:
    return json.loads(STAN.read_text(encoding="utf-8")) if STAN.exists() else {}


def zapisz_stan(stan: dict) -> None:
    KATALOG.mkdir(parents=True, exist_ok=True)
    tymczasowy = STAN.with_suffix(".tmp")
    tymczasowy.write_text(json.dumps(stan, ensure_ascii=False, indent=1), encoding="utf-8")
    tymczasowy.replace(STAN)


def adres(pod_id: str) -> str:
    return f"https://{pod_id}-8000.proxy.runpod.net"


def gotowy(pod_id: str, klucz: str) -> bool:
    """Serwer modelu odpowiada na /v1/models listą z naszym modelem — dopiero wtedy przyjmie pracę."""
    zadanie = urllib.request.Request(adres(pod_id) + "/v1/models",
                                     headers={"Authorization": f"Bearer {klucz}", "User-Agent": PODPIS})
    try:
        with urllib.request.urlopen(zadanie, timeout=15) as odp:
            dane = json.loads(odp.read().decode("utf-8"))
            return any(m.get("id") == NAZWA_MODELU for m in dane.get("data", []))
    except (OSError, ValueError):
        return False


def cialo_poda(nr: int, klucz: str, gpu: str, chmura: str, cuda: str, model: str = MODEL,
               dodatkowe: tuple[str, ...] = ()) -> dict:
    return {
        "name": f"lex-tlumacz-{nr:02d}",
        "imageName": OBRAZ,
        "gpuTypeIds": gpu.split(","),
        "gpuTypePriority": "availability",
        "gpuCount": 1,
        "cloudType": chmura,
        # Obraz vLLM 0.30 jest zbudowany na CUDA 13.0. Na hoście ze sterownikiem CUDA 12.8–12.9
        # działa przez warstwę zgodności, a ta działa tylko na kartach serwerowych (A40, L40, L40S);
        # karty stacji roboczych (RTX A6000, RTX 6000 Ada) — tylko z `--cuda 13.0`.
        "allowedCudaVersions": cuda.split(","),
        "containerDiskInGb": 60,
        "volumeInGb": 0,
        "minVCPUPerGPU": 4,
        "minRAMPerGPU": 24,
        "ports": ["8000/http"],
        "env": {"HF_HUB_DISABLE_TELEMETRY": "1"},
        # Punkt wejścia obrazu to `vllm serve`; tu same argumenty. Tylko flagi stabilne od wielu
        # wydań — nieznana flaga zatrzymałaby serwer, a pod poszedłby w pętlę restartów.
        "dockerStartCmd": [
            model,
            "--served-model-name", NAZWA_MODELU,
            "--max-model-len", "16384",
            "--gpu-memory-utilization", "0.92",
            "--max-num-seqs", "64",
            "--api-key", klucz,
            "--host", "0.0.0.0",
            "--port", "8000",
            *dodatkowe,
        ],
    }


def zakres(tekst: str) -> list[int]:
    wynik: list[int] = []
    for czesc in tekst.split(","):
        if "-" in czesc:
            a, b = czesc.split("-")
            wynik.extend(range(int(a), int(b) + 1))
        else:
            wynik.append(int(czesc))
    return wynik


def zaloz(paczki: list[int], gpu: str, chmura: str, cuda: str, model: str = MODEL,
          dodatkowe: tuple[str, ...] = ()) -> None:
    # Operator zatrzymał pody ręcznie (24.09, 14:08) — dopóki leży ten plik, nowych podów się nie zakłada.
    if (KATALOG / "STOP-ZAKLADANIA").exists():
        raise SystemExit("zakładanie podów wstrzymane: " + str(KATALOG / "STOP-ZAKLADANIA"))
    stan = wczytaj_stan()
    for nr in paczki:
        if str(nr) in stan and not stan[str(nr)].get("zamkniety"):
            print(f"paczka {nr:02d}: pod już jest ({stan[str(nr)]['id']}), pomijam")
            continue
        klucz = secrets.token_hex(24)
        pod = _api("POST", "/pods", cialo_poda(nr, klucz, gpu, chmura, cuda, model, dodatkowe))
        stan[str(nr)] = {"id": pod["id"], "klucz": klucz, "gpu": gpu, "chmura": chmura, "cuda": cuda, "model": model, "dodatkowe": list(dodatkowe),
                         "koszt_h": pod.get("costPerHr"), "zalozony": time.time()}
        zapisz_stan(stan)
        print(f"paczka {nr:02d}: pod {pod['id']} ({gpu}, {chmura}, {pod.get('costPerHr')} USD/h)")


def czekaj(paczki: list[int], limit: int) -> bool:
    stan = wczytaj_stan()
    start = time.time()
    oczekujace = {nr for nr in paczki if not stan[str(nr)].get("gotowy")}
    while oczekujace and time.time() - start < limit:
        for nr in sorted(oczekujace):
            wpis = stan[str(nr)]
            if gotowy(wpis["id"], wpis["klucz"]):
                wpis["gotowy"] = time.time()
                print(f"paczka {nr:02d}: gotowy po {wpis['gotowy'] - wpis['zalozony']:.0f} s od założenia")
                oczekujace.discard(nr)
                zapisz_stan(stan)
        if oczekujace:
            time.sleep(10)
    for nr in sorted(oczekujace):
        print(f"paczka {nr:02d}: NIE GOTOWY po {limit} s")
    return not oczekujace


def pokaz_stan() -> None:
    for nr, wpis in sorted(wczytaj_stan().items(), key=lambda x: int(x[0])):
        if wpis.get("zamkniety"):
            print(f"paczka {int(nr):02d}: zamknięty")
            continue
        try:
            pod = _api("GET", f"/pods/{wpis['id']}")
            status = pod.get("desiredStatus")
        except RuntimeError as blad:
            status = f"błąd: {blad}"
        print(f"paczka {int(nr):02d}: {wpis['id']} {status} gotowy={gotowy(wpis['id'], wpis['klucz'])}")


def zamknij(paczki: list[int]) -> None:
    stan = wczytaj_stan()
    for nr in paczki:
        wpis = stan.get(str(nr))
        if not wpis or wpis.get("zamkniety"):
            continue
        try:
            _api("DELETE", f"/pods/{wpis['id']}")
        except RuntimeError as blad:
            # Pod skasowany ręcznie w panelu RunPod: nie ma czego zamykać, zapisujemy jako zamknięty.
            if " 404 " not in str(blad):
                raise
            print(f"paczka {nr:02d}: pod {wpis['id']} już nie istnieje")
        wpis["zamkniety"] = time.time()
        zapisz_stan(stan)
        print(f"paczka {nr:02d}: pod {wpis['id']} zamknięty")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("polecenie", choices=["zaloz", "stan", "czekaj", "zamknij"])
    a.add_argument("--paczki", default="1-15")
    a.add_argument("--gpu", default="NVIDIA A40,NVIDIA L40,NVIDIA L40S",
                   help="karty 48 GB w kolejności dostępności, po przecinku")
    a.add_argument("--cuda", default="13.0,12.9,12.8", help="dopuszczalne wersje CUDA hosta")
    a.add_argument("--model", default=MODEL, help="repozytorium modelu na Hugging Face")
    a.add_argument("--dodatkowe", default="", help="dalsze flagi serwera vLLM, np. \"--quantization fp8\"")
    a.add_argument("--chmura", default="COMMUNITY", choices=["COMMUNITY", "SECURE"])
    a.add_argument("--limit", type=int, default=300)
    arg = a.parse_args()
    paczki = zakres(arg.paczki)
    if arg.polecenie == "zaloz":
        zaloz(paczki, arg.gpu, arg.chmura, arg.cuda, arg.model, tuple(arg.dodatkowe.split()))
    elif arg.polecenie == "czekaj":
        return 0 if czekaj(paczki, arg.limit) else 1
    elif arg.polecenie == "stan":
        pokaz_stan()
    else:
        zamknij(paczki)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
