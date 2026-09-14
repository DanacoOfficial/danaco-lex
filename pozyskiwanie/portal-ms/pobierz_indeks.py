#!/usr/bin/env python3
"""Indeks orzeczen sadow powszechnych z Portalu Orzeczen.

Indeks jest tu cenniejszy niz sie wydaje: oprocz identyfikatora niesie sygnature,
date, sad, wydzial, rodzaj orzeczenia, wyciag tresci ORAZ pole thesis, czyli teze.
To znaczy, ze komplet metryki i tez dla 465 tysiecy orzeczen mozna miec w minutach,
a dopiero pelne uzasadnienia wymagaja godzin.

Ustalenia z pomiaru, ktore ten kod respektuje:
  - glebokie przesuniecie degraduje sie liniowo: offset=300000 to 46,8 s wobec
    0,8 s przy zerze, wiec okno jest miesieczne, a przesuniecie tylko w oknie;
  - host nazywa sie wroclawskim, ale serwuje cala Polske — innych nie ma;
  - nie ustawiac naglowka Host, bo wpycha zapytanie w zapore posrednika.
"""
import os
import sys
import time
import json
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree

BAZA = "https://apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api"
CEL = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/portal-ms-indeks"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
LIMIT = 500


def zapytaj(adres, prob=4):
    for i in range(prob):
        try:
            r = urllib.request.Request(adres, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=90) as o:
                return o.read()
        except Exception:
            if i == prob - 1:
                return None
            time.sleep(2 * (i + 1))
    return None


def miesiace(od_roku=1994, do_roku=2026):
    for rok in range(od_roku, do_roku + 1):
        for m in range(1, 13):
            nast = (rok + 1, 1) if m == 12 else (rok, m + 1)
            yield (f"{rok}-{m:02d}-01",
                   f"{nast[0]}-{nast[1]:02d}-01",
                   f"{rok}-{m:02d}")


def okno(zakres):
    od, do, etykieta = zakres
    plik = os.path.join(CEL, f"{etykieta}.jsonl")
    if os.path.exists(plik) and os.path.getsize(plik) > 0:
        return etykieta, -1
    wiersze = []
    offset = 0
    while True:
        adres = (f"{BAZA}/judgements?limit={LIMIT}&offset={offset}"
                 f"&dateFrom={od}&dateTo={do}&sort=date-asc")
        dane = zapytaj(adres)
        if dane is None:
            break
        try:
            korzen = ElementTree.fromstring(dane)
        except ElementTree.ParseError:
            break
        pozycje = korzen.findall(".//judgement")
        if not pozycje:
            break
        for p in pozycje:
            wiersze.append({d.tag: (d.text or "").strip() for d in p})
        razem = int(korzen.get("total") or 0)
        offset += LIMIT
        if offset >= razem or len(pozycje) < LIMIT:
            break
    if wiersze:
        with open(plik, "w", encoding="utf-8") as f:
            for w in wiersze:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
    return etykieta, len(wiersze)


def main():
    os.makedirs(CEL, exist_ok=True)
    zakresy = list(miesiace())
    print(f"okien miesiecznych: {len(zakresy)}")
    t0 = time.time()
    razem = pominiete = 0
    with ThreadPoolExecutor(max_workers=12) as pula:
        for i, (etykieta, n) in enumerate(pula.map(okno, zakresy), 1):
            if n < 0:
                pominiete += 1
            else:
                razem += n
            if i % 24 == 0:
                print(f"  {i}/{len(zakresy)} okien, {razem:,} orzeczen, "
                      f"{time.time()-t0:.0f}s".replace(",", " "))
                sys.stdout.flush()
    print(f"\nokien: {len(zakresy)}  pominietych (juz pobrane): {pominiete}")
    print(f"orzeczen w indeksie: {razem:,}".replace(",", " "))
    print(f"czas: {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
