#!/usr/bin/env python3
"""Polski tytuł dla artykułów obcojęzycznych w `pismiennictwo/otwarte` — treść zostaje w oryginale.

Decyzja Operatora z 24.09.2026: artykułów piśmiennictwa otwartego się nie tłumaczy; każdy
dostaje na początku pliku tytuł oryginalny i jego przekład na polski:

    Tytuł: <tytuł w języku oryginału>
    Tytuł po polsku: <przekład tytułu> (przekład maszynowy)

    <treść bez zmian>

Tytuł wskazuje model z początku tekstu (nagłówek czasopisma, autorzy i DOI stoją często
przed tytułem) i od razu go tłumaczy. Plik sprzed zmiany schodzi do katalogu zdjętych.

    python-lex baza/tlumaczenie/tytuly_pismiennictwa.py [--wykonaj] [--watki 600]
"""
from __future__ import annotations

import argparse
import fcntl
import http.client
import json
import os
import re
import shutil
import sys
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from itertools import cycle
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp

ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-tytuly-pismiennictwa")
WYNIK = pody.KATALOG / "TYTULY-PISMIENNICTWA.jsonl"
PROMPT = """The text below is the beginning of a scholarly article extracted from a PDF. A journal header,
author names, affiliations, ORCID or DOI may stand before the title. Find the title of the article.
Answer with exactly two lines and nothing else:
TITLE: <the title exactly as it appears in the text, on one line>
TYTUŁ: <the title translated into Polish>"""
W_CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")


def zapytaj(pod: dict, tekst: str) -> str:
    u = urllib.parse.urlparse(pody.adres(pod["id"]))
    pol = http.client.HTTPSConnection(u.netloc, timeout=120)
    try:
        cialo = {"model": pody.NAZWA_MODELU, "temperature": 0.0, "max_tokens": 300,
                 "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": tekst}]}
        pol.request("POST", "/v1/chat/completions", body=json.dumps(cialo).encode(),
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {pod['klucz']}",
                             "User-Agent": pody.PODPIS})
        odp = pol.getresponse()
        dane = odp.read()
        if odp.status != 200:
            raise RuntimeError(f"HTTP {odp.status}")
        return json.loads(dane)["choices"][0]["message"]["content"]
    finally:
        pol.close()


def rozbierz(odp: str) -> tuple[str, str] | None:
    en = re.search(r"^\s*TITLE:\s*(.+)$", odp, re.MULTILINE)
    pl = re.search(r"^\s*TYTU[ŁL]:\s*(.+)$", odp, re.MULTILINE)
    if not pl:
        return None
    if en:
        en_t = en.group(1)
    else:
        # Model podaje czasem tytuł oryginalny bez etykiety — w pierwszym wierszu przed „TYTUŁ:”.
        wiersze = [w.strip() for w in odp[:pl.start()].splitlines() if w.strip()]
        if not wiersze:
            return None
        en_t = wiersze[0]
    en_t, pl_t = en_t.strip().strip('"„”'), pl.group(1).strip().strip('"„”')
    if not (3 <= len(en_t) <= 400 and 3 <= len(pl_t) <= 450) or W_CJK.search(pl_t):
        return None
    return en_t, pl_t


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--watki", type=int, default=600)
    a.add_argument("--pody", default="61-75,91")
    a.add_argument("--od-konca", action="store_true", help="lista od końca (drugi bieg obok pierwszego)")
    arg = a.parse_args()
    stan = pody.wczytaj_stan()
    pody_lista = [stan[str(n)] for n in pody.zakres(arg.pody) if str(n) in stan and not stan[str(n)].get("zamkniety")]
    ids = [w.split("\t")[0] for w in (pody.KATALOG / "paczki" / "SPIS.tsv").read_text(encoding="utf-8").splitlines()[1:]
           if w.startswith("pismiennictwo/otwarte/")]
    gotowe = {}
    if WYNIK.exists():
        for w in WYNIK.read_text(encoding="utf-8").splitlines():
            d = json.loads(w)
            gotowe[d["id"]] = d
    do_zrobienia = [i for i in ids if i not in gotowe and (pp.BIBLIOTEKA / i).is_file()]
    if arg.od_konca:
        do_zrobienia.reverse()
    print(f"artykułów {len(ids)}, z tytułem {len(gotowe)}, do zrobienia {len(do_zrobienia)}, podów {len(pody_lista)}",
          flush=True)
    zamek = threading.Lock()
    kolejka = cycle(pody_lista)
    licz = {"ok": 0, "zle": 0}

    def zadanie(dok_id: str) -> None:
        tekst = (pp.BIBLIOTEKA / dok_id).read_text(encoding="utf-8", errors="replace")[:2500]
        for _ in range(3):
            with zamek:
                pod = next(kolejka)
            try:
                wynik = rozbierz(zapytaj(pod, tekst))
            except (OSError, http.client.HTTPException, RuntimeError, ValueError, KeyError):
                continue
            if wynik:
                with zamek:
                    with open(WYNIK, "a", encoding="utf-8") as f:
                        f.write(json.dumps({"id": dok_id, "tytul": wynik[0], "tytul_pl": wynik[1]},
                                           ensure_ascii=False) + "\n")
                    licz["ok"] += 1
                    if licz["ok"] % 500 == 0:
                        print(f"tytułów {licz['ok']}", flush=True)
                return
        with zamek:
            licz["zle"] += 1

    if pody_lista:
        with ThreadPoolExecutor(arg.watki) as pula:
            list(pula.map(zadanie, do_zrobienia))
    print(f"tytuły: {licz}", flush=True)
    if not arg.wykonaj:
        return 0
    wszystkie = {json.loads(w)["id"]: json.loads(w) for w in WYNIK.read_text(encoding="utf-8").splitlines()}
    ZDJETE.mkdir(parents=True, exist_ok=True)
    zamek = open(pody.KATALOG / ".tytuly.lock", "w")  # noqa: SIM115 — blokada do końca procesu
    fcntl.flock(zamek, fcntl.LOCK_EX)
    wstawione = 0
    with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as manifest:
        for dok_id, d in wszystkie.items():
            sciezka = pp.BIBLIOTEKA / dok_id
            if not sciezka.is_file():
                continue
            tekst = sciezka.read_text(encoding="utf-8", errors="replace")
            if tekst.startswith("Tytuł: "):
                continue
            # Artykuł z tytułem polskim w oryginale — tytuł polski nie jest przekładem.
            dopisek = "" if d["tytul"] == d["tytul_pl"] else " (przekład maszynowy)"
            nowy = f"Tytuł: {d['tytul']}\nTytuł po polsku: {d['tytul_pl']}{dopisek}\n\n{tekst}"
            kopia = ZDJETE / dok_id
            kopia.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sciezka, kopia)
            tymczasowy = ZDJETE / f".{os.getpid()}.tmp"
            tymczasowy.write_text(nowy, encoding="utf-8")
            shutil.copymode(sciezka, tymczasowy)
            os.replace(tymczasowy, sciezka)
            manifest.write(f"zmiana\t{dok_id}\t{kopia}\t{dok_id}\ttytuł oryginalny i polski na początku pliku\n")
            wstawione += 1
    print(f"wstawionych tytułów: {wstawione}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
