"""Repozytoria OAI-PMH: metadane prac prawniczych i ich pelne teksty.

Kanaly (verb=ListRecords, metadataPrefix=oai_dc):
  open.icm.edu.pl  — CEON Repozytorium Otwarte (depot.ceon.pl przekierowuje tutaj)
  ruj.uj.edu.pl    — Repozytorium Uniwersytetu Jagiellonskiego
  repozytorium.amu.edu.pl — AMUR, Uniwersytet im. Adama Mickiewicza
  dspace.uni.lodz.pl — Repozytorium Uniwersytetu Lodzkiego
Filtr: tytul, opis lub haslo przedmiotowe wskazuje na prawo, a prawa okreslone jako CC
albo domena publiczna. Czego licencji nie da sie ustalic, tego nie bierzemy.
Bieg wznawialny: znacznik wznowienia i numer partii leza w katalogu stanu.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).parent))
from wspolne import (
    KORZEN,
    gotowy,
    licencja_otwarta,
    pdf_na_tekst,
    pobierz,
    prawnicze,
    zapisz_atomowo,
    zapisz_json,
)

REPOZYTORIA = {
    "ceon": "https://open.icm.edu.pl/server/oai/request",
    "ruj": "https://ruj.uj.edu.pl/server/oai/request",
    "amur": "https://repozytorium.amu.edu.pl/server/oai/request",
    "ul": "https://dspace.uni.lodz.pl/oai/request",
}

# Przerwa miedzy partiami; wydawca, ktory dlawi, wymaga dluzszej.
PAUZA = float(os.environ.get("DANACO_OAI_PAUZA", "1.0"))
# Gorny pulap partii jednego biegu; bieg jest wznawialny, wiec pulap tylko dzieli prace.
PARTIE = int(os.environ.get("DANACO_OAI_PARTIE", "400"))

PRZESTRZENIE = {
    "oai": "http://www.openarchives.org/OAI/2.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "oai_dc": "http://www.openarchives.org/OAI/2.0/oai_dc/",
}


def pola(rekord: ElementTree.Element) -> dict[str, list[str]]:
    wynik: dict[str, list[str]] = {}
    for element in rekord.iter():
        if not element.tag.startswith(f"{{{PRZESTRZENIE['dc']}}}"):
            continue
        nazwa = element.tag.split("}")[1]
        if element.text:
            wynik.setdefault(nazwa, []).append(element.text.strip())
    return wynik


def kandydat(opis: dict[str, list[str]]) -> tuple[bool, str]:
    """Rozstrzyga, czy rekord jest prawniczy i czy jego licencja jest otwarta."""
    tresc = " ".join(
        opis.get("title", []) + opis.get("subject", []) + opis.get("description", [])
    )
    if not prawnicze(tresc):
        return False, "nie-prawnicze"
    prawa = " ".join(opis.get("rights", []))
    if not licencja_otwarta(prawa):
        return False, "licencja-nieustalona"
    return True, prawa


def adres_pdf(opis: dict[str, list[str]]) -> str | None:
    for adres in opis.get("identifier", []) + opis.get("relation", []):
        if adres.startswith("http") and adres.lower().endswith(".pdf"):
            return adres
    return None


def wykaz_z_partii(stan: Path) -> list[dict]:
    """Odczytuje kandydatow ze wszystkich partii zapisanych w katalogu stanu."""
    zebrane: list[dict] = []
    widziane: set[str] = set()
    nazwa = stan.name.removeprefix("oai-")
    for plik in sorted(stan.glob("partia-*.xml")):
        try:
            drzewo = ElementTree.fromstring(plik.read_bytes())
        except ElementTree.ParseError:
            continue
        for rekord in drzewo.iter(f"{{{PRZESTRZENIE['oai']}}}record"):
            opis = pola(rekord)
            czy, powod = kandydat(opis)
            if not czy:
                continue
            identyfikator = rekord.findtext(
                f"{{{PRZESTRZENIE['oai']}}}header/{{{PRZESTRZENIE['oai']}}}identifier"
            )
            if identyfikator in widziane:
                continue
            widziane.add(identyfikator)
            zebrane.append(
                {
                    "zrodlo": nazwa,
                    "identyfikator": identyfikator,
                    "tytul": (opis.get("title") or [None])[0],
                    "autorzy": opis.get("creator", []),
                    "rok": (opis.get("date") or [None])[0],
                    "jezyk": (opis.get("language") or [None])[0],
                    "licencja": powod,
                    "slowa_kluczowe": opis.get("subject", []),
                    "adresy": opis.get("identifier", []),
                    "pdf": adres_pdf(opis),
                }
            )
    return zebrane


def zbierz(nazwa: str, adres_bazowy: str, limit_partii: int = PARTIE) -> None:
    stan = KORZEN / "stan" / f"oai-{nazwa}"
    stan.mkdir(parents=True, exist_ok=True)
    wykaz = KORZEN / "wykaz" / f"oai-{nazwa}.jsonl"
    teksty = KORZEN / "pelne-teksty" / f"oai-{nazwa}"
    katalog_pdf = KORZEN / "pdf" / f"oai-{nazwa}"

    plik_znacznika = stan / "znacznik.json"
    if gotowy(plik_znacznika):
        pozycja = json.loads(plik_znacznika.read_text("utf-8"))
        numer_partii = pozycja["partia"]
        znacznik = pozycja.get("znacznik")
        if znacznik is None:
            print(f"{nazwa}: wykaz juz domkniety", flush=True)
    else:
        numer_partii, znacznik = 0, None

    licznik = {"kandydat": 0, "nie-prawnicze": 0, "licencja-nieustalona": 0}
    zebrane: list[dict] = []

    while numer_partii < limit_partii:
        plik_partii = stan / f"partia-{numer_partii:05d}.xml"
        if gotowy(plik_partii):
            surowe = plik_partii.read_bytes()
        else:
            if znacznik:
                adres = f"{adres_bazowy}?verb=ListRecords&resumptionToken={znacznik}"
            elif numer_partii == 0:
                adres = f"{adres_bazowy}?verb=ListRecords&metadataPrefix=oai_dc"
            else:
                break
            surowe = pobierz(adres, limit_czasu=180)
            zapisz_atomowo(plik_partii, surowe)
            time.sleep(PAUZA)

        drzewo = ElementTree.fromstring(surowe)
        for rekord in drzewo.iter(f"{{{PRZESTRZENIE['oai']}}}record"):
            opis = pola(rekord)
            czy, powod = kandydat(opis)
            if not czy:
                licznik[powod] = licznik.get(powod, 0) + 1
                continue
            licznik["kandydat"] += 1
            identyfikator = rekord.findtext(
                f"{{{PRZESTRZENIE['oai']}}}header/{{{PRZESTRZENIE['oai']}}}identifier"
            )
            zebrane.append(
                {
                    "zrodlo": nazwa,
                    "identyfikator": identyfikator,
                    "tytul": (opis.get("title") or [None])[0],
                    "autorzy": opis.get("creator", []),
                    "rok": (opis.get("date") or [None])[0],
                    "jezyk": (opis.get("language") or [None])[0],
                    "licencja": powod,
                    "slowa_kluczowe": opis.get("subject", []),
                    "adresy": opis.get("identifier", []),
                    "pdf": adres_pdf(opis),
                }
            )

        element_znacznika = drzewo.find(f".//{{{PRZESTRZENIE['oai']}}}resumptionToken")
        znacznik = (
            element_znacznika.text
            if element_znacznika is not None and element_znacznika.text
            else None
        )
        numer_partii += 1
        zapisz_json(plik_znacznika, {"partia": numer_partii, "znacznik": znacznik})
        if numer_partii % 10 == 0:
            print(f"{nazwa}: partia {numer_partii} {licznik}", flush=True)
        if znacznik is None:
            break

    # Wykaz powstaje ze WSZYSTKICH zapisanych partii, nie tylko z tych pobranych teraz;
    # inaczej wznowiony bieg nadpisalby wykaz samym swoim odcinkiem.
    zebrane = wykaz_z_partii(stan)
    linie = "\n".join(json.dumps(p, ensure_ascii=False) for p in zebrane) + "\n"
    zapisz_atomowo(wykaz, linie.encode("utf-8"))
    print(f"{nazwa}: wykaz {wykaz} ({len(zebrane)} pozycji) {licznik}", flush=True)

    pobrane = {"pobrane": 0, "gotowe": 0, "brak-pdf": 0, "blad": 0}
    for pozycja in zebrane:
        nazwa_pliku = (
            (pozycja["identyfikator"] or "").replace("/", "_").replace(":", "_")
        )
        if not pozycja["pdf"]:
            pobrane["brak-pdf"] += 1
            continue
        plik_tekstu = teksty / f"{nazwa_pliku}.txt"
        if gotowy(plik_tekstu):
            pobrane["gotowe"] += 1
            continue
        plik_pdf = katalog_pdf / f"{nazwa_pliku}.pdf"
        try:
            if not gotowy(plik_pdf):
                tresc = pobierz(pozycja["pdf"], prob=3, limit_czasu=120)
                if not tresc.startswith(b"%PDF"):
                    pobrane["brak-pdf"] += 1
                    continue
                zapisz_atomowo(plik_pdf, tresc)
                time.sleep(0.7)
            if pdf_na_tekst(plik_pdf, plik_tekstu):
                pobrane["pobrane"] += 1
        except Exception:  # noqa: BLE001 - pojedynczy plik nie konczy biegu
            pobrane["blad"] += 1
    print(f"{nazwa}: pelne teksty {pobrane}", flush=True)
    zapisz_json(KORZEN / "stan" / f"oai-{nazwa}-podsumowanie.json", pobrane | licznik)


def main() -> None:
    wybrane = sys.argv[1:] or list(REPOZYTORIA)
    for nazwa in wybrane:
        try:
            zbierz(nazwa, REPOZYTORIA[nazwa])
        except Exception as blad:  # noqa: BLE001 - jedno repozytorium nie konczy biegu
            print(f"{nazwa}: bieg przerwany: {blad}", flush=True)


if __name__ == "__main__":
    main()
