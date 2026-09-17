"""Biblioteka Nauki: wykaz publikacji prawniczych o otwartym dostepie i ich pelne teksty.

Kanal: POST https://bibliotekanauki.pl/api/search (dyscypliny 32 nauki prawne, 35 prawo kanoniczne),
szczegol GET /api/articles|books|chapters/{id}, pelny tekst GET /{rodzaj}/{id}.pdf.
Bieg jest wznawialny: gotowe pliki sa pomijane, strony wykazu zapisywane osobno.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from wspolne import (
    KORZEN,
    gotowy,
    pdf_na_tekst,
    pobierz,
    zapisz_atomowo,
    zapisz_json,
)

SZUKAJ = "https://bibliotekanauki.pl/api/search"
DYSCYPLINY = [32, 35]
ROZMIAR_STRONY = 100
SCIEZKA_RODZAJU = {
    "ARTICLE": "articles",
    "SIMPLE_BOOK": "books",
    "COLLECTIVE_WORK": "books",
    "CHAPTER": "chapters",
}

STRONY = KORZEN / "stan" / "bibliotekanauki-strony"
WYKAZ = KORZEN / "wykaz" / "bibliotekanauki.jsonl"
METADANE = KORZEN / "metadane" / "bibliotekanauki"
PDF = KORZEN / "pdf" / "bibliotekanauki"
TEKSTY = KORZEN / "pelne-teksty" / "bibliotekanauki"


def zapytanie(numer_strony: int) -> dict:
    tresc = {
        "paginationCriteria": {
            "pageNumber": numer_strony,
            "pageSize": ROZMIAR_STRONY,
            "sortingCriteria": {"fieldName": "score", "direction": "DESC"},
        },
        "searchCriteria": {
            "generalSearchString": "",
            "scientificDisciplines": DYSCYPLINY,
            "openResources": True,
        },
    }
    odpowiedz = pobierz(
        SZUKAJ,
        dane=json.dumps(tresc).encode("utf-8"),
        naglowki={"Content-Type": "application/json"},
    )
    return json.loads(odpowiedz)


def zbierz_wykaz() -> list[dict]:
    """Przechodzi strony wyszukiwania i zapisuje kazda osobno, zeby bieg dalo sie wznowic."""
    STRONY.mkdir(parents=True, exist_ok=True)
    numer_strony = 1
    wszystkie: list[dict] = []
    while True:
        plik = STRONY / f"strona-{numer_strony:05d}.json"
        if gotowy(plik):
            dane = json.loads(plik.read_text("utf-8"))
        else:
            dane = zapytanie(numer_strony)
            zapisz_json(plik, dane)
            time.sleep(1.0)
        dokumenty = dane.get("documents") or []
        if not dokumenty:
            break
        wszystkie.extend(dokumenty)
        print(
            f"wykaz strona {numer_strony}: {len(dokumenty)} pozycji, razem {len(wszystkie)}",
            flush=True,
        )
        numer_strony += 1
    linie = "\n".join(json.dumps(d, ensure_ascii=False) for d in wszystkie) + "\n"
    zapisz_atomowo(WYKAZ, linie.encode("utf-8"))
    print(f"wykaz zapisany: {WYKAZ} ({len(wszystkie)} pozycji)", flush=True)
    return wszystkie


def licencja_wolna(szczegol: dict) -> tuple[bool, str]:
    licencja = szczegol.get("license") or {}
    nazwa = licencja.get("nameEn") or licencja.get("namePl") or ""
    if licencja.get("creativeCommons"):
        return True, nazwa
    if "domena publiczna" in nazwa.lower() or "public domain" in nazwa.lower():
        return True, nazwa
    return False, nazwa


def pobierz_pozycje(pozycja: dict) -> str:
    identyfikator = str(pozycja["publicationId"])
    rodzaj = SCIEZKA_RODZAJU.get(pozycja.get("publicationType") or "")
    if rodzaj is None:
        return "rodzaj-nieobslugiwany"

    plik_metadanych = METADANE / f"{identyfikator}.json"
    if gotowy(plik_metadanych):
        szczegol = json.loads(plik_metadanych.read_text("utf-8"))
    else:
        szczegol = json.loads(
            pobierz(f"https://bibliotekanauki.pl/api/{rodzaj}/{identyfikator}")
        )
        szczegol["_rodzaj"] = rodzaj
        szczegol["_adres"] = f"https://bibliotekanauki.pl/{rodzaj}/{identyfikator}"
        zapisz_json(plik_metadanych, szczegol)
        time.sleep(0.3)

    wolna, nazwa_licencji = licencja_wolna(szczegol)
    if not wolna:
        return f"licencja-odrzucona:{nazwa_licencji[:40]}"
    if szczegol.get("restricted"):
        return "dostep-ograniczony"
    if "PDF" not in (szczegol.get("fullTextFormats") or []):
        return "brak-pdf"

    plik_tekstu = TEKSTY / f"{identyfikator}.txt"
    if gotowy(plik_tekstu):
        return "gotowe"

    plik_pdf = PDF / f"{identyfikator}.pdf"
    if not gotowy(plik_pdf):
        tresc = pobierz(f"https://bibliotekanauki.pl/{rodzaj}/{identyfikator}.pdf")
        if not tresc.startswith(b"%PDF"):
            return "odpowiedz-nie-jest-pdf"
        zapisz_atomowo(plik_pdf, tresc)
        time.sleep(0.7)

    if not pdf_na_tekst(plik_pdf, plik_tekstu):
        return "tekst-pusty"
    return "pobrane"


def main() -> None:
    wykaz = zbierz_wykaz()
    if "--tylko-wykaz" in sys.argv:
        return
    licznik: dict[str, int] = {}
    for numer, pozycja in enumerate(wykaz, 1):
        try:
            wynik = pobierz_pozycje(pozycja)
        except Exception as blad:  # noqa: BLE001 - pojedyncza pozycja nie konczy biegu
            wynik = f"blad:{type(blad).__name__}"
            print(f"blad {pozycja.get('publicationId')}: {blad}", flush=True)
        klucz = wynik.split(":")[0]
        licznik[klucz] = licznik.get(klucz, 0) + 1
        if numer % 100 == 0:
            print(f"{numer}/{len(wykaz)} {licznik}", flush=True)
    print(f"koniec: {licznik}", flush=True)
    zapisz_json(KORZEN / "stan" / "bibliotekanauki-podsumowanie.json", licznik)


if __name__ == "__main__":
    main()
