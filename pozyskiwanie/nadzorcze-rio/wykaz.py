#!/usr/bin/env python3
"""Wykazy rozstrzygniec nadzorczych wojewodow i uchwal kolegiow RIO z dziennikow wojewodzkich.

Pyta o wszystkie rodzaje aktu zawierajace "NADZOR" oraz o wszystkich wydawcow bedacych
kolegium RIO. Wynik: po jednym pliku wykazu na wojewodztwo, zapis atomowy, bieg wznawialny.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import HOSTY, log, norm, pobierz, zapisz

CEL = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne"
STRONA = 500


def wiarygodne(pozycje, rok, dzial):
    """Czesc wydawcow przyjmuje filtry i je ignoruje. Sprawdzamy, czy odpowiedz naprawde
    dotyczy zadanego rocznika i zadanego rodzaju aktu."""
    for p in pozycje:
        if p.get("Year") != rok:
            return False
        if dzial == "nadzorcze" and "NADZOR" not in (p.get("LegalActType") or "").upper():
            return False
        if dzial == "rio" and "obrachunkow" not in (p.get("Title") or "").lower():
            return False
    return True


def z_wykazu_eli(baza, kod, rok, dzial, etykieta):
    """Zapasowe zrodlo dla rocznika ucietego na 500: wykaz ELI rocznika nie ma stronicowania
    i niesie rodzaj aktu, wiec pozwala odtworzyc komplet pozycji."""
    d = norm(json.loads(pobierz(f"{baza}api/eli/acts/{kod}/{rok}", limit=600)))
    wybrane = []
    for it in d.get("items", []):
        rodzaj = (it.get("type") or "").upper()
        tytul = (it.get("title") or "").lower()
        pasuje = "NADZOR" in rodzaj if dzial == "nadzorcze" else "obrachunkow" in tytul
        if not pasuje:
            continue
        wybrane.append({
            "Year": it.get("year"),
            "Position": it.get("pos"),
            "JournalNumber": it.get("volume") or 0,
            "Title": it.get("title"),
            "LegalActType": it.get("type"),
            "Eli": it.get("eli"),
            "ZrodloWykazu": "eli",
            "Etykieta": etykieta,
        })
    return wybrane


def rocznikami(baza, kod, dzial, etykieta, ciało_bazowe, lata):
    """PageNumber jest ignorowane - serwis zawsze oddaje 500 najnowszych pozycji.
    Zbior tniemy polem Year, ktore dziala; rocznik ponad 500 pozycji jest zglaszany."""
    zebrane = []
    ogolem = json.loads(
        pobierz(baza + "api/SearchLegalAct", dane=dict(ciało_bazowe, ResultCount=1))
    ).get("TotalItems", 0)
    for rok in lata:
        ciało = dict(ciało_bazowe, Year=rok, PageNumber=1, ResultCount=STRONA)
        odp = json.loads(pobierz(baza + "api/SearchLegalAct", dane=ciało))
        pozycje = odp.get("LegalActs") or []
        if len(pozycje) >= STRONA or not wiarygodne(pozycje, rok, dzial):
            log("rocznik", rok, "wyszukiwarka niewiarygodna lub ucieta - siegam po wykaz ELI")
            pozycje = z_wykazu_eli(baza, kod, rok, dzial, etykieta)
            log("rocznik", rok, "z wykazu ELI:", len(pozycje))
        zebrane.extend(pozycje)
        time.sleep(0.5)
    return zebrane, ogolem


def rodzaje_nadzorcze(baza):
    slownik = norm(json.loads(pobierz(baza + "api/legalacttype")))
    return [r["name"] for r in slownik if "NADZOR" in r["name"].upper()]


def wydawcy_rio(baza):
    slownik = norm(json.loads(pobierz(baza + "api/publisher")))
    return [w["name"] for w in slownik if "obrachunkow" in w["name"].lower()]


def klucz(p):
    return (p.get("Year"), p.get("JournalNumber") or 0, p.get("Position"))


def wojewodztwo(woj, host, dzial):
    baza = f"https://{host}/"
    plik = f"{CEL}/{dzial}/{woj}/_wykaz.json"
    if os.path.exists(plik):
        log(woj, dzial, "wykaz juz jest - pomijam")
        return
    opis = norm(json.loads(pobierz(baza + "api/eli/acts")))[0]
    kod, lata = opis["code"], sorted(opis["years"], reverse=True)
    if dzial == "nadzorcze":
        etykiety = rodzaje_nadzorcze(baza)
        log(woj, "rodzaje:", etykiety)
        zapytania = [{"SelectedLegalActType": [e]} for e in etykiety]
    else:
        etykiety = wydawcy_rio(baza)
        log(woj, "kolegia RIO:", etykiety)
        zapytania = [{"PublisherName": e} for e in etykiety]
    scalone, liczniki = {}, {}
    for etykieta, zap in zip(etykiety, zapytania):
        pozycje, ogolem = rocznikami(baza, kod, dzial, etykieta, zap, lata)
        liczniki[etykieta] = {"TotalItems": ogolem, "pobrano": len(pozycje)}
        log(woj, etykieta, "TotalItems", ogolem, "zebrano", len(pozycje))
        for p in pozycje:
            scalone[klucz(p)] = p
    tresc = {
        "wojewodztwo": woj,
        "host": host,
        "kod": kod,
        "lata": lata,
        "dzial": dzial,
        "pobrano": time.strftime("%F %T"),
        "liczniki": liczniki,
        "unikalnych": len(scalone),
        "pozycje": [scalone[k] for k in sorted(scalone, key=lambda k: tuple(x or 0 for x in k))],
    }
    zapisz(plik, json.dumps(tresc, ensure_ascii=False).encode())
    log(woj, dzial, "ZAPISANO", len(scalone), "pozycji ->", plik)


def main():
    dzial = sys.argv[1] if len(sys.argv) > 1 else "nadzorcze"
    wybrane = sys.argv[2].split(",") if len(sys.argv) > 2 else list(HOSTY)
    for woj in wybrane:
        try:
            wojewodztwo(woj, HOSTY[woj], dzial)
        except Exception as e:  # noqa: BLE001 - jeden niedostepny wydawca nie konczy biegu
            log(woj, dzial, "BLAD", type(e).__name__, str(e)[:200])
    log("KONIEC", dzial)


if __name__ == "__main__":
    main()
