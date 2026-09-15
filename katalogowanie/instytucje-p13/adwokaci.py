"""Krajowy Rejestr Adwokatów: lista (status 2 i 3) oraz karty wykonujących zawód z adresem kancelarii."""
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

from wspolne import dziennik, pobierz, tekst, wczytaj_klucze, zapisz

BAZA = "https://rejestradwokatow.pl/adwokat"
LISTA = "adwokaci_lista.jsonl"
KARTY = "adwokaci.jsonl"
STATUSY = {2: "Wykonujący zawód", 3: "Niewykonujący zawodu"}


def strona_listy(status, nr):
    h = pobierz(f"{BAZA}/list/strona/{nr}/sta/{status}")
    wiersze = []
    for tr in re.findall(r"<tr>(.*?)</tr>", h, re.S):
        tds = [tekst(t) for t in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        m = re.search(r'href="(https://rejestradwokatow.pl/adwokat/[^"]+-(\d+))"', tr)
        if m and len(tds) >= 7:
            wiersze.append({"id": int(m.group(2)), "url": m.group(1), "nazwisko": tds[1], "imie": tds[2],
                            "imie2": tds[3], "miejscowosc": tds[4], "izba": tds[5], "status": tds[6]})
    ost = re.search(r'strona/(\d+)/sta/\d+">ostatnia', h)
    return wiersze, int(ost.group(1)) if ost else nr


WATKI = int(os.environ.get("P13_WATKI", "4"))
PRZERWA = float(os.environ.get("P13_PRZERWA", "0"))


def karta(w):
    time.sleep(PRZERWA)
    h = pobierz(w["url"])
    if "(" not in h or "/Adw/" not in h:
        raise RuntimeError("brak karty w odpowiedzi")
    r = dict(w)
    m = re.search(r"\(([A-Z]+/Adw/[^)]+)\)", h)
    r["numer_wpisu"] = m.group(1) if m else None
    m = re.search(r'data-ea="([^"]*)" data-eb="([^"]*)"', h)
    r["email"] = f"{m.group(1)}@{m.group(2)}" if m and m.group(1) and m.group(2) else None
    m = re.search(r"MIEJSCE WYKONYWANIA ZAWODU</span></h3>(.*?)<h3", h, re.S)
    miejsca = []
    if m:
        for blok in re.findall(r"<div>(.*?)</div>", m.group(1), re.S):
            linie = tekst(blok).splitlines()
            if not linie:
                continue
            tel = [re.sub(r"^[^:]+:\s*", "", l) for l in linie if re.match(r"(Stacjonarny|Komórkowy|Faks|Fax)\s*:", l)]
            tel = [t for t in tel if t]
            adres = [l for l in linie if ":" not in l]
            miejsca.append({"forma": adres[0] if adres else None, "nazwa": adres[1] if len(adres) > 3 else None,
                            "ulica": adres[-2] if len(adres) >= 3 else None,
                            "kod_miejscowosc": adres[-1] if len(adres) >= 2 else None, "telefony": tel})
    r["miejsca_wykonywania"] = miejsca
    r["zrodlo"] = "Krajowy Rejestr Adwokatów (rejestradwokatow.pl)"
    zapisz(KARTY, r)


def main():
    znane = wczytaj_klucze(LISTA, "id")
    for status in ([] if os.environ.get("P13_BEZ_LISTY") else STATUSY):
        wiersze, ostatnia = strona_listy(status, 1)
        stron = list(range(1, ostatnia + 1))
        dziennik(f"lista status {status}: {ostatnia} stron")
        with ThreadPoolExecutor(4) as ex:
            for ws, _ in ex.map(lambda n: strona_listy(status, n), stron):
                for w in ws:
                    if w["id"] not in znane:
                        znane.add(w["id"])
                        zapisz(LISTA, w)
    import json
    from wspolne import WYJSCIE
    gotowe = wczytaj_klucze(KARTY, "id")
    do = []
    with open(os.path.join(WYJSCIE, LISTA), encoding="utf-8") as f:
        for l in f:
            w = json.loads(l)
            if w["status"].startswith("Wykonujący") and w["id"] not in gotowe:
                do.append(w)
                gotowe.add(w["id"])
    dziennik(f"karty do pobrania: {len(do)}")

    def bezpiecznie(w):
        try:
            karta(w)
        except Exception as e:
            dziennik(f"BLAD {w['url']}: {e}")
            if "403" in str(e):
                time.sleep(600)

    with ThreadPoolExecutor(WATKI) as ex:
        for i, _ in enumerate(ex.map(bezpiecznie, do)):
            if i % 1000 == 0:
                dziennik(f"karty {i}/{len(do)}")
    dziennik("KONIEC adwokaci")


if __name__ == "__main__":
    main()
