#!/usr/bin/env python3
"""Wykaz brakow prawa miejscowego: rocznik po roczniku, deklaracja serwisu wobec skladu.

Postac wiersza: wojewodztwo, rok, deklarowane, w skladzie, brak.
Bez tego wykazu bieg schodzi rocznikami na slepo i zostawia dziury w srodku zakresu.
"""
import json, ssl, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "DzUrzWoj"
WYKAZ = KORZEN / "dzienniki" / "prawo-miejscowe-braki.tsv"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
DOMENY = {
    "dolnoslaskie": "edzienniki.duw.pl", "lubelskie": "edziennik.lublin.uw.gov.pl",
    "lubuskie": "dzienniki.luw.pl", "lodzkie": "dziennik.lodzkie.eu",
    "malopolskie": "edziennik.malopolska.uw.gov.pl", "opolskie": "duwo.opole.uw.gov.pl",
    "podkarpackie": "edziennik.rzeszow.uw.gov.pl", "podlaskie": "edziennik.bialystok.uw.gov.pl",
    "pomorskie": "edziennik.gdansk.uw.gov.pl", "slaskie": "dzienniki.slask.eu",
    "swietokrzyskie": "edziennik.kielce.uw.gov.pl", "warminsko-mazurskie": "edzienniki.olsztyn.uw.gov.pl",
    "wielkopolskie": "edziennik.poznan.uw.gov.pl", "zachodniopomorskie": "e-dziennik.szczecin.uw.gov.pl",
}


def norm(o):
    if isinstance(o, dict): return {(k[:1].lower() + k[1:]): norm(v) for k, v in o.items()}
    if isinstance(o, list): return [norm(x) for x in o]
    return o


# Poznan odpowiada wielokrotnie wolniej niz reszta - krotki limit czasu daje falszywe "brak danych".
CZAS_DOMENY = {"edziennik.poznan.uw.gov.pl": 300}


def get(url, czas=90, proby=3):
    for i in range(proby):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": UA}), timeout=czas, context=CTX).read()
        except Exception:
            if i == proby - 1:
                raise


def wojewodztwo(woj):
    dom = DOMENY[woj]
    try:
        wyd = norm(json.loads(get(f"https://{dom}/api/eli/acts", 40)))
        kod, lata = wyd[0]["code"], sorted(wyd[0]["years"])
    except Exception as blad:
        return [(woj, 0, 0, 0, 0, f"blad-wykazu:{type(blad).__name__}")]

    def rok(r):
        try:
            j = norm(json.loads(get(f"https://{dom}/api/eli/acts/{kod}/{r}", CZAS_DOMENY.get(dom, 90))))
            dekl = j.get("totalCount") or len(j["items"])
        except Exception as blad:
            return (woj, r, 0, 0, 0, f"blad-rocznika:{type(blad).__name__}")
        kat = SKLAD / woj / str(r)
        mam = sum(1 for _ in kat.glob("*.txt")) if kat.is_dir() else 0
        return (woj, r, dekl, mam, max(0, dekl - mam), "")

    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(rok, lata))


def main() -> int:
    wiersze = []
    with ThreadPoolExecutor(7) as ex:
        for czesc in ex.map(wojewodztwo, DOMENY):
            wiersze += czesc
    wiersze.sort(key=lambda w: (-w[4], w[0], w[1]))
    with WYKAZ.open("w", encoding="utf-8") as f:
        f.write("wojewodztwo\trok\tdeklarowane\tw_skladzie\tbrak\tuwaga\n")
        for w in wiersze:
            f.write("\t".join(str(x) for x in w) + "\n")
    brak = sum(w[4] for w in wiersze)
    print(f"wykaz: {WYKAZ}")
    print(f"rocznikow z brakiem: {sum(1 for w in wiersze if w[4] > 0)}, brakuje lacznie: {brak}")
    for w in wiersze[:12]:
        if w[4]: print(f"  {w[0]:22} {w[1]} brak {w[4]:6d} z {w[2]:6d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
