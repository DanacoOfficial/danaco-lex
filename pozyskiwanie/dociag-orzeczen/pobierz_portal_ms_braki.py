#!/usr/bin/env python3
"""Tresc SA i SO z Portalu Orzeczen dla pozycji, ktorych nie ma na dysku.

Kanal ostatni w kolejnosci: najpierw szukamy w zbiorach lokalnych
(pokrycie_portal_ms.py), potem w SAOS, a tutaj trafia tylko reszta.
Identyfikator portalowy jest juz ustalony przez pokrycie_portal_ms.py i
lezy w wykazie do-portalu-<grupa>.tsv, wiec zadne zapytanie do indeksu nie
jest potrzebne — idzie sie wprost po tresc.

Na tym samym punkcie pracuje rownolegly bieg kolegi. Tempo trzymamy nisko:
dwa watki i pol sekundy odstepu, czyli rzad wielkosci mniej niz tamten bieg.
Dlawienie wydawcy zwalnia bieg, nie konczy go.
"""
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
API = "https://apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api"
UA = "DanacoLEX/2.0 (kontakt: support@danaco-group.pl)"
GRUPY = os.environ.get("GRUPY", "wyciag-starej-bazy-SA,"
                                "wyciag-starej-bazy-SO").split(",")
# Punkt dzielony z rownoleglym biegiem — stad dwa watki zamiast osmiu.
WATKI = int(os.environ.get("WATKI", "2"))
ODSTEP = float(os.environ.get("ODSTEP", "0.5"))

_tempo = threading.Lock()
_ostatnie = [0.0]


def przepustka():
    with _tempo:
        odstanie = ODSTEP - (time.monotonic() - _ostatnie[0])
        if odstanie > 0:
            time.sleep(odstanie)
        _ostatnie[0] = time.monotonic()


def na_tekst(xml):
    tekst = re.sub(r"<\?xml.*?\?>", " ", xml or "", flags=re.DOTALL)
    tekst = re.sub(r"<xName[^>]*>|</xName>", "", tekst)
    tekst = re.sub(r"</(xText|xLexLink|xBlock|xRows|xRow|p|div)>", "\n", tekst)
    tekst = re.sub(r"<[^>]+>", " ", tekst)
    tekst = (tekst.replace("&lt;", "<").replace("&gt;", ">")
             .replace("&quot;", '"').replace("&apos;", "'")
             .replace("&nbsp;", " ").replace("&amp;", "&"))
    tekst = re.sub(r"[ \t\xa0]+", " ", tekst)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", tekst).strip()


def zapisz(sciezka, tekst):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tmp = sciezka + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekst)
    os.replace(tmp, sciezka)


def zapytaj(adres, prob=4):
    ostatni = "brak odpowiedzi"
    for i in range(prob):
        przepustka()
        try:
            zad = urllib.request.Request(adres, headers={"User-Agent": UA})
            with urllib.request.urlopen(zad, timeout=90) as o:
                return o.read().decode("utf-8", "replace"), None
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return None, f"HTTP {e.code}"
            ostatni = f"HTTP {e.code}"
            time.sleep(min(300, 20 * 2 ** i) if e.code == 429
                       else min(120, 5 * 2 ** i))
        except Exception as e:  # noqa: BLE001 — kazda awaria sieci to powtorka
            ostatni = str(e)[:120]
            time.sleep(min(120, 5 * 2 ** i))
    return None, ostatni


def przerob_grupe(grupa):
    sciezka = os.path.join(ROBOCZE, f"do-portalu-{grupa}.tsv")
    if not os.path.exists(sciezka):
        print(f"{grupa}: brak wykazu {sciezka}", flush=True)
        return
    zadania = []
    with open(sciezka, encoding="utf-8") as f:
        for w in f:
            p = w.rstrip("\n").split("\t")
            if len(p) >= 4:
                zadania.append(p)
    cel = os.path.join(ROBOCZE, "tresc", grupa)
    os.makedirs(cel, exist_ok=True)
    print(f"{grupa}: do pobrania z Portalu {len(zadania)}", flush=True)

    raport, niedostepne = [], []
    zamek = threading.Lock()

    def jedno(p):
        nr, sygnatura, data, oid = p[:4]
        docelowy = os.path.join(cel, f"{nr}.txt")
        if os.path.exists(docelowy):
            return
        surowa, blad = zapytaj(f"{API}/judgement/content?id="
                               + urllib.parse.quote(oid))
        if surowa is None:
            with zamek:
                niedostepne.append((nr, sygnatura, data,
                                    f"Portal Orzeczen: {blad}"))
            return
        tekst = na_tekst(surowa)
        if len(tekst) < 200:
            with zamek:
                niedostepne.append((nr, sygnatura, data,
                                    f"tresc Portalu zbyt krotka ({len(tekst)})"))
            return
        zapisz(docelowy, tekst)
        with zamek:
            raport.append({"nr": nr, "sygnatura": sygnatura, "data": data,
                           "id_portalu": oid, "znakow": len(tekst),
                           "jezyk": "pol", "zrodlo": "portal-ms"})

    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        for i, _ in enumerate(pula.map(jedno, zadania), 1):
            if i % 100 == 0:
                print(f"{grupa} {i}/{len(zadania)} pobrane {len(raport)} "
                      f"niedostepne {len(niedostepne)}", flush=True)

    with open(os.path.join(ROBOCZE, f"pobrane-portal-{grupa}.jsonl"), "w",
              encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in raport)
    with open(os.path.join(ROBOCZE, f"_niedostepne-portal-{grupa}.tsv"), "w",
              encoding="utf-8") as f:
        f.write("nr\tsygnatura\tdata\tpowod\n")
        f.writelines("\t".join(x) + "\n" for x in sorted(niedostepne))
    print(f"{grupa} KONIEC pobrane {len(raport)} "
          f"niedostepne {len(niedostepne)}", flush=True)


def main():
    for grupa in GRUPY:
        przerob_grupe(grupa)
    return 0


if __name__ == "__main__":
    sys.exit(main())
