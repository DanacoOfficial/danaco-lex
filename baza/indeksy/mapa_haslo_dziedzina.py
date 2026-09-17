#!/usr/bin/env python3
"""Mapa hasel wydawcy na dziedziny prawa w ukladzie, ktory wskazal Operator.

Slownik ISAP jest plaski (2 476 hasel bez nadrzednosci), wiec pietro „dziedzina"
robimy sami. Uklad dziedzin bierzemy z serwisu, ktorego uzywa Operator — 31 pol,
nazwa w nazwe. Mapa stoi tutaj cala, jawnie: haslo rozpoznaje wzorzec nazwy,
wzorce czytane od najwezszego do najszerszego, pierwsze trafienie wygrywa,
`wyjatki` zdejmuja zachlannosc rdzenia (`sluzba cywilna` to nie prawo cywilne).

Haslo, ktorego zaden wzorzec nie rozpoznaje, zostaje **bez dziedziny** — jawna
luka jest lepsza od zgadywania. Mapa nie zmienia przypisania aktu do hasla.

    python3 baza/indeksy/mapa_haslo_dziedzina.py --raport
    python3 baza/indeksy/mapa_haslo_dziedzina.py --diagnoza
    python3 baza/indeksy/mapa_haslo_dziedzina.py --wykonaj
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import re
import unicodedata

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "mapa-haslo-dziedzina-2026-09-17"

# (kod, nazwa, wzorce, wyjatki) — kolejnosc ma znaczenie
DZIEDZINY: list[tuple[str, str, list[str], list[str]]] = [
    ("podatki", "Podatki", [
        "podat", "akcyz", "ordynacja podatkowa", "vat", "ryczalt", "danin",
        "oplata skarbowa", "opodatkowan", "ulgi podatkowe", "karne skarbowe",
    ], []),
    ("rachunkowosc", "Rachunkowość", [
        "rachunkow", "ksiegi handlowe", "sprawozdanie finansowe", "bilans",
        "biegly rewident", "audyt",
    ], []),
    ("banki", "Banki", [
        "bank", "kredyt", "pozyczk", "lichwa", "nbp", "pieniadz", "waluta",
        "kurs walut", "stopy procentowe", "karty platnicze", "oszczednos",
    ], []),
    ("ubezpieczenia-majatkowe", "Ubezpieczenia majątkowe i osobowe", [
        "ubezpieczenia majatkowe", "ubezpieczenia osobowe", "ubezpieczenia gospodarcze",
        "ubezpieczenia komunikacyjne", "zaklady ubezpiecze", "reasekuracj",
    ], []),
    ("zamowienia-publiczne", "Zamówienia publiczne", [
        "zamowienia publiczne", "przetarg", "koncesja na roboty",
    ], []),
    ("ochrona-danych", "Ochrona danych osobowych", [
        "dane osobowe", "ochrona danych", "informacje niejawne", "profilowanie",
    ], []),
    ("wlasnosc-intelektualna", "Własność intelektualna", [
        "prawa autorskie", "wlasnosc przemyslowa", "patent", "znaki towarowe",
        "wzory uzytkowe", "wynalaz", "prawo autorskie",
    ], []),
    ("bhp", "BHP", [
        "bezpieczenstwo i higiena", "bhp", "wypadki przy pracy", "choroby zawodowe",
        "czynniki szkodliwe",
    ], []),
    ("praca-ubezpieczenia", "Praca i ubezpieczenia społeczne", [
        "praca", "pracow", "pracodaw", "kodeks pracy", "czas pracy", "urlop",
        "wynagrodzen", "place", "zatrudnian", "zatrudnien", "bezroboc",
        "emerytur", "rent", "ubezpieczenia spoleczne", "skladk", "zus",
        "zasilk", "swiadczenia rodzinne", "zwiazki zawodowe", "uklady zbiorowe",
        "fundusz pracy", "uposazen", "odprawy", "swiadczenia pracownicze",
    ], ["wspolprac", "opracow"]),
    ("pomoc-spoleczna", "Pomoc społeczna", [
        "pomoc spoleczn", "opieka spoleczn", "niepelnosprawn", "kombatanc",
        "weterani", "bezdomn", "domy pomocy", "swiadczenia rodzinne", "alimentacyjn",
    ], []),
    ("zdrowie", "Zdrowie", [
        "zdrowi", "lecznic", "szpital", "aptek", "lek ", "leki", "farmaceut",
        "choroby", "epidem", "sanitarn", "ratownictwo medyczne", "krwiodawstw",
        "transplant", "uzdrowisk", "narodowy fundusz zdrowia",
    ], []),
    ("edukacja-nauka", "Edukacja i nauka", [
        "oswiat", "szkolnictw", "szkoly", "nauczyciel", "uczniow", "student",
        "nauk", "badania naukowe", "stopnie i tytuly", "instytuty", "przedszkol",
        "egzamin", "matur", "ksztalcen", "wychowanie",
    ], []),
    ("kultura-media", "Kultura, sztuka i media", [
        "kultur", "sztuk", "muze", "bibliotek", "teatr", "film", "zabytk",
        "radiofonia", "telewizj", "prasa", "media", "dziedzictwo narodowe",
    ], []),
    ("ochrona-srodowiska", "Ochrona środowiska", [
        "ochrona srodowisk", "ochrona przyrody", "odpad", "emisj", "powietrz",
        "haas", "halas", "rezerwat", "park narodowy", "parki krajobrazowe",
        "recykling", "gospodarka wodna", "wody", "zanieczyszcze", "klimat",
    ], []),
    ("rolnictwo-lesnictwo", "Rolnictwo i leśnictwo", [
        "rolnic", "rolnictw", "las", "lesnictw", "lesne", "zwierzet", "roslin",
        "weterynar", "rybolow", "ryback", "obszarow wiejskich", "plody rolne",
        "hodowl", "nasiennictw", "grunty rolne", "izby rolnicze",
    ], []),
    ("budownictwo-nieruchomosci", "Budownictwo i nieruchomości", [
        "budownictw", "budowlan", "nieruchomos", "grunt", "geodez", "kataster",
        "ksiegi wieczyste", "zagospodarowanie przestrzenne", "planowanie przestrzenne",
        "mieszkan", "lokal", "wywlaszcz", "spoldzielnie mieszkaniowe",
    ], []),
    ("infrastruktura", "Infrastruktura", [
        "transport", "drog", "kolej", "lotnic", "zegluga", "morsk", "port",
        "telekomunikac", "poczt", "energet", "gaz", "paliw", "gornict",
        "elektroenerget", "cieplownict", "wodociag", "komunikacj", "pojazd",
        "ruch drogowy", "autostrad",
    ], []),
    ("gospodarcze", "Gospodarcze i handlowe prawo", [
        "dzialalnosc gospodarcz", "przedsiebior", "spolk", "handel", "rynek",
        "konkurencj", "konsument", "koncesj", "licencj", "upadlos", "restruktur",
        "prywatyzacj", "eksport", "import", "cla", "clo", "celn", "turystyk",
        "uslugi", "produkcj", "przemysl", "gielda", "papiery wartosciowe",
        "obrot towarow", "umowy gospodarcze", "umowy handlowe",
    ], []),
    ("finanse", "Finanse", [
        "finans", "budzet", "oplat", "ceny", "taryf", "dotacj", "subwencj",
        "fundusz", "dochod", "wydatk", "zadluzeni", "obligacj", "wskaznik",
        "rezerw", "gospodarka finansowa", "srodki publiczne", "egzekucja administracyjna",
    ], []),
    ("spadki", "Spadki", ["spadk", "dziedziczen", "testament", "zachowek"], []),
    ("cywilne", "Cywilne prawo i postępowanie", [
        "cywiln", "wlasnosc", "zobowiazan", "umow", "najem", "dzierzaw",
        "hipotek", "zastaw", "notariusz", "komornic", "odszkodowan",
        "zadoscuczynien", "darowizn", "rodzin", "malzens", "alimen", "opiek",
        "przysposobien", "kuratel", "stan cywilny",
    ], ["sluzba cywilna", "obrona cywilna", "lotnictwo cywilne", "umowy miedzynarodow"]),
    ("karne", "Karne prawo i postępowanie", [
        "karn", "przestepstw", "wykrocze", "kara ", "kary", "areszt", "wiezien",
        "zaklady karne", "nieletni", "amnest", "ulaskaw", "recydyw", "narkotyk",
        "terroryz", "ekstradycj", "swiadek koronny", "przepadek", "resocjalizacj",
    ], []),
    ("wojsko-sluzby", "Wojsko, Policja i inne służby", [
        "wojsk", "zolnier", "obron", "policj", "straz", "abw", "agencja wywiadu",
        "sluzba wiezienna", "sluzba celna", "bezpieczenstwo panstwa", "kontyngent",
        "mobilizacj", "weterani dzialan", "bron, amunicj", "materialy wybuchow",
        "sluzba graniczna", "straz graniczna", "panstwowa straz pozarna",
    ], []),
    ("wymiar-sprawiedliwosci", "Wymiar sprawiedliwości i zawody prawnicze", [
        "sad", "sedzi", "prokurat", "adwokat", "radc", "notarial", "biegly",
        "lawnic", "trybunal", "koszty sadowe", "aplikac", "samorzad zawodow",
        "odpowiedzialnosc dyscyplinarn", "egzekucja sadowa", "mediacj",
    ], []),
    ("samorzad", "Samorząd terytorialny", [
        "samorzad terytorialn", "gmin", "powiat", "wojewodztw", "miast",
        "solectw", "zwiazki miedzygminne", "mienie komunalne", "referendum lokalne",
    ], []),
    ("konstytucyjne", "Prawo konstytucyjne", [
        "konstytuc", "sejm", "senat", "posl", "senator", "prezydent", "rada ministrow",
        "wybor", "referend", "obywatelstw", "prawa czlowieka", "partie polityczne",
        "mandat", "godlo", "hymn", "flaga", "ordery", "odznaczeni", "odznak",
        "stan wojenny", "stan wyjatkowy", "immunitet",
    ], []),
    ("miedzynarodowe", "Prawo międzynarodowe", [
        "umowy miedzynarodow", "ratyfikac", "unia europejsk", "wspolnot",
        "dyplomatyczn", "konsul", "traktat", "konwencj", "protokol",
        "wspolpraca miedzynarodow", "cudzoziemc", "uchodzc", "azyl", "wiza",
        "granic", "nato", "onz", "organizacje miedzynarodow", "zagranic",
    ], []),
    ("administracja-publiczna", "Administracja publiczna", [
        "administracja rzadow", "administracja panstwow", "naczelne i centralne",
        "ministrow", "urzedy", "sluzba cywilna", "organizacja i zakres dzialania",
        "regulamin organizacyjny", "statut", "komisje", "pelnomocnik rzadu",
        "informacja publiczna", "petycj", "skargi i wnioski", "archiw",
    ], []),
    ("administracyjne", "Administracyjne prawo i postępowanie", [
        "administrac", "postepowanie administracyjne", "zezwolen", "pozwolen",
        "rejestr", "ewidencj", "dokument", "dowod osobisty", "paszport",
        "meldun", "kontrol", "nadzor", "inspekcj", "kary pieniezne",
        "oplaty administracyjne", "decyzj", "zaswiadcze", "postepowanie egzekucyjne",
    ], []),
    ("varia", "Varia", [
        "rocznic", "uczczenie pamieci", "swiet", "numizmatyk", "monety",
        "nazwy miejscowosci", "czas urzedowy", "miary", "normalizacj",
        "statystyk", "sprostowanie", "porzadkowanie prawa", "programy wieloletnie",
    ], []),
]


def norma(tekst: str) -> str:
    t = unicodedata.normalize("NFKD", tekst.lower().replace("ł", "l").replace("Ł", "l"))
    return "".join(z for z in t if not unicodedata.combining(z))


@functools.lru_cache(maxsize=4096)
def _wzorzec(w: str) -> "re.Pattern[str]":
    # Wzorzec od POCZATKU wyrazu, nie gdziekolwiek w srodku. Bez tego `rodo`
    # lapie „naRODOwe" i „ochrona sRODOwiska" (11 976 aktow poszlo do ochrony
    # danych osobowych), a `sad` lapie „zaSADy". Rdzen nadal dziala na koncu:
    # `\bsad` trafia w „sady", „sadowy", ale juz nie w „zasady".
    return re.compile(r"\b" + re.escape(w))


def dopasowanie(nazwa: str) -> tuple[str, str] | None:
    n = norma(nazwa)
    for kod, _, wzorce, wyjatki in DZIEDZINY:
        if any(_wzorzec(x).search(n) for x in wyjatki):
            continue
        for w in wzorce:
            if _wzorzec(w).search(n):
                return kod, w
    return None


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raport", action="store_true")
    p.add_argument("--diagnoza", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()

    pol = psycopg.connect(DSN, autocommit=False)
    hasla = pol.execute(
        "SELECT kod, nazwa, aktow FROM wspolne.polka WHERE poziom='haslo' ORDER BY aktow DESC"
    ).fetchall()
    nazwy = {k: n for k, n, _, _ in DZIEDZINY}
    przypisane: dict[str, list] = {}
    nieprzypisane: list[tuple[str, int]] = []
    wg_wzorca: dict[tuple[str, str], list] = {}
    for kod, nazwa, aktow in hasla:
        d = dopasowanie(nazwa)
        if d is None:
            nieprzypisane.append((nazwa, aktow))
            continue
        przypisane.setdefault(d[0], []).append((kod, nazwa, aktow))
        wg_wzorca.setdefault(d, []).append((nazwa, aktow))

    if a.diagnoza:
        for (dz, wzorzec), wpisy in sorted(wg_wzorca.items(),
                                           key=lambda t: -sum(x for _, x in t[1]))[:25]:
            print(f"{sum(x for _, x in wpisy):7d} akt · {dz:26s} · '{wzorzec}' · "
                  + ", ".join(n for n, _ in wpisy[:5]))
        return 0

    wynik = {
        "hasel": len(hasla),
        "przypisanych": sum(len(v) for v in przypisane.values()),
        "nieprzypisanych": len(nieprzypisane),
        "aktow_przypisanych": sum(x for v in przypisane.values() for _, _, x in v),
        "aktow_nieprzypisanych": sum(x for _, x in nieprzypisane),
        "wg_dziedziny": {nazwy[d]: {"hasel": len(v), "aktow": sum(x for _, _, x in v)}
                         for d, v in sorted(przypisane.items(),
                                            key=lambda t: -sum(x for _, _, x in t[1]))},
    }
    if a.raport:
        wynik["nieprzypisane_najwieksze"] = [n for n, _ in nieprzypisane[:30]]

    if a.wykonaj:
        pol.execute("DELETE FROM wspolne.polka WHERE poziom IN ('galaz','dziedzina')")
        pol.execute("UPDATE wspolne.polka SET rodzic='krajowe-dziedziny' WHERE poziom='haslo'")
        pol.execute("INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, kolejnosc, bieg) "
                    "VALUES ('polka','prawo-krajowe','krajowe-galezie','Dziedziny (układ LEX)',0,%s) "
                    "ON CONFLICT (poziom, kod) DO UPDATE SET nazwa=excluded.nazwa", (BIEG,))
        for i, (d, wpisy) in enumerate(sorted(przypisane.items(),
                                              key=lambda t: -sum(x for _, _, x in t[1])), start=1):
            pol.execute("""INSERT INTO wspolne.polka (poziom, rodzic, kod, nazwa, aktow, kolejnosc, bieg)
                           VALUES ('dziedzina','krajowe-galezie',%s,%s,%s,%s,%s)
                           ON CONFLICT (poziom, kod) DO UPDATE SET aktow=excluded.aktow""",
                        (d, nazwy[d], sum(x for _, _, x in wpisy), i, BIEG))
            for kod_h, _, _ in wpisy:
                pol.execute("UPDATE wspolne.polka SET rodzic=%s WHERE poziom='haslo' AND kod=%s",
                            (d, kod_h))
        pol.execute("UPDATE wspolne.polka SET aktow=(SELECT count(*) FROM wspolne.polka d "
                    "WHERE d.poziom='dziedzina') WHERE kod='krajowe-galezie'")
        pol.execute("UPDATE wspolne.polka SET aktow=(SELECT count(*) FROM wspolne.polka h "
                    "WHERE h.poziom='haslo' AND h.rodzic='krajowe-dziedziny') "
                    "WHERE kod='krajowe-dziedziny'")
        pol.commit()
    else:
        pol.rollback()
    print(json.dumps(wynik, ensure_ascii=False, indent=1 if a.raport else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
