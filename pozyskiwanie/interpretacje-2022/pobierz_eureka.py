#!/usr/bin/env python3
"""Pobieranie informacji podatkowych z Eureki (eureka.mf.gov.pl) za lata 2022-2026.

Etap 1: wykaz metadanych (wyszukiwarka, okna miesięczne, dzielone na dni przy >9000).
Etap 2: pełne dokumenty GET /informacje/{id}, zapis gzip per id. Wznawialne.
"""
import calendar
import datetime as dt
import gzip
import json
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://eureka.mf.gov.pl/api/public/v1"
CEL = os.environ.get("CEL", "/danaco/projekty/danaco-lex/zrodla/90-poza-baza/interpretacje/interpretacje-eureka")
WYKAZ = os.path.join(CEL, "wykaz")
DOK = os.path.join(CEL, "dokumenty")
ODSTEP = float(os.environ.get("ODSTEP", "0"))
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "8"))
LATA = [2026, 2025, 2024, 2023, 2022]
KOLUMNY = ["ID_INFORMACJI", "SYG", "DT_WYD", "DATA_PUBLIKACJI", "KATEGORIA_INFORMACJI",
           "STATUS_INFORMACJI", "TEZA", "AUTOR", "DAT_WAZ_OD", "DAT_WAZ_DO"]
UA = {"User-Agent": "Mozilla/5.0 (DanacoLEX; archiwizacja zrodel publicznych)",
      "Content-Type": "application/json", "Accept": "application/json"}
blokada = threading.Lock()
licznik = {"ok": 0, "blad": 0, "pominiete": 0}


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def http(url, dane=None, proby=6):
    for n in range(proby):
        try:
            time.sleep(ODSTEP)
            req = urllib.request.Request(url, data=dane, headers=UA, method="POST" if dane else "GET")
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            if getattr(e, "code", None) == 404:
                raise
            time.sleep(min(60, 2 ** n))
            ostatni = e
    raise ostatni


def szukaj(od, do, strona, rozmiar=1000):
    cialo = {"filter": {"DT_WYD_start": od, "DT_WYD_end": do}, "columns": KOLUMNY,
             "searchInFullPhrase": False, "searchInContent": False, "searchInSynonyms": False,
             "searchQuery": "", "warunkiDodatkowe": []}
    url = f"{API}/wyszukiwarka/informacje?size={rozmiar}&page={strona}&sort=ID_INFORMACJI%2Casc"
    d = json.loads(http(url, json.dumps(cialo).encode()))
    if "results" not in d:
        raise RuntimeError(str(d)[:300])
    return d


def okno(od, do):
    wynik = []
    pierwsza = szukaj(od, do, 0)
    ile = pierwsza["totalHits"]
    if ile > 9000 and od != do:
        d0 = dt.date.fromisoformat(od); d1 = dt.date.fromisoformat(do)
        dzien = d0
        while dzien <= d1:
            wynik += okno(dzien.isoformat(), dzien.isoformat())
            dzien += dt.timedelta(days=1)
        return wynik
    wynik += pierwsza["results"]
    strona = 1
    while len(wynik) < min(ile, 10000) and strona * 1000 < 10000:
        r = szukaj(od, do, strona)["results"]
        if not r:
            break
        wynik += r
        strona += 1
    if len(wynik) < ile:
        log(f"UWAGA okno {od}..{do}: pobrano {len(wynik)} z {ile}")
    return wynik


def etap_wykaz(rok, mies):
    plik = os.path.join(WYKAZ, f"{rok}-{mies:02d}.jsonl")
    if os.path.exists(plik):
        return plik
    dzis = dt.date.today()
    if dt.date(rok, mies, 1) > dzis:
        return None
    od = f"{rok}-{mies:02d}-01"
    do = f"{rok}-{mies:02d}-{calendar.monthrange(rok, mies)[1]}"
    rek = okno(od, do)
    uniq = {r["ID_INFORMACJI"]: r for r in rek}
    tmp = plik + ".tmp"
    with open(tmp, "w") as f:
        for r in uniq.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, plik)
    log(f"wykaz {rok}-{mies:02d}: {len(uniq)} pozycji")
    return plik


def pobierz_dok(rok, mies, ident):
    kat = os.path.join(DOK, str(rok), f"{mies:02d}")
    plik = os.path.join(kat, f"{ident}.json.gz")
    if os.path.exists(plik):
        with blokada:
            licznik["pominiete"] += 1
        return
    try:
        dane = http(f"{API}/informacje/{ident}")
        json.loads(dane)
        os.makedirs(kat, exist_ok=True)
        tmp = plik + ".tmp"
        with gzip.open(tmp, "wb") as f:
            f.write(dane)
        os.replace(tmp, plik)
        with blokada:
            licznik["ok"] += 1
    except Exception as e:
        with blokada:
            licznik["blad"] += 1
        with open(os.path.join(CEL, "bledy.tsv"), "a") as f:
            f.write(f"{time.strftime('%F %T')}\t{ident}\t{rok}-{mies:02d}\t{str(e)[:200]}\n")


def main():
    os.makedirs(WYKAZ, exist_ok=True)
    os.makedirs(DOK, exist_ok=True)
    miesiace = [(r, m) for r in LATA for m in range(12, 0, -1)]
    with ThreadPoolExecutor(ROWNOLEGLE) as ex:
        list(ex.map(lambda rm: etap_wykaz(*rm), miesiace))
    razem = 0
    zadania = []
    for r, m in miesiace:
        p = os.path.join(WYKAZ, f"{r}-{m:02d}.jsonl")
        if os.path.exists(p):
            for linia in open(p):
                zadania.append((r, m, json.loads(linia)["ID_INFORMACJI"]))
    razem = len(zadania)
    log(f"ETAP 1 zakonczony: {razem} pozycji w wykazie 2022-2026")
    start = time.time()

    def raport():
        while True:
            time.sleep(60)
            with blokada:
                zrob = sum(licznik.values())
                log(f"postep: {licznik} / {razem}, {zrob / max(1, time.time() - start):.1f}/s")
            if zrob >= razem:
                return
    threading.Thread(target=raport, daemon=True).start()
    with ThreadPoolExecutor(ROWNOLEGLE) as ex:
        list(ex.map(lambda z: pobierz_dok(*z), zadania))
    log(f"KONIEC: {licznik} / {razem}")




def pracownik(lista):
    """Tryb rozproszony: pobiera id z pliku TSV (rok, miesiąc, id) do CEL z ENV."""
    os.makedirs(os.path.join(CEL, "dokumenty"), exist_ok=True)
    zad = [(int(a), int(b), c) for a, b, c in (l.split("\t") for l in open(lista).read().splitlines() if l.strip())]
    with ThreadPoolExecutor(ROWNOLEGLE) as ex:
        list(ex.map(lambda z: pobierz_dok(*z), zad))
    log(f"KONIEC pracownika: {licznik} / {len(zad)}")


if __name__ == "__main__":
    sys.exit(pracownik(sys.argv[1]) if len(sys.argv) > 1 else main())
