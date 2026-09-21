#!/usr/bin/env python3
"""Kolekcja testowa `lex_przepisy_rozczl` — wektory rozczłonkowane obok produkcji.

Punkt = przepis (ten sam identyfikator co w `lex_przepisy`), trzy wektory nazwane:
  numer      — „art. 10"
  tresc150   — „nazwa aktu · tytuł" ≤ 150 znaków
  tresc110   — „nazwa aktu · tytuł" ≤ 110 znaków
Etykiety z `baza/wektory/etykiety_rozczlonkowane.py`. Każdy unikalny tekst liczony raz
(ONNX Runtime, BGE-M3, okno 128, normalizacja — jak `licz_wektory_onnx.py`).
Bufor wektorów wznawialny: zrodla/wyciag/wektory/rozczl-bufor.f32 + rozczl-teksty.json.
Kolekcji produkcyjnej nie dotyka.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import requests
from transformers import AutoTokenizer

W = Path(__file__).resolve().parents[1] / "zrodla_biblioteka" / "wyciag" / "wektory"
MODEL = "/danaco/programy/modele/embedder"
QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_przepisy_rozczl"
WYM = 1024
WSAD = 64
WATKI = int(sys.argv[1]) if len(sys.argv) > 1 else 16


def czytaj(nazwa):
    return [json.loads(l) for l in (W / f"etykiety-przepisy-{nazwa}-v2.jsonl").open(encoding="utf-8") if l.strip()]


def main() -> int:
    t150, t110, numery = czytaj("tresc150"), czytaj("tresc110"), czytaj("numer")
    teksty = list(dict.fromkeys([r["etykieta"] for r in numery] + [r["etykieta"] for r in t150]
                                + [r["etykieta"] for r in t110]))
    bufor, spis = W / "rozczl-bufor.f32", W / "rozczl-teksty.json"
    if spis.exists() and json.loads(spis.read_text(encoding="utf-8")) != teksty:
        sys.exit("spis tekstów zmienił się — usuń rozczl-bufor.f32 i rozczl-teksty.json")
    spis.write_text(json.dumps(teksty, ensure_ascii=False), encoding="utf-8")
    gotowe = bufor.stat().st_size // (WYM * 4) if bufor.exists() else 0
    print(f"tekstów unikalnych {len(teksty)}, policzonych {gotowe}", flush=True)

    if gotowe < len(teksty):
        tok = AutoTokenizer.from_pretrained(MODEL)
        o = ort.SessionOptions(); o.intra_op_num_threads = WATKI; o.inter_op_num_threads = 1
        sesja = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", o, providers=["CPUExecutionProvider"])
        start = time.time()
        with bufor.open("ab") as wy:
            PARTIA = 4096
            for p in range(gotowe, len(teksty), PARTIA):
                partia = teksty[p:p + PARTIA]
                kolej = sorted(range(len(partia)), key=lambda i: len(partia[i]))
                wynik = np.empty((len(partia), WYM), dtype=np.float32)
                for b in range(0, len(kolej), WSAD):
                    idx = kolej[b:b + WSAD]
                    t = tok([partia[i] for i in idx], padding=True, truncation=True, max_length=128, return_tensors="np")
                    v = sesja.run(["sentence_embedding"], {"input_ids": t["input_ids"], "attention_mask": t["attention_mask"]})[0]
                    v = v / np.linalg.norm(v, axis=1, keepdims=True)
                    for m, i in enumerate(idx):
                        wynik[i] = v[m]
                wy.write(wynik.tobytes()); wy.flush()
                zrob = p + len(partia)
                tempo = (zrob - gotowe) / (time.time() - start)
                print(json.dumps({"policzone": zrob, "z": len(teksty), "na_sekunde": round(tempo, 1),
                                  "zostalo_min": round((len(teksty) - zrob) / tempo / 60, 1)}), flush=True)

    macierz = np.fromfile(bufor, dtype=np.float32).reshape(-1, WYM)
    pozycja = {t: i for i, t in enumerate(teksty)}
    requests.delete(f"{QDRANT}/collections/{KOLEKCJA}", timeout=60)
    r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}", json={
        "vectors": {n: {"size": WYM, "distance": "Cosine"} for n in ("numer", "tresc150", "tresc110")},
        "hnsw_config": {"m": 16, "ef_construct": 100}}, timeout=60)
    r.raise_for_status()
    for s in range(0, len(t150), 256):
        punkty = []
        for a, b in zip(t150[s:s + 256], t110[s:s + 256]):
            punkty.append({"id": a["id"], "payload": {"eli": a["eli"], "akt": a["akt"], "oznaczenie": a["oznaczenie"],
                                                      "numer": a["numer"], "etykieta150": a["etykieta"], "etykieta110": b["etykieta"]},
                           "vector": {"numer": macierz[pozycja[a["numer"].lower()]].tolist(),
                                      "tresc150": macierz[pozycja[a["etykieta"]]].tolist(),
                                      "tresc110": macierz[pozycja[b["etykieta"]]].tolist()}})
        requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=true", json={"points": punkty}, timeout=300).raise_for_status()
    info = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=60).json()["result"]
    print(json.dumps({"kolekcja": KOLEKCJA, "punktow": info["points_count"], "status": info["status"]}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
