#!/bin/bash
# Szybki start poda: uv zamiast pip (instalacja vLLM ok. 1-2 min zamiast 10), model pobierany
# rownolegle z instalacja, potem od razu generowanie paczek podanych w argumentach.
# Uzycie na podzie: bash start_pod_szybki.sh 0003 0004
cd /workspace/autotezy
mkdir -p paczki wyniki dzienniki /workspace/modele
echo "START $(date -u +%T)"
curl -LsSf https://astral.sh/uv/install.sh | sh > dzienniki/uv.log 2>&1
UV=/root/.local/bin/uv
( $UV tool run --from huggingface_hub hf download DanacoCore/pan-paragraf --local-dir /workspace/modele/pan-paragraf > dzienniki/pobieranie-modelu.log 2>&1; echo "MODEL rc=$? $(date -u +%T)" ) &
$UV venv /root/venv --python 3.12 > dzienniki/venv.log 2>&1
VIRTUAL_ENV=/root/venv $UV pip install "vllm==0.29.0" ninja > dzienniki/instalacja.log 2>&1
echo "VLLM rc=$? $(date -u +%T)"
wait
echo "GOTOWE $(date -u +%T)"
export PATH=/root/venv/bin:$PATH
for p in "$@"; do
  echo "START paczka $p $(date -u +%T)"
  python -u generuj_autotezy.py --paczka paczki/paczka-$p.jsonl.zst --porcje 1-10 --okno 32768 > dzienniki/paczka-$p.log 2>&1
  echo "KONIEC paczka $p rc=$? $(date -u +%T)"
done
echo BIEGI-ZAKONCZONE
