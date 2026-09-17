#!/usr/bin/env python3
"""Łagodne, wznawialne pobieranie informacji podatkowych z Eureki.

Różnice wobec pobierz_eureka.py: jedno połączenie z podtrzymaniem, jeden wątek,
odstęp między żądaniami, nagłówki przeglądarkowe, oczekiwanie na powrót punktu
API zamiast porzucenia biegu. Gotowy plik jest pomijany, zapis atomowy.

Zmienne: CEL, ODSTEP (s), PROBEK_DO_PRZERWY, PRZERWA (s), LIMIT.
"""
import gzip
import http.client
import json
import os
import ssl
import sys
import time

HOST = "eureka.mf.gov.pl"
BAZA = "/api/public/v1"
CEL = os.environ.get("CEL", "/danaco/projekty/danaco-lex/zrodla/90-poza-baza/interpretacje/interpretacje-eureka")
WYKAZ = os.path.join(CEL, "wykaz")
DOK = os.path.join(CEL, "dokumenty")
ODSTEP = float(os.environ.get("ODSTEP", "1.0"))
PRZERWA = float(os.environ.get("PRZERWA", "300"))
PROBEK_DO_PRZERWY = int(os.environ.get("PROBEK_DO_PRZERWY", "12"))
LIMIT = int(os.environ.get("LIMIT", "0"))
NAGLOWKI = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "pl-PL,pl;q=0.9",
    "Referer": f"https://{HOST}/",
    "Connection": "keep-alive",
}


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


class Polaczenie:
    """Jedno połączenie HTTPS z podtrzymaniem; odtwarzane po zerwaniu."""

    def __init__(self):
        self.c = None

    def _otworz(self):
        self.c = http.client.HTTPSConnection(
            HOST, 443, timeout=45, context=ssl.create_default_context())

    def zamknij(self):
        try:
            if self.c:
                self.c.close()
        except Exception:
            pass
        self.c = None

    def pobierz(self, sciezka):
        if self.c is None:
            self._otworz()
        try:
            self.c.request("GET", sciezka, headers=NAGLOWKI)
            o = self.c.getresponse()
            dane = o.read()
            if o.status != 200:
                raise RuntimeError(f"HTTP {o.status}")
            return dane
        except Exception:
            self.zamknij()
            raise


def zyje(p):
    """Czy punkt API odpowiada. Sprawdzane na dokumencie kontrolnym."""
    try:
        p.pobierz(f"{BAZA}/slowniki/kategorie-informacji")
        return True
    except Exception:
        pass
    try:
        p.pobierz(f"{BAZA}/informacje/691620")
        return True
    except Exception:
        return False


def zadania():
    """Pozycje z wykazu, dla których nie ma jeszcze pliku."""
    wynik = []
    for nazwa in sorted(os.listdir(WYKAZ)):
        if not nazwa.endswith(".jsonl"):
            continue
        rok, mies = nazwa[:-6].split("-")
        kat = os.path.join(DOK, rok, mies)
        maja = set(os.listdir(kat)) if os.path.isdir(kat) else set()
        for linia in open(os.path.join(WYKAZ, nazwa)):
            ident = str(json.loads(linia)["ID_INFORMACJI"])
            if f"{ident}.json.gz" not in maja:
                wynik.append((rok, mies, ident))
    return wynik


def zapisz(rok, mies, ident, dane):
    kat = os.path.join(DOK, rok, mies)
    os.makedirs(kat, exist_ok=True)
    plik = os.path.join(kat, f"{ident}.json.gz")
    tmp = plik + ".tmp"
    with gzip.open(tmp, "wb") as f:
        f.write(dane)
    os.replace(tmp, plik)


def main():
    zad = zadania()
    log(f"do pobrania: {len(zad)}")
    if not zad:
        log("wykaz wyczerpany")
        return 0
    p = Polaczenie()
    ok = pod = 0
    pod_rzad = 0
    for rok, mies, ident in zad:
        plik = os.path.join(DOK, rok, mies, f"{ident}.json.gz")
        if os.path.exists(plik):
            continue
        while True:
            try:
                time.sleep(ODSTEP)
                dane = p.pobierz(f"{BAZA}/informacje/{ident}")
                json.loads(dane)
                zapisz(rok, mies, ident, dane)
                ok += 1
                pod_rzad = 0
                break
            except Exception as e:
                pod += 1
                pod_rzad += 1
                if pod_rzad >= PROBEK_DO_PRZERWY:
                    log(f"{pod_rzad} niepowodzeń z rzędu ({e}); przerwa {PRZERWA:.0f}s")
                    time.sleep(PRZERWA)
                    pod_rzad = 0
                    if not zyje(p):
                        log("punkt API nadal milczy; czekam dalej")
                        continue
                    log("punkt API odpowiada; wracam do pobierania")
                else:
                    time.sleep(min(30, 2 ** pod_rzad))
        if ok and ok % 200 == 0:
            log(f"postęp: pobrano {ok}, niepowodzeń {pod}")
        if LIMIT and ok >= LIMIT:
            break
    log(f"koniec przebiegu: pobrano {ok}, niepowodzeń {pod}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
