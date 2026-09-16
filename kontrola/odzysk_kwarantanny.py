#!/usr/bin/env python3
"""Odzysk aktów z kwarantanny: plik ma samą żywą paginę zamiast treści.

Objaw znaleziony w składzie: plik na 162 bajty, w którym stoi wyłącznie nagłówek
strony („Dziennik Urzêdowy / Województwa Œl¹skiego Nr 83 – 9932 – Poz. 2370"),
a treści aktu nie ma wcale. Wszystkie takie pliki pochodzą z roczników sprzed 2012.

Bieg pobiera akt jeszcze raz — obiema drogami, bo część dzienników oddaje 406
zamiast 404 na `text.pdf` — i rozstrzyga, co jest przyczyną:

  * treść wraca        → plik odzyskany, po drodze naprawa kodowania, jeżeli trzeba;
  * wraca sama pagina  → treść aktu jest obrazem, akt czeka na OCR;
  * PDF nie wraca      → akt zostaje w kwarantannie z tym powodem.

Kodowania nie naprawiamy własnym pomysłem: `kodowanie_cp1250` robi to od dawna
dla tej samej wady w tych samych dziennikach, a jego mapa wynika wprost z obu
stron kodowych i nie ma w niej nic uznaniowego.

Zapisy addytywne: plik składu nadpisujemy wyłącznie treścią dłuższą od obecnej,
a poprzednie brzmienie odkłada się w katalogu cofnięcia.

Użycie:
    python3 kontrola/odzysk_kwarantanny.py --sucho     # sam rozpoznanie
    python3 kontrola/odzysk_kwarantanny.py --watki 16
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
KWARANTANNA = SKLAD / "KWARANTANNA.tsv"
POWOD = "sam-naglowek-strony-bez-tresci-do-ponownego-pobrania"

sys.path.insert(0, str(KORZEN / "pozyskiwanie" / "eli-sejm" / "narzedzia-tekstu"))
import kodowanie_cp1250 as kod                                   # noqa: E402
sys.path.insert(0, str(KORZEN / "pozyskiwanie" / "akty-lokalne"))
from pobierz_tekst_vps import DOMENY                             # noqa: E402

BIEG = os.environ.get("BIEG", "odzysk-kwarantanny-20260916")
COFNIECIE = KORZEN / "baza" / "robocze" / BIEG
RAPORT = KORZEN / "kontrola" / "odzysk-kwarantanny.tsv"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
BLOKADA = threading.Lock()

# DzUrzWoj-slaskie_2006_83-02370.txt -> województwo, rok, tom, pozycja.
R_NAZWA = re.compile(r"^DzUrzWoj-(?P<woj>[a-z-]+)_(?P<rok>\d{4})_"
                     r"(?:(?P<vol>\d+)-)?(?P<pos>\d+)\.txt$")
# Żywa pagina: „Dziennik Urzędowy", „Województwa …", „Poz. 2370", numer strony.
R_PAGINA = re.compile(r"^\s*(dziennik\s+urz|wojew[oó]dztwa\b|poz\.|nr\s+\d+|[–—-]?\s*\d+\s*[–—-]?)",
                      re.I)
# Kod publikatora w API bierze się z nazwy województwa; ustala go sam serwis,
# więc czytamy go z wykazu, a nie zgadujemy.
KODY: dict[str, str] = {}


def log(*a):
    with BLOKADA:
        print(time.strftime("%F %T"), *a, flush=True)


def pobierz(url: str, proby: int = 3) -> bytes:
    for i in range(proby):
        try:
            zad = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(zad, timeout=120, context=CTX) as r:
                return r.read()
        except Exception as e:
            if getattr(e, "code", None) in (404, 406, 410):
                return b""
            if i == proby - 1:
                return b""
            time.sleep(4 * (i + 1))
    return b""


def kod_publikatora(woj: str) -> str:
    with BLOKADA:
        if woj in KODY:
            return KODY[woj]
    import json
    dane = pobierz(f"https://{DOMENY[woj]}/api/eli/acts")
    kodp = ""
    if dane:
        try:
            wyd = json.loads(dane)
            kodp = wyd[0].get("code") or wyd[0].get("Code") or ""
        except Exception:
            kodp = ""
    with BLOKADA:
        KODY[woj] = kodp
    return kodp


def na_tekst(dane: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(dane)
        tmp = f.name
    try:
        w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", tmp, "-"],
                           capture_output=True, timeout=300)
        return w.stdout.decode("utf-8", "replace")
    except Exception:
        return ""
    finally:
        os.unlink(tmp)


def sama_pagina(tekst: str) -> bool:
    """Czy z PDF-u wyszły wyłącznie żywe paginy — czyli treść jest obrazem."""
    wiersze = [w.strip() for w in tekst.splitlines() if w.strip()]
    if not wiersze:
        return True
    tresciwe = [w for w in wiersze if not R_PAGINA.match(w) and len(w) > 12]
    return len(tresciwe) < 3


def przerob(wpis: tuple[Path, str]) -> dict:
    sciezka, _powod = wpis
    m = R_NAZWA.match(sciezka.name)
    if not m:
        return {"plik": sciezka, "stan": "nazwa-nierozpoznana"}
    woj, rok = m["woj"], int(m["rok"])
    vol, pos = int(m["vol"] or 0), int(m["pos"])
    if woj not in DOMENY:
        return {"plik": sciezka, "stan": "dziennik-nieznany"}
    baza = f"https://{DOMENY[woj]}/"
    kodp = kod_publikatora(woj)

    dane = b""
    if kodp:
        dane = pobierz(f"{baza}api/eli/acts/{kodp}/{rok}/{pos}/text.pdf")
    if not dane.startswith(b"%PDF"):
        dane = pobierz(f"{baza}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
    if not dane.startswith(b"%PDF"):
        return {"plik": sciezka, "stan": "pdf-niedostepny"}

    tekst = na_tekst(dane)
    if sama_pagina(tekst):
        return {"plik": sciezka, "stan": "tresc-jest-obrazem-do-ocr", "znakow": len(tekst.strip())}

    naprawione = False
    if kod.dotkniety(tekst):
        po = kod.napraw(tekst)
        if kod.naprawa_bezpieczna(tekst, po):
            tekst, naprawione = po, True

    stare = sciezka.read_text(encoding="utf-8", errors="replace") if sciezka.exists() else ""
    if len(tekst.strip()) <= len(stare.strip()):
        return {"plik": sciezka, "stan": "nowa-tresc-nie-dluzsza", "znakow": len(tekst.strip())}
    return {"plik": sciezka, "stan": "odzyskany", "tekst": tekst,
            "znakow": len(tekst.strip()), "kodowanie": naprawione}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sucho", action="store_true")
    ap.add_argument("--watki", type=int, default=12)
    a = ap.parse_args()

    wpisy, zagubione = [], 0
    for linia in KWARANTANNA.read_text(encoding="utf-8").splitlines()[1:]:
        czesci = linia.split("\t")
        if len(czesci) < 2 or czesci[1] != POWOD:
            continue
        # Kwarantanna zapisuje jedne wiersze scieżką pełną, inne względem składu.
        # Bez rozwiązania względnej plik „nie istnieje", porównanie z dotychczasową
        # treścią wypada puste i każdy akt wygląda na odzyskany — a zapis trafiłby
        # obok składu, do katalogu roboczego.
        sc = Path(czesci[0])
        wpisy.append(((sc if sc.is_absolute() else SKLAD / sc), czesci[1]))
    zagubione = sum(1 for sc, _ in wpisy if not sc.exists())
    log(f"kwarantanna: {len(wpisy)} aktów z powodem „{POWOD}\", "
        f"bez pliku w składzie: {zagubione}")
    if not wpisy:
        return 0

    COFNIECIE.mkdir(parents=True, exist_ok=True)
    liczniki: dict[str, int] = {}
    naprawy_kodowania = 0
    with ThreadPoolExecutor(a.watki) as pula, RAPORT.open("w", encoding="utf-8") as raport:
        raport.write("plik\tstan\tznakow\tkodowanie_naprawione\n")
        for i, w in enumerate(pula.map(przerob, wpisy), 1):
            stan = w["stan"]
            liczniki[stan] = liczniki.get(stan, 0) + 1
            if stan == "odzyskany" and not a.sucho:
                cel = w["plik"]
                if cel.exists():
                    shutil.copy2(cel, COFNIECIE / cel.name)
                cel.write_text(w["tekst"], encoding="utf-8")
            if w.get("kodowanie"):
                naprawy_kodowania += 1
            raport.write(f"{w['plik']}\t{stan}\t{w.get('znakow', '')}\t"
                         f"{int(bool(w.get('kodowanie')))}\n")
            if i % 25 == 0:
                log(f"  {i}/{len(wpisy)} · {liczniki}")

    log(f"koniec · {liczniki} · naprawa kodowania w {naprawy_kodowania} aktach")
    log(f"raport: {RAPORT} · cofnięcie: {COFNIECIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
