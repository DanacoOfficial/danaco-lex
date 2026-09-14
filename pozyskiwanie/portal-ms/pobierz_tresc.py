#!/usr/bin/env python3
"""Pelne uzasadnienia orzeczen sadow powszechnych z Portalu Orzeczen.

Wejscie: indeks miesieczny z pobierz_indeks.py. Dla kazdego orzeczenia pobierane
sa dwa zasoby — metryka rozszerzona (sklad, powolane przepisy, hasla) i tresc
w formacie NeuroSoft z pelnym uzasadnieniem.

Ustalenia z pomiaru:
  - rownoleglosc 16-32; przy 64 przepustowosc SPADA z 58,5 do 44,6 dok/s;
  - 1-5 procent pozycji zwraca 404 na tresci mimo poprawnego identyfikatora —
    to orzeczenia bez opublikowanego uzasadnienia, stan normalny;
  - zapisujemy po miesiacu, zeby bieg byl wznawialny bez powtarzania calosci.
"""
import glob
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BAZA = "https://apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api"
INDEKS = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/portal-ms-indeks"
CEL = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/portal-ms-tresc"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ROWNOLEGLE = 24


def zapytaj(adres, prob=3):
    for i in range(prob):
        try:
            r = urllib.request.Request(adres, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=90) as o:
                return o.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == prob - 1:
                return None
        except Exception:
            if i == prob - 1:
                return None
        time.sleep(1.5 * (i + 1))
    return None


def jedno(oid):
    szcz = zapytaj(f"{BAZA}/judgement/details?id={oid}")
    tresc = zapytaj(f"{BAZA}/judgement/content?id={oid}")
    if szcz is None and tresc is None:
        return None
    return {"id": oid, "szczegoly": szcz, "tresc": tresc,
            "ma_tresc": tresc is not None}


def miesiac(plik):
    etykieta = os.path.basename(plik).replace(".jsonl", "")
    wyj = os.path.join(CEL, f"{etykieta}.jsonl")
    if os.path.exists(wyj) and os.path.getsize(wyj) > 0:
        return etykieta, -1, 0
    idy = []
    for l in open(plik, encoding="utf-8"):
        if l.strip():
            d = json.loads(l)
            if d.get("id"):
                idy.append(d["id"])
    if not idy:
        return etykieta, 0, 0
    wyniki, bez = [], 0
    with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        for w in pula.map(jedno, idy):
            if w is None:
                bez += 1
            else:
                wyniki.append(w)
                if not w["ma_tresc"]:
                    bez += 1
    with open(wyj, "w", encoding="utf-8") as f:
        for w in wyniki:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
    return etykieta, len(wyniki), bez


def main():
    os.makedirs(CEL, exist_ok=True)
    pliki = sorted(glob.glob(os.path.join(INDEKS, "*.jsonl")), reverse=True)
    print(f"okien miesiecznych w indeksie: {len(pliki)}")
    t0 = time.time()
    razem = bez_tresci = 0
    for i, p in enumerate(pliki, 1):
        etykieta, n, bez = miesiac(p)
        if n >= 0:
            razem += n
            bez_tresci += bez
        czas = time.time() - t0
        print(f"  [{i}/{len(pliki)}] {etykieta}  {n if n>=0 else 'pominiety':>8}  "
              f"narastajaco {razem:,}  {razem/max(czas,1):.0f} dok/s".replace(",", " "))
        sys.stdout.flush()
    print(f"\npobranych: {razem:,}  bez opublikowanej tresci: {bez_tresci:,}"
          .replace(",", " "))
    print(f"czas: {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
