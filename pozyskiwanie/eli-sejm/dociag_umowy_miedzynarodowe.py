#!/usr/bin/env python3
"""Dociaga tresc aktow prawa miedzynarodowego (umowy, konwencje, protokoly, oswiadczenia
rzadowe), ktore sa w akty.akt bez wpisu w akty.akt_tekst.

Kolejnosc dla kazdej pozycji: najpierw text.html (postac tekstowa), przy niepowodzeniu
text.pdf. Zrodlo zapisuje sie w zrodla/01-akty-prawne/eli-brakujace-wydania-<dzien>/,
tekst trafia do skladu pod metryka TEGO wydania: <publikator>_<rok>_<pozycja>.txt.
Istniejacego pliku w skladzie nie nadpisuje - w skladzie pracuja rownolegle inne biegi.
Wznawialne: pobrane zrodlo pomija.
"""
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
ZRODLO = os.environ.get("ZRODLO", f"{KORZEN}/zrodla/01-akty-prawne/eli-umowy-miedzynarodowe-20260916")
BAZA = "https://api.sejm.gov.pl/eli/acts"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ROWNOLEGLE = int(os.environ.get("ROWNOLEGLE", "24"))
MIN_HTML = 900
MIN_TEKST = 300

LOCK = threading.Lock()
L = {"html": 0, "pdf": 0, "brak-zrodla": 0, "do-skladu": 0,
     "wymaga-ocr": 0, "juz-w-skladzie": 0, "blad": 0}
KODY = {}
RAPORT = open(os.environ.get("RAPORT", "/tmp/dociag-umowy.tsv"), "a", buffering=1)


def zlicz(k, kod=None):
    with LOCK:
        L[k] = L.get(k, 0) + 1
        if kod is not None:
            KODY[kod] = KODY.get(kod, 0) + 1


def pobierz(url):
    zad = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(zad, timeout=120) as o:
            return o.read(), 200
    except urllib.error.HTTPError as e:
        return None, e.code
    except Exception:
        return None, 0


def na_tekst_html(bajty):
    t = bajty.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?i)</(p|div|tr|h[1-6]|li)>", "\n", t)
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    import html as _h
    t = _h.unescape(t).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n\s*\n+", "\n\n", t)
    return t.strip()


def na_tekst_pdf(sciezka):
    try:
        w = subprocess.run(["pdftotext", "-layout", "-q", sciezka, "-"],
                           capture_output=True, timeout=300)
        return w.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return ""


# Skrot publikatora w skladzie plikowym: Dziennik Ustaw to urzedowo "Dz.U." -> DzU.
# Identyfikator ELI zostaje wydawcy ("DU/1997/553") i tu sie go nie zmienia.
SKROT_SKLADU = {"DU": "DzU"}


def zapisz_do_skladu(pub, rok, poz, tekst):
    skrot = SKROT_SKLADU.get(pub, pub)
    kat = f"{SKLAD}/{skrot}/{rok}"
    os.makedirs(kat, exist_ok=True)
    cel = f"{kat}/{skrot}_{rok}_{poz}.txt"
    if os.path.exists(cel):          # sprawdzenie tuz przed zapisem - cudzego nie nadpisujemy
        zlicz("juz-w-skladzie")
        return False
    tmp = cel + ".czesciowy"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekst.rstrip() + "\n")
    try:
        os.link(tmp, cel)
    except FileExistsError:
        os.remove(tmp)
        zlicz("juz-w-skladzie")
        return False
    os.remove(tmp)
    zlicz("do-skladu")
    return True


def jeden(eli):
    pub, rok, poz = eli.split("/")
    kat = f"{ZRODLO}/{pub}/{rok}"
    os.makedirs(kat, exist_ok=True)
    plik_html, plik_pdf = f"{kat}/{poz}.html", f"{kat}/{poz}.pdf"
    tekst, postac = "", ""
    if os.path.exists(plik_html):
        tekst, postac = na_tekst_html(open(plik_html, "rb").read()), "html"
    elif os.path.exists(plik_pdf):
        tekst, postac = na_tekst_pdf(plik_pdf), "pdf"
    else:
        dane, kod = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.html")
        if dane and len(dane) >= MIN_HTML and b"Please enable JavaScript" not in dane:
            open(plik_html, "wb").write(dane)
            zlicz("html")
            tekst, postac = na_tekst_html(dane), "html"
        else:
            dane, kod = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.pdf")
            if dane and dane[:4] == b"%PDF":
                open(plik_pdf, "wb").write(dane)
                zlicz("pdf")
                tekst, postac = na_tekst_pdf(plik_pdf), "pdf"
                if tekst.strip():
                    open(plik_pdf[:-4] + ".txt", "w", encoding="utf-8").write(tekst)
                os.remove(plik_pdf)
            else:
                zlicz("brak-zrodla", kod)
                RAPORT.write(f"{eli}\tbrak-zrodla\t{kod}\n")
                return
    if len(tekst) < MIN_TEKST:
        zlicz("wymaga-ocr")
        RAPORT.write(f"{eli}\twymaga-ocr\t{postac}\n")
        return
    if zapisz_do_skladu(pub, rok, poz, tekst):
        RAPORT.write(f"{eli}\tdo-skladu\t{postac}\n")


def main():
    wykaz = [w.strip() for w in open(sys.argv[1], encoding="utf-8") if w.strip()]
    start = time.time()
    with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        for i, _ in enumerate(pula.map(jeden, wykaz), 1):
            if i % 2000 == 0:
                print(int(time.time() - start), "s", i, L, flush=True)
    print("KONIEC", L, flush=True)
    print("KODY", KODY, flush=True)


if __name__ == "__main__":
    main()
