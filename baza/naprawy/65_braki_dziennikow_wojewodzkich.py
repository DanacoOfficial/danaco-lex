#!/usr/bin/env python3
"""Braki składu dzienników wojewódzkich: deklaracja wydawcy wobec składu i dociągnięcie brakujących pozycji.

Polecenie Operatora z 19.09.2026: „jeśli czegoś brakuje, to trzeba to dociągnąć jak najszybciej".
Kanał i praktyka: `dokumentacja/ZRODLA-KANALY.md` rozdz. 2, `ZRODLA-POBIERANIE-PRAKTYKA.md`.

  --wykaz    deklaracje wydawcy (`api/eli/acts/{KOD}/{rok}`) wobec składu; wynik do pliku TSV
  --pobierz  brakujące pozycje: `text.pdf` (zapasowo `GetActPdf.ashx`) → `pdftotext -layout` → skład
  --ocr      pozycje, które przy --pobierz okazały się skanem: `pdftoppm -r 200 -gray` → `tesseract -l pol`

Pozycje porównywane są po (rok, pozycja) — numer zeszytu nie decyduje o obecności. Plik składu nigdy
nie jest nadpisywany. PDF bez warstwy tekstowej nie zostawia pustego pliku — idzie do wykazu do OCR.
Mazowieckie (Akamai) i kujawsko-pomorskie (odpowiada tylko z danaco-system) wymagają osobnej drogi.
"""
from __future__ import annotations

import argparse
import importlib.util
import http.client
import json
import re
import ssl
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzWoj"
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
DOMENY = {
    "dolnoslaskie": "edzienniki.duw.pl", "lubelskie": "edziennik.lublin.uw.gov.pl",
    "lubuskie": "dzienniki.luw.pl", "lodzkie": "dziennik.lodzkie.eu",
    "malopolskie": "edziennik.malopolska.uw.gov.pl", "opolskie": "duwo.opole.uw.gov.pl",
    "podkarpackie": "edziennik.rzeszow.uw.gov.pl", "podlaskie": "edziennik.bialystok.uw.gov.pl",
    "pomorskie": "edziennik.gdansk.uw.gov.pl", "slaskie": "dzienniki.slask.eu",
    "swietokrzyskie": "edziennik.kielce.uw.gov.pl", "warminsko-mazurskie": "edzienniki.olsztyn.uw.gov.pl",
    "wielkopolskie": "edziennik.poznan.uw.gov.pl", "zachodniopomorskie": "e-dziennik.szczecin.uw.gov.pl",
}
CZAS = {"edziennik.poznan.uw.gov.pl": 300}
# Serwis odpowiada wyłącznie spod adresu danego serwera — zapytanie idzie przez SSH, PDF wraca strumieniem.
DOMENY["kujawsko-pomorskie"] = "edzienniki.bydgoszcz.uw.gov.pl"
PRZEZ_SSH = {"edzienniki.bydgoszcz.uw.gov.pl": "danaco-system"}
RX_POZ = re.compile(r"_(\d{4})_(?:\d+-)?(\d+)\.txt$")
MIN_ZNAKOW = 200
BLEDY = (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, subprocess.TimeoutExpired)


def male_klucze(o):
    if isinstance(o, dict):
        return {k[:1].lower() + k[1:]: male_klucze(v) for k, v in o.items()}
    if isinstance(o, list):
        return [male_klucze(x) for x in o]
    return o


def przez_ssh(host: str, url: str, czas: int) -> bytes:
    wynik = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", host,
                            f"curl -sk --http1.1 -i -m {czas} -A '{UA}' '{url}'"],
                           capture_output=True, timeout=czas + 60, check=False)
    naglowki, _, tresc = wynik.stdout.partition(b"\r\n\r\n")
    status = naglowki.split(b" ", 2)[1:2]
    kod = int(status[0]) if status and status[0].isdigit() else 0
    if kod != 200:
        raise urllib.error.HTTPError(url, kod or 599, "przez-ssh", None, None)
    return tresc


def pobierz_url(url: str, czas: int = 90, proby: int = 3) -> bytes:
    host = PRZEZ_SSH.get(url.split("/")[2])
    for proba in range(proby):
        try:
            if host:
                return przez_ssh(host, url, czas)
            zad = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(zad, timeout=czas, context=CTX).read()
        except urllib.error.HTTPError as blad:
            if blad.code == 404 or proba == proby - 1:
                raise
        except BLEDY:
            if proba == proby - 1:
                raise
    raise RuntimeError("nieosiągalne")


def w_skladzie(woj: str, rok: int) -> set[int]:
    katalog = SKLAD / woj / str(rok)
    if not katalog.is_dir():
        return set()
    return {int(m.group(2)) for n in katalog.iterdir() if (m := RX_POZ.search(n.name))}


def deklaracje(woj: str) -> list[dict]:
    dom = DOMENY[woj]
    wydawca = male_klucze(json.loads(pobierz_url(f"https://{dom}/api/eli/acts", 60)))
    kod, lata = wydawca[0]["code"], sorted(wydawca[0]["years"])

    def rocznik(rok: int) -> list[dict]:
        j = male_klucze(json.loads(pobierz_url(f"https://{dom}/api/eli/acts/{kod}/{rok}", CZAS.get(dom, 120))))
        mam = w_skladzie(woj, rok)
        return [{"woj": woj, "dom": dom, "rok": rok, "zeszyt": i.get("volume") or 0, "poz": i["pos"],
                 "eli": i.get("eli") or f"{kod}/{rok}/{i['pos']}", "tytul": (i.get("title") or "")[:200]}
                for i in j["items"] if i.get("pos") and i["pos"] not in mam]

    with ThreadPoolExecutor(6) as ex:
        return [p for czesc in ex.map(rocznik, lata) for p in czesc]


def nazwa(p: dict) -> str:
    klucz = f"{p['zeszyt']}-{p['poz']}" if p["zeszyt"] else str(p["poz"])
    return f"DzUrzWoj-{p['woj']}_{p['rok']}_{klucz}.txt"


def pdf_na_tekst(pdf: bytes, bufor: Path) -> str:
    with tempfile.NamedTemporaryFile(suffix=".pdf", dir=bufor) as plik:
        plik.write(pdf)
        plik.flush()
        wynik = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", plik.name, "-"],
                               capture_output=True, timeout=300, check=False)
    return wynik.stdout.decode("utf-8", errors="replace")


PARAGRAF = [re.compile(r"(?m)^[ \t]*\$[ \t]*(?=[0-9IlXV])"), re.compile(r"(?<!\d)(?<!\d )\$[ \t]*(?=\d)")]


def ocr(pdf: bytes, bufor: Path) -> str:
    with tempfile.TemporaryDirectory(dir=bufor) as katalog:
        wejscie = Path(katalog) / "a.pdf"
        wejscie.write_bytes(pdf)
        subprocess.run(["pdftoppm", "-r", "200", "-gray", "-png", str(wejscie), str(Path(katalog) / "s")],
                       capture_output=True, timeout=900, check=False)
        strony = []
        for obraz in sorted(Path(katalog).glob("s-*.png")):
            wynik = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                                   capture_output=True, timeout=600, check=False)
            strony.append(wynik.stdout.decode("utf-8", errors="replace"))
    tekst = "\n\f".join(strony)
    for wzor in PARAGRAF:
        tekst = wzor.sub("§ ", tekst)
    return tekst


def dociagnij(p: dict, bufor: Path, z_ocr: bool = False) -> tuple[str, dict]:
    cel = SKLAD / p["woj"] / str(p["rok"]) / nazwa(p)
    if cel.exists() or p["poz"] in w_skladzie(p["woj"], p["rok"]):
        return "już-jest", p
    czas = CZAS.get(p["dom"], 120)
    drogi = [f"https://{p['dom']}/api/eli/acts/{p['eli']}/text.pdf",
             f"https://{p['dom']}/GetActPdf.ashx?year={p['rok']}&book={p['zeszyt']}&position={p['poz']}"]
    if p["dom"] in PRZEZ_SSH:
        drogi.reverse()
    pdf, ostatni_blad = None, ""
    for url in drogi:
        try:
            pdf = pobierz_url(url, czas)
            if pdf[:4] == b"%PDF":
                break
            # Poznań oddaje PDF z uciętym nagłówkiem, reszta pliku cała — poppler odbudowuje odsyłacze.
            if pdf.rstrip().endswith(b"%%EOF"):
                pdf = b"%PDF-1.4\n" + pdf
                break
            pdf, ostatni_blad = None, "nie-pdf"
        except urllib.error.HTTPError as blad:
            ostatni_blad = f"http-{blad.code}"
        except BLEDY as blad:
            ostatni_blad = type(blad).__name__
    if pdf is None:
        return ("nieoddawana-404" if ostatni_blad == "http-404" else f"blad:{ostatni_blad}"), p
    tekst = ocr(pdf, bufor) if z_ocr else pdf_na_tekst(pdf, bufor)
    if len(tekst.strip()) < MIN_ZNAKOW:
        return ("ocr-bez-tekstu" if z_ocr else "skan-bez-warstwy-tekstowej"), p
    if not re.search(rf"P\s*o\s*z\s*\.?\s*{p['poz']}\b", tekst[:3000]) and not z_ocr:
        return "bez-numeru-pozycji-w-tekscie", p
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst, encoding="utf-8")
    p["plik"] = str(cel.relative_to(KORZEN))
    p["narzedzie"] = "tesseract-pol-200dpi" if z_ocr else "pdftotext"
    return "dociagnieta", p


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykaz", type=Path, required=True, help="plik TSV braków (zapis przy --policz, odczyt przy --pobierz)")
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--policz", action="store_true")
    g.add_argument("--pobierz", action="store_true")
    g.add_argument("--ocr", action="store_true")
    a.add_argument("--woj", nargs="*", default=list(DOMENY))
    a.add_argument("--watki", type=int, default=12, help="wątków na serwis wydawcy")
    a.add_argument("--wynik", type=Path, help="plik TSV z wynikiem każdej pozycji")
    w = a.parse_args()

    if w.policz:
        braki, bledy = [], []
        with ThreadPoolExecutor(len(w.woj)) as ex:
            for woj, wynik in zip(w.woj, ex.map(lambda x: _bezpiecznie(deklaracje, x), w.woj)):
                if isinstance(wynik, Exception):
                    bledy.append(f"{woj}: {type(wynik).__name__} {wynik}")
                else:
                    braki += wynik
        with w.wykaz.open("w", encoding="utf-8") as f:
            for p in braki:
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
        licz = Counter((p["woj"], "przed 2012" if p["rok"] < 2012 else "od 2012") for p in braki)
        for (woj, okres), n in sorted(licz.items()):
            print(f"{woj:20s} {okres:11s} brak {n:>6}")
        print(f"RAZEM brakujących pozycji: {len(braki)}")
        for b in bledy:
            print("BŁĄD WYKAZU:", b)
        return 0

    braki = [json.loads(x) for x in w.wykaz.read_text(encoding="utf-8").splitlines() if x.strip()]
    braki = [p for p in braki if p["woj"] in w.woj]
    if w.ocr:
        skany = set()
        for linia in w.wykaz.with_suffix(".wynik.tsv").read_text(encoding="utf-8").splitlines():
            pola = linia.split("\t")
            if pola[0] == "skan-bez-warstwy-tekstowej":
                skany.add((pola[1], int(pola[2]), int(pola[4])))
        braki = [p for p in braki if (p["woj"], p["rok"], p["poz"]) in skany]
    bufor = Path(tempfile.mkdtemp(prefix="pdf-", dir=w.wykaz.parent))
    wyniki: Counter = Counter()
    zamek = threading.Lock()
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    domyslny = w.wykaz.with_suffix(".ocr.tsv" if w.ocr else ".wynik.tsv")
    wynik_plik = (w.wynik or domyslny).open("a", encoding="utf-8")

    def zapisz(stan: str, p: dict) -> None:
        with zamek:
            wyniki[stan.split(":")[0]] += 1
            wynik_plik.write(f"{stan}\t{p['woj']}\t{p['rok']}\t{p['zeszyt']}\t{p['poz']}\t{p.get('plik', '')}\n")
            if stan == "dociagnieta":
                with POCHODZENIE.open("a", encoding="utf-8") as poch:
                    poch.write(f"{Path(p['plik']).name}\tDzUrzWoj\t{p['plik']}\thttps://{p['dom']}/api/eli/acts/{p['eli']}"
                               f"\t65_braki_dziennikow_wojewodzkich\t{teraz}\t{p['narzedzie']}\tdociągnięcie braku 19.09\n")
            suma = sum(wyniki.values())
            if suma % 500 == 0:
                print(f"  … {suma}/{len(braki)} {dict(wyniki)}", flush=True)

    def serwis(woj: str) -> None:
        moje = [p for p in braki if p["woj"] == woj]
        with ThreadPoolExecutor(w.watki) as ex:
            for stan, p in ex.map(lambda x: _bezpiecznie2(dociagnij, x, bufor, w.ocr), moje):
                zapisz(stan, p)

    with ThreadPoolExecutor(len(w.woj)) as ex:
        list(ex.map(serwis, w.woj))
    wynik_plik.close()
    print("WYNIK:", dict(wyniki))
    return 0


def _bezpiecznie(f, x):
    try:
        return f(x)
    except BLEDY as blad:
        return blad


def _bezpiecznie2(f, p, bufor, z_ocr=False):
    try:
        return f(p, bufor, z_ocr)
    except BLEDY as blad:
        return f"blad:{type(blad).__name__}", p


if __name__ == "__main__":
    raise SystemExit(main())
