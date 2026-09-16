#!/bin/bash
# Próba jednej paczki v2 (100 orzeczeń, prompt v3) na dwóch modelach po kolei:
# Qwen3.5-35B-A3B-FP8, potem Pan Paragraf. Obraz runpod/pytorch, vLLM 0.29.0 przez uv.
# Użycie na podzie: nohup bash start_proba.sh > dzienniki/proba.log 2>&1 &
cd /workspace/autotezy || exit 1
mkdir -p paczki wyniki/qwen35 wyniki/pan-paragraf dzienniki /workspace/modele
echo "START $(date -u +%T)"
(cd paczki && sha256sum -c SUMY.sha256) || { echo "SUMY-NIEZGODNE"; exit 2; }

curl -LsSf https://astral.sh/uv/install.sh | sh > dzienniki/uv.log 2>&1
UV=/root/.local/bin/uv
for model in Qwen/Qwen3.5-35B-A3B-FP8 DanacoCore/pan-paragraf; do
  (
    $UV tool run --from huggingface_hub hf download "$model" --local-dir "/workspace/modele/${model#*/}" \
      > "dzienniki/pobieranie-${model#*/}.log" 2>&1
    echo "MODEL $model rc=$? $(date -u +%T)"
  ) &
done
$UV venv /root/venv --python 3.12 > dzienniki/venv.log 2>&1
VIRTUAL_ENV=/root/venv $UV pip install "vllm==0.29.0" ninja > dzienniki/instalacja.log 2>&1
echo "VLLM rc=$? $(date -u +%T)"
wait
echo "GOTOWE $(date -u +%T)"
export PATH=/root/venv/bin:$PATH

echo "START qwen35 $(date -u +%T)"
python -u generuj_autotezy.py --paczka paczki/paczka-0001.jsonl.zst --porcje 1-2 --okno 32768 \
  --model /workspace/modele/Qwen3.5-35B-A3B-FP8 --wyniki wyniki/qwen35 --bez-myslenia --bez-obrazow \
  > dzienniki/qwen35.log 2>&1
echo "KONIEC qwen35 rc=$? $(date -u +%T)"

echo "START pan-paragraf $(date -u +%T)"
python -u generuj_autotezy.py --paczka paczki/paczka-0001.jsonl.zst --porcje 1-2 --okno 32768 \
  --model /workspace/modele/pan-paragraf --wyniki wyniki/pan-paragraf \
  > dzienniki/pan-paragraf.log 2>&1
echo "KONIEC pan-paragraf rc=$? $(date -u +%T)"
echo PROBA-ZAKONCZONA
