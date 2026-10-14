#!/usr/bin/env python3
"""Kontrola warstwy wektorowej wg planu rozdz. 12.3 — trafienie adresowane i opisowe.

Adresowane: „art. 415 kc" ma zwrócić art. 415 Kodeksu cywilnego na pozycji 1.
Opisowe: parafraza tytułu artykułu — tak, jak pyta prawnik (decyzja Operatora 37).
Wynik do katalogu roboczego (baza/miejsca.py)/KONTROLA.md; progu nie deklarujemy, zapisujemy pomiar.

Uruchamiać interpreterem `wiedza` — tam stoi `requests` i model zanurzeń:
  /danaco-server/danaco-projects/danaco-lex/lex-zapytania/srodowisko/bin/python baza/wektory/kontrola_wektorow.py
"""
import importlib.util
import os
import sys
from pathlib import Path

import requests

Q = "http://127.0.0.1:6333"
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

MODEL = "/danaco-server/danaco-projects/danaco-lex/lex-zapytania/modele/embedder"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
WYNIK = miejsca.roboczy("wektory") / "KONTROLA.md"

ADRESOWANE = [
    ("art. 415 kc", "art. 415", "Kodeks cywilny"),
    ("art. 233 kpc", "art. 233", "Kodeks postępowania cywilnego"),
    ("art. 7 kpk", "art. 7", "Kodeks postępowania karnego"),
    ("art. 178a kk", "art. 178a", "Kodeks karny"),
]
OPISOWE = [
    ("odpowiedzialność za szkodę wyrządzoną z winy własnej", "Kodeks cywilny"),
    ("swobodna ocena dowodów przez sąd", None),
    ("jazda samochodem po pijanemu", "Kodeks karny"),
    ("rozwiązanie umowy o pracę bez wypowiedzenia", "Kodeks pracy"),
    ("zachowek dla pominiętego w testamencie", "Kodeks cywilny"),
    ("przedawnienie roszczeń majątkowych", "Kodeks cywilny"),
]


def szukaj(model, tekst, kolekcja="lex_przepisy", ile=5):
    v = model.encode([tekst], normalize_embeddings=True)[0].tolist()
    r = requests.post(f"{Q}/collections/{kolekcja}/points/search", headers=_naglowki_qdrant(),
                      json={"vector": v, "limit": ile, "with_payload": True}, timeout=60)
    return [t["payload"].get("etykieta", "") for t in r.json().get("result", [])] if r.status_code == 200 else []


def main() -> int:
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(MODEL, device="cpu")
    m.max_seq_length = 128
    linie = ["# Kontrola warstwy wektorowej", "",
             "Pomiar wg planu rozdz. 12.3. Progu nie deklarujemy — zapisujemy wynik.", ""]
    traf_a = 0
    linie += ["## Trafienie adresowane", "", "| Zapytanie | Pozycja 1 | Trafione |", "|---|---|---|"]
    for zap, art, akt in ADRESOWANE:
        w = szukaj(m, zap)
        ok = bool(w) and w[0].startswith(art) and akt in w[0]
        traf_a += ok
        linie.append(f"| `{zap}` | {w[0][:80] if w else '—'} | {'tak' if ok else 'NIE'} |")
    traf_o = 0
    linie += ["", "## Trafienie opisowe (parafraza tytułu artykułu)", "",
              "| Zapytanie | Pozycja 1 | Akt zgodny |", "|---|---|---|"]
    for zap, akt in OPISOWE:
        w = szukaj(m, zap)
        ok = bool(w) and (akt is None or akt in w[0])
        traf_o += ok
        linie.append(f"| `{zap}` | {w[0][:80] if w else '—'} | {'tak' if ok else 'nie'} |")
    linie += ["", f"**Adresowane: {traf_a}/{len(ADRESOWANE)} · Opisowe: {traf_o}/{len(OPISOWE)}**", ""]
    linie += ["## Wyszukiwanie aktu (lex_akty)", "", "| Zapytanie | Pozycja 1 |", "|---|---|"]
    for zap in ("rozporządzenie ministra rolnictwa w sprawie pomocy finansowej",
                "ustawa o ochronie danych osobowych", "postanowienie prezydenta o nadaniu odznaczeń"):
        w = szukaj(m, zap, "lex_akty", 3)
        linie.append(f"| `{zap}` | {w[0][:90] if w else '—'} |")
    WYNIK.write_text("\n".join(linie) + "\n", encoding="utf-8")
    print("\n".join(linie[-30:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
