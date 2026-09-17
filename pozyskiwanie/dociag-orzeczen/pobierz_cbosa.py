#!/usr/bin/env python3
"""Dociag urwanych orzeczen sadow administracyjnych z CBOSA.

104 136 orzeczen WSA i 2 541 NSA ma w bazie sam naglowek — srednio 450 znakow,
konczy sie w polowie sentencji. Zrodlem bylo `wyciag-starej-bazy`, ktory dla
tych pozycji przywiozl same metryki.

CBOSA (orzeczenia.nsa.gov.pl) wystawia pelne teksty. Droga: `/cbo/search?q=`
z sygnatura, potem odnosnik `/doc/<id>`, ktorego napis zgadza sie z sygnatura —
**strona wyszukiwania niesie takze pasek najnowszych orzeczen**, wiec branie
pierwszego `/doc/` z brzegu daje cudze orzeczenie (sprawdzone).

Zapis: jeden plik na numer DanacoLex w `zrodla/03-orzecznictwo/cbosa/<nr>.txt`.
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

CEL = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/cbosa"
WYKAZ = os.environ.get("WYKAZ", "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/cbosa-do-pobrania.tsv")
WATKI = int(os.environ.get("WATKI", "6"))
ODSTEP = float(os.environ.get("ODSTEP", "0.15"))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"}

ODNOSNIK = re.compile(r'<a href="(/doc/[A-Z0-9]+)"[^>]*>(.{0,120}?)</a>', re.S)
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


def pobierz(url: str) -> str:
    wolno()
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
        return r.read().decode("utf-8", "replace")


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
        wynik = pobierz("https://orzeczenia.nsa.gov.pl/cbo/search?q="
                        + urllib.parse.quote(sygnatura))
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
    if sum(licznik.values()) % 200 == 0:
        print(time.strftime("%H:%M:%S"), licznik, flush=True)


def main() -> int:
    os.makedirs(CEL, exist_ok=True)
    zadania = [w.rstrip("\n").split("\t")[:2] for w in open(WYKAZ, encoding="utf-8") if w.strip()]
    print(f"zadan: {len(zadania)}", flush=True)
    with ThreadPoolExecutor(WATKI) as pula:
        list(pula.map(jeden, zadania))
    print("KONIEC", licznik, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
