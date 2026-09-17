"""DOAJ: polskie czasopisma prawnicze, ich artykuly i pelne teksty.

Kanaly: GET https://doaj.org/api/search/journals/... (wykaz czasopism),
GET https://doaj.org/api/search/articles/... (artykuly czasopisma po ISSN).
DOAJ podaje licencje na poziomie czasopisma; bierzemy wylacznie Creative Commons i CC0.
Bieg wznawialny: strony wynikow i pobrane pliki sa pomijane, gdy juz leza na dysku.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from wspolne import KORZEN, gotowy, pdf_na_tekst, pobierz, zapisz_atomowo, zapisz_json

API = "https://doaj.org/api/search"
PYTANIE_CZASOPISM = (
    "(bibjson.subject.term:law OR bibjson.subject.term:Law) "
    "AND bibjson.publisher.country:PL"
)

STRON_NA_PYTANIE = 10
ROCZNIKI = list(range(1990, 2027))

CZASOPISMA = KORZEN / "wykaz" / "doaj-czasopisma.json"
WYKAZ = KORZEN / "wykaz" / "doaj-artykuly.jsonl"
STRONY = KORZEN / "stan" / "doaj-strony"
METADANE = KORZEN / "metadane" / "doaj"
PDF = KORZEN / "pdf" / "doaj"
TEKSTY = KORZEN / "pelne-teksty" / "doaj"


def zbierz_czasopisma() -> list[dict]:
    if gotowy(CZASOPISMA):
        return json.loads(CZASOPISMA.read_text("utf-8"))
    adres = f"{API}/journals/{urllib.parse.quote(PYTANIE_CZASOPISM)}?pageSize=100"
    dane = json.loads(pobierz(adres))
    czasopisma = dane.get("results", [])
    zapisz_json(CZASOPISMA, czasopisma)
    return czasopisma


def issn_czasopisma(czasopismo: dict) -> list[str]:
    opis = czasopismo.get("bibjson", {})
    return [x for x in (opis.get("pissn"), opis.get("eissn")) if x]


def licencja_czasopisma(czasopismo: dict) -> dict | None:
    for licencja in czasopismo.get("bibjson", {}).get("license", []) or []:
        rodzaj = (licencja.get("type") or "").upper()
        if rodzaj.startswith("CC"):
            return {"typ": licencja.get("type"), "adres": licencja.get("url")}
    return None


def strony_pytania(pytanie: str, znacznik: str) -> list[dict]:
    """Przechodzi strony jednego pytania. DOAJ oddaje najwyzej 1000 rekordow na pytanie."""
    zebrane: list[dict] = []
    numer_strony = 1
    while numer_strony <= STRON_NA_PYTANIE:
        plik = STRONY / f"{znacznik}-{numer_strony:04d}.json"
        if gotowy(plik):
            dane = json.loads(plik.read_text("utf-8"))
        else:
            adres = (
                f"{API}/articles/{urllib.parse.quote(pytanie)}"
                f"?pageSize=100&page={numer_strony}"
            )
            dane = json.loads(pobierz(adres))
            zapisz_json(plik, dane)
            time.sleep(1.5)
        wyniki = dane.get("results") or []
        if not wyniki:
            break
        zebrane.extend(wyniki)
        if len(zebrane) >= int(dane.get("total") or 0):
            break
        numer_strony += 1
    return zebrane


def artykuly_czasopisma(issn: str) -> list[dict]:
    """Dzieli zbior artykulow rocznikami, bo pojedyncze pytanie DOAJ konczy sie na 1000."""
    zebrane: list[dict] = []
    for rok in ROCZNIKI:
        pytanie = f'bibjson.journal.issns:"{issn}" AND bibjson.year:{rok}'
        zebrane.extend(strony_pytania(pytanie, f"{issn}-{rok}"))
    return zebrane


def adres_pelnego_tekstu(artykul: dict) -> str | None:
    for odsylacz in artykul.get("bibjson", {}).get("link", []) or []:
        if (odsylacz.get("type") or "") == "fulltext" and odsylacz.get("url"):
            return odsylacz["url"]
    return None


def pobierz_artykul(pozycja: dict) -> str:
    identyfikator = pozycja["id"]
    plik_metadanych = METADANE / f"{identyfikator}.json"
    if not gotowy(plik_metadanych):
        zapisz_json(plik_metadanych, pozycja)

    plik_tekstu = TEKSTY / f"{identyfikator}.txt"
    if gotowy(plik_tekstu):
        return "gotowe"

    adres = pozycja.get("_pelny_tekst")
    if not adres:
        return "brak-odsylacza"

    plik_pdf = PDF / f"{identyfikator}.pdf"
    if not gotowy(plik_pdf):
        tresc = pobierz(adres, prob=3, limit_czasu=90)
        time.sleep(1.0)
        if not tresc.startswith(b"%PDF"):
            return "odsylacz-nie-jest-pdf"
        zapisz_atomowo(plik_pdf, tresc)

    if not pdf_na_tekst(plik_pdf, plik_tekstu):
        return "tekst-pusty"
    return "pobrane"


def main() -> None:
    STRONY.mkdir(parents=True, exist_ok=True)
    czasopisma = zbierz_czasopisma()
    print(f"czasopism prawniczych PL w DOAJ: {len(czasopisma)}", flush=True)

    kandydaci: list[dict] = []
    for czasopismo in czasopisma:
        licencja = licencja_czasopisma(czasopismo)
        tytul = czasopismo.get("bibjson", {}).get("title")
        if licencja is None:
            print(f"pomijam bez licencji CC: {tytul}", flush=True)
            continue
        for issn in issn_czasopisma(czasopismo):
            try:
                artykuly = artykuly_czasopisma(issn)
            except Exception as blad:  # noqa: BLE001 - jedno czasopismo nie konczy biegu
                print(f"blad czasopisma {tytul} ({issn}): {blad}", flush=True)
                continue
            for artykul in artykuly:
                artykul["_czasopismo"] = tytul
                artykul["_licencja"] = licencja
                artykul["_issn"] = issn
                artykul["_pelny_tekst"] = adres_pelnego_tekstu(artykul)
                kandydaci.append(artykul)
            print(f"{tytul} ({issn}): {len(artykuly)} artykulow", flush=True)

    widziane: set[str] = set()
    jednokrotni = []
    for artykul in kandydaci:
        if artykul["id"] in widziane:
            continue
        widziane.add(artykul["id"])
        jednokrotni.append(artykul)

    linie = "\n".join(json.dumps(a, ensure_ascii=False) for a in jednokrotni) + "\n"
    zapisz_atomowo(WYKAZ, linie.encode("utf-8"))
    print(f"wykaz DOAJ: {WYKAZ} ({len(jednokrotni)} artykulow)", flush=True)

    licznik: dict[str, int] = {}
    for numer, artykul in enumerate(jednokrotni, 1):
        try:
            wynik = pobierz_artykul(artykul)
        except Exception as blad:  # noqa: BLE001 - pojedynczy artykul nie konczy biegu
            wynik = f"blad:{type(blad).__name__}"
        klucz = wynik.split(":")[0]
        licznik[klucz] = licznik.get(klucz, 0) + 1
        if numer % 100 == 0:
            print(f"{numer}/{len(jednokrotni)} {licznik}", flush=True)
    print(f"koniec: {licznik}", flush=True)
    zapisz_json(KORZEN / "stan" / "doaj-podsumowanie.json", licznik)


if __name__ == "__main__":
    main()
