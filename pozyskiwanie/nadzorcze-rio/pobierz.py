#!/usr/bin/env python3
"""Pobieranie tresci rozstrzygniec nadzorczych i uchwal kolegiow RIO wedlug wczesniej
zebranych wykazow. Najpierw HTML, a gdy go brak - PDF wraz z odczytem pdftotext -layout.

Zapis atomowy, gotowy plik pomijany, bieg wznawialny. Nic nie czeka w pamieci procesu.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import HOSTY, log, pobierz, zapisz

CEL = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne"
WATKI = int(os.environ.get("DANACO_WATKI", "4"))
MIN_WOLNE = 60 * 2**30
STOP = threading.Event()
BLOKADY = {}


def nazwa(p):
    ksiega = p.get("JournalNumber") or 0
    trzon = f"{p['Position']:05d}" if not ksiega else f"{ksiega}-{p['Position']:05d}"
    return trzon


def na_tekst(sciezka_pdf, sciezka_txt):
    if os.path.exists(sciezka_txt):
        return
    tymczasowy = f"{sciezka_txt}.{os.getpid()}.part"
    wynik = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", sciezka_pdf, tymczasowy],
        capture_output=True,
        timeout=300,
        check=False,
    )
    if wynik.returncode == 0 and os.path.exists(tymczasowy):
        os.replace(tymczasowy, sciezka_txt)


def wolne_ok():
    if shutil.disk_usage(CEL).free < MIN_WOLNE and not STOP.is_set():
        log("STOP: wolne miejsce ponizej", MIN_WOLNE // 2**30, "GiB")
        STOP.set()
    return not STOP.is_set()


def jedna(baza, kod, katalog, p):
    if not wolne_ok():
        return "stop"
    rok, trzon = p.get("Year"), nazwa(p)
    kat = f"{katalog}/{rok}"
    html, pdf = f"{kat}/{trzon}.html", f"{kat}/{trzon}.pdf"
    ksiega_gotowa = f"{kat}/_ksiegi/{(p.get('JournalNumber') or 0):04d}.pdf"
    if os.path.exists(html) or os.path.exists(pdf):
        return "juz"
    if (p.get("JournalNumber") or 0) and os.path.exists(ksiega_gotowa):
        return "juz"
    try:
        dane = pobierz(f"{baza}api/eli/acts/{kod}/{rok}/{p['Position']}/text.html", proby=3)
        if dane and b"<p>" in dane and len(dane) > 400:
            zapisz(html, dane)
            return "html"
    except urllib.error.HTTPError:
        pass
    except Exception as e:  # noqa: BLE001 - brak HTML nie konczy pozycji, probujemy PDF
        log("html nieudany", rok, p["Position"], type(e).__name__, str(e)[:100])
    ksiega = p.get("JournalNumber") or 0
    if ksiega:
        # Starsze roczniki nie maja pliku pojedynczego aktu - wydawca oddaje cala ksiege
        # dziennika, te sama dla wszystkich pozycji. Pobieramy ja raz na ksiege.
        return ksiega_raz(baza, kat, rok, ksiega, p)
    try:
        dane = pobierz(f"{baza}api/eli/acts/{kod}/{rok}/{p['Position']}/text.pdf", proby=2)
        if not dane.startswith(b"%PDF"):
            dane = pobierz(f"{baza}GetActPdf.ashx?year={rok}&book=0&position={p['Position']}")
        if dane.startswith(b"%PDF"):
            zapisz(pdf, dane)
            na_tekst(pdf, f"{kat}/{trzon}.txt")
            return "pdf"
    except Exception as e:  # noqa: BLE001 - pojedyncza pozycja nie konczy rocznika
        log("pdf nieudany", rok, p["Position"], type(e).__name__, str(e)[:100])
    return "brak"


def ksiega_raz(baza, kat, rok, ksiega, p):
    """Ksiega dziennika pobierana raz, nie raz na pozycje. Pozycje w niej zawarte
    wypisuje plik towarzyszacy - rozciecie na akty nalezy do obrobki, nie do pobierania."""
    cel = f"{kat}/_ksiegi/{ksiega:04d}.pdf"
    spis = f"{kat}/_ksiegi/{ksiega:04d}.pozycje"
    with BLOKADY.setdefault(cel, threading.Lock()):
        if not os.path.exists(cel):
            try:
                dane = pobierz(f"{baza}GetActPdf.ashx?year={rok}&book={ksiega}&position={p['Position']}")
            except Exception as e:  # noqa: BLE001 - jedna ksiega nie konczy rocznika
                log("ksiega nieudana", rok, ksiega, type(e).__name__, str(e)[:100])
                return "brak"
            if not dane.startswith(b"%PDF"):
                return "brak"
            zapisz(cel, dane)
            na_tekst(cel, f"{kat}/_ksiegi/{ksiega:04d}.txt")
        os.makedirs(os.path.dirname(spis), exist_ok=True)
        with open(spis, "a") as f:
            f.write(f"{p['Position']}\n")
    return "ksiega"


def wojewodztwo(woj, dzial):
    katalog = f"{CEL}/{dzial}/{woj}"
    plik = f"{katalog}/_wykaz.json"
    if not os.path.exists(plik):
        log(woj, dzial, "brak wykazu - pomijam")
        return
    with open(plik) as f:
        wykaz = json.load(f)
    baza, kod = f"https://{wykaz['host']}/", wykaz["kod"]
    pozycje = wykaz["pozycje"]
    log(woj, dzial, "pozycji w wykazie:", len(pozycje))
    licz = {}
    with ThreadPoolExecutor(WATKI) as ex:
        for stan in ex.map(lambda p: jedna(baza, kod, katalog, p), pozycje):
            licz[stan] = licz.get(stan, 0) + 1
            suma = sum(licz.values())
            if suma % 250 == 0:
                log(woj, dzial, suma, "/", len(pozycje), licz)
    log(woj, dzial, "KONIEC", licz)


def main():
    dzial = sys.argv[1] if len(sys.argv) > 1 else "nadzorcze"
    wybrane = sys.argv[2].split(",") if len(sys.argv) > 2 else list(HOSTY)
    for woj in wybrane:
        if STOP.is_set():
            break
        try:
            wojewodztwo(woj, dzial)
        except Exception as e:  # noqa: BLE001 - niedostepny wydawca nie konczy biegu
            log(woj, dzial, "BLAD", type(e).__name__, str(e)[:200])
    log("KONIEC BIEGU", dzial, ",".join(wybrane))


if __name__ == "__main__":
    main()
