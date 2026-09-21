#!/usr/bin/env python3
"""Przeglad kompletnosci prawa miejscowego co do rocznika.

Pobieranie schodzi rocznikami wstecz nierowno i zostawia dziury w srodku zakresu,
ktorych nie widac po najstarszym roczniku w skladzie ani po roznicy sum. Ten przeglad
zestawia dla kazdego wojewodztwa i kazdego rocznika liczbe plikow w skladzie
z liczba pozycji deklarowana przez serwis wydawcy.

Deklaracje bierze jednym zadaniem na rocznik (api/positions?year=<rok>&isList=true),
nie dwunastoma miesiecznymi. Liczby pozycji nie parsuje z calego JSON-a, tylko liczy
wystapienia pola wystepujacego doklalnie raz w pozycji - odpowiedz roczna siega
kilku megabajtow.

Bieg niczego nie pobiera i niczego nie zmienia; wypisuje wykaz brakow.
"""
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla_biblioteka/akty/dzienniki-urzedowe-wojewodztw"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
ZNACZNIK = b'"IsTechnicalPosition":'
LATA = range(int(os.environ.get("OD", "1999")), int(os.environ.get("DO", "2027")))

DOMENY = {
    "dolnoslaskie": "edzienniki.duw.pl", "kujawsko-pomorskie": "edzienniki.bydgoszcz.uw.gov.pl",
    "lubelskie": "edziennik.lublin.uw.gov.pl", "lubuskie": "dzienniki.luw.pl",
    "lodzkie": "dziennik.lodzkie.eu", "malopolskie": "edziennik.malopolska.uw.gov.pl",
    "mazowieckie": "edziennik.mazowieckie.pl", "opolskie": "duwo.opole.uw.gov.pl",
    "podkarpackie": "edziennik.rzeszow.uw.gov.pl", "podlaskie": "edziennik.bialystok.uw.gov.pl",
    "pomorskie": "edziennik.gdansk.uw.gov.pl", "slaskie": "dzienniki.slask.eu",
    "swietokrzyskie": "edziennik.kielce.uw.gov.pl",
    "warminsko-mazurskie": "edzienniki.olsztyn.uw.gov.pl",
    "wielkopolskie": "edziennik.poznan.uw.gov.pl",
    "zachodniopomorskie": "e-dziennik.szczecin.uw.gov.pl",
}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
BLOKADA = threading.Lock()
WYNIK = []


def log(*a):
    with BLOKADA:
        print(time.strftime("%T"), *a, flush=True)


def w_skladzie(woj, rok):
    kat = f"{SKLAD}/{woj}/{rok}"
    if not os.path.isdir(kat):
        return None            # katalogu nie ma wcale - rocznik nietkniety
    return sum(1 for n in os.listdir(kat) if n.endswith(".txt"))


def deklaracja(domena, rok, proby=4):
    """Liczba pozycji rocznika wedle serwisu wydawcy; None gdy nie udalo sie ustalic."""
    url = f"https://{domena}/api/positions?year={rok}&isList=true"
    for i in range(proby):
        try:
            zad = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(zad, timeout=300, context=CTX) as o:
                ile = 0
                ogon = b""
                while True:
                    kawalek = o.read(1 << 20)
                    if not kawalek:
                        break
                    dane = ogon + kawalek
                    ile += dane.count(ZNACZNIK)
                    ogon = dane[-len(ZNACZNIK):]
                return ile
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 0
            if i == proby - 1:
                return None
        except Exception:
            if i == proby - 1:
                return None
        time.sleep(3 * (i + 1))
    return None


# Dwa watki na wydawce - tyle samo, ile bierze pobieranie w pozyskiwanie/akty-lokalne.
BRAMKI = {w: threading.Semaphore(2) for w in DOMENY}


def para(zadanie):
    woj, rok = zadanie
    with BRAMKI[woj]:
        dekl = deklaracja(DOMENY[woj], rok)
    ma = w_skladzie(woj, rok)
    with BLOKADA:
        WYNIK.append((woj, rok, dekl, ma))
        ile = len(WYNIK)
    if ile % 50 == 0:
        log("sprawdzonych rocznikow:", ile)


def main():
    zadania = [(w, r) for w in DOMENY for r in LATA]
    with ThreadPoolExecutor(max_workers=2 * len(DOMENY)) as pula:
        list(pula.map(para, zadania))
    WYNIK.sort()
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write("wojewodztwo\trok\tdeklarowane\tw_skladzie\tbrakuje\tstan\n")
        for woj, rok, dekl, ma in WYNIK:
            if dekl is None:
                stan, brak = "nieustalone", ""
            elif dekl == 0:
                stan, brak = "rocznik pusty u wydawcy", 0
            else:
                mm = ma or 0
                brak = max(0, dekl - mm)
                if mm == 0:
                    stan = "brak calego rocznika"
                elif brak == 0:
                    stan = "komplet"
                else:
                    stan = "niepelny"
            f.write(f"{woj}\t{rok}\t{'' if dekl is None else dekl}\t"
                    f"{'' if ma is None else ma}\t{brak}\t{stan}\n")
    print("zapisano", sys.argv[1], "wierszy:", len(WYNIK))


if __name__ == "__main__":
    main()
