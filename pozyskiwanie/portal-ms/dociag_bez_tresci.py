#!/usr/bin/env python3
"""Dociąg treści dla wierszy bazy, które mają metrykę bez dokumentu.

Wiersze `orzecznictwo.orzeczenie` ze `znakow_tresci = 0` i pozycją z Portalu
Orzeczeń nie niosą identyfikatora portalowego — wiąże je z Portalem para
(sygnatura, data orzeczenia). Indeks miesięczny Portalu trzyma obie wartości
razem z identyfikatorem, więc mapowanie budujemy z indeksu na dysku.

Bieg zapisuje treść paczka po paczce pod `zrodla/03-orzecznictwo/portal-ms-dociag`
(jeden plik na wiersz bazy, zapis atomowy, gotowy plik pomijany). Do bazy nic tu
nie trafia — wczytanie jest osobnym, addytywnym krokiem.
"""
import glob
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BAZA = "https://apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api"
INDEKS = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/portal-ms-indeks"
CEL = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/portal-ms-dociag"
WYKAZ = os.path.join(CEL, "_wykaz-do-dociagu.tsv")
NIEDOSTEPNE = os.path.join(CEL, "_niedostepne-u-wydawcy.tsv")
BEZ_MAPOWANIA = os.path.join(CEL, "_bez-mapowania.tsv")
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "8"))
ODSTEP = float(os.environ.get("ODSTEP", "0.15"))


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def klucz(sygnatura, data):
    return (" ".join((sygnatura or "").split()).upper(), str(data)[:10])


def mapa_indeksu():
    """(sygnatura, data) -> identyfikator portalowy."""
    m = {}
    for p in sorted(glob.glob(os.path.join(INDEKS, "*.jsonl"))):
        for linia in open(p, encoding="utf-8"):
            if not linia.strip():
                continue
            try:
                d = json.loads(linia)
            except Exception:
                continue
            if d.get("id") and d.get("signature") and d.get("date"):
                m.setdefault(klucz(d["signature"], d["date"]), d["id"])
    return m


def zapytaj(adres, prob=3):
    for i in range(prob):
        try:
            time.sleep(ODSTEP)
            r = urllib.request.Request(adres, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=90) as o:
                return o.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == prob - 1:
                raise
        except Exception:
            if i == prob - 1:
                raise
        time.sleep(2.0 * (i + 1))
    return None


def jeden(zadanie):
    nr, oid = zadanie
    plik = os.path.join(CEL, f"{nr}.json.gz")
    if os.path.exists(plik):
        return "juz"
    try:
        tresc = zapytaj(f"{BAZA}/judgement/content?id={oid}")
        szcz = zapytaj(f"{BAZA}/judgement/details?id={oid}")
    except Exception as e:
        with open(os.path.join(CEL, "_bledy.tsv"), "a") as f:
            f.write(f"{time.strftime('%F %T')}\t{nr}\t{oid}\t{str(e)[:150]}\n")
        return "blad"
    if tresc is None:
        with open(NIEDOSTEPNE, "a") as f:
            f.write(f"{nr}\t{oid}\t404\n")
        return "niedostepne"
    dane = json.dumps({"nr": nr, "id_portalu": oid, "tresc": tresc,
                       "szczegoly": szcz}, ensure_ascii=False).encode()
    tmp = f"{plik}.{os.getpid()}.tmp"
    with gzip.open(tmp, "wb") as f:
        f.write(dane)
    os.replace(tmp, plik)
    return "ok"


def main():
    os.makedirs(CEL, exist_ok=True)
    if not os.path.exists(WYKAZ):
        log(f"brak wykazu {WYKAZ}; wytworz go zapytaniem do bazy")
        return 2
    log("buduje mapowanie z indeksu Portalu")
    mapa = mapa_indeksu()
    log(f"mapowanie: {len(mapa)} pozycji")
    zadania = []
    bez = 0
    znane_bez = set()
    if os.path.exists(BEZ_MAPOWANIA):
        znane_bez = {l.split("\t")[0] for l in open(BEZ_MAPOWANIA)}
    for linia in open(WYKAZ, encoding="utf-8"):
        cz = linia.rstrip("\n").split("\t")
        if len(cz) < 3:
            continue
        nr, sygnatura, data = cz[0], cz[1], cz[2]
        if os.path.exists(os.path.join(CEL, f"{nr}.json.gz")):
            continue
        oid = mapa.get(klucz(sygnatura, data))
        if not oid:
            bez += 1
            if nr not in znane_bez:
                with open(BEZ_MAPOWANIA, "a") as f:
                    f.write(f"{nr}\t{sygnatura}\t{data}\n")
            continue
        zadania.append((nr, oid))
    log(f"do pobrania: {len(zadania)}; bez mapowania w indeksie: {bez}")
    licznik = {}
    with ThreadPoolExecutor(ROWNOLEGLE) as ex:
        for i, wynik in enumerate(ex.map(jeden, zadania), 1):
            licznik[wynik] = licznik.get(wynik, 0) + 1
            if i % 200 == 0:
                log(f"postep {i}/{len(zadania)}: {licznik}")
    log(f"koniec: {licznik}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
