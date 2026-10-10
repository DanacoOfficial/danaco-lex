#!/usr/bin/env python3
"""Zakłada kolekcje lex_przepisy, lex_akty i lex_tezy w Qdrant i zasila je wektorami BGE-M3.

Wejście: pliki etykiet i wektorów z katalogu roboczego (`baza/miejsca.py`); dawne
zrodla/wyciag zdjęto 21.09.2026 razem z surowcem starej bazy
(float32, 1024 wymiary, znormalizowane). Ładunek punktu wg planu rozdz. 12.2.
Idempotentny: ponowne uruchomienie nadpisuje punkty o tych samych identyfikatorach.
"""
import os
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import requests

KORZEN = Path(__file__).resolve().parents[2]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
QDRANT = "http://127.0.0.1:6333"
def _naglowki_qdrant() -> dict:
    """Nagłówek api-key Qdranta: LEX_QDRANT_KLUCZ albo wiersz QDRANT__SERVICE__API_KEY= z /danaco-server/danaco-config/secrets/danaco-lex/qdrant.env."""
    klucz = os.environ.get("LEX_QDRANT_KLUCZ", "")
    if not klucz:
        try:
            with open(os.environ.get("LEX_QDRANT_KLUCZ_PLIK", "/danaco-server/danaco-config/secrets/danaco-lex/qdrant.env"), encoding="utf-8") as plik:
                for wiersz in plik:
                    if wiersz.startswith("QDRANT__SERVICE__API_KEY="):
                        klucz = wiersz.split("=", 1)[1].strip()
        except OSError:
            pass
    return {"api-key": klucz} if klucz else {}

WYMIAR = 1024


def podepnij_alias(alias: str, kolekcja: str) -> None:
    """Alias niesie rolę, nazwa własna pokolenie — usługa pyta wyłącznie po aliasie.

    Dzięki temu drugie pokolenie wektorów wchodzi przestawieniem aliasu, a pierwsze
    zostaje obok jako droga odwrotu. Przy jednym egzemplarzu bazy to jedyne
    cofnięcie, jakim dysponujemy.
    """
    r = requests.post(f"{QDRANT}/collections/aliases", headers=_naglowki_qdrant(), json={"actions": [
        {"create_alias": {"collection_name": kolekcja, "alias_name": alias}}]}, timeout=60)
    if r.status_code != 200:
        sys.exit(f"Qdrant odmówił aliasu {alias} → {kolekcja}: {r.status_code} {r.text[:200]}")
    print(f"alias {alias} → {kolekcja}")


def zaloz(nazwa: str) -> None:
    r = requests.put(f"{QDRANT}/collections/{nazwa}", headers=_naglowki_qdrant(), json={
        "vectors": {"size": WYMIAR, "distance": "Cosine"},
        "optimizers_config": {"default_segment_number": 4},
        "hnsw_config": {"m": 16, "ef_construct": 128},
    }, timeout=60)
    if r.status_code not in (200, 409):
        sys.exit(f"Qdrant odmówił założenia {nazwa}: {r.status_code} {r.text[:200]}")
    print(f"kolekcja {nazwa}: gotowa")


def zasil(nazwa: str, etykiety: Path, wektory: Path, wsad: int = 256) -> int:
    meta = [json.loads(l) for l in etykiety.open(encoding="utf-8") if l.strip()]
    surowe = np.fromfile(wektory, dtype=np.float32)
    n = surowe.size // WYMIAR
    if n < len(meta):
        print(f"UWAGA {nazwa}: wektorów {n}, etykiet {len(meta)} — zasilam tyle, ile policzone")
    v = surowe[: n * WYMIAR].reshape(n, WYMIAR)
    wyslane = 0
    for i in range(0, n, wsad):
        punkty = []
        for j in range(i, min(i + wsad, n)):
            m = meta[j]
            ladunek = {"etykieta": m["etykieta"], "znakow": m.get("znakow")}
            if nazwa == "lex_przepisy":
                ladunek |= {"akt": m.get("akt"), "oznaczenie": m.get("oznaczenie"),
                            "numer_kanon": m.get("numer_kanon"), "uchylony": m.get("uchylony")}
                pid = int(m["id"])
            elif nazwa.startswith("lex_tezy"):
                # Identyfikatorem punktu jest numer DanacoLex tezy — ten sam, którym
                # `pismiennictwo.norma_tezy` wiąże tezę z jednostką aktu, więc wynik
                # toru wektorowego złącza się z adresowym bez tablicy pośredniej.
                ladunek |= {"nr": m.get("nr"), "orzeczenie_nr": m.get("orzeczenie_nr"),
                            "sygnatura": m.get("sygnatura"), "norma": m.get("norma"),
                            "dziedzina": m.get("dziedzina"), "pochodzenie": m.get("pochodzenie")}
                pid = int(m["nr"])
            else:
                ladunek |= {"eli": m.get("eli"), "typ": m.get("typ"), "rok": m.get("rok"),
                            "w_mocy": m.get("w_mocy")}
                pid = j + 1
            punkty.append({"id": pid, "vector": v[j].tolist(), "payload": ladunek})
        r = requests.put(f"{QDRANT}/collections/{nazwa}/points?wait=false", headers=_naglowki_qdrant(),
                         json={"points": punkty}, timeout=120)
        if r.status_code != 200:
            sys.exit(f"Qdrant odmówił zapisu do {nazwa}: {r.status_code} {r.text[:200]}")
        wyslane += len(punkty)
        if (i // wsad) % 40 == 0:
            print(f"  {nazwa}: {wyslane}/{n}", flush=True)
    return wyslane


def main() -> int:
    p = argparse.ArgumentParser(description="Zakłada i zasila kolekcje wektorów LEX.")
    p.add_argument("--tylko", choices=["przepisy", "akty", "tezy", "tezy3"],
                   help="zasil jedną kolekcję")
    # v2 = etykiety z pełnym rozwinięciem nazwy aktu (baza/wektory/buduj_etykiety_v2.py);
    # inne pliki wejściowe, te same kolekcje — punkty nadpisują się po identyfikatorze
    p.add_argument("--v2", action="store_true",
                   help="bierz etykiety-*-v2.jsonl i wektory-*-v2.f32")
    a = p.parse_args()
    przyrostek = "-v2" if a.v2 else ""
    wynik = {}
    # (krotka wejścia, nazwa kolekcji, alias roli). Nowe pokolenia dostają
    # przyrostek wersji w nazwie własnej; alias przestawia się osobno.
    for krotka, kolekcja, alias in (("przepisy", "lex_przepisy", "przepisy"),
                                    ("akty", "lex_akty", "akty"),
                                    ("tezy", "lex_tezy_v1", "tezy"),
                                    # Pokolenie 3 (norma + teza, bez fragmentów uzasadnień) idzie obok,
                                    # bez aliasu — przestawienie dopiero po sprawdzeniu w przedsionku.
                                    ("tezy3", "lex_tezy_v3", None)):
        if (a.tylko and a.tylko != krotka) or (not a.tylko and alias is None):
            continue
        et = W / f"etykiety-{krotka}{przyrostek}.jsonl"
        wek = W / f"wektory-{krotka}{przyrostek}.f32"
        if not wek.exists():
            print(f"pomijam {kolekcja}: brak {wek.name} (wektory jeszcze się liczą)")
            continue
        zaloz(kolekcja)
        wynik[kolekcja] = zasil(kolekcja, et, wek)
        if alias:
            podepnij_alias(alias, kolekcja)
    print(json.dumps(wynik, ensure_ascii=False))
    for k in wynik:
        r = requests.get(f"{QDRANT}/collections/{k}", headers=_naglowki_qdrant(), timeout=30).json()
        print(k, "points_count =", r["result"]["points_count"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
