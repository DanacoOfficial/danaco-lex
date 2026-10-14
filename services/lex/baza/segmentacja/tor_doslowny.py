#!/usr/bin/env python3
"""Tor dosłowny — zapytania adresowane („art. 415 kc", „§ 12 rozporządzenia").

Wektor jest słaby w dokładnym dopasowaniu numerów: „art. 415 kc" trafia w „art. 415c"
(pomiar 15.09.2026: adresowane 2/4 wektorem, opisowe 5/6). Dlatego adresowane idą
indeksem dosłownym, a wektor odpowiada za opisowe — zgodnie z planem rozdz. 13.1.

Buduje indeks (skrót aktu, numer kanoniczny) -> punkt i wyszukuje w nim.
Użycie:  tor_doslowny.py --buduj
         tor_doslowny.py "art. 415 kc"
"""
import argparse
import json
import re
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
INDEKS = W / "indeks-doslowny.json"

# potoczne skróty kodeksów -> skrót aktu w bazie
SKROTY = {
    "kc": "KC", "kpc": "KPC", "kk": "KK", "kpk": "KPK", "kp": "KP", "kro": "KRO",
    "ksh": "KSH", "kw": "KW", "kpa": "KPA", "kkw": "KKW", "kks": "KKS", "kpw": "KPW",
    "op": "OP", "usp": "USP", "prbank": "PrBank", "prbud": "PrBud",
}
RX_ZAP = re.compile(r"^\s*(?:art\.?|§)\s*([\w.]+?)\s*(?:§\s*(\w+))?\s+([\w.]+)\s*$", re.IGNORECASE)
RX_NUM = re.compile(r"(?:art\.?|§)\s*([0-9]+[a-z]*(?:\s*[¹²³⁴⁵⁶⁷⁸⁹]|\^\d+|_\d+)?)", re.IGNORECASE)


def norm_numer(s: str) -> str:
    s = (s or "").strip().lower().replace(" ", "")
    for zn, cyf in zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"):
        s = s.replace(zn, "_" + cyf)
    return re.sub(r"[.\s]+$", "", s)


def buduj() -> int:
    idx: dict[str, list] = {}
    for linia in (W / "etykiety-przepisy.jsonl").open(encoding="utf-8"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        akt = (r.get("akt") or "").strip()
        m = RX_NUM.search(r.get("oznaczenie") or "")
        if not (akt and m):
            continue
        klucz = f"{akt.lower()}|{norm_numer(m.group(1))}"
        idx.setdefault(klucz, []).append({"id": r["id"], "etykieta": r["etykieta"]})
    INDEKS.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    print(f"indeks dosłowny: {len(idx)} kluczy z {sum(len(v) for v in idx.values())} jednostek")
    return 0


def szukaj(zapytanie: str, ile: int = 10) -> int:
    if not INDEKS.exists():
        sys.exit("Brak indeksu — uruchom najpierw: tor_doslowny.py --buduj")
    idx = json.loads(INDEKS.read_text(encoding="utf-8"))
    m = RX_ZAP.match(zapytanie)
    if not m:
        print("To nie jest zapytanie adresowane (oczekuję np. „art. 415 kc”).")
        return 1
    numer, skrot = norm_numer(m.group(1)), m.group(3).lower().replace(".", "")
    akt = SKROTY.get(skrot, skrot)
    trafienia = idx.get(f"{akt.lower()}|{numer}", [])
    if not trafienia:
        print(f"Brak trafienia dla art. {numer} w akcie {akt}.")
        return 1
    for i, t in enumerate(trafienia[:ile], 1):
        print(f"{i:2d}. [{t['id']}] {t['etykieta'][:150]}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Tor dosłowny dla zapytań adresowanych.")
    p.add_argument("zapytanie", nargs="?")
    p.add_argument("--buduj", action="store_true")
    a = p.parse_args()
    if a.buduj:
        return buduj()
    if not a.zapytanie:
        p.error("podaj zapytanie albo --buduj")
    return szukaj(a.zapytanie)


if __name__ == "__main__":
    sys.exit(main())
