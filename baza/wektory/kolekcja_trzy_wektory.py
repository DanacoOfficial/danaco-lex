#!/usr/bin/env python3
"""Kolekcja testowa `lex_przepisy_trzy` — pełne rozczłonkowanie etykiety na trzy wektory.

Wariant po pomiarze z `ROZCZLONKOWANIE-20260915.json`: limit 110 znaków przy nazwie
aktu na początku ucinał tytuł przepisu, więc wszystkie artykuły długiego aktu dostawały
ten sam wektor. Tu każdy człon ma własny wektor:
  numer   „art. 10" (wektory z `rozczl-bufor.f32`)
  akt     nazwa aktu bez formuły identyfikacyjnej (4 167 unikalnych)
  tytul   tytuł przepisu ≤ 150 znaków na granicy słowa (74 302 unikalne)
ONNX Runtime, BGE-M3, okno 128, normalizacja. Bufor wznawialny `trzy-bufor.f32`.
Produkcji nie dotyka.
"""
from __future__ import annotations

import os
import json
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import requests
from transformers import AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etykiety_rozczlonkowane import utnij

W = Path(__file__).resolve().parents[1] / "zrodla_biblioteka" / "wyciag" / "wektory"
MODEL = "/danaco-server/danaco-projects/danaco-lex/lex-zapytania/modele/embedder"
QDRANT = "http://127.0.0.1:6333"
def _naglowki_qdrant() -> dict:
    """Nagłówek api-key Qdranta: LEX_QDRANT_KLUCZ albo wiersz QDRANT__SERVICE__API_KEY= z /etc/danaco/secrets/danaco-lex/qdrant.env."""
    klucz = os.environ.get("LEX_QDRANT_KLUCZ", "")
    if not klucz:
        try:
            with open(os.environ.get("LEX_QDRANT_KLUCZ_PLIK", "/etc/danaco/secrets/danaco-lex/qdrant.env"), encoding="utf-8") as plik:
                for wiersz in plik:
                    if wiersz.startswith("QDRANT__SERVICE__API_KEY="):
                        klucz = wiersz.split("=", 1)[1].strip()
        except OSError:
            pass
    return {"api-key": klucz} if klucz else {}

KOLEKCJA = "lex_przepisy_trzy"
WYM = 1024
ZRODLA = ("etykiety-przepisy-v2.jsonl", "etykiety-przepisy-v2-uzupelnienie.jsonl")


def main() -> int:
    rekordy = []
    for f in ZRODLA:
        for l in (W / f).open(encoding="utf-8"):
            if not l.strip():
                continue
            r = json.loads(l)
            cz = [c.strip() for c in r["etykieta"].split(" · ")]
            rekordy.append({"id": r["id"], "eli": r["eli"], "akt": r["akt"], "oznaczenie": r["oznaczenie"],
                            "numer": cz[0].lower(), "nazwa": r.get("nazwa_aktu") or (cz[1] if len(cz) >= 2 else ""),
                            "tytul": utnij(cz[-1] if len(cz) >= 3 else "", 150)})
    teksty = list(dict.fromkeys([r["nazwa"] for r in rekordy] + [r["tytul"] for r in rekordy]))
    bufor, spis = W / "trzy-bufor.f32", W / "trzy-teksty.json"
    spis.write_text(json.dumps(teksty, ensure_ascii=False), encoding="utf-8")
    gotowe = bufor.stat().st_size // (WYM * 4) if bufor.exists() else 0
    print(f"tekstów unikalnych {len(teksty)}, policzonych {gotowe}", flush=True)
    if gotowe < len(teksty):
        tok = AutoTokenizer.from_pretrained(MODEL)
        o = ort.SessionOptions(); o.intra_op_num_threads = 16; o.inter_op_num_threads = 1
        s = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", o, providers=["CPUExecutionProvider"])
        start = time.time()
        with bufor.open("ab") as wy:
            for p in range(gotowe, len(teksty), 4096):
                partia = teksty[p:p + 4096]
                kolej = sorted(range(len(partia)), key=lambda i: len(partia[i]))
                wynik = np.empty((len(partia), WYM), dtype=np.float32)
                for b in range(0, len(kolej), 64):
                    idx = kolej[b:b + 64]
                    t = tok([partia[i] or " " for i in idx], padding=True, truncation=True, max_length=128, return_tensors="np")
                    v = s.run(["sentence_embedding"], {"input_ids": t["input_ids"], "attention_mask": t["attention_mask"]})[0]
                    v = v / np.linalg.norm(v, axis=1, keepdims=True)
                    for m, i in enumerate(idx):
                        wynik[i] = v[m]
                wy.write(wynik.tobytes()); wy.flush()
                zrob = p + len(partia); tempo = (zrob - gotowe) / (time.time() - start)
                print(json.dumps({"policzone": zrob, "z": len(teksty), "na_sekunde": round(tempo, 1),
                                  "zostalo_min": round((len(teksty) - zrob) / tempo / 60, 1)}), flush=True)
    m = np.fromfile(bufor, dtype=np.float32).reshape(-1, WYM)
    poz = {t: i for i, t in enumerate(teksty)}
    num_teksty = json.loads((W / "rozczl-teksty.json").read_text(encoding="utf-8"))
    num_m = np.fromfile(W / "rozczl-bufor.f32", dtype=np.float32).reshape(-1, WYM)
    num_poz = {t: i for i, t in enumerate(num_teksty)}
    requests.delete(f"{QDRANT}/collections/{KOLEKCJA}", headers=_naglowki_qdrant(), timeout=60)
    requests.put(f"{QDRANT}/collections/{KOLEKCJA}", headers=_naglowki_qdrant(), json={
        "vectors": {n: {"size": WYM, "distance": "Cosine"} for n in ("numer", "akt", "tytul")},
        "hnsw_config": {"m": 16, "ef_construct": 100}}, timeout=60).raise_for_status()
    for s0 in range(0, len(rekordy), 256):
        pk = [{"id": r["id"], "payload": {k: r[k] for k in ("eli", "akt", "oznaczenie", "numer", "nazwa", "tytul")},
               "vector": {"numer": num_m[num_poz[r["numer"]]].tolist(), "akt": m[poz[r["nazwa"]]].tolist(),
                          "tytul": m[poz[r["tytul"]]].tolist()}} for r in rekordy[s0:s0 + 256]]
        requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=true", headers=_naglowki_qdrant(), json={"points": pk}, timeout=300).raise_for_status()
    info = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", headers=_naglowki_qdrant(), timeout=60).json()["result"]
    print(json.dumps({"kolekcja": KOLEKCJA, "punktow": info["points_count"]}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
