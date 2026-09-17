"""Wspolne funkcje pobierania z dziennikow wojewodzkich (silnik Legislator, API ELI)."""
import json
import os
import ssl
import threading
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# Bez mazowieckiego - tam pracuje osobny bieg. Kujawsko-pomorskie bywa pod 403.
HOSTY = {
    "dolnoslaskie": "edzienniki.duw.pl",
    "kujawsko-pomorskie": "edzienniki.bydgoszcz.uw.gov.pl",
    "lubelskie": "edziennik.lublin.uw.gov.pl",
    "lubuskie": "dzienniki.luw.pl",
    "lodzkie": "dziennik.lodzkie.eu",
    "malopolskie": "edziennik.malopolska.uw.gov.pl",
    "opolskie": "duwo.opole.uw.gov.pl",
    "podkarpackie": "edziennik.rzeszow.uw.gov.pl",
    "podlaskie": "edziennik.bialystok.uw.gov.pl",
    "pomorskie": "edziennik.gdansk.uw.gov.pl",
    "slaskie": "dzienniki.slask.eu",
    "swietokrzyskie": "edziennik.kielce.uw.gov.pl",
    "warminsko-mazurskie": "edzienniki.olsztyn.uw.gov.pl",
    "wielkopolskie": "edziennik.poznan.uw.gov.pl",
    "zachodniopomorskie": "e-dziennik.szczecin.uw.gov.pl",
}


def norm(o):
    """Czesc wydawcow oddaje klucze od wielkiej litery. Sprowadzamy je do jednej postaci."""
    if isinstance(o, dict):
        return {(k[:1].lower() + k[1:]): norm(v) for k, v in o.items()}
    if isinstance(o, list):
        return [norm(x) for x in o]
    return o


def log(*a):
    print(time.strftime("%F %T"), *a, flush=True)


def pobierz(url, dane=None, proby=5, limit=180):
    """Zadanie HTTP z ponowieniem. Dlawienie wydawcy wydluza odstep, nie konczy biegu."""
    naglowki = {"User-Agent": UA}
    if dane is not None:
        naglowki["Content-Type"] = "application/json"
        dane = json.dumps(dane, ensure_ascii=False).encode()
    ostatni = None
    for i in range(proby):
        try:
            zad = urllib.request.Request(url, data=dane, headers=naglowki)
            with urllib.request.urlopen(zad, timeout=limit, context=CTX) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise
            ostatni = e
        except Exception as e:  # noqa: BLE001 - kazdy blad sieci ma byc ponowiony
            ostatni = e
        time.sleep(min(120, 8 * 2**i))
    raise ostatni


def zapisz(sciezka, dane):
    """Zapis atomowy: plik tymczasowy obok celu, potem przemianowanie.
    Nazwa tymczasowa niesie numer procesu i watku - nad jednym katalogiem bywa
    kilka biegow naraz i wspolna nazwa .part konczy sie wyscigiem."""
    if os.path.exists(sciezka):
        return False
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tymczasowy = f"{sciezka}.{os.getpid()}.{threading.get_ident()}.part"
    with open(tymczasowy, "wb") as f:
        f.write(dane)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tymczasowy, sciezka)
    return True
