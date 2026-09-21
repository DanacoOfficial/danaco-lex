#!/usr/bin/env python3
"""Rejestr luk bazy `lex` — jedno miejsce, w którym każda wada jest zmierzona.

Walidator `walidacja_budowy.py` odpowiada na pytanie, czy budowa zgadza się
z manifestem. Ten rejestr odpowiada na inne: co dziś w bazie jest niepełne
albo niepoprawne, jak bardzo i co trzeba zrobić, żeby to domknąć.

Każda pozycja rejestru ma miarę (zapytanie SQL), wartość graniczną i wagę.
Czytelny wynik trafia do `dokumentacja/REJESTR-LUK.md`, surowy pomiar poza projekt
(`baza/miejsca.py` — wyniki biegów nie leżą w repozytorium). Rejestr niczego nie zmienia.

Uruchomienie:

    /danaco/programy/srodowiska/lex/bin/python3 kontrola/rejestr_luk.py
"""
from __future__ import annotations

import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import psycopg

KORZEN = Path(__file__).resolve().parent.parent
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
WYNIK_JSON = ROBOCZE / "REJESTR-LUK.json"
WYNIK_MD = KORZEN / "dokumentacja" / "REJESTR-LUK.md"

DSN = (
    os.environ.get("DANACO_LEX_DSN")
    or os.environ.get("LEX_DSN")
    or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
)

QDRANT = os.environ.get("DANACO_QDRANT") or "http://127.0.0.1:6333"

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
        ("Akty samoistne po przepięciu UPOL bez skrótu i bez nazwy potocznej — "
        "nie ma czym rozwiązać adresu"),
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
        "akt-z-jednostkami-bez-rozbioru",
        "tresc-aktow",
        KRYTYCZNA,
        ("Akty obowiązujące z tekstem, typu mającego jednostki redakcyjne "
        "(rozporządzenie, ustawa, dekret, zarządzenie, uchwała), bez rozbioru"),
        # Pozycja zawężona 15.09.2026. Poprzednia liczyła wszystkie akty bez
        # jednostek — także postanowienia, obwieszczenia, komunikaty i ogłoszenia,
        # które jednostek redakcyjnych nie mają i mieć nie będą. Przy tamtej
        # postaci pozycja nie mogła zejść do zera, choć granicę miała zapisaną na 0.
        """select count(*) from akty.akt a
           join akty.akt_tekst t on t.akt_id = a.id
           where a.w_mocy
           and a.typ in ('Rozporządzenie', 'Ustawa', 'Dekret', 'Zarządzenie', 'Uchwała')
           and not exists (select 1 from akty.jednostka j where j.akt_id = a.id)""",
        0,
    ),
    (
        "orzeczenie-tk-w-tabeli-aktow",
        "tresc-aktow",
        SREDNIA,
        ("Wyroki Trybunału Konstytucyjnego stojące w `akty.akt` — wada modelu, "
        "nie zaległość rozbioru"),
        # Wyrok Trybunału nie jest aktem normatywnym w sensie tej tabeli: nie ma
        # jednostek redakcyjnych, nie ma brzmień, nie podlega nowelizacji, a kolumna
        # `w_mocy` znaczy przy nim co innego niż przy ustawie. Dopóki tam stoją,
        # zaniżają każdą miarę pokrycia liczoną po `akty.akt` i są wieczystym
        # odrzutem bramek segmentacyjnych. Pozycja informacyjna: przeniesienie ich
        # do orzecznictwa to osobna robota i osobna decyzja.
        "select count(*) from akty.akt where typ = 'Orzeczenie'",
        None,
    ),
    (
        "akt-bez-jednostek-redakcyjnych",
        "tresc-aktow",
        NISKA,
        ("Akty obowiązujące z tekstem, których typ jednostek redakcyjnych nie ma "
        "(postanowienie, obwieszczenie, komunikat, ogłoszenie) — nie ma czego rozbierać"),
        """select count(*) from akty.akt a
           join akty.akt_tekst t on t.akt_id = a.id
           where a.w_mocy
           and a.typ not in ('Rozporządzenie', 'Ustawa', 'Dekret', 'Zarządzenie', 'Uchwała')
           and not exists (select 1 from akty.jednostka j where j.akt_id = a.id)""",
        None,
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
        "akt-w-mocy-tekst-nie-wczytany",
        "tresc-aktow",
        WYSOKA,
        ("Akty obowiązujące i nienowelizowane, przy których rejestr ELI ma postać "
        "tekstową, a tekstu nie wczytano — zaległość, nie granica źródła"),
        """select count(*) from akty.akt a where a.w_mocy
           and a.brak_tekstu_powod = 'nie-wczytano'""",
        0,
    ),
    (
        "akt-w-mocy-tylko-skan",
        "tresc-aktow",
        SREDNIA,
        ("Akty obowiązujące, przy których rejestr zna wyłącznie postać obrazową — "
        "tekst wymaga OCR-u, nie pobrania"),
        """select count(*) from akty.akt a where a.w_mocy
           and a.brak_tekstu_powod in ('tylko-skan', 'ocr-nieuzyteczny')""",
        None,
    ),
    (
        "akt-w-mocy-tylko-brzmienie-oglaszane",
        "tresc-aktow",
        SREDNIA,
        ("Akty obowiązujące i nowelizowane, przy których rejestr ma wyłącznie "
        "postać `H` — brzmienie sprzed nowelizacji, którego wziąć nie wolno"),
        """select count(*) from akty.akt a where a.w_mocy
           and a.brak_tekstu_powod = 'tylko-brzmienie-oglaszane'""",
        None,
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
        "Akty oznaczone wadą tekstu, które dziś nie mają w bazie żadnego tekstu",
        # Wady `najlepszy-tekst:*` opisują pole `najlepszy_tekst` z wykazu, a nie
        # tekst, który w bazie stoi: ładowacz tego pola nie czyta i buduje złączenie
        # od nowa. Z 987 aktów z taką wadą 897 ma dziś tekst dobrej postaci
        # (789 z O-ocr, 67 z O, 26 z U, 15 z T), a bez tekstu jest 90 — i tylko one
        # są luką. Pomiar po samej wadzie liczył historię wyboru, nie stan bazy.
        """select count(*) from akty.akt a
           where a.wady && array['najlepszy-tekst-wadliwy',
                                 'najlepszy-tekst:zaslepka-html',
                                 'najlepszy-tekst:belkot-ocr',
                                 'najlepszy-tekst:zla-diakrytyka-univers-pl']
             and not exists (select 1 from akty.akt_tekst t where t.akt_id = a.id)""",
        0,
    ),
    (
        "wada-tekstu-nieaktualna",
        "tresc-aktow",
        NISKA,
        ("Akty niosące wadę `najlepszy-tekst:*` mimo dobrego tekstu w bazie — "
        "ślad po dawnym wyborze postaci, do sprzątnięcia"),
        """select count(*) from akty.akt a
           where a.wady && array['najlepszy-tekst-wadliwy',
                                 'najlepszy-tekst:zaslepka-html',
                                 'najlepszy-tekst:belkot-ocr',
                                 'najlepszy-tekst:zla-diakrytyka-univers-pl']
             and exists (select 1 from akty.akt_tekst t where t.akt_id = a.id)""",
        None,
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
        ("Orzeczenia bez treści, które mają sygnaturę i datę — dopasowalne do plików "
        "źródłowych — treść bierze się z plików biblioteki, bo paczki zdjęto)"),
        """select count(*) from orzecznictwo.orzeczenie
           where coalesce(znakow_tresci, 0) = 0
             and sygnatura_norm is not null and data_orzeczenia is not null""",
        0,
    ),
    (
        "orzeczenie-tresc-poza-baza",
        "tresc-orzeczen",
        WYSOKA,
        ("Orzeczenia oznaczone jako `tresc-jeszcze-niepobrana` — w większości "
        "zaległość wczytania, nie pobrania (pliki: TSUE 14 094/14 094, "
        "ETPCz 6 217/9 576; razem 20 311 z 23 670 leży w `zrodla/`)"),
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
        # `norma_tezy.teza_id` niesie `teza.id`, nie `teza.nr` — złączenie po `nr` nigdy
        # nie trafiało i pozycja pokazywała pełną liczbę tez z normą niezależnie od biegu.
        """select count(*) from pismiennictwo.teza t
           where coalesce(t.norma, '') <> ''
           and not exists (select 1 from pismiennictwo.norma_tezy n where n.teza_id = t.id)""",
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
        ("Tezy poza wyszukiwaniem po znaczeniu — różnica wobec liczby punktów "
        "w kolekcji pod aliasem `tezy`"),
        # Do kolekcji nie wchodzą tezy oznaczone jako duplikat ani wstrzymane
        # decyzją 35 (`do_ponownej_ekstrakcji`), więc różnica liczona wobec
        # wszystkich tez pokazywałaby brak, którego nie ma.
        ("qdrant:tezy",
         """select count(*) from pismiennictwo.teza t
            where t.duplikat_do is null
              and not ('do_ponownej_ekstrakcji' = any(t.flagi))
              and length(btrim(coalesce(t.teza, ''))) >= 40"""),
        0,
    ),
    (
        "orzeczenie-bez-wektora",
        "wektory",
        KRYTYCZNA,
        ("Orzeczenia poza wyszukiwaniem po znaczeniu — różnica wobec liczby punktów "
        "w kolekcji pod aliasem `orzeczenia`"),
        # Wektor orzeczenia liczy się z jego treści, a treści w bazie nie ma —
        # dopóki nie wejdzie, ta pozycja mierzy zaległość wczytania, nie liczenia.
        ("qdrant:orzeczenia",
         """select count(*) from orzecznictwo.orzeczenie
            where duplikat_do is null"""),
        0,
    ),
    (
        "jednostka-bez-wektora",
        "wektory",
        WYSOKA,
        ("Jednostki w mocy i nieuchylone bez wektora — różnica wobec liczby punktów "
        "w kolekcji pod aliasem `przepisy`"),
        # Poprzednia postać tej pozycji odejmowała od liczby jednostek stałą 90043
        # wpisaną w zapytanie. Miara stała więc w miejscu niezależnie od tego, ile
        # punktów naprawdę jest w kolekcji, i liczyła wszystkie jednostki, także
        # uchylone, których wektorować nie ma po co. Liczbę punktów bierzemy teraz
        # z Qdranta, a jednostki zawężamy do tych, które wektor ma dostać.
        ("qdrant:przepisy",
         """select count(*) from akty.jednostka j
             join akty.akt a on a.id = j.akt_id
            where a.w_mocy and not j.uchylony"""),
        0,
    ),
    (
        "kolekcja-testowa-qdrant",
        "wektory",
        NISKA,
        ("Punkty w kolekcjach testowych Qdranta (`lex_przepisy_rozczl`, "
        "`lex_przepisy_trzy`) — do skasowania po decyzji o postaci wektora"),
        # Pozycja stała dotąd jako „poza-baza" z pustym zapytaniem, więc rejestr
        # o niej wspominał, ale niczego nie mierzył. Liczbę punktów da się
        # odczytać z Qdranta tak samo jak dla kolekcji produkcyjnych.
        "qdrant-suma:lex_przepisy_rozczl,lex_przepisy_trzy",
        0,
    ),
]


def punkty_kolekcji(nazwa: str) -> int:
    """Liczba punktów kolekcji Qdranta — po aliasie roli albo po nazwie własnej.

    Bez `requests`: środowisko `lex` ma psycopg i orjson, a nie klienta HTTP.
    Do jednego zapytania GET biblioteka standardowa wystarcza.
    """
    try:
        with urlopen(f"{QDRANT}/collections/{nazwa}", timeout=15) as odp:
            return int(json.load(odp)["result"]["points_count"])
    except HTTPError as blad:
        # Kolekcji jeszcze nie ma — to nie jest brak pomiaru, tylko zero punktów.
        # Inaczej pozycja „wszystko poza wyszukiwaniem" znikałaby z rejestru
        # dokładnie wtedy, gdy luka jest największa.
        if blad.code == 404:
            return 0
        raise


def zmierz(pol: psycopg.Connection) -> list[dict]:
    wyniki = []
    for klucz, obszar, waga, opis, sql, granica in POZYCJE:
        # Pozycja w postaci ("qdrant:<alias>", sql) mierzy różnicę: ile bytów
        # w bazie ma dostać wektor, minus ile punktów jest już w kolekcji.
        if isinstance(sql, str) and sql.startswith("qdrant-suma:"):
            try:
                wartosc = sum(punkty_kolekcji(n)
                              for n in sql.split(":", 1)[1].split(","))
                stan = ("w-toku" if granica is None
                        else ("domkniete" if wartosc <= granica else "otwarte"))
            except (URLError, OSError, ValueError, KeyError) as blad:
                wartosc, stan = None, f"niezmierzone: {blad.__class__.__name__}"
            wyniki.append({"klucz": klucz, "obszar": obszar, "waga": waga, "opis": opis,
                           "zmierzone": wartosc, "granica": granica, "stan": stan})
            continue
        if isinstance(sql, tuple):
            alias, sql_bytow = sql
            try:
                with pol.cursor() as kur:
                    kur.execute(sql_bytow)
                    bytow = kur.fetchone()[0]
                punktow = punkty_kolekcji(alias.split(":", 1)[1])
                wartosc = max(bytow - punktow, 0)
                stan = ("w-toku" if granica is None
                        else ("domkniete" if wartosc <= granica else "otwarte"))
            except (psycopg.Error, URLError, OSError, ValueError, KeyError) as blad:
                wartosc, stan = None, f"niezmierzone: {blad.__class__.__name__}"
                pol.rollback()
            wyniki.append({"klucz": klucz, "obszar": obszar, "waga": waga, "opis": opis,
                           "zmierzone": wartosc, "granica": granica, "stan": stan})
            continue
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
        (f"Pomiar: **{chwila}** · pozycji: **{len(wyniki)}** · "
        f"otwartych: **{sum(1 for w in wyniki if w['stan'] == 'otwarte')}**"),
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
