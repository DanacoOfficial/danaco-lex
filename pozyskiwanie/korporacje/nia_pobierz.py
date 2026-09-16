#!/usr/bin/env python3
"""Skany uchwał samorządu aptekarskiego (bip.nia.org.pl) — pobranie, bez OCR.

Wydawca wystawia skany bez użytecznej warstwy tekstowej, więc tekst powstaje
z własnego OCR: `pozyskiwanie/korporacje/ocr_skanow.py`. Ten skrypt zbiera
wyłącznie obrazy i wykaz metadanych.

Skany zostają na dysku poza składem, w `zrodla/90-poza-baza/samorzady/nia/`.
Nie są kasowane po OCR: to jedyny egzemplarz obrazu, a lepszy model da lepszy
wynik tylko wtedy, gdy obraz przetrwa.

Oznaczenie aktu bierze się z etykiety odnośnika u wydawcy („Uchwała Nr IX/01/2024"),
nie z nazwy pliku na serwerze — ta jest okrojonym tytułem z pogubioną diakrytyką.

Użycie:
    python3 pozyskiwanie/korporacje/nia_pobierz.py
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
CEL = KORZEN / "zrodla" / "90-poza-baza" / "samorzady" / "nia"
BAZA = "https://bip.nia.org.pl"
SPIS = f"{BAZA}/index.php/organizacja/uchwaly-i-zarzadzenia.html"
UA = {"User-Agent": "Mozilla/5.0 (DanacoLEX; archiwizacja zrodel publicznych)"}
ODSTEP = 0.3

R_LINK = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
R_ZNACZNIK = re.compile(r"<[^>]+>")
R_DZIAL = re.compile(r"uchwaly-i-zarzadzenia/\d+-[a-z0-9-]+\.html$", re.I)
# Oznaczenie wydawcy: „Uchwała Nr IX/01/2024" — kadencja, numer, rok.
R_OZNACZENIE = re.compile(r"Uchwa[łl]a\s+Nr\s*([IVXL]+)\s*/\s*(\d+)\s*/\s*(\d{4})", re.I)

# Organ wydający, odczytany z działu wydawcy. Powielamy jego podział.
ORGANY = (("kadencji-nra", "nra"), ("krajowy-zjazd-aptekarzy", "kza"))


def pobierz(url: str) -> bytes:
    # Wydawca wystawia odnośniki z polskimi znakami i spacjami w ścieżce;
    # bez zakodowania urllib odrzuca je jako niepoprawny adres.
    czesci = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit(czesci._replace(
        path=urllib.parse.quote(czesci.path, safe="/%")))
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def linki(kod: str, strona_url: str) -> list[tuple[str, str]]:
    out = []
    for m in R_LINK.finditer(kod):
        etykieta = html.unescape(R_ZNACZNIK.sub(" ", m.group(2)))
        etykieta = re.sub(r"\s+", " ", etykieta).strip()
        out.append((urllib.parse.urljoin(strona_url, m.group(1)), etykieta))
    return out


def organ_dzialu(url: str) -> str:
    for wzor, kod in ORGANY:
        if wzor in url.lower():
            return kod
    return "nieustalony"


def main() -> int:
    kod = pobierz(SPIS).decode("utf-8", errors="replace")
    dzialy = sorted({u for u, _ in linki(kod, SPIS) if R_DZIAL.search(u)})
    print(f"działów wydawcy: {len(dzialy)}", flush=True)

    CEL.mkdir(parents=True, exist_ok=True)
    wykaz_plik = CEL / "wykaz.jsonl"
    znane = set()
    if wykaz_plik.exists():
        for w in wykaz_plik.read_text(encoding="utf-8").splitlines():
            if w.strip():
                znane.add(json.loads(w)["url_pdf"])

    liczniki = {"pdf": 0, "byly": 0, "bez_oznaczenia": 0, "blad": 0}
    with wykaz_plik.open("a", encoding="utf-8") as wykaz:
        for dzial in dzialy:
            organ = organ_dzialu(dzial)
            try:
                strona = pobierz(dzial).decode("utf-8", errors="replace")
            except Exception as e:
                print(f"  dział {dzial}: {type(e).__name__}: {e}", flush=True)
                continue
            pdfy = [(u, t) for u, t in linki(strona, dzial) if u.lower().endswith(".pdf")]
            print(f"  {dzial.rsplit('/', 1)[-1]} [{organ}]: {len(pdfy)} plików", flush=True)
            for url, etykieta in pdfy:
                if url in znane:
                    liczniki["byly"] += 1
                    continue
                ozn = R_OZNACZENIE.search(etykieta)
                if not ozn:
                    liczniki["bez_oznaczenia"] += 1
                    print(f"    bez oznaczenia, pomijam: {etykieta[:70]}", flush=True)
                    continue
                kadencja, numer, rok = ozn.group(1).lower(), int(ozn.group(2)), ozn.group(3)
                kat = CEL / organ
                kat.mkdir(parents=True, exist_ok=True)
                sciezka = kat / urllib.parse.unquote(url.rsplit("/", 1)[-1])
                try:
                    if not sciezka.exists():
                        sciezka.write_bytes(pobierz(url))
                        time.sleep(ODSTEP)
                except Exception as e:
                    liczniki["blad"] += 1
                    print(f"    BŁĄD {url[:70]}: {type(e).__name__}: {e}", flush=True)
                    continue
                wykaz.write(json.dumps({
                    "samorzad": "nia", "organ": organ, "kadencja": kadencja,
                    "numer": f"{ozn.group(1)}/{numer}/{rok}", "numer_w_kadencji": numer,
                    "rok": int(rok), "tytul": etykieta, "url_pdf": url,
                    "plik": str(sciezka.relative_to(KORZEN)),
                }, ensure_ascii=False) + "\n")
                wykaz.flush()
                znane.add(url)
                liczniki["pdf"] += 1
            time.sleep(ODSTEP)

    print(f"koniec · {liczniki} · cel {CEL}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
