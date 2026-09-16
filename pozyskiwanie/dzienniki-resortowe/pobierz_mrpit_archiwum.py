#!/usr/bin/env python3
"""Odzyskanie Dziennika Urzędowego Ministra Rozwoju, Pracy i Technologii.

Resort zniesiono w 2021 r., a jego witryna `dziennikurzedowy.mrpit.gov.pl` od
tego czasu oddaje wyłącznie błąd 500 — wraz z nią znikł jedyny publikator tego
dziennika. Treść aktów zachowała się w Internet Archive, więc bierzemy ją stamtąd:
CDX wskazuje migawki stron roczników, a każdy załącznik pobieramy w postaci
surowej (przyrostek `id_`), bez ramki archiwum.

Rok i pozycję czytamy z nagłówka PDF-u, bo tylko one są adresem nadanym przez
wydawcę; strona rocznika daje wyłącznie tytuł aktu.
"""

from __future__ import annotations

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import PROG_ZNAKOW, sciezka_aktu  # noqa: E402
from pobierz_html import (  # noqa: E402
    adres_z_tekstu,
    pobierz_zasob,
    pozycje_wordpress_z_tresci,
    strona,
    tekst_z_pdf,
    zapisz_wykaz,
)

WITRYNA = "dziennikurzedowy.mrpit.gov.pl"
ARCHIWUM = "https://web.archive.org/web/{}id_/{}"
CDX = (
    "http://web.archive.org/cdx/search/cdx?url={}&fl=original,timestamp"
    "&filter=statuscode:200&collapse=urlkey"
)
GALAZ, SKROT = "DzUrzMin", "mrpit"
KATALOG = "ministra-rozwoju-pracy-i-technologii"
WATKI = 2
PROBY_ARCHIWUM = 6
PRZERWA = 2.0


def wiersze_cdx(wzorzec: str) -> list[tuple[str, str]]:
    """Archiwum bywa chwilowo wyłączone i oddaje wtedy stronę HTML zamiast
    wykazu — ponawiamy, dopóki nie przyjdą wiersze CDX."""
    for proba in range(PROBY_ARCHIWUM):
        try:
            tresc = pobierz_zasob(CDX.format(quote(wzorzec, safe=""))).decode("utf-8", errors="replace")
        except RuntimeError:  # 503 znaczy tu przerwę w pracy archiwum, nie brak zasobu
            tresc = "<html>"
        if "<html" not in tresc.lower():
            return [tuple(w.split(" ")[:2]) for w in tresc.splitlines() if w.strip()]
        time.sleep(15 * (proba + 1))
    raise RuntimeError("archiwum nie oddaje wykazu migawek")


def strony_rocznikow() -> list[str]:
    """Migawki stron rocznika — strona główna i podstrony `/<rok>-2/`."""
    zebrane: dict[str, tuple[str, str]] = {}
    for oryginal, stempel in wiersze_cdx(f"{WITRYNA}*"):
        sciezka = re.sub(r"^https?://[^/]+", "", oryginal)
        # Bierzemy też migawki z zapytaniem w adresie: tabela jest stronicowana,
        # a pełny wykaz roku widać dopiero pod `?perPage=`.
        if not re.fullmatch(r"/(?:\d{4}-\d/)?(?:\?.*)?", sciezka):
            continue
        klucz = sciezka
        if klucz not in zebrane or stempel > zebrane[klucz][1]:
            zebrane[klucz] = (oryginal, stempel)
    return [ARCHIWUM.format(stempel, oryginal) for oryginal, stempel in zebrane.values()]


def na_archiwum(adres: str, stempel: str) -> str:
    return ARCHIWUM.format(stempel, adres)


def jeden_akt(adres_pliku: str, tytul: str, ogloszenie: str) -> tuple[str, dict]:
    time.sleep(PRZERWA)  # archiwum dławi ruch — wolniej znaczy tu szybciej
    tekst = tekst_z_pdf(pobierz_zasob(adres_pliku))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", {}
    rok, poz = adres_z_tekstu(tekst)
    if not rok or not poz:
        return "bez_adresu", {}
    cel = sciezka_aktu(GALAZ, KATALOG, SKROT, rok, str(poz))
    metryka = {"rok": rok, "poz": poz, "tytul": tytul, "ogloszenie": ogloszenie}
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", metryka
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", metryka


def bieg() -> int:
    zebrane: dict[str, dict] = {}
    for strona_rocznika in strony_rocznikow():
        stempel = re.search(r"/web/(\d{14})id_/", strona_rocznika).group(1)
        try:
            tresc = strona(strona_rocznika)
        except RuntimeError as blad:  # migawka bywa niedostępna — reszta rocznikow zostaje
            print(f"mrpit: pominięta migawka {strona_rocznika}: {blad}", flush=True)
            continue
        for wpis in pozycje_wordpress_z_tresci(tresc):
            plik = re.sub(r"^https?://web\.archive\.org/web/\d+id_/", "", wpis["plik"])
            zebrane.setdefault(plik, {**wpis, "plik": na_archiwum(plik, stempel)})
    print(f"mrpit: załączników w archiwum: {len(zebrane)}", flush=True)

    metryki: list[dict] = []
    licznik = {"nowy": 0, "byl": 0, "pusty": 0, "bez_adresu": 0, "blad": 0}
    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        zlecenia = [
            pula.submit(jeden_akt, w["plik"], w.get("tytul", ""), w.get("ogloszenie", ""))
            for w in zebrane.values()
        ]
        for zlecenie in as_completed(zlecenia):
            try:
                stan, metryka = zlecenie.result()
            except Exception:  # migawka bywa niedostępna — liczymy i idziemy dalej
                licznik["blad"] += 1
                continue
            licznik[stan] += 1
            if metryka:
                metryki.append(metryka)
    for rok in sorted({m["rok"] for m in metryki}):
        zapisz_wykaz(KATALOG, rok, [m for m in metryki if m["rok"] == rok])
    print(f"mrpit {licznik}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(bieg())
