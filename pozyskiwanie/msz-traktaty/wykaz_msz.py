#!/usr/bin/env python3
"""Pobiera wykaz umow miedzynarodowych z Internetowej Bazy Traktatowej MSZ.

Baza MSZ jest jedynym urzedowym wykazem umow, ktorych strona jest Rzeczpospolita
Polska, wraz ze stanem zwiazania (data wejscia w zycie) i odesłaniem do miejsca
ogloszenia w Dzienniku Ustaw. Sluzy tu za liste kontrolna: sprawdzamy, czy kazda
umowa z wykazu MSZ ma odpowiednik w akty.akt.

Pobierane sa wylacznie metryki (tytul, daty, adres publikacyjny), nie teksty -
warunki ponownego wykorzystania bazy MSZ nie sa ustalone.

Zakladki bazy odpowiadaja podzialowi wydawcy i zostaja zachowane jako 'wykaz'.
"""
import html as _h
import json
import re
import sys
import time
import urllib.parse
import urllib.request

BAZA = "https://traktaty.msz.gov.pl"
UA = "DanacoLEX/2.0 (kontakt: support@danaco-group.pl)"
ZAKLADKI = [f"umowa-{n}" for n in range(1, 8)]
NA_STRONE = 200

RE_ZNALEZIONO = re.compile(r"Znalezionych umów:\s*(\d+)")
# Rekordy bywaja niepelne - brak daty wejscia w zycie albo adresu publikacyjnego
# znaczy, ze umowa nie weszla w zycie albo nie zostala ogloszona. Takiego rekordu
# nie wolno pominac, bo to wlasnie on jest ustaleniem o luce.
RE_REKORD = re.compile(r"Tytuł umowy:\s*\|(.*?)(?=Tytuł umowy:|Znalezionych umów:|\Z)", re.S)
POLA = {"podpisana": "Data podpisania", "wejscie": "Data wejścia w życie",
        "publikacja": "Publikacja umowy"}


def na_plaski(b):
    t = b.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"<[^>]+>", "|", t)
    return re.sub(r"\|{2,}", "|", _h.unescape(t).replace("\xa0", " "))


def strona(zakladka, nr):
    dane = urllib.parse.urlencode({"button": "SZUKAJ", "pagination": nr}).encode()
    zad = urllib.request.Request(f"{BAZA}/{zakladka}", data=dane,
                                 headers={"User-Agent": UA})
    for proba in range(5):
        try:
            with urllib.request.urlopen(zad, timeout=120) as o:
                return na_plaski(o.read())
        except Exception as e:
            if proba == 4:
                raise
            time.sleep(3 * (proba + 1))
            del e


def main():
    wynik = []
    for z in ZAKLADKI:
        pierwsza = strona(z, 1)
        m = RE_ZNALEZIONO.search(pierwsza)
        ile = int(m.group(1)) if m else 0
        stron = (ile + NA_STRONE - 1) // NA_STRONE
        print(f"{z}: umow {ile}, stron {stron}", flush=True)
        for nr in range(1, stron + 1):
            t = pierwsza if nr == 1 else strona(z, nr)
            for r in RE_REKORD.finditer(t):
                tresc = r.group(1)
                d = {"tytul": tresc.split("|", 1)[0].strip(), "wykaz": z}
                for klucz, etykieta in POLA.items():
                    m2 = re.search(re.escape(etykieta) + r":\s*\|([^|]*)\|", tresc)
                    d[klucz] = m2.group(1).strip() if m2 else ""
                wynik.append(d)
            time.sleep(0.5)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        for d in wynik:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print("pozycji zapisanych:", len(wynik))


if __name__ == "__main__":
    main()
