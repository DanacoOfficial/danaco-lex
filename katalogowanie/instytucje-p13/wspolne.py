"""Wspólne narzędzia pobierania luki P13: HTTP z ponowieniami, zapis JSONL dopisywany, wznowienie."""
import html
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

WYJSCIE = "/danaco/projekty/danaco-lex/zrodla/instytucje/wykazy-20260914-uzupelnienia"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX-P13/1.0"
_blokada = threading.Lock()


def teraz():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pobierz(url, dane=None, proby=4, timeout=40, naglowki=None, kodowanie="utf-8"):
    body = urllib.parse.urlencode(dane, doseq=True).encode() if dane is not None else None
    for i in range(proby):
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": UA, **(naglowki or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode(kodowanie, "replace")
        except Exception as e:
            ostatni = e
            time.sleep(2 * (i + 1))
    raise ostatni


def tekst(fragment):
    t = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t).replace("\xa0", " ")
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines() if l.strip())


def zapisz(plik, rekord):
    rekord.setdefault("pobrano", teraz())
    with _blokada, open(os.path.join(WYJSCIE, plik), "a", encoding="utf-8") as f:
        f.write(json.dumps(rekord, ensure_ascii=False) + "\n")


def wczytaj_klucze(plik, pole):
    p = os.path.join(WYJSCIE, plik)
    if not os.path.exists(p):
        return set()
    wynik = set()
    with open(p, encoding="utf-8") as f:
        for l in f:
            try:
                wynik.add(json.loads(l)[pole])
            except Exception:
                pass
    return wynik


def dziennik(msg):
    print(f"{teraz()} {msg}", flush=True)
