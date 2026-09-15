#!/usr/bin/env python3
"""Rejestr luk bazy `lex` — jedno miejsce, w którym każda wada jest zmierzona.

Walidator `walidacja_budowy.py` odpowiada na pytanie, czy budowa zgadza się
z manifestem. Ten rejestr odpowiada na inne: co dziś w bazie jest niepełne
albo niepoprawne, jak bardzo i co trzeba zrobić, żeby to domknąć.

Każda pozycja rejestru ma miarę (zapytanie SQL), wartość graniczną i wagę.
Wynik trafia do `kontrola/luki/REJESTR-LUK.json` oraz do
`dokumentacja/REJESTR-LUK.md`. Rejestr niczego w bazie nie zmienia.

Uruchomienie:

    /danaco/programy/srodowiska/lex/bin/python3 kontrola/rejestr_luk.py
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parent.parent
WYNIK_JSON = KORZEN / "kontrola" / "luki" / "REJESTR-LUK.json"
WYNIK_MD = KORZEN / "dokumentacja" / "REJESTR-LUK.md"

DSN = (
    os.environ.get("DANACO_LEX_DSN")
    or os.environ.get("LEX_DSN")
    or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
)

KRYTYCZNA = "krytyczna"
WYSOKA = "wysoka"
SREDNIA = "srednia"
NISKA = "niska"

# (klucz, obszar, waga, opis, zapytanie, granica)
# Granica to najwyższa wartość uznawana za domkniętą; None oznacza pozycję
# mierzoną wyłącznie informacyjnie.
POZYCJE = [
    (
        "skrot-aktu-docelowego",
        "adresowanie",
        KRYTYCZNA,
        "Akty samoistne po przepięciu UPOL bez skrótu i bez nazwy potocznej — "
        "nie ma czym rozwiązać adresu",
        """select count(distinct a.id) from akty.akt a
           join naprawy.przypiecie_jednostka_20260915 p on p.akt_id = a.id
           where coalesce(a.skrot, '') = ''
             and coalesce(a.nazwa_potoczna, '') = ''
             and a.tytul !~* 'o zmianie'""",
        0,
    ),
    (
        "skrot-roboczy",
        "adresowanie",
        WYSOKA,
        "Skróty w postaci roboczej (wersaliki z łącznikami) zamiast zapisu prawniczego",
        """select count(*) from akty.akt
           where skrot ~ '^[A-ZĄĆĘŁŃÓŚŹŻ0-9-]+$' and skrot like '%-%'""",
        0,
    ),
    (
        "akt-w-mocy-bez-jednostek",
        "tresc-aktow",
        WYSOKA,
        "Akty obowiązujące bez rozbioru na jednostki — niedostępne dla toru adresowego",
        """select count(*) from akty.akt a where a.w_mocy
           and not exists (select 1 from akty.jednostka j where j.akt_id = a.id)""",
        None,
    ),
    (
        "akt-w-mocy-z-tekstem-bez-jednostek",
        "tresc-aktow",
        KRYTYCZNA,
        "Akty obowiązujące z pobranym tekstem, których nie rozebrano na jednostki",
        """select count(*) from akty.akt a
           join akty.akt_tekst t on t.akt_id = a.id
           where a.w_mocy
           and not exists (select 1 from akty.jednostka j where j.akt_id = a.id)""",
        0,
    ),
    (
        "akt-w-mocy-bez-tekstu",
        "tresc-aktow",
        WYSOKA,
        "Akty obowiązujące bez pobranego tekstu źródłowego",
        """select count(*) from akty.akt a where a.w_mocy
           and not exists (select 1 from akty.akt_tekst t where t.akt_id = a.id)""",
        0,
    ),
    (
        "jednostka-bez-brzmienia",
        "tresc-aktow",
        WYSOKA,
        "Jednostki bez ani jednego brzmienia",
        """select count(*) from akty.jednostka j
           where not exists (select 1 from akty.brzmienie b where b.jednostka_id = j.id)""",
        0,
    ),
    (
        "brak-poziomu-ustep",
        "tresc-aktow",
        WYSOKA,
        "Poziom ustępu nieobecny w hierarchii jednostek",
        "select count(*) from akty.jednostka where poziom = 'ust'",
        None,
    ),
    (
        "tekst-aktu-wadliwy",
        "tresc-aktow",
        SREDNIA,
        "Akty z tekstem oznaczonym jako wadliwy (zaślepka, bełkot OCR, zła diakrytyka)",
        """select count(*) from akty.akt
           where wady && array['najlepszy-tekst-wadliwy',
                               'najlepszy-tekst:zaslepka-html',
                               'najlepszy-tekst:belkot-ocr',
                               'najlepszy-tekst:zla-diakrytyka-univers-pl']""",
        0,
    ),
    (
        "orzeczenie-bez-tresci",
        "tresc-orzeczen",
        KRYTYCZNA,
        "Orzeczenia bez treści w bazie — wyszukiwarka nie sięga do uzasadnienia",
        "select count(*) from orzecznictwo.orzeczenie where coalesce(znakow_tresci, 0) = 0",
        0,
    ),
    (
        "orzeczenie-bez-tresci-z-kluczem",
        "tresc-orzeczen",
        KRYTYCZNA,
        "Orzeczenia bez treści, które mają sygnaturę i datę — dopasowalne do plików "
        "źródłowych (pomiar: kontrola/pokrycie_tresci_orzeczen.py)",
        """select count(*) from orzecznictwo.orzeczenie
           where coalesce(znakow_tresci, 0) = 0
             and sygnatura_norm is not null and data_orzeczenia is not null""",
        0,
    ),
    (
        "orzeczenie-tresc-do-pobrania",
        "tresc-orzeczen",
        WYSOKA,
        "Orzeczenia, których treść jest u źródła, ale nie została pobrana",
        """select count(*) from orzecznictwo.orzeczenie
           where wady && array['tresc-jeszcze-niepobrana']""",
        0,
    ),
    (
        "orzeczenie-bez-sadu",
        "metadane-orzeczen",
        SREDNIA,
        "Orzeczenia bez sądu dopasowanego do rejestru",
        "select count(*) from orzecznictwo.orzeczenie where sad_id is null",
        None,
    ),
    (
        "orzeczenie-bez-daty",
        "metadane-orzeczen",
        SREDNIA,
        "Orzeczenia bez daty orzeczenia",
        "select count(*) from orzecznictwo.orzeczenie where data_orzeczenia is null",
        None,
    ),
    (
        "orzeczenie-bez-sygnatury",
        "metadane-orzeczen",
        WYSOKA,
        "Orzeczenia bez znormalizowanej sygnatury — niedostępne dla toru sygnaturowego",
        """select count(*) from orzecznictwo.orzeczenie
           where sygnatura_norm is null or sygnatura_norm = ''""",
        0,
    ),
    (
        "orzeczenie-bez-galezi",
        "metadane-orzeczen",
        NISKA,
        "Orzeczenia bez przypisanej gałęzi prawa",
        "select count(*) from orzecznictwo.orzeczenie where wady && array['brak-galezi']",
        None,
    ),
    (
        "teza-bez-normy-rozebranej",
        "orzeczenia-po-normie",
        KRYTYCZNA,
        "Tezy z normą, dla których nie ma jeszcze rozbioru w `norma_tezy`",
        """select count(*) from pismiennictwo.teza t
           where coalesce(t.norma, '') <> ''
           and not exists (select 1 from pismiennictwo.norma_tezy n where n.teza_id = t.nr)""",
        0,
    ),
    (
        "norma-bez-jednostki",
        "orzeczenia-po-normie",
        WYSOKA,
        "Rozebrane normy tezy bez ani jednego przypięcia do jednostki",
        """select count(*) from pismiennictwo.norma_tezy n
           where not exists (select 1 from pismiennictwo.norma_tezy_jednostka j
                             where j.norma_tezy_id = n.id)""",
        None,
    ),
    (
        "norma-jednostka-nierozwiazana",
        "orzeczenia-po-normie",
        WYSOKA,
        "Przypięcia normy bez rozwiązanej jednostki w składzie aktów",
        """select count(*) from pismiennictwo.norma_tezy_jednostka
           where jednostka_id is null""",
        None,
    ),
    (
        "teza-bez-wektora",
        "wektory",
        KRYTYCZNA,
        "Tezy poza wyszukiwaniem po znaczeniu — kolekcji `lex_tezy` nie ma",
        "select count(*) from pismiennictwo.teza",
        0,
    ),
    (
        "orzeczenie-bez-wektora",
        "wektory",
        KRYTYCZNA,
        "Orzeczenia poza wyszukiwaniem po znaczeniu — kolekcji `lex_orzeczenia` nie ma",
        "select count(*) from orzecznictwo.orzeczenie",
        0,
    ),
    (
        "jednostka-bez-wektora",
        "wektory",
        WYSOKA,
        "Jednostki bez wektora — kolekcja `lex_przepisy` ma 90 043 punkty",
        "select count(*) - 90043 from akty.jednostka",
        0,
    ),
    (
        "kolekcja-testowa-qdrant",
        "wektory",
        NISKA,
        "Kolekcje testowe Qdrant pozostawione po pomiarach — do skasowania po decyzji",
        None,
        0,
    ),
]


def zmierz(pol: psycopg.Connection) -> list[dict]:
    wyniki = []
    for klucz, obszar, waga, opis, sql, granica in POZYCJE:
        if sql is None:
            wyniki.append(
                {
                    "klucz": klucz,
                    "obszar": obszar,
                    "waga": waga,
                    "opis": opis,
                    "zmierzone": None,
                    "granica": granica,
                    "stan": "poza-baza",
                }
            )
            continue
        try:
            with pol.cursor() as kur:
                kur.execute(sql)
                wartosc = kur.fetchone()[0]
            stan = "w-toku" if granica is None else ("domkniete" if wartosc <= granica else "otwarte")
        except psycopg.Error as blad:
            wartosc, stan = None, f"niezmierzone: {blad.__class__.__name__}"
            pol.rollback()
        wyniki.append(
            {
                "klucz": klucz,
                "obszar": obszar,
                "waga": waga,
                "opis": opis,
                "zmierzone": wartosc,
                "granica": granica,
                "stan": stan,
            }
        )
    return wyniki


def zapisz_md(wyniki: list[dict], chwila: str) -> None:
    kolejnosc = {KRYTYCZNA: 0, WYSOKA: 1, SREDNIA: 2, NISKA: 3}
    posortowane = sorted(wyniki, key=lambda w: (kolejnosc[w["waga"]], w["obszar"], w["klucz"]))
    wiersze = [
        "# Rejestr luk bazy `lex`",
        "",
        f"Pomiar: **{chwila}** · pozycji: **{len(wyniki)}** · "
        f"otwartych: **{sum(1 for w in wyniki if w['stan'] == 'otwarte')}**",
        "",
        "Rejestr powstaje z `kontrola/rejestr_luk.py`. Każda pozycja ma zapytanie",
        "mierzące, wartość graniczną i wagę. Pozycje bez granicy są mierzone",
        "informacyjnie — ich domknięcie wymaga decyzji o zakresie, nie samej naprawy.",
        "",
        "| Waga | Obszar | Luka | Zmierzone | Granica | Stan |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for w in posortowane:
        zmierzone = "—" if w["zmierzone"] is None else f"{w['zmierzone']:n}".replace(",", " ")
        granica = "—" if w["granica"] is None else str(w["granica"])
        wiersze.append(
            f"| {w['waga']} | {w['obszar']} | {w['opis']} | {zmierzone} | {granica} | {w['stan']} |"
        )
    wiersze.append("")
    wiersze.append("Danaco Core CRS v1.1.0 / © Danaco Holding Group")
    WYNIK_MD.write_text("\n".join(wiersze), encoding="utf-8")


def main() -> int:
    chwila = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with psycopg.connect(DSN, autocommit=True, connect_timeout=15) as pol:
        with pol.cursor() as kur:
            kur.execute("set lock_timeout = '3s'")
            kur.execute("set statement_timeout = '600s'")
        wyniki = zmierz(pol)

    WYNIK_JSON.parent.mkdir(parents=True, exist_ok=True)
    WYNIK_JSON.write_text(
        json.dumps({"pomiar": chwila, "dsn": DSN, "pozycje": wyniki}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    zapisz_md(wyniki, chwila)

    otwarte = [w for w in wyniki if w["stan"] == "otwarte"]
    print(f"pozycji: {len(wyniki)} · otwartych: {len(otwarte)}")
    for w in sorted(otwarte, key=lambda w: w["waga"]):
        print(f"  {w['waga']:10} {w['klucz']:36} {w['zmierzone']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
