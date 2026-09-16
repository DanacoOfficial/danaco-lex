#!/usr/bin/env python3
"""Warstwa zapytań LEX — rozpoznaje rodzaj pytania i kieruje do właściwego toru.

Adresowane („art. 415 kc") → tor dosłowny (4/4 w pomiarze).
Opisowe („przedawnienie roszczeń majątkowych") → wektor lex_przepisy (5/6).
Pytanie o akt („ustawa o ochronie danych osobowych") → wektor lex_akty.
Odbiorcą jest agent; to jest jedno wejście zamiast trzech osobnych narzędzi.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import requests

KORZEN = Path(__file__).resolve().parents[1]
Q = "http://127.0.0.1:6333"
MODEL = "/danaco/programy/modele/embedder"
RX_ADRES = re.compile(r"^\s*(?:art\.?|§)\s*[\w.]+", re.I)
RX_AKT = re.compile(r"^\s*(ustawa|rozporz[ąa]dzenie|dekret|obwieszczenie|uchwa[łl]a|"
                    r"zarz[ąa]dzenie|postanowienie|kodeks)\b", re.I)
_model = None


def model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL, device="cpu")
        _model.max_seq_length = 128
    return _model


def wektorowo(zapytanie: str, kolekcja: str, ile: int) -> list[dict]:
    v = model().encode([zapytanie], normalize_embeddings=True)[0].tolist()
    r = requests.post(f"{Q}/collections/{kolekcja}/points/search",
                      json={"vector": v, "limit": ile, "with_payload": True}, timeout=60)
    if r.status_code != 200:
        sys.exit(f"Qdrant {kolekcja}: {r.status_code} {r.text[:200]}")
    return [{"wynik": t["payload"].get("etykieta", ""), "trafnosc": round(t["score"], 3),
             "id": t["id"]} for t in r.json()["result"]]


def doslownie(zapytanie: str, ile: int) -> list[dict]:
    sys.path.insert(0, str(KORZEN / "katalogowanie"))
    import tor_doslowny as td
    if not td.INDEKS.exists():
        return []
    idx = json.loads(td.INDEKS.read_text(encoding="utf-8"))
    m = td.RX_ZAP.match(zapytanie)
    if not m:
        return []
    numer = td.norm_numer(m.group(1))
    skrot = m.group(3).lower().replace(".", "")
    akt = td.SKROTY.get(skrot, skrot)
    return [{"wynik": t["etykieta"], "trafnosc": 1.0, "id": t["id"]}
            for t in idx.get(f"{akt.lower()}|{numer}", [])[:ile]]


def main() -> int:
    p = argparse.ArgumentParser(description="Zadaje pytanie bazie LEX właściwym torem.")
    p.add_argument("zapytanie")
    p.add_argument("--ile", type=int, default=8)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if RX_ADRES.match(a.zapytanie):
        tor, wyniki = "dosłowny", doslownie(a.zapytanie, a.ile)
        if not wyniki:
            tor, wyniki = "wektor (dosłowny bez trafienia)", wektorowo(a.zapytanie, "lex_przepisy", a.ile)
    elif RX_AKT.match(a.zapytanie):
        tor, wyniki = "wektor lex_akty", wektorowo(a.zapytanie, "lex_akty", a.ile)
    else:
        tor, wyniki = "wektor lex_przepisy", wektorowo(a.zapytanie, "lex_przepisy", a.ile)
    if a.json:
        print(json.dumps({"zapytanie": a.zapytanie, "tor": tor, "wyniki": wyniki}, ensure_ascii=False, indent=1))
    else:
        print(f"[tor: {tor}]")
        for i, w in enumerate(wyniki, 1):
            print(f"{i:2d}. [{w['trafnosc']}] {w['wynik'][:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
