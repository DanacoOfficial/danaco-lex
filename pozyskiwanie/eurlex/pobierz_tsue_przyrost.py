#!/usr/bin/env python3
"""Przyrost TSUE/Sadu UE z CELLAR ponad to, co juz lezy na dysku.

Naprawia dwie wady zmierzone 15.09.2026 w `pobierz_tsue.py`:

1. CELLAR nie zawsze oddaje tresc pod `Accept: application/xhtml+xml` — czesc
   dokumentow ma datastream tylko jako `text/html` (i odwrotnie). Bez proby
   obu typow REST oddaje 404 "does not hold a content datastream of the
   requested type" dla dokumentow, ktore naprawde maja tresc.
2. SPARQL `expression_uses_language POL` NIE gwarantuje istnienia tresci —
   dla duzej czesci CELEX (zmierzone: ok. 55% probki 1954-2026, obu typow
   Accept) istnieje sam rekord metadanych (ekspresja jezykowa), a REST po obu
   typach zwraca 404, i nawet `Accept: */*` daje wylacznie `application/rdf+xml`
   (metadane), bez tresci w zadnym formacie. Te CELEX zapisujemy jako trwaly
   brak (`brak-datastreamu`), zeby kolejne biegi ich nie powtarzaly w kolko.

Wznawialny: `_stan_przyrostu.tsv` (celex, status, kiedy) pomija juz
rozstrzygniete pozycje. Zapis pliku docelowego atomowy (tmp + rename).
"""
import os
import sys
import time
import json
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
CEL = os.path.join(KORZEN, "zrodla/03-orzecznictwo/tsue-cellar")
DZIENNIK = os.path.join(KORZEN, "dzienniki/AGENT-orzeczenia-pozyskanie-tsue.log")
STAN = os.path.join(CEL, "_stan_przyrostu.tsv")
LISTA_CELOW = os.path.join(KORZEN,
    "zrodla/03-orzecznictwo/wykaz/_staging/tsue-do-pobrania.json")
REST = "http://publications.europa.eu/resource/celex/"
UA = "DanacoLEX/2.0 (kontakt: support@danaco-core.pl)"
TYPY = ("application/xhtml+xml", "text/html")


def log(*a):
    linia = f"{time.strftime('%Y-%m-%d %H:%M:%S')} " + " ".join(str(x) for x in a)
    print(linia, flush=True)


def wczytaj_stan() -> dict:
    stan = {}
    if os.path.exists(STAN):
        with open(STAN, encoding="utf-8") as f:
            for linia in f:
                czesci = linia.rstrip("\n").split("\t")
                if len(czesci) >= 2:
                    stan[czesci[0]] = czesci[1]
    return stan


def zapisz_stan_wiersz(celex: str, status: str) -> None:
    with open(STAN, "a", encoding="utf-8") as f:
        f.write(f"{celex}\t{status}\t{time.strftime('%Y-%m-%dT%H:%M:%S')}\n")


def pobierz(celex: str):
    plik = os.path.join(CEL, f"{celex}.html")
    if os.path.exists(plik) and os.path.getsize(plik) > 500:
        return celex, "juz-na-dysku", 0
    ostatni_blad = None
    for typ in TYPY:
        r = urllib.request.Request(REST + celex, headers={
            "User-Agent": UA, "Accept": typ, "Accept-Language": "pol"})
        try:
            with urllib.request.urlopen(r, timeout=90) as o:
                tresc = o.read()
            if len(tresc) < 500:
                ostatni_blad = "odpowiedz-za-krotka"
                continue
            tmp = plik + f".tmp{os.getpid()}"
            with open(tmp, "wb") as f:
                f.write(tresc)
            os.replace(tmp, plik)
            return celex, "ok", len(tresc)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                ostatni_blad = "brak-datastreamu"
            else:
                ostatni_blad = f"http-{e.code}"
        except Exception as e:
            ostatni_blad = f"wyjatek-{type(e).__name__}"
    return celex, ostatni_blad or "brak-datastreamu", 0


def main():
    if not os.path.exists(LISTA_CELOW):
        log("BRAK listy celow:", LISTA_CELOW, "- uruchom najpierw pomiar SPARQL")
        sys.exit(1)
    with open(LISTA_CELOW, encoding="utf-8") as f:
        cele = json.load(f)
    stan = wczytaj_stan()
    do_zrobienia = [c for c in cele if stan.get(c) not in ("ok", "juz-na-dysku")]
    log(f"START przyrost TSUE: cele={len(cele)} juz-rozstrzygniete={len(cele)-len(do_zrobienia)} "
        f"do-zrobienia={len(do_zrobienia)}")

    t0 = time.time()
    ok = bledy = 0
    bledy_wg_powodu = {}
    with ThreadPoolExecutor(max_workers=4) as pula:
        for i, (celex, status, rozmiar) in enumerate(pula.map(pobierz, do_zrobienia), 1):
            zapisz_stan_wiersz(celex, status)
            if status in ("ok", "juz-na-dysku"):
                ok += 1
            else:
                bledy += 1
                bledy_wg_powodu[status] = bledy_wg_powodu.get(status, 0) + 1
            if i % 500 == 0 or i == len(do_zrobienia):
                tempo = i / max(time.time() - t0, 0.001)
                log(f"  {i}/{len(do_zrobienia)}  ok={ok} bledy={bledy} "
                    f"tempo={tempo:.1f}/s powody={bledy_wg_powodu}")
    log(f"KONIEC przyrost TSUE: ok={ok} bledy={bledy} czas={time.time()-t0:.0f}s "
        f"powody={bledy_wg_powodu}")


if __name__ == "__main__":
    main()
