#!/usr/bin/env python3
"""Wektory BGE-M3 z ONNX Runtime — ta sama liczba, 2,6 razy szybciej na procesorze.

Pomiar na tym serwerze przy czterech wątkach i pełnym obciążeniu maszyny:
PyTorch 7,1 etykiety/s, ONNX Runtime 18,6 etykiety/s. Wyjście jest identyczne —
`sentence_embedding` eksportu to ten sam CLS z normalizacją, cosinus z wektorem
PyTorcha wynosi 1,0 na próbie kontrolnej.

Wejście  `katalogu roboczego (baza/miejsca.py)/etykiety-{zbior}-v2.jsonl`
Wyjście  `katalogu roboczego (baza/miejsca.py)/wektory-{zbior}-v2.f32` (float32, 1024, znormalizowane)

Bieg jest wznawialny: liczba gotowych wektorów wynika z rozmiaru pliku wyjścia.
Wewnątrz partii etykiety idą do modelu **posortowane po długości**, a wracają
na swoje miejsca — dopełnienie krótkich zdań zerami do najdłuższego w paczce
jest tu główną stratą czasu.

    /danaco-server/danaco-projects/danaco-lex/lex-zapytania/srodowisko/bin/python3 baza/wektory/licz_wektory_onnx.py akty
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer

KORZEN = Path(__file__).resolve().parents[2]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
MODEL = "/danaco-server/danaco-projects/danaco-lex/lex-zapytania/modele/embedder"
WYMIAR = 1024
WSAD = 32
PARTIA = 2048
WATKI = int(sys.argv[2]) if len(sys.argv) > 2 else 12
# Okno tokenów kolekcji. `uslugi/zapytania/tory.py`, `baza/wektory/kontrola_wektorow.py`
# i `kontrola_wektorow.py` liczą zapytanie w oknie 128 — dokument policzony
# w szerszym oknie widzi w etykiecie więcej, niż zapytanie kiedykolwiek zobaczy.
OKNO = int(sys.argv[3]) if len(sys.argv) > 3 else 128
PRZYROSTEK = "" if OKNO == 128 else f"-okno{OKNO}"


def etykiety(zbior: str) -> list[str]:
    plik = W / f"etykiety-{zbior}-v2.jsonl"
    with plik.open(encoding="utf-8") as f:
        return [json.loads(l)["etykieta"] for l in f if l.strip()]


def licz_partie(sesja, tokenizer, teksty: list[str]) -> np.ndarray:
    """Zwraca wektory w kolejności wejścia; do modelu idą posortowane po długości."""
    kolejnosc = sorted(range(len(teksty)), key=lambda i: len(teksty[i]))
    wynik = np.empty((len(teksty), WYMIAR), dtype=np.float32)
    for poczatek in range(0, len(kolejnosc), WSAD):
        indeksy = kolejnosc[poczatek:poczatek + WSAD]
        paczka = tokenizer([teksty[i] for i in indeksy], padding=True,
                           truncation=True, max_length=OKNO, return_tensors="np")
        wyjscie = sesja.run(["sentence_embedding"],
                            {"input_ids": paczka["input_ids"],
                             "attention_mask": paczka["attention_mask"]})[0]
        wyjscie = wyjscie / np.linalg.norm(wyjscie, axis=1, keepdims=True)
        for miejsce, i in enumerate(indeksy):
            wynik[i] = wyjscie[miejsce]
    return wynik


def main() -> int:
    zbior = sys.argv[1] if len(sys.argv) > 1 else "akty"
    # Czwarty argument dzieli zbiór na plastry: `3/0`, `3/1`, `3/2`. Każdy plaster
    # liczy osobny proces do własnego pliku, a `scal_plastry.py` skleja je po
    # kolei w jeden `.f32`. Skalowanie wewnątrz jednej sesji ONNX nasyca się przy
    # ośmiu wątkach (pomiar 15.09: 4 → 27,4/s, 8 → 45,5/s, 16 → 37,9/s), więc
    # trzy procesy po osiem wątków dają na 24 rdzeniach około trzy razy więcej
    # niż jeden proces na dwudziestu czterech.
    plaster = sys.argv[4] if len(sys.argv) > 4 else ""
    ile_plastrow, nr_plastra = (int(x) for x in plaster.split("/")) if plaster else (1, 0)
    znak = f"-p{nr_plastra}z{ile_plastrow}" if ile_plastrow > 1 else ""
    cel = W / f"wektory-{zbior}-v2{PRZYROSTEK}{znak}.f32"
    postep = W / f"POSTEP-wektory-{zbior}-v2{PRZYROSTEK}{znak}.json"

    teksty = etykiety(zbior)
    if ile_plastrow > 1:
        krok = -(-len(teksty) // ile_plastrow)      # sufit dzielenia
        teksty = teksty[nr_plastra * krok:(nr_plastra + 1) * krok]
    gotowe = cel.stat().st_size // (WYMIAR * 4) if cel.exists() else 0
    print(f"{zbior}: etykiet {len(teksty)}, policzonych {gotowe}, wątków {WATKI}, "
          f"okno {OKNO}, plaster {nr_plastra + 1}/{ile_plastrow}, plik {cel.name}",
          flush=True)
    if gotowe >= len(teksty):
        print("nic do liczenia", flush=True)
        return 0

    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    opcje = ort.SessionOptions()
    opcje.intra_op_num_threads = WATKI
    opcje.inter_op_num_threads = 1
    sesja = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", opcje,
                                 providers=["CPUExecutionProvider"])

    start = time.time()
    with cel.open("ab") as wy:
        for poczatek in range(gotowe, len(teksty), PARTIA):
            partia = teksty[poczatek:poczatek + PARTIA]
            wy.write(licz_partie(sesja, tokenizer, partia).tobytes())
            wy.flush()
            zrobione = poczatek + len(partia)
            tempo = (zrobione - gotowe) / max(time.time() - start, 1e-9)
            stan = {"zbior": zbior, "plaster": f"{nr_plastra + 1}/{ile_plastrow}",
                    "policzone": zrobione, "wszystkich": len(teksty),
                    "na_sekunde": round(tempo, 1), "silnik": "onnxruntime",
                    "okno": OKNO,
                    "zostalo_minut": round((len(teksty) - zrobione) / max(tempo, 1e-9) / 60, 1)}
            postep.write_text(json.dumps(stan, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps(stan, ensure_ascii=False), flush=True)
    print(f"{zbior}: gotowe {len(teksty)} w {(time.time()-start)/60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
