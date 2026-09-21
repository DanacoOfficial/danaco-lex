"""Rozdz. 8.2 — skróty nierozstrzygnięte słownikiem, dopięte pokryciem artykułów.

Po słowniku oznaczeń (skrypt 01) zostaje garść skrótów, których nie ma ani
``skrot-eli.json``, ani pole ``eli_zrodlo`` jednostek: ``OrdPod``, ``KKW``,
``WarTechR`` i podobne. Zamiast zgadywać, do czego się odnoszą, pytamy danych.

Skrót niesie zbiór numerów artykułów, na które powołują się orzeczenia
i komentarze. Akt, którego struktura **zawiera cały ten zbiór** i który jest
przy tym najmniejszy, jest jedynym rozsądnym kandydatem: akt mniejszy zbioru
nie pomieści, a akt dużo większy pokryłby go przypadkiem.

Warunki przyjęcia — wszystkie naraz:
  * co najmniej ``MIN_ARTYKULOW`` różnych numerów artykułów (dowód musi być duży),
  * pokrycie zbioru co najmniej ``MIN_POKRYCIE`` (część numerów z powołań nie
    istnieje w żadnym akcie — to szum wydobywacza, nie dowód przeciw kandydatowi),
  * akt nie większy niż ``MAX_ROZROST`` × liczba numerów w zbiorze,
  * kandydat najmniejszy jest istotnie mniejszy od następnego.
Skrót, który któregoś warunku nie spełnia, zostaje nierozstrzygnięty.

Wyjście
  baza/dane-posrednie/skrot-z-pokrycia.tsv        (dopisywany do akt_oznaczenie.tsv)
  baza/dane-posrednie/METRYKA-skroty-z-pokrycia.json
"""

from __future__ import annotations

import collections
import datetime
import json
import sys
from datetime import timezone as _strefa
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wspolne_89 import (
    ROBOCZE,
    WYCIAG,
    czytaj_json_zst,
    czytaj_zst,
    dziennik,
    metryka,
    numer_kanon,
    rozwiaz_akt,
    wczytaj_oznaczenia,
)

POWOLANIA = sorted((WYCIAG / "powiazania").glob("orzeczenie_przepisy.*.jsonl.zst"))
KOMENTARZE = [
    WYCIAG / "pismiennictwo" / "komentarze.0001.jsonl.zst",
    WYCIAG / "pismiennictwo" / "komentarze-zakup-2026.jsonl.zst",
]

MIN_ARTYKULOW = 20
MIN_POKRYCIE = 0.85
MAX_ROZROST = 2.0
PRZEWAGA = 1.15  # kandydat najmniejszy musi być o tyle mniejszy od następnego


def zbierz_nierozstrzygniete(oznaczenia: dict[str, str]) -> dict[str, set[str]]:
    zbiory: dict[str, set[str]] = collections.defaultdict(set)
    for plik in KOMENTARZE:
        for rek in czytaj_json_zst(plik):
            skrot = rek.get("kodeks")
            numer = numer_kanon(str(rek.get("numer_artykulu") or ""))
            if skrot and numer and rozwiaz_akt(oznaczenia, skrot) is None:
                zbiory[skrot].add(numer)
    for plik in POWOLANIA:
        for wiersz in czytaj_zst(plik):
            if not wiersz.strip():
                continue
            rek = json.loads(wiersz)
            skrot = rek.get("akt_skrot")
            if not skrot or rozwiaz_akt(oznaczenia, skrot) is not None:
                continue
            numer = numer_kanon(rek.get("numer"))
            if numer:
                zbiory[skrot].add(numer)
    return zbiory


def wczytaj_akty() -> dict[str, set[str]]:
    akty: dict[str, set[str]] = collections.defaultdict(set)
    with open(ROBOCZE / "jednostka_klucz.tsv", encoding="utf-8") as plik:
        next(plik)
        for wiersz in plik:
            eli, alias, _aid, _uch = wiersz.rstrip("\n").split("\t")
            akty[eli].add(alias)
    return akty


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    oznaczenia = wczytaj_oznaczenia()
    zbiory = zbierz_nierozstrzygniete(oznaczenia)
    akty = wczytaj_akty()
    tytuly = {}
    wykaz = (
        Path(__file__).resolve().parents[2]
        / "zrodla_biblioteka/akty-prawne/wykaz/akty-wykaz.jsonl"
    )
    with open(wykaz, encoding="utf-8") as plik:
        for wiersz in plik:
            rek = json.loads(wiersz)
            tytuly[rek["eli"]] = rek.get("tytul") or ""

    przyjete: list[tuple[str, str, str, dict]] = []
    odrzucone: list[dict] = []

    for skrot, numery in sorted(zbiory.items(), key=lambda p: -len(p[1])):
        if len(numery) < MIN_ARTYKULOW:
            odrzucone.append(
                {"skrot": skrot, "numerow": len(numery), "powod": "za-maly-dowod"}
            )
            continue
        kandydaci = []
        for eli, artykuly in akty.items():
            trafionych = len(numery & artykuly)
            pokrycie = trafionych / len(numery)
            if pokrycie < MIN_POKRYCIE:
                continue
            if len(artykuly) > MAX_ROZROST * len(numery):
                continue
            kandydaci.append((len(artykuly), eli, pokrycie))
        kandydaci.sort()
        if not kandydaci:
            odrzucone.append(
                {"skrot": skrot, "numerow": len(numery), "powod": "brak-aktu-pokrywajacego"}
            )
            continue
        if len(kandydaci) > 1 and kandydaci[1][0] < PRZEWAGA * kandydaci[0][0]:
            odrzucone.append(
                {
                    "skrot": skrot,
                    "numerow": len(numery),
                    "powod": "kandydaci-nierozroznialni",
                    "kandydaci": [
                        {"eli": e, "artykulow": n, "tytul": tytuly.get(e, "")[:90]}
                        for n, e, _p in kandydaci[:3]
                    ],
                }
            )
            continue
        rozmiar, eli, pokrycie = kandydaci[0]
        przyjete.append(
            (
                skrot,
                "skrot-z-pokrycia",
                eli,
                {
                    "numerow_w_dowodzie": len(numery),
                    "artykulow_w_akcie": rozmiar,
                    "pokrycie": round(pokrycie, 4),
                    "tytul": tytuly.get(eli, ""),
                    "nastepny_kandydat": (
                        {"eli": kandydaci[1][1], "artykulow": kandydaci[1][0]}
                        if len(kandydaci) > 1
                        else None
                    ),
                },
            )
        )

    plik_wynik = ROBOCZE / "skrot-z-pokrycia.tsv"
    with open(plik_wynik, "w", encoding="utf-8") as wyj:
        wyj.write("oznaczenie\trodzaj\teli\n")
        for skrot, rodzaj, eli, _dowod in przyjete:
            wyj.write(f"{skrot}\t{rodzaj}\t{eli}\n")

    # dopisanie do słownika oznaczeń, bez dublowania
    slownik = ROBOCZE / "akt_oznaczenie.tsv"
    istniejace = set()
    with open(slownik, encoding="utf-8") as plik:
        next(plik)
        for wiersz in plik:
            istniejace.add(wiersz.split("\t", 1)[0])
    dopisanych = 0
    with open(slownik, "a", encoding="utf-8") as wyj:
        for skrot, rodzaj, eli, _d in przyjete:
            if skrot not in istniejace:
                wyj.write(f"{skrot}\t{rodzaj}\t{eli}\n")
                dopisanych += 1

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "8.2",
        "progi": {
            "min_artykulow": MIN_ARTYKULOW,
            "min_pokrycie": MIN_POKRYCIE,
            "max_rozrost": MAX_ROZROST,
            "przewaga": PRZEWAGA,
        },
        "skrotow_nierozstrzygnietych_na_wejsciu": len(zbiory),
        "przyjetych": len(przyjete),
        "dopisanych_do_slownika": dopisanych,
        "przyjete": [
            {"skrot": s, "eli": e, **d} for s, _r, e, d in przyjete
        ],
        "odrzucone": odrzucone[:60],
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-skroty-z-pokrycia.json", dane)
    dziennik(
        "przepis-glowny.log",
        f"[05] skróty z pokrycia: przyjęto {len(przyjete)} z {len(zbiory)} "
        f"nierozstrzygniętych, dopisano {dopisanych}",
    )


if __name__ == "__main__":
    main()
