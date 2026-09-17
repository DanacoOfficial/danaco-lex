#!/usr/bin/env python3
"""Liczenie wektorow BGE-M3 na karcie — program uruchamiany NA PODZIE.

Czyta `etykiety.jsonl` ({"nr": ..., "etykieta": ...}) i zapisuje `wektory.jsonl`
({"nr": ..., "v": [1024 liczb]}). Model ten sam co na serwerze (BAAI/bge-m3),
**okno 128 znacznikow i normalizacja L2** — tak samo jak liczy `Zanurzacz` na
procesorze, zeby wektory z poda i z serwera lezaly w jednej przestrzeni.

    python3 pod_licz_wektory.py etykiety.jsonl wektory.jsonl [wsad]
"""
import json
import sys
import time

import torch
from transformers import AutoModel, AutoTokenizer

MODEL = "BAAI/bge-m3"
OKNO = 128


def main() -> int:
    wejscie, wyjscie = sys.argv[1], sys.argv[2]
    wsad = int(sys.argv[3]) if len(sys.argv) > 3 else 256
    urzadzenie = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModel.from_pretrained(MODEL, torch_dtype=torch.float16).to(urzadzenie).eval()

    wiersze = [json.loads(w) for w in open(wejscie, encoding="utf-8")]
    print(f"urzadzenie {urzadzenie} · etykiet {len(wiersze)}", flush=True)
    start = time.time()
    with open(wyjscie, "w", encoding="utf-8") as f, torch.inference_mode():
        for i in range(0, len(wiersze), wsad):
            paczka = wiersze[i:i + wsad]
            wejscia = tok([r["etykieta"] for r in paczka], padding=True, truncation=True,
                          max_length=OKNO, return_tensors="pt").to(urzadzenie)
            wynik = model(**wejscia).last_hidden_state[:, 0]          # CLS, jak w BGE-M3 dense
            wynik = torch.nn.functional.normalize(wynik, p=2, dim=1)  # L2, jak na serwerze
            for rekord, wektor in zip(paczka, wynik.float().cpu().tolist()):
                f.write(json.dumps({"nr": rekord["nr"], "v": wektor}) + "\n")
            if (i // wsad) % 20 == 0:
                tempo = (i + len(paczka)) / max(1e-6, time.time() - start)
                print(f"  {i + len(paczka)}/{len(wiersze)} · {tempo:.0f}/s", flush=True)
    print(f"KONIEC {len(wiersze)} w {time.time() - start:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
