#!/usr/bin/env python3
"""Mapa hasel wydawcy na galezie prawa — pietro, ktorego wydawca nie prowadzi.

Slownik ISAP jest **plaski**: 2 476 hasel bez nadrzednosci. Zeby uzytkownik mogl
wejsc od „prawo cywilne" i schodzic w dol, ktos musi te hasla pogrupowac. Nie ma
tego u wydawcy i nie da sie tego z niego wyprowadzic — wiec robimy to sami,
**jawnie**: ponizej stoi cala mapa, haslo po hasle rozpoznawane wzorcem nazwy.

Zasady, ktore ta mapa trzyma:
  * wzorce sa czytane w kolejnosci od najwezszego do najszerszego; pierwsze
    trafienie wygrywa, wiec `podatek dochodowy` idzie do finansow, zanim ogolne
    `dochod` zdazy cokolwiek zlapac;
  * haslo, ktorego zaden wzorzec nie rozpoznaje, **nie dostaje galezi** i stoi
    w wykazie `nieprzypisane` — zgadywanie byloby gorsze niz jawna luka;
  * mapa nie zmienia przypisania aktu do hasla. Akt nalezy tam, gdzie wstawil go
    wydawca; my dokladamy tylko pietro nad haslami.

    python3 baza/indeksy/mapa_haslo_galaz.py --raport
    python3 baza/indeksy/mapa_haslo_galaz.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os
import re
import unicodedata

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "mapa-haslo-galaz-2026-09-17"

# Kolejnosc ma znaczenie: pierwszy pasujacy wzorzec przypisuje galaz.
LEKSYKON: list[tuple[str, list[str], list[str]]] = [
    ("karne", [
        "karn", "przestepstw", "wykrocze", "kara ", "kary", "areszt", "wiezien",
        "zaklady karne", "policj", "prokurat", "sluzba wiezienna", "nieletni",
        "amnest", "ulaskaw", "recydyw", "przemyt", "narkotyk", "dopalacz",
        "terroryz", "ekstradycj", "swiadek koronny", "przepadek",
        "bron, amunicj", "materialy wybuchow",
    ], []),
    ("rodzinne", [
        "rodzin", "malzens", "alimen", "opiek", "przysposobien", "macierzyn",
        "ojcostw", "dzieck", "dzieci", "kurator", "piecza", "wychowawcz",
    ], []),
    ("pracy-ubezpieczen", [
        "praca", "pracow", "pracodaw", "prawo pracy", "kodeks pracy", "czas pracy",
        "rynek pracy", "inspekcja pracy", "sady pracy", "prace ", "prac spolecz", "wynagrodzen", "place", "zatrudnien", "bezrobo", "urlop",
        "emerytur", "rent", "ubezpieczenia spoleczne", "skladk", "zus",
        "swiadczenia rodzinne", "zasilk", "bhp", "zwiazki zawodowe",
        "uklady zbiorowe", "staz", "szkolenie zawodowe", "wypadki przy pracy",
        "choroby zawodowe", "fundusz pracy", "minimalne wynagrodzenie",
    ], ["wspolprac", "opracow", "wspolpraca"]),
    ("miedzynarodowe-europejskie", [
        "umowy miedzynarodow", "ratyfikac", "unia europejsk", "wspolnot",
        "dyplomatyczn", "konsul", "traktat", "konwencj", "protokol",
        "wspolpraca miedzynarodow", "cudzoziemc", "uchodzc", "azyl", "wiza",
        "granic", "nato", "onz",
    ], []),
    ("finansowe-podatkowe", [
        "podat", "akcyz", "clo", "celn", "budzet", "finans", "oplat", "danin",
        "rachunkow", "ksiegow", "bank", "kredyt", "pozyczk", "papiery wartosciowe",
        "gielda", "waluta", "kurs walut", "stopy procentowe", "inflacj",
        "dotacj", "subwencj", "egzekucja administracyjna", "skarb panstwa",
        "vat", "ceny", "taryf", "marze", "rezerw", "obligacj", "fundusze",
        "wskaznik", "skladnik", "wplat", "dochod", "wydatk", "zadluzeni",
    ], []),
    ("gospodarcze", [
        "dzialalnosc gospodarcz", "przedsiebior", "spolk", "handel", "rynek",
        "konkurencj", "konsument", "zamowienia publiczne", "koncesj", "licencj",
        "energet", "gaz", "paliw", "gornict", "transport", "kolej", "lotnic",
        "zegluga", "morsk", "porty", "drog", "telekomunikac", "poczt", "budownictw",
        "nieruchomosc", "grunt", "geodez", "rolnictw", "rolnic", "lesnictw",
        "rybolow", "ryback", "weterynar", "zywnos", "turystyk", "uslugi",
        "inwestycj", "prywatyzacj", "upadlos", "restruktur", "przemysl",
        "produkcj", "eksport", "import", "przedsiebiorczos", "innowac",
    ], []),
    ("cywilne", [
        "cywiln", "wlasnosc", "spadk", "zobowiazan", "umow", "najem", "dzierzaw",
        "hipotek", "zastaw", "ksiegi wieczyste", "notariusz", "komornic",
        "postepowanie cywilne", "odszkodowan", "zadoscuczynien", "darowizn",
        "prawa autorskie", "wlasnosc przemyslowa", "patent", "znaki towarowe",
    ], ["sluzba cywilna", "obrona cywilna", "lotnictwo cywilne", "stan cywilny"]),
    ("konstytucyjne", [
        "konstytuc", "sejm", "senat", "posl", "senator", "prezydent", "rada ministrow",
        "wybor", "referend", "obywatelstw", "prawa czlowieka", "trybunal",
        "samorzad terytorialn", "gmin", "powiat", "wojewodztw", "miast", "region",
        "sady powszechne", "sady okregowe", "sady apelacyjne", "sady rejonowe",
        "sady wojskowe", "sady administracyjne", "ministrow", "komisje",
        "organizacja i zakres dzialania", "regulamin organizacyjny",
        "powszechny obowiazek obrony", "uczczenie pamieci", "monety", "numizmatyk",
        "administracji", "organy administracji", "wojsko", "obrona", "bezpieczenstwo panstwa",
        "stan wojenny", "stan wyjatkowy", "godlo", "hymn", "flaga", "ordery",
        "odznaczenia", "odznak", "rocznic", "swieta", "mandat",
    ], []),
    ("zawodowe-dyscyplinarne", [
        "adwokat", "radc", "notarial", "lekarz", "pielegniar", "aptekar",
        "architekt", "inzynier", "biegly rewident", "doradca podatkowy",
        "rzecznik patentowy", "samorzad zawodow", "odpowiedzialnosc dyscyplinarn",
        "sedzi", "prokurator", "kwalifikacje", "egzamin", "aplikac", "zawod",
        "stopnie i tytuly naukowe", "uposazen", "stanowiska", "mianowan",
    ], []),
    ("administracyjne", [
        "administrac", "postepowanie administracyjne", "zezwolen", "pozwolen",
        "rejestr", "ewidencj", "dokument", "dowod osobisty", "paszport",
        "meldun", "ochrona srodowisk", "ochrona przyrody", "odpad", "woda",
        "gospodarka wodna", "powietrz", "hala", "oswiata", "wychowanie",
        "szkolnictw", "nauka", "kultur", "zabytk", "sport", "zdrowi",
        "lecznic", "szpital", "apteki", "pomoc spoleczn", "opieka zdrowotna",
        "statyst", "informacja publiczna", "dane osobowe", "archiw",
        "radiofonia", "telewizj", "media", "kontrol", "nadzor", "inspekcj",
        "planowanie", "zagospodarowanie", "program", "fundusz celowy",
        "swiadczenia", "pomoc finansow", "dofinansowanie", "statut",
        "informatyzacj", "systemy teleinformatyczne", "komunikacj", "formularz",
        "sprawozdawczos", "sprostowanie", "status", "osobowosc prawna",
        "niepelnosprawn", "choroby zakazne", "ratownict", "zwierzet", "roslin",
        "badawczo-rozwojow", "instytuty naukow", "porzadkowanie prawa",
        "pojazdy", "obszarow wiejskich", "waloryzacj", "stawki", "towar",
        "ubezpieczeni", "organizacje miedzynarodow", "ochrona",
    ], []),
]


def norma(tekst: str) -> str:
    # NFKD nie rozklada „ł" — bez tej podmiany „dzialalnosc" nigdy nie trafia
    # w „działalność" i mapa gubi kilkaset hasel.
    t = unicodedata.normalize("NFKD", tekst.lower().replace("ł", "l").replace("Ł", "l"))
    return "".join(z for z in t if not unicodedata.combining(z))


def galaz_dla(nazwa: str) -> str | None:
    return (dopasowanie(nazwa) or (None, None))[0]


def dopasowanie(nazwa: str) -> tuple[str, str] | None:
    """(galaz, wzorzec, ktory zadzialal) — do diagnozy, ktory wzorzec co lapie.

    Wyjatki galezi zdejmuja zachlannosc rdzenia: „wspolpraca zagraniczna" nie jest
    prawem pracy, choc niesie w sobie „prac".
    """
    n = norma(nazwa)
    for kod, wzorce, wyjatki in LEKSYKON:
        if any(x in n for x in wyjatki):
            continue
        for w in wzorce:
            if w in n:
                return kod, w
    return None


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raport", action="store_true")
    p.add_argument("--diagnoza", action="store_true",
                   help="ktory wzorzec ile hasel zlapal i jakie — do polowania na zachlannosc")
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()

    pol = psycopg.connect(DSN, autocommit=False)
    hasla = pol.execute(
        "SELECT kod, nazwa, aktow FROM wspolne.polka WHERE poziom='haslo' ORDER BY aktow DESC"
    ).fetchall()
    przypisane: dict[str, list] = {}
    nieprzypisane: list[tuple[str, int]] = []
    for kod, nazwa, aktow in hasla:
        g = galaz_dla(nazwa)
        if g is None:
            nieprzypisane.append((nazwa, aktow))
        else:
            przypisane.setdefault(g, []).append((kod, nazwa, aktow))

    wynik = {
        "hasel": len(hasla),
        "przypisanych": sum(len(v) for v in przypisane.values()),
        "nieprzypisanych": len(nieprzypisane),
        "aktow_przypisanych": sum(a for v in przypisane.values() for _, _, a in v),
        "aktow_nieprzypisanych": sum(a for _, a in nieprzypisane),
        "wg_galezi": {g: {"hasel": len(v), "aktow": sum(a for _, _, a in v)}
                      for g, v in sorted(przypisane.items())},
    }
    if a.diagnoza:
        wg_wzorca: dict[tuple[str, str], list] = {}
        for kod, nazwa, aktow in hasla:
            d = dopasowanie(nazwa)
            if d:
                wg_wzorca.setdefault(d, []).append((nazwa, aktow))
        pozycje = sorted(wg_wzorca.items(), key=lambda t: -sum(a for _, a in t[1]))
        for (galaz, wzorzec), wpisy in pozycje[:25]:
            print(f"{sum(a for _, a in wpisy):7d} akt · {galaz:28s} · '{wzorzec}' · "
                  + ", ".join(n for n, _ in wpisy[:6]))
        return 0

    if a.raport:
        wynik["nieprzypisane_najwieksze"] = [n for n, _ in nieprzypisane[:40]]
        print(json.dumps(wynik, ensure_ascii=False, indent=1))
        return 0

    if a.wykonaj:
        pol.execute("DELETE FROM wspolne.polka WHERE poziom = 'galaz'")
        pol.execute("INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, kolejnosc, bieg) "
                    "VALUES ('polka','prawo-krajowe','krajowe-galezie','Gałęzie prawa',0,%s) "
                    "ON CONFLICT (poziom, kod) DO NOTHING", (BIEG,))
        for g, wpisy in przypisane.items():
            nazwa = pol.execute("SELECT nazwa FROM wspolne.galaz WHERE kod=%s", (g,)).fetchone()[0]
            pol.execute("""INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
                           VALUES ('galaz','krajowe-galezie',%s,%s,%s,0,%s)
                           ON CONFLICT (poziom, kod) DO UPDATE SET aktow = excluded.aktow""",
                        (g, nazwa, sum(a for _, _, a in wpisy), BIEG))
            for kod_h, nazwa_h, aktow_h in wpisy:
                pol.execute("""UPDATE wspolne.polka SET rodzic = %s
                                WHERE poziom='haslo' AND kod = %s""", (g, kod_h))
        pol.commit()
    print(json.dumps(wynik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
