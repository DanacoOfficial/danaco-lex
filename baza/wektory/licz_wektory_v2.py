#!/usr/bin/env python3
"""Liczy wektory BGE-M3 dla etykiet v2 — lokalnie, na procesorze.

Wejście:  zrodla/wyciag/wektory/etykiety-{przepisy,akty}-v2.jsonl
Wyjście:  zrodla/wyciag/wektory/wektory-{przepisy,akty}-v2.f32  (float32, 1024,
          znormalizowane) + POSTEP-*.json z licznikiem, żeby bieg dało się wznowić.

Dopisuje do pliku wyjściowego partiami; przerwany bieg wznawia się od liczby
gotowych wektorów, nie liczy niczego drugi raz.

    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/licz_wektory_v2.py przepisy
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
MODEL = "/danaco/programy/modele/embedder"
WYMIAR = 1024
WSAD = 64
PARTIA = 4096          # co tyle wektorów dopisujemy do pliku i meldujemy postęp


def etykiety(zbior: str) -> list[str]:
    plik = W / f"etykiety-{zbior}-v2.jsonl"
    teksty = []
    with plik.open(encoding="utf-8") as f:
        for linia in f:
            if linia.strip():
                teksty.append(json.loads(linia)["etykieta"])
    return teksty


def main() -> int:
    zbior = sys.argv[1] if len(sys.argv) > 1 else "przepisy"
    cel = W / f"wektory-{zbior}-v2.f32"
    postep = W / f"POSTEP-wektory-{zbior}-v2.json"

    teksty = etykiety(zbior)
    gotowe = cel.stat().st_size // (WYMIAR * 4) if cel.exists() else 0
    print(f"{zbior}: etykiet {len(teksty)}, policzonych {gotowe}", flush=True)
    if gotowe >= len(teksty):
        print("nic do liczenia", flush=True)
        return 0

    torch.set_num_threads(24)
    model = SentenceTransformer(MODEL, device="cpu")
    model.max_seq_length = 192

    start = time.time()
    with cel.open("ab") as wy:
        for poczatek in range(gotowe, len(teksty), PARTIA):
            partia = teksty[poczatek:poczatek + PARTIA]
            wektory = model.encode(
                partia, batch_size=WSAD, normalize_embeddings=True,
                convert_to_numpy=True, show_progress_bar=False,
            ).astype(np.float32)
            wy.write(wektory.tobytes())
            wy.flush()
            zrobione = poczatek + len(partia)
            uplyw = time.time() - start
            tempo = (zrobione - gotowe) / max(uplyw, 1e-9)
            zostalo = (len(teksty) - zrobione) / max(tempo, 1e-9)
            stan = {"zbior": zbior, "policzone": zrobione, "wszystkich": len(teksty),
                    "na_sekunde": round(tempo, 1), "zostalo_minut": round(zostalo / 60, 1)}
            postep.write_text(json.dumps(stan, ensure_ascii=False) + "\n",
                              encoding="utf-8")
            print(json.dumps(stan, ensure_ascii=False), flush=True)
    print(f"{zbior}: gotowe {len(teksty)} wektorów w {(time.time()-start)/60:.1f} min",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
