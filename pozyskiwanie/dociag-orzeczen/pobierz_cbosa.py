#!/usr/bin/env python3
"""Dociag urwanych orzeczen sadow administracyjnych z CBOSA.

104 136 orzeczen WSA i 2 541 NSA ma w bazie sam naglowek — srednio 450 znakow,
konczy sie w polowie sentencji. Zrodlem bylo `wyciag-starej-bazy`, ktory dla
tych pozycji przywiozl same metryki.

CBOSA (orzeczenia.nsa.gov.pl) wystawia pelne teksty, ale **nie da sie go pytac
adresem**: `/cbo/search?q=...` i `/cbo/find?sygnatura=...` oddaja HTTP 200 ze
strona, ktora ignoruje zapytanie i pokazuje pasek najnowszych orzeczen — branie
pierwszego `/doc/` z brzegu daje cudze orzeczenie (sprawdzone, tak wygladal
pierwszy bieg). Dziala wylacznie **odeslanie formularza** `/cbo/query`:
POST na `/cbo/search` z polem `sygnatura`, z ciasteczkiem sesji i naglowkiem
Referer.

Wydawca odcina adres po serii zadan i prog jest niski: osiem watkow zablokowalo
nas po dwustu zadaniach, dwa watki z odstepem 0,6 s — rowniez po dwustu (41 %
zadan konczylo sie wtedy odmowa). Idziemy jednym watkiem co dwie sekundy, a po
odmowie bieg czeka kwadrans zamiast dokladac zadan — dokladanie przedluza
odciecie.

Zapis: jeden plik na numer DanacoLex w `zrodla/orzecznictwo/cbosa/<nr>.txt`.
Wznawialne — gotowy plik jest pomijany.
"""
from __future__ import annotations

import html
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

CEL = os.environ.get("CEL", "/danaco/projekty/danaco-lex/zrodla/orzecznictwo/cbosa")
WYKAZ = os.environ.get("WYKAZ", "/danaco/projekty/danaco-lex/zrodla/orzecznictwo/cbosa-do-pobrania.tsv")
WATKI = int(os.environ.get("WATKI", "1"))
ODSTEP = float(os.environ.get("ODSTEP", "2.0"))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"}

ODNOSNIK = re.compile(r'<a href="(/doc/[A-Z0-9]+)"[^>]*>(.{0,120}?)</a>', re.S)
SZUKAJ = "https://orzeczenia.nsa.gov.pl/cbo/search"
FORMULARZ = "https://orzeczenia.nsa.gov.pl/cbo/query"
SKRYPT = re.compile(r"<(script|style)\b.*?</\1>", re.I | re.S)
BLOKOWE = re.compile(r"</(p|div|br|tr|li|h[1-6])\s*/?>", re.I)
ZNACZNIK = re.compile(r"<[^>]+>")
licznik = {"ok": 0, "brak": 0, "blad": 0, "pominiete": 0}
blokada = threading.Lock()
_tempo = threading.Lock()
_ostatnie = [0.0]


def wolno():
    with _tempo:
        czekaj = ODSTEP - (time.monotonic() - _ostatnie[0])
        if czekaj > 0:
            time.sleep(czekaj)
        _ostatnie[0] = time.monotonic()


_otwieracz = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(__import__("http.cookiejar", fromlist=["x"]).CookieJar()))


def pobierz(url: str, dane: bytes | None = None) -> str:
    wolno()
    naglowki = {**UA, "Referer": FORMULARZ}
    if dane is not None:
        naglowki["Content-Type"] = "application/x-www-form-urlencoded"
    with _otwieracz.open(urllib.request.Request(url, data=dane, headers=naglowki),
                         timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def sesja() -> None:
    """Formularz zaklada ciasteczko sesji; bez niego POST oddaje pasek nowosci.

    Gdy wydawca ma nas odcietych, samo wejscie na formularz konczy sie zerwaniem
    polaczenia. Bieg ma wtedy **czekac**, a nie umierac — inaczej dozorca
    wznawia go co pol godziny i za kazdym razem trafia w to samo.
    """
    for proba in range(96):          # dwie doby czekania kwadransami
        try:
            pobierz(FORMULARZ)
            return
        except Exception as blad:
            print(f"{time.strftime('%H:%M:%S')} wydawca nie odpowiada "
                  f"({type(blad).__name__}) — czekam kwadrans", flush=True)
            time.sleep(900)
    raise SystemExit("wydawca nie odpowiada od dwoch dob")


def na_tekst(surowe: str) -> str:
    t = BLOKOWE.sub("\n", SKRYPT.sub("", surowe))
    t = html.unescape(ZNACZNIK.sub(" ", t))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(w.strip() for w in t.split("\n"))).strip()


def norm(s: str) -> str:
    return re.sub(r"\s+", "", (s or "").upper())


def jeden(zadanie: tuple[str, str]) -> None:
    nr, sygnatura = zadanie
    plik = os.path.join(CEL, f"{nr}.txt")
    if os.path.exists(plik):
        licznik["pominiete"] += 1
        return
    try:
        wynik = pobierz(SZUKAJ, urllib.parse.urlencode(
            {"sygnatura": sygnatura, "odmiana": "on", "submit": "szukaj"}).encode())
        cel = next((m.group(1) for m in ODNOSNIK.finditer(wynik)
                    if norm(m.group(2)).startswith(norm(sygnatura) + "-")), None)
        if not cel:
            licznik["brak"] += 1
            return
        tekst = na_tekst(pobierz("https://orzeczenia.nsa.gov.pl" + cel))
        if len(tekst) < 600:
            licznik["brak"] += 1
            return
        with open(plik + ".part", "w", encoding="utf-8") as f:
            f.write(tekst)
        os.replace(plik + ".part", plik)
        licznik["ok"] += 1
    except Exception:
        licznik["blad"] += 1
        time.sleep(900)   # odmowa = odciecie adresu, nie usterka pozycji
    if sum(licznik.values()) % 200 == 0:
        print(time.strftime("%H:%M:%S"), licznik, flush=True)


def main() -> int:
    os.makedirs(CEL, exist_ok=True)
    sesja()
    zadania = [w.rstrip("\n").split("\t")[:2] for w in open(WYKAZ, encoding="utf-8") if w.strip()]
    print(f"zadan: {len(zadania)}", flush=True)
    with ThreadPoolExecutor(WATKI) as pula:
        list(pula.map(jeden, zadania))
    print("KONIEC", licznik, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
