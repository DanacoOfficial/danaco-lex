#!/usr/bin/env python3
"""Wyszukiwanie w kolekcjach wektorów LEX — dwa poziomy wg decyzji 38.

lex_przepisy: krótkie zapytanie adresowane albo parafraza tytułu artykułu.
lex_akty:     dłuższa fraza odpowiadająca dokumentowi.
Użycie: szukaj.py "zapytanie" [--kolekcja lex_przepisy|lex_akty] [--ile 10]
"""
import argparse
import sys

import requests

QDRANT = "http://127.0.0.1:6333"
MODEL = "/danaco/programy/modele/embedder"


def wektor(tekst: str) -> list[float]:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(MODEL, device="cpu")
    model.max_seq_length = 128
    return model.encode([tekst], normalize_embeddings=True)[0].tolist()


def main() -> int:
    p = argparse.ArgumentParser(description="Szuka przepisu albo aktu po znaczeniu.")
    p.add_argument("zapytanie")
    p.add_argument("--kolekcja", default="lex_przepisy", choices=["lex_przepisy", "lex_akty", "lex_tezy_v3"])
    p.add_argument("--ile", type=int, default=10)
    a = p.parse_args()
    r = requests.post(f"{QDRANT}/collections/{a.kolekcja}/points/search",
                      json={"vector": wektor(a.zapytanie), "limit": a.ile, "with_payload": True},
                      timeout=60)
    if r.status_code != 200:
        sys.exit(f"Qdrant: {r.status_code} {r.text[:200]}")
    for i, t in enumerate(r.json()["result"], 1):
        ład = t["payload"]
        print(f"{i:2d}. [{t['score']:.3f}] {ład.get('etykieta', '')[:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
