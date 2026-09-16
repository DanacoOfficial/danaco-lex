#!/usr/bin/env python3
"""Pobieranie uchwał i dokumentów samorządu lekarskiego (nil.org.pl).

Katalog wydawcy stronicuje AJAX-em: GET /pioro/mycalendar2/get-calendar-content/doc
z parametrem active_page. Wybrany organ nie jest parametrem żądania — siedzi
w sesji, ustawiony przez wcześniejsze wejście na stronę katalogu danego organu.
Stąd osobna sesja (osobne ciasteczka) na każdy organ.

Wznawialny: PDF już leżący na dysku jest pomijany, wykaz.jsonl scalany po URL-u.
"""

import argparse
import html
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

import urllib.request
import urllib.error
import http.cookiejar

BAZA = "https://nil.org.pl"
KORZEN = Path("/danaco/projekty/danaco-lex/zrodla/90-poza-baza/samorzady/nil")
WYKAZ = KORZEN / "wykaz.jsonl"
DZIENNIK = Path("/danaco/projekty/danaco-lex/dzienniki/nil-pobieranie.log")

ORGANY = {
    "nrl": "/dokumenty/naczelnej-rady-lekarskiej",
    "prezydium-nrl": "/dokumenty/prezydium-naczelnej-rady-lekarskiej",
    "krajowy-zjazd-lekarzy": "/dokumenty/krajowego-zjazdu-lekarzy",
    "obwieszczenia-zarzadzenia-prezesa-nrl": "/dokumenty/obwieszczenia-i-zarzadzenia-prezesa-nrl",
}

PRZEGLADARKA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")

ODSTEP = 0.3
_zawor = threading.Lock()
_ostatnie = [0.0]
_dziennik_zamek = threading.Lock()


def melduj(tresc):
    wiersz = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {tresc}"
    with _dziennik_zamek:
        print(wiersz, flush=True)
        with DZIENNIK.open("a", encoding="utf-8") as f:
            f.write(wiersz + "\n")


def przytrzymaj():
    """Wymusza minimalny odstęp między żądaniami niezależnie od wątku."""
    with _zawor:
        odstep = time.monotonic() - _ostatnie[0]
        if odstep < ODSTEP:
            time.sleep(ODSTEP - odstep)
        _ostatnie[0] = time.monotonic()


def otwieracz():
    ciasteczka = http.cookiejar.CookieJar()
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(ciasteczka))
    o.addheaders = [("User-Agent", PRZEGLADARKA),
                    ("Accept-Language", "pl,en;q=0.7")]
    return o


def pobierz(o, url, proby=4, binarnie=False):
    for nr in range(1, proby + 1):
        przytrzymaj()
        try:
            with o.open(url, timeout=90) as odp:
                dane = odp.read()
            return dane if binarnie else dane.decode("utf-8", "replace")
        except Exception as blad:
            if nr == proby:
                raise
            melduj(f"PONOWIENIE {nr}/{proby} {url} :: {blad}")
            time.sleep(2 * nr)


# --- rozbiór listy dokumentów -------------------------------------------------

POZYCJA = re.compile(
    r'<a href="(/uploaded_files/documents/[^"]+)"[^>]*>.*?'
    r'<strong>(.*?)</strong>.*?<span>(.*?)</span>',
    re.S)
OZNACZENIE = re.compile(r'numer:\s*(.*?)\s*z\s*dnia:\s*([0-9.\-]+)')


def oczysc(tekst):
    return html.unescape(re.sub(r"<[^>]+>", "", tekst)).strip()


def rozbierz_liste(kod):
    """Zwraca pozycje (url_pdf, tytul, numer, data) z fragmentu HTML listy."""
    wynik = []
    for sciezka, tytul, opis in POZYCJA.findall(kod):
        opis = oczysc(opis)
        dop = OZNACZENIE.search(opis)
        numer, data = (dop.group(1), dop.group(2)) if dop else ("", "")
        wynik.append({
            "url_pdf": urljoin(BAZA, html.unescape(sciezka)),
            "tytul": oczysc(tytul),
            "numer": numer,
            "data": data,
        })
    return wynik


def ostatnia_strona(kod):
    numery = [int(n) for n in re.findall(r'js_ajax_box_page_link">(\d+)<', kod)]
    return max(numery) if numery else 1


def zbierz_organ(organ, sciezka_organu, limit_stron=None):
    """Przechodzi stronicowanie jednego organu i zwraca opisy dokumentów."""
    o = otwieracz()
    pierwsza = pobierz(o, BAZA + sciezka_organu)
    stron = ostatnia_strona(pierwsza)
    if limit_stron:
        stron = min(stron, limit_stron)
    melduj(f"[{organ}] stron do przejścia: {stron}")

    dokumenty = []
    widziane = set()
    ajax = (BAZA + "/pioro/mycalendar2/get-calendar-content/doc"
            "?by=month&active_page={}")
    for strona in range(1, stron + 1):
        kod = pierwsza if strona == 1 else None
        if kod is None:
            surowe = pobierz(o, ajax.format(strona))
            try:
                kod = json.loads(surowe).get("ajax_box") or ""
            except json.JSONDecodeError:
                melduj(f"[{organ}] strona {strona}: odpowiedź nie jest JSON-em")
                continue
        pozycje = rozbierz_liste(kod)
        if not pozycje:
            melduj(f"[{organ}] strona {strona}: pusta — przerywam przechodzenie")
            break
        nowe = 0
        for p in pozycje:
            if p["url_pdf"] in widziane:
                continue
            widziane.add(p["url_pdf"])
            p["organ"] = organ
            p["plik"] = f"{organ}/{p['url_pdf'].rsplit('/', 1)[-1]}"
            dokumenty.append(p)
            nowe += 1
        if nowe == 0:
            melduj(f"[{organ}] strona {strona}: same powtórzenia — przerywam")
            break
        if strona % 25 == 0 or strona == stron:
            melduj(f"[{organ}] strona {strona}/{stron}, dokumentów: {len(dokumenty)}")
    melduj(f"[{organ}] zebrano opisów: {len(dokumenty)}")
    return dokumenty


# --- pobieranie plików --------------------------------------------------------

def sciagnij(opis, o):
    cel = KORZEN / opis["plik"]
    if cel.exists() and cel.stat().st_size > 0:
        return "pominiety"
    cel.parent.mkdir(parents=True, exist_ok=True)
    try:
        dane = pobierz(o, opis["url_pdf"], binarnie=True)
    except Exception as blad:
        melduj(f"BŁĄD {opis['url_pdf']} :: {blad}")
        return "blad"
    if not dane:
        melduj(f"BŁĄD pusty plik {opis['url_pdf']}")
        return "blad"
    tymczasowy = cel.with_suffix(cel.suffix + ".czesc")
    tymczasowy.write_bytes(dane)
    tymczasowy.rename(cel)
    return "pobrany"


def wczytaj_wykaz():
    znane = {}
    if WYKAZ.exists():
        for wiersz in WYKAZ.read_text(encoding="utf-8").splitlines():
            wiersz = wiersz.strip()
            if not wiersz:
                continue
            try:
                zapis = json.loads(wiersz)
            except json.JSONDecodeError:
                continue
            znane[(zapis["organ"], zapis["url_pdf"])] = zapis
    return znane


def zapisz_wykaz(zapisy):
    kolejnosc = {o: i for i, o in enumerate(ORGANY)}
    posortowane = sorted(zapisy.values(),
                         key=lambda z: (kolejnosc.get(z["organ"], 99), z["url_pdf"]))
    tymczasowy = WYKAZ.with_suffix(".jsonl.nowy")
    with tymczasowy.open("w", encoding="utf-8") as f:
        for z in posortowane:
            f.write(json.dumps({k: z[k] for k in
                                ("organ", "numer", "data", "tytul", "url_pdf", "plik")},
                               ensure_ascii=False) + "\n")
    tymczasowy.rename(WYKAZ)


def main():
    parser = argparse.ArgumentParser(description="Pobieranie dokumentów NIL")
    parser.add_argument("--organ", action="append", choices=list(ORGANY),
                        help="ogranicz do wskazanego organu (można powtórzyć)")
    parser.add_argument("--strony", type=int, help="limit stron na organ (próba)")
    parser.add_argument("--tylko-wykaz", action="store_true",
                        help="zbierz opisy bez pobierania plików")
    args = parser.parse_args()

    KORZEN.mkdir(parents=True, exist_ok=True)
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    organy = args.organ or list(ORGANY)

    melduj(f"START organy={','.join(organy)}")
    zapisy = wczytaj_wykaz()
    melduj(f"wykaz wejściowy: {len(zapisy)} pozycji")

    do_pobrania = []
    for organ in organy:
        try:
            dokumenty = zbierz_organ(organ, ORGANY[organ], args.strony)
        except Exception as blad:
            melduj(f"BŁĄD przechodzenia [{organ}] :: {blad}")
            continue
        for opis in dokumenty:
            zapisy[(opis["organ"], opis["url_pdf"])] = opis
        do_pobrania.extend(dokumenty)
        zapisz_wykaz(zapisy)

    melduj(f"wykaz: {len(zapisy)} pozycji, do sprawdzenia plików: {len(do_pobrania)}")
    if args.tylko_wykaz:
        return

    liczniki = {"pobrany": 0, "pominiety": 0, "blad": 0}
    zamek = threading.Lock()
    lokalne = threading.local()

    def zadanie(opis):
        if not hasattr(lokalne, "o"):
            lokalne.o = otwieracz()
        wynik = sciagnij(opis, lokalne.o)
        with zamek:
            liczniki[wynik] += 1
            zrobione = sum(liczniki.values())
            if zrobione % 200 == 0:
                melduj(f"pliki {zrobione}/{len(do_pobrania)} :: {liczniki}")
        return wynik

    with ThreadPoolExecutor(max_workers=4) as pula:
        list(pula.map(zadanie, do_pobrania))

    melduj(f"KONIEC {liczniki}")
    rozklad = {}
    for z in zapisy.values():
        rozklad[z["organ"]] = rozklad.get(z["organ"], 0) + 1
    melduj(f"rozkład wykazu po organach: {rozklad}")


if __name__ == "__main__":
    sys.exit(main())
