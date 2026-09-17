#!/usr/bin/env python3
"""Tresc orzeczen SA, SO i SN z portalu SAOS dla pozycji bez dokumentu.

Wiazanie idzie po sygnaturze i dacie, bo wiersze w bazie nie maja
identyfikatora zewnetrznego. Wyszukiwarka SAOS nie ma pola „sygnatura", a
zapytanie pelnotekstowe sygnatura zwraca albo zero trafien, albo wynik
rozmyty. Tansze i pewniejsze jest okno jednodniowe: liczba orzeczen SAOS
na dobe nie przekracza kilkuset, wiec jedno zapytanie na date wystarcza, a
dopasowanie sygnatury robimy u siebie.

Ustalenia z pomiaru na zywym API:
  - hosta api.saos.org.pl juz nie ma w DNS; dziala www.saos.org.pl/api;
  - wyszukiwanie po samej dacie dla sadow powszechnych sprzed 2010 oddaje
    zero trafien — SAOS tych rocznikow nie prowadzi;
  - tresc lezy w /api/judgments/<id> pod kluczem textContent.

Wznawialnosc: gotowy plik tresci jest pomijany, odpowiedzi wyszukiwarki
sa buforowane na dysku, zapis przez plik tymczasowy.
"""
import html.parser
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BAZA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
ROBOCZE = os.path.join(BAZA, "dociag-bez-tresci")
API = "https://www.saos.org.pl/api"
# Zapora SAOS odrzuca podpis przypominajacy przegladarke odmowa 403 —
# zmierzone na zywym punkcie: "Mozilla/5.0" daje 403, wlasny napis 429,
# a podpis domyslny urllib 200. Dlatego zadanie idzie bez naglowka
# User-Agent. Nie dokladaj go.
# SAOS stoi na innym hoscie niz Portal Orzeczen MS, ale tempo trzymamy
# nisko: punkt odpowiada w 4-24 s, a powyzej trzech zadan naraz odmawia
# kodem 429. Zmierzone: przy osmiu watkach co trzecie zadanie to odmowa,
# a bieg stoi na karencji dluzej, niz zyskuje na rownoleglosci. Trzy watki
# i poltorej sekundy odstepu sa szybsze w praktyce niz osiem watkow.
WATKI = int(os.environ.get("WATKI", "3"))
ODSTEP = float(os.environ.get("ODSTEP", "1.5"))
GRUPY = os.environ.get("GRUPY", "wyciag-starej-bazy-SA,wyciag-starej-bazy-SO,"
                                "wyciag-starej-bazy-SN").split(",")
RODZAJ_SADU = {"SA": "COMMON", "SO": "COMMON", "SR": "COMMON", "SN": "SUPREME"}

_tempo = threading.Lock()
_ostatnie = [0.0]


def przepustka():
    with _tempo:
        odstanie = ODSTEP - (time.monotonic() - _ostatnie[0])
        if odstanie > 0:
            time.sleep(odstanie)
        _ostatnie[0] = time.monotonic()


class NaTekst(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.czesci = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "br", "div", "tr", "li"):
            self.czesci.append("\n")

    def handle_data(self, dane):
        self.czesci.append(dane)


def na_tekst(dokument):
    p = NaTekst()
    p.feed(dokument)
    tekst = "".join(p.czesci)
    tekst = re.sub(r"[ \t\xa0]+", " ", tekst)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", tekst).strip()


def norm(s):
    return re.sub(r"[^A-Z0-9]+", "", (s or "").upper())


def zapisz(sciezka, dane):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tmp = sciezka + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(dane)
    os.replace(tmp, sciezka)


def pobierz_json(url, prob=5):
    for p in range(prob):
        przepustka()
        try:
            zad = urllib.request.Request(
                url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(zad, timeout=120) as r:
                return json.loads(r.read().decode("utf-8", "replace")), None
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None, f"HTTP {e.code}"
            # Dlawienie wydawcy to powod do zwolnienia tempa, nie do rezygnacji.
            time.sleep(min(300, 20 * 2 ** p) if e.code == 429
                       else min(120, 5 * 2 ** p))
            ostatni = f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001 — kazda awaria sieci to powtorka
            time.sleep(min(120, 5 * 2 ** p))
            ostatni = str(e)[:120]
    return None, ostatni


def indeks_dnia(data, rodzaj, bufor):
    """Sygnatury orzeczen danego dnia i rodzaju sadu -> identyfikator SAOS."""
    plik = os.path.join(bufor, f"{rodzaj}-{data}.json")
    if os.path.exists(plik):
        with open(plik, encoding="utf-8") as f:
            return json.load(f)
    mapa, strona = {}, 0
    while True:
        q = urllib.parse.urlencode({
            "judgmentDateFrom": data, "judgmentDateTo": data,
            "courtType": rodzaj, "pageSize": 100, "pageNumber": strona})
        dane, blad = pobierz_json(f"{API}/search/judgments?{q}")
        if dane is None:
            return {"_blad": blad or "brak odpowiedzi"}
        pozycje = dane.get("items") or []
        for i in pozycje:
            for c in i.get("courtCases") or []:
                mapa.setdefault(norm(c.get("caseNumber")), i["id"])
        if len(pozycje) < 100:
            break
        strona += 1
    zapisz(plik, json.dumps(mapa, ensure_ascii=False))
    return mapa


def tresc_orzeczenia(ident):
    dane, blad = pobierz_json(f"{API}/judgments/{ident}")
    if dane is None:
        return None, blad
    d = dane.get("data") or {}
    surowa = d.get("textContent") or ""
    if not surowa.strip():
        return None, "SAOS ma metryke bez tresci"
    return na_tekst(surowa), None


def wczytaj(nazwa):
    poz = []
    sciezka = os.path.join(ROBOCZE, nazwa)
    if not os.path.exists(sciezka):
        return poz
    with open(sciezka, encoding="utf-8") as f:
        for w in f:
            p = w.rstrip("\n").split("\t")
            if len(p) >= 5:
                poz.append(p)
    return poz


def przerob_grupe(grupa):
    zadania = wczytaj(f"do-sieci-{grupa}.tsv")
    if not zadania:
        print(f"{grupa}: brak zadan", flush=True)
        return
    cel = os.path.join(ROBOCZE, "tresc", grupa)
    bufor = os.path.join(ROBOCZE, "bufor-saos")
    os.makedirs(cel, exist_ok=True)
    os.makedirs(bufor, exist_ok=True)
    print(f"{grupa}: do pobrania {len(zadania)}", flush=True)

    raport, nieznalezione = [], []
    zamek = threading.Lock()

    def jedno(p):
        nr, sygnatura, sygn_norm, data, organ = p[:5]
        docelowy = os.path.join(cel, f"{nr}.txt")
        if os.path.exists(docelowy):
            return
        rodzaj = RODZAJ_SADU.get(organ, "COMMON")
        if not data:
            with zamek:
                nieznalezione.append((nr, sygnatura, data,
                                      "brak daty w bazie — SAOS wymaga okna dziennego"))
            return
        mapa = indeks_dnia(data, rodzaj, bufor)
        if "_blad" in mapa:
            with zamek:
                nieznalezione.append((nr, sygnatura, data,
                                      "wyszukiwarka SAOS: " + mapa["_blad"]))
            return
        ident = mapa.get(norm(sygnatura)) or mapa.get(norm(sygn_norm))
        if ident is None:
            powod = ("SAOS nie prowadzi orzeczen tego rodzaju sadu na ten dzien"
                     if not mapa else
                     "sygnatury nie ma w wykazie SAOS na ten dzien")
            with zamek:
                nieznalezione.append((nr, sygnatura, data, powod))
            return
        tekst, blad = tresc_orzeczenia(ident)
        if not tekst or len(tekst) < 200:
            with zamek:
                nieznalezione.append((nr, sygnatura, data,
                                      blad or "tresc SAOS zbyt krotka"))
            return
        zapisz(docelowy, tekst)
        with zamek:
            raport.append({"nr": nr, "sygnatura": sygnatura, "data": data,
                           "organ": organ, "saos_id": ident,
                           "znakow": len(tekst), "jezyk": "pol",
                           "zrodlo": "saos"})

    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        for i, _ in enumerate(pula.map(jedno, zadania), 1):
            if i % 100 == 0:
                print(f"{grupa} {i}/{len(zadania)} pobrane {len(raport)} "
                      f"nieznalezione {len(nieznalezione)}", flush=True)

    with open(os.path.join(ROBOCZE, f"pobrane-{grupa}.jsonl"), "w",
              encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in raport)
    with open(os.path.join(ROBOCZE, f"_niedostepne-u-wydawcy-{grupa}.tsv"), "w",
              encoding="utf-8") as f:
        f.write("nr\tsygnatura\tdata\tpowod\n")
        f.writelines("\t".join(x) + "\n" for x in sorted(nieznalezione))
    print(f"{grupa} KONIEC pobrane {len(raport)} "
          f"nieznalezione {len(nieznalezione)}", flush=True)


def main():
    for grupa in GRUPY:
        przerob_grupe(grupa)
    return 0


if __name__ == "__main__":
    sys.exit(main())
