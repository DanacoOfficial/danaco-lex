"""Pelne teksty z repozytoriow DSpace, ktorych Dublin Core nie niesie odsylacza do pliku.

Drugie przejscie po OAI-PMH z metadataPrefix=ore: wpis atom:link typu application/pdf
wskazuje plik do pobrania. Laczymy go z wykazem kandydatow po identyfikatorze OAI.
Bieg wznawialny: partie i gotowe pliki sa pomijane.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).parent))
from oai import PRZESTRZENIE, REPOZYTORIA
from wspolne import KORZEN, gotowy, pdf_na_tekst, pobierz, zapisz_atomowo, zapisz_json

ATOM = "http://www.w3.org/2005/Atom"


def mapa_plikow(
    nazwa: str, adres_bazowy: str, limit_partii: int = 400
) -> dict[str, str]:
    """Buduje odwzorowanie identyfikator OAI -> adres pliku PDF."""
    stan = KORZEN / "stan" / f"oai-{nazwa}-ore"
    stan.mkdir(parents=True, exist_ok=True)
    plik_znacznika = stan / "znacznik.json"
    if gotowy(plik_znacznika):
        pozycja = json.loads(plik_znacznika.read_text("utf-8"))
        numer_partii, znacznik = pozycja["partia"], pozycja.get("znacznik")
    else:
        numer_partii, znacznik = 0, None

    mapa: dict[str, str] = {}
    while numer_partii < limit_partii:
        plik_partii = stan / f"partia-{numer_partii:05d}.xml"
        if gotowy(plik_partii):
            surowe = plik_partii.read_bytes()
        else:
            if znacznik:
                adres = f"{adres_bazowy}?verb=ListRecords&resumptionToken={znacznik}"
            elif numer_partii == 0:
                adres = f"{adres_bazowy}?verb=ListRecords&metadataPrefix=ore"
            else:
                break
            surowe = pobierz(adres, limit_czasu=180)
            zapisz_atomowo(plik_partii, surowe)
            time.sleep(1.0)

        drzewo = ElementTree.fromstring(surowe)
        for rekord in drzewo.iter(f"{{{PRZESTRZENIE['oai']}}}record"):
            identyfikator = rekord.findtext(
                f"{{{PRZESTRZENIE['oai']}}}header/{{{PRZESTRZENIE['oai']}}}identifier"
            )
            if not identyfikator:
                continue
            for odsylacz in rekord.iter(f"{{{ATOM}}}link"):
                if odsylacz.get("type") == "application/pdf" and odsylacz.get("href"):
                    mapa[identyfikator] = odsylacz.get("href")
                    break

        element = drzewo.find(f".//{{{PRZESTRZENIE['oai']}}}resumptionToken")
        znacznik = element.text if element is not None and element.text else None
        numer_partii += 1
        zapisz_json(plik_znacznika, {"partia": numer_partii, "znacznik": znacznik})
        if numer_partii % 20 == 0:
            print(f"{nazwa}: ore partia {numer_partii}, plikow {len(mapa)}", flush=True)
        if znacznik is None:
            break
    return mapa


def pobierz_teksty(nazwa: str, mapa: dict[str, str]) -> dict[str, int]:
    wykaz = KORZEN / "wykaz" / f"oai-{nazwa}.jsonl"
    if not gotowy(wykaz):
        return {"brak-wykazu": 1}
    teksty = KORZEN / "pelne-teksty" / f"oai-{nazwa}"
    katalog_pdf = KORZEN / "pdf" / f"oai-{nazwa}"
    licznik = {"pobrane": 0, "gotowe": 0, "brak-pliku": 0, "blad": 0}

    for wiersz in wykaz.read_text("utf-8").splitlines():
        if not wiersz.strip():
            continue
        pozycja = json.loads(wiersz)
        identyfikator = pozycja.get("identyfikator") or ""
        adres = pozycja.get("pdf") or mapa.get(identyfikator)
        if not adres:
            licznik["brak-pliku"] += 1
            continue
        nazwa_pliku = identyfikator.replace("/", "_").replace(":", "_")
        plik_tekstu = teksty / f"{nazwa_pliku}.txt"
        if gotowy(plik_tekstu):
            licznik["gotowe"] += 1
            continue
        plik_pdf = katalog_pdf / f"{nazwa_pliku}.pdf"
        try:
            if not gotowy(plik_pdf):
                tresc = pobierz(adres, prob=3, limit_czasu=120)
                if not tresc.startswith(b"%PDF"):
                    licznik["brak-pliku"] += 1
                    continue
                zapisz_atomowo(plik_pdf, tresc)
                time.sleep(0.5)
            if pdf_na_tekst(plik_pdf, plik_tekstu):
                licznik["pobrane"] += 1
            else:
                licznik["blad"] += 1
        except Exception:  # noqa: BLE001 - pojedynczy plik nie konczy biegu
            licznik["blad"] += 1
        razem = licznik["pobrane"] + licznik["gotowe"]
        if razem and razem % 100 == 0:
            print(f"{nazwa}: {licznik}", flush=True)
    return licznik


def main() -> None:
    for nazwa in sys.argv[1:] or list(REPOZYTORIA):
        try:
            mapa = mapa_plikow(nazwa, REPOZYTORIA[nazwa])
            print(f"{nazwa}: plikow PDF w repozytorium {len(mapa)}", flush=True)
            licznik = pobierz_teksty(nazwa, mapa)
            print(f"{nazwa}: {licznik}", flush=True)
            zapisz_json(KORZEN / "stan" / f"oai-{nazwa}-pliki.json", licznik)
        except Exception as blad:  # noqa: BLE001 - jedno repozytorium nie konczy biegu
            print(f"{nazwa}: bieg przerwany: {blad}", flush=True)


if __name__ == "__main__":
    main()
