#!/usr/bin/env python3
"""Druga droga do treści orzeczeń, których Portal Orzeczeń nie wydaje.

Portal Orzeczeń oddaje 404 na punkcie treści dla części pozycji, choć metryka
(`judgement/details`) odpowiada poprawnie — uzasadnienie nie zostało tam
opublikowane. Te same orzeczenia bywają w SAOS (System Analizy Orzeczeń
Sądowych), który wydaje pełny tekst. Wiązanie po sygnaturze, sprawdzane datą
orzeczenia — sygnatura sama nie wystarcza, bo powtarza się między sądami.

Wejście: wykaz `_niedostepne-u-wydawcy.tsv` z biegu `dociag_bez_tresci.py`.
Zapis: jeden plik na wiersz bazy, atomowo, gotowy plik pomijany.
"""
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

SAOS = "https://www.saos.org.pl/api"
CEL = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/portal-ms-saos"
ZRODLO = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/portal-ms-dociag"
WYKAZ = os.path.join(ZRODLO, "_wykaz-do-dociagu.tsv")
NIEDOSTEPNE = os.path.join(ZRODLO, "_niedostepne-u-wydawcy.tsv")
BRAK_W_SAOS = os.path.join(CEL, "_brak-w-saos.tsv")
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ODSTEP = float(os.environ.get("ODSTEP", "0.5"))
PRZERWA = float(os.environ.get("PRZERWA", "120"))
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "4"))
blokada = Lock()


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def zapytaj(adres, prob=4):
    ostatni = None
    for i in range(prob):
        try:
            time.sleep(ODSTEP)
            r = urllib.request.Request(adres, headers={
                "User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(r, timeout=90) as o:
                return json.loads(o.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            ostatni = e
        except Exception as e:
            ostatni = e
        time.sleep(min(60, 3.0 * (i + 1)))
    raise ostatni


def znajdz(sygnatura, data):
    """Orzeczenie SAOS o tej sygnaturze i tej dacie; None, gdy nie ma."""
    adres = (f"{SAOS}/search/judgments?pageSize=20&caseNumber="
             + urllib.parse.quote(sygnatura))
    d = zapytaj(adres)
    if not d:
        return None
    for poz in d.get("items", []):
        if str(poz.get("judgmentDate", ""))[:10] != str(data)[:10]:
            continue
        numery = [c.get("caseNumber") for c in poz.get("courtCases", [])]
        if sygnatura in numery:
            return poz.get("id")
    return None


def main():
    os.makedirs(CEL, exist_ok=True)
    metryki = {}
    for linia in open(WYKAZ, encoding="utf-8"):
        cz = linia.rstrip("\n").split("\t")
        if len(cz) >= 3:
            metryki[cz[0]] = (cz[1], cz[2])
    if not os.path.exists(NIEDOSTEPNE):
        log(f"brak wykazu {NIEDOSTEPNE}")
        return 2
    pominiete = set()
    if os.path.exists(BRAK_W_SAOS):
        pominiete = {l.split("\t")[0] for l in open(BRAK_W_SAOS)}
    zadania = []
    for linia in open(NIEDOSTEPNE, encoding="utf-8"):
        nr = linia.split("\t")[0]
        if nr in pominiete or nr not in metryki:
            continue
        if os.path.exists(os.path.join(CEL, f"{nr}.json.gz")):
            continue
        zadania.append(nr)
    zadania = sorted(set(zadania), key=int)
    log(f"do sprawdzenia w SAOS: {len(zadania)}")
    licznik = {"ok": 0, "brak": 0, "blad": 0}

    def jeden(nr):
        sygnatura, data = metryki[nr]
        try:
            ident = znajdz(sygnatura, data)
        except Exception as e:
            with blokada:
                licznik["blad"] += 1
            log(f"SAOS nie odpowiada ({str(e)[:100]}); przerwa {PRZERWA:.0f}s")
            time.sleep(PRZERWA)
            return
        if not ident:
            with blokada:
                licznik["brak"] += 1
                with open(BRAK_W_SAOS, "a") as f:
                    f.write(f"{nr}\t{sygnatura}\t{data}\n")
            return
        try:
            pelne = zapytaj(f"{SAOS}/judgments/{ident}")
        except Exception:
            with blokada:
                licznik["blad"] += 1
            return
        tresc = ((pelne or {}).get("data") or {}).get("textContent") or ""
        if len(tresc) < 200:
            with blokada:
                licznik["brak"] += 1
                with open(BRAK_W_SAOS, "a") as f:
                    f.write(f"{nr}\t{sygnatura}\t{data}\tsaos-bez-tresci\n")
            return
        plik = os.path.join(CEL, f"{nr}.json.gz")
        tmp = f"{plik}.{os.getpid()}.{id(nr)}.tmp"
        with gzip.open(tmp, "wb") as f:
            f.write(json.dumps({"nr": int(nr), "id_saos": ident,
                                "sygnatura": sygnatura, "data": data,
                                "saos": pelne}, ensure_ascii=False).encode())
        os.replace(tmp, plik)
        with blokada:
            licznik["ok"] += 1

    with ThreadPoolExecutor(ROWNOLEGLE) as ex:
        for i, _ in enumerate(ex.map(jeden, zadania), 1):
            if i % 200 == 0:
                log(f"postep {i}/{len(zadania)}: {licznik}")
    ok, brak, blad = licznik["ok"], licznik["brak"], licznik["blad"]
    log(f"koniec: pobrano {ok}, brak w SAOS {brak}, bledow {blad}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
