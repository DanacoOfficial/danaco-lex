#!/usr/bin/env python3
"""Zbiór regulaminów i uchwał Naczelnej Rady Adwokackiej (adwokatura.pl/regulaminy).

Jedyne źródło spośród pięciu samorządów zawodowych, które daje PDF-y z natywną
warstwą tekstową — u lekarzy i aptekarzy leżą skany z OCR-em gubiącym polskie
znaki, u radców zbiór jest za logowaniem, u notariuszy zakładka jest pusta.

Zgodnie z zasadą składu: do repozytorium trafia wyłącznie tekst. PDF jest
narzędziem przejściowym — ląduje w katalogu tymczasowym i ginie po wyciągnięciu
treści. Nazwa pliku to nazwa nadana przez wydawcę (stem jego pliku), zmienione
jest wyłącznie rozszerzenie. Podziału na działy nie wymyślamy — powielamy ten,
który wydawca ma na stronie.

Użycie:
    python3 pozyskiwanie/korporacje/nra_pobierz.py            # pobranie i wyciąg
    python3 pozyskiwanie/korporacje/nra_pobierz.py --spis     # sam spis, bez pobierania
"""
from __future__ import annotations

import argparse
import html
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
CEL = KORZEN / "zrodla" / "00-tekst-jednolity" / "NRA"
BAZA = "https://www.adwokatura.pl"
SPIS = f"{BAZA}/regulaminy/"
UA = {"User-Agent": "Mozilla/5.0 (DanacoLEX; archiwizacja zrodel publicznych)"}
ODSTEP = 0.3

R_LINK = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
R_ZNACZNIK = re.compile(r"<[^>]+>")


def pobierz(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def strona(url: str) -> str:
    return pobierz(url).decode("utf-8", errors="replace")


def linki(kod: str, wzor: str) -> list[tuple[str, str]]:
    out = []
    for m in R_LINK.finditer(kod):
        if wzor in m.group(1):
            etykieta = html.unescape(R_ZNACZNIK.sub("", m.group(2))).strip()
            out.append((urllib.parse.urljoin(BAZA, m.group(1)), etykieta))
    return out


def dzialy() -> dict[str, str]:
    """Działy tematyczne wydawcy — jego podział, nie nasz."""
    kod = strona(SPIS)
    wynik = {"regulaminy": SPIS}
    for url, etykieta in linki(kod, "regulaminy/"):
        if url.rstrip("/") == SPIS.rstrip("/"):
            continue
        nazwa = url.rstrip("/").rsplit("/", 1)[-1]
        if nazwa and etykieta:
            wynik[nazwa] = url
    return wynik


def wyciag(pdf: Path) -> str:
    w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
                       capture_output=True, timeout=180)
    return w.stdout.decode("utf-8", errors="replace")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spis", action="store_true", help="tylko wypisz, co jest do wzięcia")
    a = ap.parse_args()

    spis = dzialy()
    print(f"działów wydawcy: {len(spis)}", flush=True)
    zebrane: dict[str, tuple[str, str]] = {}          # stem -> (url, dzial)
    for nazwa, url in spis.items():
        try:
            kod = strona(url)
        except Exception as e:
            print(f"  dział {nazwa}: {type(e).__name__}: {e}", flush=True)
            continue
        pdfy = linki(kod, ".pdf")
        for adres, _ in pdfy:
            stem = adres.rsplit("/", 1)[-1]
            if stem.lower().endswith(".pdf"):
                zebrane.setdefault(stem[:-4], (adres, nazwa))
        print(f"  {nazwa}: {len(pdfy)} plików", flush=True)
        time.sleep(ODSTEP)

    print(f"razem plików wydawcy: {len(zebrane)}", flush=True)
    if a.spis:
        return 0

    liczniki = {"tekst": 0, "pusty": 0, "blad": 0, "byly": 0}
    with tempfile.TemporaryDirectory(prefix="nra-") as tmp:
        for i, (stem, (adres, dzial)) in enumerate(sorted(zebrane.items()), 1):
            kat = CEL / dzial
            kat.mkdir(parents=True, exist_ok=True)
            cel = kat / f"{stem}.txt"
            if cel.exists():
                liczniki["byly"] += 1
                continue
            try:
                surowy = pobierz(adres)
                tymczasowy = Path(tmp) / f"{stem}.pdf"
                tymczasowy.write_bytes(surowy)
                tekst = wyciag(tymczasowy)
                tymczasowy.unlink()                    # PDF nie zostaje nigdzie
            except Exception as e:
                liczniki["blad"] += 1
                print(f"  BŁĄD {stem}: {type(e).__name__}: {e}", flush=True)
                continue
            if len(tekst.strip()) < 200:
                liczniki["pusty"] += 1
                print(f"  bez warstwy tekstowej: {stem} ({len(tekst.strip())} zn.)", flush=True)
                continue
            cel.write_text(tekst, encoding="utf-8")
            liczniki["tekst"] += 1
            if i % 25 == 0:
                print(f"  {i}/{len(zebrane)} · {liczniki}", flush=True)
            time.sleep(ODSTEP)

    print(f"koniec · {liczniki} · cel {CEL}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
