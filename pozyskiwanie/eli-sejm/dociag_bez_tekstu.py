#!/usr/bin/env python3
"""Ponowne pobranie postaci ogloszonej (PDF) aktow bledne usunietych przez sprzatanie.

Wykaz: zrodla/01-akty-prawne/eli-O-BEZ-TEKSTU.tsv, wiersz w postaci <publikator>/<rok>/<ID>.
Cel: zrodla/01-akty-prawne/eli-O-przed2002/<publikator>/<rok>/<ID>.pdf
Wznawialne: istniejacy plik pomija, nie nadpisuje. Zapis dopiero po sprawdzeniu naglowka %PDF.
"""
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
WYKAZ = f"{KORZEN}/zrodla/01-akty-prawne/eli-O-BEZ-TEKSTU.tsv"
CEL = f"{KORZEN}/zrodla/01-akty-prawne/eli-O-przed2002"
BAZA = "https://api.sejm.gov.pl/eli/acts"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "12"))
MIN_WOLNE = 8 * 2**30

LOCK = threading.Lock()
STOP = threading.Event()
LICZNIKI = {"POBRANO": 0, "ISTNIEJE": 0, "BRAK": 0, "BLAD": 0, "NIE-PDF": 0}


def log(*a):
    with LOCK:
        print(time.strftime("%F %T"), *a, flush=True)


def zlicz(klucz):
    with LOCK:
        LICZNIKI[klucz] += 1


def pozycja_z_identyfikatora(ident):
    """Pozycja z identyfikatora ELI. Trzy postacie w wykazie:

    D19520251 / M19300106  -> litera, rok, czterocyfrowa pozycja  -> 251, 106
    WMP19460540096         -> litery, rok, zeszyt, pozycja        -> 96
    D20070714-zalaczniki   -> przyrostek po myslniku pomijany     -> 714
    """
    rdzen = ident.split("-", 1)[0]
    cyfry = "".join(z for z in rdzen if z.isdigit())
    if len(cyfry) < 8:
        raise ValueError(f"za krotki identyfikator: {ident}")
    return int(cyfry[-4:])


def pozycje():
    """Wiersz <publikator>/<rok>/<ID> -> (publikator, rok, ID, pozycja)."""
    wynik = []
    with open(WYKAZ, encoding="utf-8") as f:
        for wiersz in f:
            w = wiersz.strip()
            if not w:
                continue
            czesci = w.split("/")
            if len(czesci) != 3:
                log("POMINIETO wiersz nie do rozbioru:", w)
                continue
            pub, rok, ident = (c.strip() for c in czesci)
            try:
                pozycja = pozycja_z_identyfikatora(ident)
            except ValueError:
                log("POMINIETO identyfikator nie do rozbioru:", w)
                continue
            wynik.append((pub, rok, ident, pozycja))
    return wynik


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


def jeden(zadanie):
    if STOP.is_set():
        return
    pub, rok, ident, pozycja = zadanie
    katalog = f"{CEL}/{pub}/{rok}"
    sciezka = f"{katalog}/{ident}.pdf"
    if os.path.exists(sciezka) and os.path.getsize(sciezka) > 0:
        zlicz("ISTNIEJE")
        return
    url = f"{BAZA}/{pub}/{rok}/{pozycja}/text.pdf"
    try:
        dane = pobierz(url)
    except urllib.error.HTTPError:
        zlicz("BRAK")
        log(pub, rok, ident, "BRAK HTTP 404", url)
        return
    except Exception as e:
        zlicz("BLAD")
        log(pub, rok, ident, "BLAD", str(e)[:150])
        return
    if not dane.startswith(b"%PDF"):
        zlicz("NIE-PDF")
        log(pub, rok, ident, "NIE-PDF, bajtow", len(dane))
        return
    os.makedirs(katalog, exist_ok=True)
    czesciowy = sciezka + ".part"
    with open(czesciowy, "wb") as f:
        f.write(dane)
    os.replace(czesciowy, sciezka)
    zlicz("POBRANO")


if __name__ == "__main__":
    zadania = pozycje()
    log("START pozycji do dociagniecia:", len(zadania), "rownoleglosc:", ROWNOLEGLE)
    with ThreadPoolExecutor(ROWNOLEGLE) as ex:
        list(ex.map(jeden, zadania))
    log("KONIEC", " ".join(f"{k}={v}" for k, v in LICZNIKI.items()))
    sys.exit(0)
