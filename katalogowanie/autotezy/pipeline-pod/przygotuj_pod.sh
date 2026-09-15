#!/bin/bash
# Przygotowanie poda RunPod do generowania autotez — sprawdzone 14.09.2026 na L40S.
# Obraz: runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404 (system blokuje pip w Pythonie
# systemowym, dlatego osobne srodowisko). Wersje przypiete do tych, na ktorych przeszedl test.
# Uzycie na podzie: bash przygotuj_pod.sh > /workspace/autotezy/dzienniki/przygotuj.log 2>&1
set -e
mkdir -p /workspace/autotezy/{paczki,wyniki,dzienniki} /workspace/modele
python3 -m venv /root/venv
/root/venv/bin/pip install -q -U pip huggingface_hub
( /root/venv/bin/hf download DanacoCore/pan-paragraf --local-dir /workspace/modele/pan-paragraf \
    > /workspace/autotezy/dzienniki/pobieranie-modelu.log 2>&1; echo "MODEL-POBRANY rc=$?" ) &
# ninja jest potrzebny vLLM do kompilacji jader przy starcie silnika — bez niego start pada.
/root/venv/bin/pip install -q "vllm==0.29.0" ninja
/root/venv/bin/python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, torch.cuda.is_available())"
wait
du -sh /workspace/modele/pan-paragraf
echo PRZYGOTOWANIE-ZAKONCZONE
