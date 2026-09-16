#!/usr/bin/env python3
"""Pobranie skanow PDF aktow, ktore w bazie stoja jako metryka bez tresci.

Wykaz: kontrola/ocr-zakres.tsv (kolumny: id, eli, publikator, rok, pozycja).
Cel:   zrodla/01-akty-prawne/eli-O-skany/<publikator>/<rok>/<publikator>_<rok>_<pozycja>.pdf
Wznawialne: istniejacy plik pomija. Zapis dopiero po sprawdzeniu naglowka %PDF.
Skany sa wyjatkiem od zasady kasowania PDF-ow - zostaja na stale (patrz README w katalogu).
"""
import os, sys, threading, time, urllib.error, urllib.request, glob
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
WYKAZ = os.environ.get("WYKAZ", f"{KORZEN}/kontrola/ocr-zakres.tsv")
CEL = f"{KORZEN}/zrodla/01-akty-prawne/eli-O-skany"
STARE = f"{KORZEN}/zrodla/01-akty-prawne/eli-O-przed2002"
BAZA = "https://api.sejm.gov.pl/eli/acts"
UA = "DanacoLEX/2.0 (kontakt: support@danaco-group.pl)"
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "8"))

LOCK = threading.Lock()
L = {"POBRANO": 0, "ISTNIEJE": 0, "ZLINKOWANO": 0, "BRAK": 0, "BLAD": 0, "NIE-PDF": 0}

def log(*a):
    with LOCK:
        print(time.strftime("%F %T"), *a, flush=True)

def zlicz(k):
    with LOCK:
        L[k] += 1

def stare_pdfy():
    m = {}
    for p in glob.glob(f"{STARE}/*/*/*.pdf"):
        cz = p.split("/")
        pub, rok, nazwa = cz[-3], cz[-2], cz[-1][:-4]
        cyfry = "".join(c for c in nazwa.split("-")[0] if c.isdigit())
        if len(cyfry) >= 8:
            m[(pub, rok, str(int(cyfry[-4:])))] = p
    return m

def pozycje():
    w = []
    with open(WYKAZ, encoding="utf-8") as f:
        for wiersz in f:
            if wiersz.startswith("#") or wiersz.startswith("eli\t") or wiersz.startswith("id\t"):
                continue
            k = wiersz.rstrip("\n").split("\t")
            if len(k) >= 5:
                w.append((k[2].strip(), k[3].strip(), k[4].strip()))
            elif k and k[0].strip().count("/") == 2:
                w.append(tuple(k[0].strip().split("/")))
    return w

def pobierz(url, proby=4):
    ostatni = None
    for i in range(proby):
        try:
            zad = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(zad, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            ostatni = f"HTTP {e.code}"
        except Exception as e:
            ostatni = f"{type(e).__name__}: {e}"
        if i < proby - 1:
            time.sleep(2 * (i + 1))
    raise RuntimeError(ostatni)

STARE_MAPA = {}

def jeden(z):
    pub, rok, poz = z
    katalog = f"{CEL}/{pub}/{rok}"
    sciezka = f"{katalog}/{pub}_{rok}_{poz}.pdf"
    if os.path.exists(sciezka) and os.path.getsize(sciezka) > 0:
        zlicz("ISTNIEJE"); return
    os.makedirs(katalog, exist_ok=True)
    zrodlo = STARE_MAPA.get(z)
    if zrodlo and os.path.getsize(zrodlo) > 0:
        try:
            os.link(zrodlo, sciezka)
        except OSError:
            import shutil; shutil.copy2(zrodlo, sciezka)
        zlicz("ZLINKOWANO"); return
    url = f"{BAZA}/{pub}/{rok}/{poz}/text.pdf"
    try:
        dane = pobierz(url)
    except urllib.error.HTTPError:
        zlicz("BRAK"); log(pub, rok, poz, "BRAK HTTP 404"); return
    except Exception as e:
        zlicz("BLAD"); log(pub, rok, poz, "BLAD", str(e)[:150]); return
    if not dane.startswith(b"%PDF"):
        zlicz("NIE-PDF"); log(pub, rok, poz, "NIE-PDF bajtow", len(dane)); return
    cz = sciezka + ".part"
    with open(cz, "wb") as f:
        f.write(dane)
    os.replace(cz, sciezka)
    zlicz("POBRANO")

def main():
    global STARE_MAPA
    STARE_MAPA = stare_pdfy()
    zad = pozycje()
    log("do zrobienia", len(zad), "; stare pdf-y na dysku", len(STARE_MAPA))
    with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as ex:
        for i, _ in enumerate(ex.map(jeden, zad), 1):
            if i % 100 == 0:
                log("postep", i, L)
    log("KONIEC", L)

if __name__ == "__main__":
    main()
