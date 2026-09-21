#!/usr/bin/env python3
"""Liczy wektory dla pliku dopełniającego v2 i wgrywa je do `lex_przepisy`.

Wejście:  zrodla/wyciag/wektory/etykiety-przepisy-v2-uzupelnienie.jsonl
Wyjście:  zrodla/wyciag/wektory/wektory-przepisy-v2-uzupelnienie.f32
          + upsert do kolekcji `lex_przepisy` (te same identyfikatory punktów)

Konwencja zgodna z kolekcją i z torem zapytań: `BAAI/bge-m3` z
`/danaco/programy/modele/embedder`, **okno 128 tokenów**, wektory znormalizowane,
1024 wymiary, metryka Cosine. Okno 128 — tak liczy `uslugi/zapytania/tory.py`,
`baza/wektory/kontrola_wektorow.py` i `baza/wektory/kontrola_wektorow.py`; wektor liczony
w innym oknie nie leży w tej samej przestrzeni co reszta kolekcji.

Nie rusza `etykiety-przepisy-v2.jsonl` ani `wektory-przepisy-v2.f32`.
Idempotentny: plik wektorów dopisuje się partiami i wznawia od gotowych,
upsert nadpisuje punkty o tych samych identyfikatorach.

    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/zasil_uzupelnienie_v2.py
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import requests

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
ETYKIETY = W / "etykiety-przepisy-v2-uzupelnienie.jsonl"
WEKTORY = W / "wektory-przepisy-v2-uzupelnienie.f32"
METRYKA = W / "METRYKA-uzupelnienie-v2.json"
MODEL = "/danaco/programy/modele/embedder"
QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_przepisy"
WYMIAR = 1024
OKNO = 128
WSAD = 64
PARTIA = 2048


def punktow() -> int:
    r = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=30)
    r.raise_for_status()
    return r.json()["result"]["points_count"]


def main() -> int:
    meta = [json.loads(l) for l in ETYKIETY.open(encoding="utf-8") if l.strip()]
    if not meta:
        print("plik dopełniający pusty — nic do zrobienia")
        return 0
    teksty = [m["etykieta"] for m in meta]
    przed = punktow()
    print(f"{KOLEKCJA}: punktów przed = {przed}; do doliczenia {len(meta)}", flush=True)

    gotowe = WEKTORY.stat().st_size // (WYMIAR * 4) if WEKTORY.exists() else 0
    if gotowe > len(teksty):
        raise SystemExit(f"plik wektorów ma {gotowe} > {len(teksty)} etykiet — usuń go i policz od nowa")
    if gotowe < len(teksty):
        import torch
        from sentence_transformers import SentenceTransformer
        torch.set_num_threads(8)
        model = SentenceTransformer(MODEL, device="cpu")
        model.max_seq_length = OKNO
        start = time.time()
        with WEKTORY.open("ab") as wy:
            for p in range(gotowe, len(teksty), PARTIA):
                partia = teksty[p:p + PARTIA]
                v = model.encode(partia, batch_size=WSAD, normalize_embeddings=True,
                                 convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
                wy.write(v.tobytes())
                wy.flush()
                print(f"  policzone {min(p + PARTIA, len(teksty))}/{len(teksty)}"
                      f"  ({time.time() - start:.0f} s)", flush=True)
        print(f"wektory policzone w {time.time() - start:.1f} s", flush=True)

    surowe = np.fromfile(WEKTORY, dtype=np.float32)
    n = surowe.size // WYMIAR
    if n != len(meta):
        raise SystemExit(f"wektorów {n}, etykiet {len(meta)} — przerywam")
    v = surowe.reshape(n, WYMIAR)
    normy = np.linalg.norm(v, axis=1)
    print(f"norma min {normy.min():.6f} max {normy.max():.6f}", flush=True)

    wyslane = 0
    for i in range(0, n, 256):
        punkty = []
        for j in range(i, min(i + 256, n)):
            m = meta[j]
            punkty.append({
                "id": int(m["id"]),
                "vector": v[j].tolist(),
                "payload": {
                    "etykieta": m["etykieta"], "znakow": m.get("znakow"),
                    "akt": m.get("akt"), "eli": m.get("eli"),
                    "oznaczenie": m.get("oznaczenie"),
                    "numer_kanon": m.get("numer_kanon"), "uchylony": m.get("uchylony"),
                },
            })
        r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=true",
                         json={"points": punkty}, timeout=180)
        if r.status_code != 200:
            raise SystemExit(f"Qdrant odmówił zapisu: {r.status_code} {r.text[:300]}")
        wyslane += len(punkty)
        print(f"  wysłane {wyslane}/{n}", flush=True)

    # kontrola: wektor z powrotem z kolekcji ma stanąć na 1,000000 wobec policzonego
    prob = list(range(0, n, max(1, n // 20)))[:20]
    r = requests.post(f"{QDRANT}/collections/{KOLEKCJA}/points",
                      json={"ids": [int(meta[j]["id"]) for j in prob],
                            "with_payload": True, "with_vector": True}, timeout=120)
    r.raise_for_status()
    po_id = {p["id"]: p for p in r.json()["result"]}
    cos_min, etykiety_zgodne = 1.0, True
    for j in prob:
        p = po_id.get(int(meta[j]["id"]))
        if p is None:
            cos_min, etykiety_zgodne = 0.0, False
            continue
        cos_min = min(cos_min, float(np.dot(np.asarray(p["vector"], dtype=np.float32), v[j])))
        etykiety_zgodne &= p["payload"].get("etykieta") == meta[j]["etykieta"]
    po = punktow()
    wynik = {
        "punktow_przed": przed, "wgranych": wyslane, "punktow_po": po,
        "round_trip_cosinus_min": round(cos_min, 6),
        "etykiety_zgodne": bool(etykiety_zgodne),
        "okno_tokenow": OKNO, "model": MODEL, "wymiar": WYMIAR,
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=1), flush=True)
    if METRYKA.exists():
        m = json.loads(METRYKA.read_text(encoding="utf-8"))
        m["zasilenie"] = wynik
        METRYKA.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
