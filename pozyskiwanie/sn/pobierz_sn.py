#!/usr/bin/env python3
"""Orzecznictwo Sadu Najwyzszego — od najnowszego miesiaca wstecz.

Baza zastana ma 203 454 orzeczenia SN z lat 1995-2023; brakuje rocznikow
2024-2026, po ktore siega praktyka. Bieg idzie wiec od miesiaca biezacego
wstecz i moze byc przerwany w dowolnej chwili bez utraty najcenniejszego
materialu.

Ustalenia z pomiaru na zywym API:
  - www.sn.pl zwraca 403 bez naglowka User-Agent, a sciezka musi miec /pl/;
  - odpowiedz jest opakowana dwukrotnie: odp["data"][0]["data"];
  - rozmiar_strony ponad 100 zwraca po cichu piec rekordow, nie blad;
  - okno wyszukiwarki tnie sie na 10 000 wynikach, wiec dla lat 2019+
    okno musi byc miesieczne;
  - API nie podaje lacznej liczby wynikow — konczymy na pustej stronie;
  - polaczenie trwale (keep-alive) podwaja tempo wzgledem urllib, ktory
    zestawia TLS do kazdego zadania: 7,5 -> 15 dok/s przy P=8;
  - sufit serwera lezy okolo 20 dok/s i nie objawia sie odmowa: powyzej
    P=16 tempo przestaje rosnac, a serwer zaczyna po cichu oddawac puste
    tresci mimo HTTP 200 i success=true. Przy P=48 w dwoch procesach
    naraz bez tresci zostawalo ponad 80% rekordow, choc te same
    dokumenty pobrane pojedynczo mialy pelny HTML. Dlatego P=16 jest
    ustawieniem domyslnym, a nie ograniczeniem ostroznosciowym.

Wznawialnosc: po kazdym miesiacu plik jest przepisywany w calosci, a przy
ponownym starcie rekord bez tresci trafia do powtorki na rowni z rekordem
w ogole nieobecnym. Bieg mozna przerwac i wznowic bez utraty i bez duplikatow.
"""
import base64
import calendar
import http.client
import json
import os
import ssl
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

HOST = "www.sn.pl"
SCIEZKA = "/pl/wyszukiwarka-orzeczen"
STALE = {"option": "com_ajax", "plugin": "snproxy", "format": "json"}
# Katalog wynikow przestawialny, bo limiter sn.pl liczy zadania na adres:
# ten sam skrypt pracuje na kilku maszynach, kazda na swoim zakresie miesiecy.
CEL = os.environ.get("SN_CEL", "/danaco/projekty/danaco-lex/zrodla/orzeczenia/sn")
UA = ("Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/2.0 "
      "(kontakt: dnaharnowicz@danaco-group.pl)")

ROWNOLEGLE = int(os.environ.get("SN_ROWNOLEGLE", "16"))
ZE_SZCZEGOLAMI = os.environ.get("SN_SZCZEGOLY", "1") == "1"
ROK_OD = int(os.environ.get("SN_ROK_OD", "2024"))
# Odstep po odmowie limitu; serwer milczy dluzej, niz sugeruje HTTP 429.
KARENCJA = float(os.environ.get("SN_KARENCJA", "20"))
# Najmniejszy odstep miedzy zadaniami w calym biegu. Limiter sn.pl jest
# kubelkowy: znosi rowne tempo, a karze serie. Zero wylacza tempowanie.
ODSTEP = float(os.environ.get("SN_ODSTEP", "0"))

_lokalne = threading.local()
_zamek_tempa = threading.Lock()
_ostatnie = [0.0]


def _przepustnica():
    """Rozsuwa zadania w czasie niezaleznie od liczby watkow."""
    if ODSTEP <= 0:
        return
    with _zamek_tempa:
        czekaj = _ostatnie[0] + ODSTEP - time.monotonic()
        if czekaj > 0:
            time.sleep(czekaj)
        _ostatnie[0] = time.monotonic()
_ctx = ssl.create_default_context()
licznik = {"pobrane": 0, "bledy": 0, "zadlawienia": 0}
zamek = threading.Lock()


def _polaczenie():
    """Jedno polaczenie trwale na watek — bez tego kazde zadanie placi za TLS."""
    c = getattr(_lokalne, "polaczenie", None)
    if c is None:
        c = http.client.HTTPSConnection(HOST, timeout=90, context=_ctx)
        _lokalne.polaczenie = c
    return c


def _zerwij():
    try:
        _lokalne.polaczenie.close()
    except Exception:
        pass
    _lokalne.polaczenie = None


def zapytaj(parametry, prob=6, odstep=None):
    zapytanie = dict(STALE)
    zapytanie.update(parametry)
    adres = SCIEZKA + "?" + urllib.parse.urlencode(zapytanie)
    for i in range(prob):
        try:
            _przepustnica()
            c = _polaczenie()
            c.request("GET", adres, headers={
                "User-Agent": UA,
                "Accept": "application/json",
                "Connection": "keep-alive"})
            odp = c.getresponse()
            tresc_bajty = odp.read()
            if odp.status != 200:
                raise OSError("HTTP %d" % odp.status)
            surowa = json.loads(tresc_bajty)
            rozpakuj(surowa)          # podnosi Zadlawienie, gdy limit
            return surowa
        except Zadlawienie:
            _zerwij()
            with zamek:
                licznik["zadlawienia"] += 1
            if i == prob - 1:
                return None
            # Limit mija dopiero po kilkudziesieciu sekundach ciszy.
            time.sleep(KARENCJA * (i + 1))
        except Exception:
            _zerwij()
            if i == prob - 1:
                return None
            time.sleep(1.0 * (i + 1))
    return None


class Zadlawienie(Exception):
    """Serwer odmowil z powodu limitu, choc odpowiedzial HTTP 200."""


def rozpakuj(odp):
    """Wynik lezy pod odp["data"][0]["data"] — sprawdzone na zywym API.

    Odmowa limitu nie przychodzi jako blad HTTP. Zewnetrzna koperta ma
    HTTP 200 i success=true, a dopiero w srodku siedzi
    {"error": "Brak tokenu", "debug": {"json_status": 429}}. Bez tego
    rozpoznania limit udaje pusty miesiac i cicho gubi caly rocznik.
    """
    if not isinstance(odp, dict):
        return None
    zewnetrzne = odp.get("data")
    if not isinstance(zewnetrzne, list) or not zewnetrzne:
        return None
    pierwszy = zewnetrzne[0]
    if not isinstance(pierwszy, dict):
        return None
    wynik = pierwszy.get("data")
    if isinstance(wynik, dict) and wynik.get("error"):
        status = (wynik.get("debug") or {}).get("json_status")
        if status == 429 or "token" in str(wynik.get("error")).lower():
            raise Zadlawienie(str(wynik.get("error")))
        return None
    return wynik


def wykaz_miesiaca(od, do):
    """Wykaz miesiaca. Pusta odpowiedz nie jest dowodem na pusty miesiac.

    API nie podaje lacznej liczby wynikow, a po dluzszym biegu potrafi na
    zuzytym polaczeniu trwalym oddac HTTP 200 z pustym wykazem. Pusta
    pierwsza strona jest wiec sprawdzana ponownie na swiezym polaczeniu
    i dopiero zgodny wynik uznajemy za faktyczny brak orzeczen.
    """
    pozycje, strona = [], 1
    while True:
        odp = zapytaj({"task": "searchOrzeczenia", "strona": strona,
                       "rozmiar_strony": 100,
                       "data_wydania_od": od, "data_wydania_do": do})
        if odp is None:
            # Proby wyczerpane na limicie. Pusty wynik bylby tu klamstwem.
            raise Zadlawienie("wykaz %s nierozstrzygniety" % od)
        d = rozpakuj(odp)
        if not d and strona == 1:
            for _ in range(2):
                _zerwij()
                time.sleep(3)
                odp = zapytaj({"task": "searchOrzeczenia", "strona": 1,
                               "rozmiar_strony": 100,
                               "data_wydania_od": od, "data_wydania_do": do})
                if odp is None:
                    raise Zadlawienie("wykaz %s nierozstrzygniety" % od)
                d = rozpakuj(odp)
                if d:
                    break
        if not d:
            break
        if not isinstance(d, list):
            break
        pozycje += [x for x in d if isinstance(x, dict) and x.get("id")]
        if len(d) < 100:
            break
        strona += 1
        if strona > 100:          # twarde okno wyszukiwarki: 10 000 wynikow
            break
    return pozycje


def tresc(oid):
    d = rozpakuj(zapytaj({"task": "OrzeczeniePlikHtml", "id": oid}))
    surowy = d.get("raw") if isinstance(d, dict) else None
    if not surowy:
        return None
    try:
        return base64.b64decode(surowy).decode("utf-8", "replace")
    except Exception:
        return None


def jedno(poz):
    oid = poz.get("id")
    if not oid:
        return None
    szczegoly = None
    if ZE_SZCZEGOLAMI:
        szczegoly = rozpakuj(zapytaj({"task": "detailsOrzeczenie", "id": oid}))
    html = tresc(oid)
    with zamek:
        licznik["pobrane"] += 1
        if html is None:
            licznik["bledy"] += 1
    return {"metryka": poz, "szczegoly": szczegoly, "tresc": html}


def wczytaj(plik):
    """Rekordy juz zapisane, po identyfikatorze.

    Rekord bez tresci nie liczy sie jako pobrany: serwer pod obciazeniem
    oddaje puste odpowiedzi, wiec takie pozycje trafiaja do powtorki.
    """
    obecne = {}
    if not os.path.exists(plik):
        return obecne
    with open(plik, encoding="utf-8") as f:
        for wiersz in f:
            wiersz = wiersz.strip()
            if not wiersz:
                continue
            try:
                r = json.loads(wiersz)
                oid = r["metryka"]["id"]
            except Exception:
                continue
            if r.get("tresc") or oid not in obecne:
                obecne[oid] = r
    return obecne


def znacznik(etykieta):
    return os.path.join(CEL, "." + etykieta + ".gotowe")


def domkniety(etykieta, biezace):
    """Czy miesiac wolno pominac bez pobierania wykazu.

    Wykaz kosztuje zadania, a limiter sn.pl liczy zadania, nie dokumenty.
    Przy wznowieniu nie ma po co odpytywac miesiecy juz domknietych. Dwa
    najswiezsze miesiace sa wyjatkiem: moga jeszcze dostac nowe orzeczenia.
    """
    if os.environ.get("SN_ODSWIEZ") == "1":
        return False
    if etykieta >= biezace:
        return False
    return os.path.exists(znacznik(etykieta))


def okna_wstecz():
    dzis = time.gmtime()
    okna = []
    for rok in range(ROK_OD, dzis.tm_year + 1):
        for m in range(1, 13):
            if rok == dzis.tm_year and m > dzis.tm_mon:
                break
            # Gorna granica jest domknieta: podanie 1. dnia nastepnego
            # miesiaca wciaga orzeczenia z tego dnia i dubluje je miedzy
            # plikami. Domykamy wiec na ostatnim dniu miesiaca.
            ostatni = calendar.monthrange(rok, m)[1]
            okna.append(("%04d-%02d-01" % (rok, m),
                         "%04d-%02d-%02d" % (rok, m, ostatni),
                         "%04d-%02d" % (rok, m)))
    okna = list(reversed(okna))
    # Zakres pozwala rozdzielic miesiace miedzy rownolegle biegi bez kolizji plikow.
    dolny = os.environ.get("SN_MIESIAC_OD")
    gorny = os.environ.get("SN_MIESIAC_DO")
    if dolny:
        okna = [o for o in okna if o[2] >= dolny]
    if gorny:
        okna = [o for o in okna if o[2] <= gorny]
    return okna


def main():
    os.makedirs(CEL, exist_ok=True)
    okna = okna_wstecz()
    print("okien miesiecznych (od najnowszego): %d, P=%d, szczegoly=%s, "
          "odstep=%.2fs" % (len(okna), ROWNOLEGLE, ZE_SZCZEGOLAMI, ODSTEP),
          flush=True)
    t0 = time.time()
    razem = 0
    nierozstrzygniete = []
    dzis = time.gmtime()
    # Biezacy i poprzedni miesiac zawsze sprawdzamy na nowo.
    granica_swiezosci = "%04d-%02d" % ((dzis.tm_year, dzis.tm_mon - 1)
                                       if dzis.tm_mon > 1
                                       else (dzis.tm_year - 1, 12))
    for i, (od, do, etykieta) in enumerate(okna, 1):
        plik = os.path.join(CEL, etykieta + ".jsonl")
        if domkniety(etykieta, granica_swiezosci):
            print("  [%d/%d] %s  domkniety wczesniej — pomijam bez wykazu"
                  % (i, len(okna), etykieta), flush=True)
            continue
        try:
            poz = wykaz_miesiaca(od, do)
        except Zadlawienie:
            # Limit nie jest dowodem na brak orzeczen: miesiac czeka na wznowienie.
            nierozstrzygniete.append(etykieta)
            print("  [%d/%d] %s  LIMIT — miesiac nierozstrzygniety, do wznowienia"
                  % (i, len(okna), etykieta), flush=True)
            time.sleep(KARENCJA * 3)
            continue
        if not poz:
            print("  [%d/%d] %s  brak orzeczen" % (i, len(okna), etykieta),
                  flush=True)
            continue
        obecne = wczytaj(plik)
        kompletne = {oid: r for oid, r in obecne.items() if r.get("tresc")}
        brakujace = [p for p in poz if p.get("id") not in kompletne]
        if not brakujace:
            with open(znacznik(etykieta), "w", encoding="utf-8") as f:
                json.dump({"rekordow": len(kompletne),
                           "domkniety": time.strftime("%Y-%m-%dT%H:%M:%S")}, f)
            print("  [%d/%d] %s  komplet (%d) — pomijam"
                  % (i, len(okna), etykieta, len(kompletne)), flush=True)
            razem += len(kompletne)
            continue
        tm = time.time()
        with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
            for w in pula.map(jedno, brakujace):
                if w:
                    obecne[w["metryka"]["id"]] = w
        # Przepisanie calego miesiaca usuwa duplikaty po powtorkach.
        tymcz = plik + ".nowy"
        with open(tymcz, "w", encoding="utf-8") as f:
            for r in obecne.values():
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(tymcz, plik)
        dt = max(time.time() - tm, 0.001)
        z_trescia = sum(1 for r in obecne.values() if r.get("tresc"))
        razem += len(obecne)
        print("  [%d/%d] %s  %d rekordow, z trescia %d  (+%d w %.0fs, %.1f dok/s)"
              "  narastajaco %d"
              % (i, len(okna), etykieta, len(obecne), z_trescia,
                 len(brakujace), dt, len(brakujace) / dt, razem), flush=True)

    print("\nrekordow lacznie: %d  czas: %.0fs  bez tresci: %d  zadlawien: %d"
          % (razem, time.time() - t0, licznik["bledy"],
             licznik["zadlawienia"]), flush=True)
    if nierozstrzygniete:
        print("miesiace nierozstrzygniete przez limit (%d): %s"
              % (len(nierozstrzygniete), ", ".join(nierozstrzygniete)), flush=True)
        print("wznow bieg — zostana podjete od nowa.", flush=True)


if __name__ == "__main__":
    main()
