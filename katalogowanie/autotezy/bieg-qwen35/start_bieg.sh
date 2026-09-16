#!/bin/bash
# Bieg tez Qwen3.5-35B-A3B-FP8 na jednym podzie w trybie czuwania: paczki z argumentów, potem
# kolejne dogrywane do paczki/. Ponowne uruchomienie nie instaluje ani nie pobiera tego, co już jest.
# Użycie na podzie: setsid nohup bash start_bieg.sh 0002 0003 > dzienniki/bieg.log 2>&1 < /dev/null &
# Bez argumentów bierze wszystkie paczki z katalogu. Koniec czuwania: plik paczki/STOP.
cd /workspace/autotezy || exit 1
mkdir -p paczki wyniki dzienniki /workspace/modele
echo "START $(date -u +%T)"
(cd paczki && sha256sum -c SUMY.sha256) || { echo "SUMY-NIEZGODNE"; echo BIEGI-ZAKONCZONE; exit 2; }

MODEL=/workspace/modele/Qwen3.5-35B-A3B-FP8
UV=/root/.local/bin/uv
[ -x "$UV" ] || curl -LsSf https://astral.sh/uv/install.sh | sh > dzienniki/uv.log 2>&1
if [ ! -f "$MODEL/.pobrany" ]; then
  (
    $UV tool run --from huggingface_hub hf download Qwen/Qwen3.5-35B-A3B-FP8 --local-dir "$MODEL" \
      > dzienniki/pobieranie-modelu.log 2>&1 && touch "$MODEL/.pobrany"
    echo "MODEL rc=$? $(date -u +%T)"
  ) &
fi
if [ ! -x /root/venv/bin/vllm ]; then
  $UV venv /root/venv --python 3.12 > dzienniki/venv.log 2>&1
  VIRTUAL_ENV=/root/venv $UV pip install "vllm==0.29.0" ninja > dzienniki/instalacja.log 2>&1
  echo "VLLM rc=$? $(date -u +%T)"
fi
wait
echo "GOTOWE $(date -u +%T)"
export PATH=/root/venv/bin:$PATH
# Na części maszyn CUDA jest zainicjowana przed rozwidleniem silnika — fork kończy się błędem.
export VLLM_WORKER_MULTIPROC_METHOD=spawn
# RTX PRO 6000 Blackwell: vLLM 0.29 odrzuca kartę w FlashInfer („sm75 or higher”) — silnik uwagi Triton.
if nvidia-smi --query-gpu=name --format=csv,noheader | grep -q Blackwell; then
  export VLLM_ATTENTION_BACKEND="${VLLM_ATTENTION_BACKEND:-TRITON_ATTN}"
  # Przechwytywanie grafów CUDA kończyło się tu brakiem pamięci — tryb eager i 85 % pamięci karty.
  export DANACO_EAGER=1 DANACO_GPU_MEM=0.85
fi

paczki=()
if [ "$#" -gt 0 ]; then
  for p in "$@"; do paczki+=("paczki/paczka-$p.jsonl.zst"); done
else
  paczki=(paczki/paczka-*.jsonl.zst)
fi
echo "START paczki ${#paczki[@]} $(date -u +%T)"
python -u generuj_autotezy.py --paczka "${paczki[@]}" --porcje 1-2 --okno 32768 --czuwaj \
  --model "$MODEL" --prompt /workspace/autotezy/prompt_systemowy.txt \
  --wyniki wyniki --bez-myslenia --bez-obrazow >> dzienniki/paczki.log 2>&1
echo "KONIEC paczki rc=$? $(date -u +%T)"
echo BIEGI-ZAKONCZONE
