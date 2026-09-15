# Nowy pod do autotez — procedura sprawdzona 14.09.2026

## Konfiguracja poda (API RunPod: `POST https://rest.runpod.io/v1/pods`, nagłówek `User-Agent` wymagany — bez niego Cloudflare 1010)

| Pole | Wartość |
|---|---|
| imageName | `runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404` |
| gpuTypeIds | `NVIDIA L40S` (zapas: `NVIDIA RTX 6000 Ada Generation`, `NVIDIA A40`) |
| containerDiskInGb / volumeInGb | 30 / 60 |
| volumeMountPath | `/workspace` |
| ports | `22/tcp`, `supportPublicIp: true` |
| env.PUBLIC_KEY | klucz `~/.ssh/id_ed25519_runpod.pub` z danaco-server |

Obraz `vllm/vllm-openai` nie ma serwera SSH — nie da się na niego nic wgrać.

## Czasy zmierzone (L40S)

| Krok | Czas |
|---|---|
| pobranie modelu `DanacoCore/pan-paragraf` (21 GB) | ok. 3 min |
| instalacja vLLM 0.29.0 (z PyTorch 2.13) | ok. 10 min |
| ładowanie modelu do GPU | 30–90 s |

## Kroki

1. `scp -P <port> przygotuj_pod.sh prompt_systemowy.txt generuj_autotezy.py root@<ip>:/workspace/autotezy/`
2. na podzie w tle: `bash przygotuj_pod.sh > dzienniki/przygotuj.log 2>&1`
3. `scp` paczek do `/workspace/autotezy/paczki/`, kontrola `sha256sum` z `MANIFEST.jsonl`
4. start: `PATH=/root/venv/bin:$PATH python -u generuj_autotezy.py --paczka paczki/paczka-NNNN.jsonl.zst --porcje 1-10 --okno 32768`
   — `PATH` z `/root/venv/bin` jest konieczny (vLLM szuka `ninja` w `PATH`)
5. wyniki: `rsync` z `/workspace/autotezy/wyniki/`

## Skrócenie startu kolejnych podów

Network Volume RunPod (jedno centrum danych) z gotowym `/root/venv` przeniesionym na wolumin
i modelem — nowy pod pomija kroki 2 (13 min) i zaczyna od ładowania modelu.
