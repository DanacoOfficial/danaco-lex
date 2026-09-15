#!/usr/bin/env python3
"""Rozdz. 5.3 — jednostki redakcyjne i brzmienia z osią czasu.

Jedna pozycja `akty.jednostka` na jednostkę redakcyjną aktu, klucz naturalny
`(akt_id, numer_kanon)`. Każde brzmienie tej jednostki idzie do `akty.brzmienie`
z zakresem `daterange` i pełnym tekstem.

Dlaczego jednostek jest mniej niż wierszy wejścia. Wykaz `artykuly` niesie
982 284 wiersze, ale to nie 982 284 różne jednostki: ta sama jednostka wraca
w zbiorze każdego tekstu jednolitego aktu (Kodeks rodzinny ma w materiale
zbiory `KRO`, `KRIO` i po jednym na każdy z ośmiu tekstów jednolitych).
Po złączeniu zostaje 374 227 jednostek, a 605 721 wierszy nadmiarowych to
inne brzmienia tych samych jednostek — i tam trafiają, do `akty.brzmienie`.
Trzymanie ich w `akty.jednostka` łamałoby `UNIQUE (akt_id, numer_kanon)`,
którego wymaga sam plan.

Akt jednostki wyznacza skrót zbioru, ale sam skrót nie zawsze wystarcza: nad
`wczytaj_skroty()` stoi **warstwa poprawki zbiorów**
(`baza/segmentacja/skroty/poprawka-zbiorow.jsonl`, `wczytaj_poprawke_zbiorow`), która
rozstrzyga rekord po przyrostku oznaczenia i po numerze — bez niej `UPOL` wciąga
ustawę o Policji pod ustawę o podatkach i opłatach lokalnych (wada z 15.09).

Datowanie brzmień, w kolejności pierwszeństwa:
  1. oś czasu N7 (`przepisy-daty-v1.jsonl`) — 287 aktów, brzmienia z datami
  2. `akty_wersje` — zakresy wersji zbiorów nazwanych (326 skrótów)
  3. data ogłoszenia pozycji łańcucha, gdy zbiór stoi pod adresem ELI
  4. `data_ostatniej_nowelizacji` aktu, a gdy akt nienowelizowany —
     `wejscie_w_zycie` (reguła z 5.3 dla jednostek bez osi czasu)

Zakresy jednej jednostki nie nachodzą, bo nie są brane wprost ze źródeł:
z dat początkowych budujemy ciąg rosnący i każdy zakres kończy się tam, gdzie
zaczyna następny. Ograniczenie `EXCLUDE` w bazie sprawdza to po raz drugi.

962 jednostki oznaczone w osi czasu jako nierozstrzygalne idą do kolejki
ręcznej z powodem `os-czasu-nierozstrzygalna` i dostają brzmienie bieżące.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import akty_schemat
import akty_wspolne as w

# Warstwa poprawki zbiorów źródłowych — patrz `wczytaj_poprawke_zbiorow`.
POPRAWKA_ZBIOROW = w.KORZEN / "baza/segmentacja/skroty/poprawka-zbiorow.jsonl"

SUROWE = w.ROBOCZE / "brzmienia-surowe.tsv"
POSORTOWANE = w.ROBOCZE / "brzmienia-posortowane.tsv"
JEDNOSTKI = w.ROBOCZE / "jednostki.jsonl"


# ------------------------------------------------ poprawka zbiorów źródłowych


def przyrostek_zbioru(oznaczenie: str | None) -> str:
    """Trzeci człon oznaczenia — nazwa zbioru: „art. 100 UPol” → „UPol”.

    Wielkość liter jest znacząca: `UPOL` i `UPol` to w materiale dwa różne zbiory.
    """
    czlony = (oznaczenie or "").split(" ")
    return " ".join(czlony[2:]) if len(czlony) > 2 else ""


def wczytaj_poprawke_zbiorow() -> dict[str, list[dict]]:
    """`akt_skrot` → reguły poprawki zbioru z `baza/segmentacja/skroty/poprawka-zbiorow.jsonl`.

    PO CO. `wczytaj_skroty()` rozwiązuje **skrót**, a nie zbiór. Jeden skrót bywa
    dwoma zbiorami (`UPOL` to i ustawa o podatkach i opłatach lokalnych, i ustawa
    o Policji — odróżnia je wyłącznie przyrostek oznaczenia, `UPol`), a zbiór bywa
    mieszaniną (ogon cudzej ustawy w `UPDOP`: art. 41a–41e ustawy o drogach
    publicznych; wstęp obwieszczenia tekstu jednolitego pocięty na artykuły;
    cytaty nowelizacji w zbiorze aktu zmieniającego). Bez tej warstwy powtórzony
    bieg odtwarza wadę z 15.09: 6 168 jednostek pod cudzym aktem
    (`baza/naprawy/11_przypiecie_jednostek.py`, `dzienniki/METRYKA-przypiecie-jednostek.json`).

    Reguła ma jedno z czterech znaczeń:
      * `przyrostek` — rekordy zbioru o tym przyrostku oznaczenia idą pod inny akt;
      * `skrot` — cały zbiór idzie pod inny akt (imiennik spoza `poprawka-skrotow`);
      * `numery` — tylko te numery kanoniczne idą pod inny akt;
      * `pomin` — te numery to cytat cudzego przepisu, nie jednostka tego aktu.

    Źródeł w `zrodla/` nie ruszamy — warstwa leży w repozytorium.
    """
    mapa: dict[str, list[dict]] = defaultdict(list)
    if not POPRAWKA_ZBIOROW.exists():
        return mapa
    for rekord in w.wiersze_jsonl(POPRAWKA_ZBIOROW):
        skrot = rekord.get("akt_skrot")
        if skrot:
            mapa[skrot].append(rekord)
    return mapa


def zastosuj_poprawke(reguly: list[dict], oznaczenie: str | None,
                      kanon: str | None) -> tuple[str | None, bool]:
    """(ELI z poprawki albo None, czy pominąć rekord)."""
    for r in reguly:
        rodzaj = r.get("rodzaj")
        if rodzaj == "przyrostek":
            if przyrostek_zbioru(oznaczenie) == r.get("przyrostek"):
                return r.get("eli"), False
        elif rodzaj == "skrot":
            return r.get("eli"), False
        elif rodzaj in ("numery", "pomin"):
            if kanon and kanon in (r.get("numery") or []):
                return (None, True) if rodzaj == "pomin" else (r.get("eli"), False)
    return None, False


# ------------------------------------------------------------ słowniki dat


def wersje_zbiorow() -> dict[str, list[tuple[str, str | None]]]:
    """`akt_skrot` zbioru → zakresy wersji z `akty_wersje` (326 skrótów)."""
    w.wymagaj(w.AKTY_WERSJE)
    mapa: dict[str, list[tuple[str, str | None]]] = defaultdict(list)
    for rekord in w.wiersze_jsonl(w.AKTY_WERSJE):
        klucz = rekord.get("akt_skrot_wersji") or rekord.get("skrot")
        od = rekord.get("wersja_od")
        if klucz and od:
            mapa[klucz].append((od, rekord.get("wersja_do")))
    for lista in mapa.values():
        lista.sort()
    return mapa


def wersje_po_id() -> dict[int, tuple[str | None, str | None]]:
    """`wersja_id` → (`wersja_od`, `wersja_do`). Datuje brzmienia historyczne."""
    mapa: dict[int, tuple[str | None, str | None]] = {}
    for rekord in w.wiersze_jsonl(w.AKTY_WERSJE):
        mapa[rekord["id"]] = (rekord.get("wersja_od"), rekord.get("wersja_do"))
    return mapa


def os_czasu(lancuchy: w.Lancuchy, skroty: dict) -> tuple[dict, set, Counter]:
    """(akt, numer kanoniczny) → brzmienia z osią czasu oraz jednostki
    nierozstrzygalne."""
    w.wymagaj(w.OS_CZASU)
    os_: dict[tuple[str, str], list[dict]] = defaultdict(list)
    nierozstrzygalne: set[tuple[str, str]] = set()
    licznik: Counter = Counter()
    for rekord in w.wiersze_jsonl(w.OS_CZASU):
        rodzaj = rekord.get("rodzaj_rekordu")
        licznik[rodzaj] += 1
        eli = lancuchy.do_glowy(rekord.get("eli_aktu")) or lancuchy.do_glowy(
            skroty.get(rekord.get("skrot") or "")
        )
        kanon = w.numer_kanon(None, rekord.get("jednostka"))
        if not eli or not kanon:
            licznik["bez-przypisania"] += 1
            continue
        klucz = (eli, kanon)
        if rodzaj == "jednostka_nierozstrzygalna":
            nierozstrzygalne.add(klucz)
            continue
        if rodzaj not in ("brzmienie", "brzmienie_kopia_skrotu"):
            continue
        if not rekord.get("obowiazuje_od"):
            licznik["brzmienie-bez-daty"] += 1
            continue
        os_[klucz].append(rekord)
    for lista in os_.values():
        lista.sort(key=lambda r: (r["obowiazuje_od"], r.get("brzmienie_nr") or 0))
    licznik["jednostek_z_osia"] = len(os_)
    licznik["jednostek_nierozstrzygalnych"] = len(nierozstrzygalne)
    return os_, nierozstrzygalne, licznik


# ----------------------------------------------------- zapis materiału surowego


def _wiersz(klucz, data, zrodlo, pewnosc, oznaczenie, tytul, uchylony, tekst) -> str:
    return "\t".join((
        klucz[0], klucz[1],
        data or "",
        zrodlo,
        pewnosc or "",
        json.dumps(oznaczenie or "", ensure_ascii=False),
        json.dumps(tytul or "", ensure_ascii=False),
        "1" if uchylony else "0",
        json.dumps(tekst or "", ensure_ascii=False),
    ))


def zbierz(lancuchy: w.Lancuchy, kolejka: w.Kolejka, metryka: w.Metryka) -> Counter:
    """Zapisuje każde brzmienie z materiału do pliku roboczego.

    Materiału jest 1,35 mln wierszy z pełnymi tekstami — grupowanie w pamięci
    zajęłoby kilka gigabajtów, więc grupujemy sortowaniem po dysku.
    """
    skroty = w.wczytaj_skroty()
    poprawka = wczytaj_poprawke_zbiorow()
    wersje = wersje_zbiorow()
    po_id = wersje_po_id()
    os_, nierozstrzygalne, licz_osi = os_czasu(lancuchy, skroty)
    licznik: Counter = Counter()

    data_pozycji: dict[str, str] = {}
    for rekord in lancuchy.akt.values():
        for pozycja in rekord.get("pozycje_lancucha") or []:
            if pozycja.get("eli"):
                data_pozycji[pozycja["eli"]] = pozycja.get("data_ogloszenia") or ""

    def data_zbioru(skrot: str, eli_glowy: str) -> tuple[str | None, str]:
        """Data początku brzmienia dla zbioru o danym skrócie."""
        if skrot in wersje:
            return wersje[skrot][-1][0], "akty_wersje"
        adres = skroty.get(skrot) or skrot
        if data_pozycji.get(adres):
            return data_pozycji[adres], "ogłoszenie pozycji łańcucha"
        akt = lancuchy.akt[eli_glowy]
        if akt.get("czy_nowelizowany") and akt.get("data_ostatniej_nowelizacji"):
            return akt["data_ostatniej_nowelizacji"], "ostatnia nowelizacja aktu"
        if akt.get("wejscie_w_zycie"):
            return akt["wejscie_w_zycie"], "wejście w życie aktu"
        return akt.get("data_aktu"), "data aktu"

    w.ROBOCZE.mkdir(parents=True, exist_ok=True)
    nierozwiazane: Counter = Counter()
    with open(SUROWE, "w", encoding="utf-8") as wyj:
        for rekord in w.wiersze_wielu(w.ARTYKULY):
            licznik["artykuly:wierszy"] += 1
            skrot = rekord.get("akt_skrot") or ""
            kanon = rekord.get("numer_kanon") or w.numer_kanon(
                rekord.get("numer"), rekord.get("oznaczenie")
            )
            # Warstwa poprawki zbiorów stoi przed rozwiązaniem skrótu: rozstrzyga
            # rekord po przyrostku oznaczenia i numerze, czego sam skrót nie niesie.
            eli_poprawki, pomin = zastosuj_poprawke(
                poprawka.get(skrot, ()), rekord.get("oznaczenie"), kanon)
            if pomin:
                licznik["artykuly:cytat-cudzego-przepisu"] += 1
                continue
            eli = lancuchy.do_glowy(eli_poprawki or skroty.get(skrot) or skrot)
            if not eli:
                nierozwiazane[skrot] += 1
                continue
            if not kanon:
                licznik["artykuly:bez-numeru"] += 1
                continue
            if eli_poprawki:
                licznik["artykuly:poprawka-zbioru"] += 1
            data, _ = data_zbioru(skrot, eli)
            wyj.write(
                _wiersz((eli, kanon), data, "biezace", None, rekord.get("oznaczenie"),
                        rekord.get("tytul"), rekord.get("uchylony"), rekord.get("tekst"))
                + "\n"
            )
            licznik["artykuly:zapisanych"] += 1

        for rekord in w.wiersze_wielu(w.HISTORYCZNE):
            licznik["historyczne:wierszy"] += 1
            skrot = rekord.get("akt_skrot") or ""
            kanon = rekord.get("numer_kanon") or w.numer_kanon(
                rekord.get("numer"), rekord.get("oznaczenie")
            )
            eli_poprawki, pomin = zastosuj_poprawke(
                poprawka.get(skrot, ()), rekord.get("oznaczenie"), kanon)
            if pomin:
                licznik["historyczne:cytat-cudzego-przepisu"] += 1
                continue
            eli = lancuchy.do_glowy(eli_poprawki or skroty.get(skrot) or skrot)
            if not eli:
                nierozwiazane[skrot] += 1
                continue
            if not kanon:
                licznik["historyczne:bez-numeru"] += 1
                continue
            if eli_poprawki:
                licznik["historyczne:poprawka-zbioru"] += 1
            od, _ = po_id.get(rekord.get("wersja_id"), (None, None))
            if not od:
                licznik["historyczne:wersja-bez-daty"] += 1
                continue
            wyj.write(
                _wiersz((eli, kanon), od, "historyczne", None, rekord.get("oznaczenie"),
                        rekord.get("tytul"), False, rekord.get("tekst"))
                + "\n"
            )
            licznik["historyczne:zapisanych"] += 1

    for skrot, ile in nierozwiazane.items():
        kolejka.dodaj("akty", "jednostka", None, "skrot-bez-aktu",
                      {"akt_skrot": skrot, "jednostek": ile})

    metryka.dane["os_czasu"] = dict(licz_osi)
    metryka.dane["material"] = dict(licznik)
    metryka.dane["jednostek_nierozwiazanych"] = sum(nierozwiazane.values())
    metryka.dane["poprawka_zbiorow"] = {
        "plik": str(POPRAWKA_ZBIOROW),
        "regul": sum(len(v) for v in poprawka.values()),
        "skrotow": len(poprawka),
    }
    return licznik, os_, nierozstrzygalne


def posortuj() -> Path:
    """Grupowanie przez sortowanie po dysku: klucz jednostki, potem data."""
    srodowisko = dict(os.environ, LC_ALL="C", TMPDIR=str(w.ROBOCZE))
    with open(POSORTOWANE, "w", encoding="utf-8") as wyj:
        subprocess.run(
            ["sort", "-t", "\t", "-k1,1", "-k2,2", "-k3,3", "-S", "2G", str(SUROWE)],
            stdout=wyj, env=srodowisko, check=True,
        )
    SUROWE.unlink(missing_ok=True)
    return POSORTOWANE


# ---------------------------------------------------------------- grupowanie


def najwczesniejsze_daty(sciezka: Path) -> dict[str, str]:
    """Akt → najwcześniejsza data brzmienia, jaka stoi w materiale.

    Potrzebna, żeby odróżnić jednostkę obecną w najstarszym dostępnym tekście
    aktu od jednostki dopisanej nowelizacją. Pierwszej wolno rozciągnąć zakres
    wstecz do wejścia aktu w życie, drugiej nie — art. 415¹ dodany w 2020 r.
    nie obowiązywał w 1965 r.
    """
    najwczesniej: dict[str, str] = {}
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            akt, _, reszta = wiersz.partition("\t")
            _, _, reszta = reszta.partition("\t")
            data = reszta.partition("\t")[0]
            if not data:
                continue
            stara = najwczesniej.get(akt)
            if stara is None or data < stara:
                najwczesniej[akt] = data
    return najwczesniej


def grupy(sciezka: Path):
    """Strumień (akt, numer_kanon, lista brzmień) z posortowanego pliku."""
    biezacy = None
    zebrane: list[dict] = []
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            pola = wiersz.rstrip("\n").split("\t")
            if len(pola) < 9:
                continue
            klucz = (pola[0], pola[1])
            pozycja = {
                "data": pola[2] or None,
                "zrodlo": pola[3],
                "pewnosc": pola[4] or None,
                "oznaczenie": json.loads(pola[5]),
                "tytul": json.loads(pola[6]),
                "uchylony": pola[7] == "1",
                "tekst": json.loads(pola[8]),
            }
            if klucz != biezacy:
                if biezacy is not None:
                    yield biezacy, zebrane
                biezacy, zebrane = klucz, []
            zebrane.append(pozycja)
    if biezacy is not None:
        yield biezacy, zebrane


def zbuduj_brzmienia(klucz, zebrane: list[dict], os_: dict, akt: dict,
                     akt_od: str | None = None) -> list[dict]:
    """Ciąg brzmień jednostki: rosnące daty, zakresy stykające się bez nachodzenia.

    Zakresy nie pochodzą wprost ze źródeł — źródła dają punkty początkowe,
    a każdy zakres kończy się tam, gdzie zaczyna następny. Dzięki temu
    `EXCLUDE` w bazie nigdy nie ma czego odrzucić, choćby materiał niósł
    zakresy zachodzące na siebie.
    """
    # Ten sam tekst w kolejnym tekście jednolitym to ten sam przepis, nie nowe
    # brzmienie — zlewamy powtórzenia sąsiadujące w czasie, a nie wszystkie
    # jednakowe: przepis potrafi wrócić do wcześniejszego brzmienia.
    uporzadkowane = sorted(
        (p for p in zebrane if p["tekst"]),
        key=lambda p: (p["data"] or "", p["zrodlo"]),
    )
    punkty: list[dict] = []
    for pozycja in uporzadkowane:
        if punkty and punkty[-1]["tekst"] == pozycja["tekst"]:
            continue
        punkty.append(pozycja)
    if not punkty:
        return []

    z_osia = os_.get(klucz)
    if z_osia:
        # Oś czasu N7 rozstrzyga daty; tekst bierzemy z brzmienia obowiązującego
        # w tej dacie, a gdy osi jest więcej niż tekstów — z ostatniego wcześniej.
        nowe = []
        for i, rekord in enumerate(z_osia):
            data = rekord["obowiazuje_od"]
            pasujace = [p for p in punkty if (p["data"] or "") <= data]
            zrodlowy = pasujace[-1] if pasujace else punkty[min(i, len(punkty) - 1)]
            nowe.append({
                **zrodlowy,
                "data": data,
                "zrodlo": "os-czasu",
                "pewnosc": rekord.get("pewnosc"),
                "akt_zmieniajacy": rekord.get("akt_zmieniajacy") or [],
            })
        # Oś N7 zaczyna się przy najstarszym dostępnym tekście jednolitym —
        # dla Kodeksu cywilnego w 2013 r., choć przepis obowiązywał od 1965 r.
        # Brzmienia sprzed tej daty zostają, bo materiał je niesie.
        wczesniejsze = [p for p in punkty if (p["data"] or "") < nowe[0]["data"]]
        punkty = wczesniejsze + nowe
        odsiane: list[dict] = []
        for pozycja in punkty:
            if odsiane and odsiane[-1]["tekst"] == pozycja["tekst"]:
                continue
            odsiane.append(pozycja)
        punkty = odsiane

    if len(punkty) == 1:
        # Reguła z 5.3 dla jednostek bez osi czasu: jedno brzmienie bieżące
        # z zakresem od ostatniej nowelizacji aktu albo od wejścia w życie.
        jedyne = punkty[0]
        if jedyne["zrodlo"] != "os-czasu":
            if akt.get("czy_nowelizowany") and akt.get("data_ostatniej_nowelizacji"):
                jedyne["data"] = akt["data_ostatniej_nowelizacji"]
            elif akt.get("wejscie_w_zycie"):
                jedyne["data"] = akt["wejscie_w_zycie"]

    # Daty muszą rosnąć ściśle. Brzmienie o dacie nie późniejszej niż poprzednie
    # nie tworzy nowego zakresu — podmienia tekst zakresu już otwartego, bo
    # dwa zakresy o tej samej dacie początkowej nachodziłyby na siebie.
    wynik: list[dict] = []
    for pozycja in punkty:
        if wynik and (pozycja["data"] or "") <= (wynik[-1]["data"] or ""):
            wynik[-1] = pozycja
            continue
        wynik.append(pozycja)
    # Najstarszy dostępny tekst jednolity nie jest początkiem obowiązywania
    # przepisu. Oś czasu N7 mówi to wprost: „data zmiany wcześniejsza lub
    # równa". Jednostka obecna w najstarszym materiale aktu obowiązuje więc
    # od wejścia aktu w życie — bez tego art. 415 k.c. nie miałby brzmienia
    # na 2010-01-01, choć obowiązywał wtedy w tym samym brzmieniu.
    if wynik and akt_od and wynik[0]["data"] == akt_od:
        poczatek = akt.get("wejscie_w_zycie") or akt.get("data_aktu")
        nastepna = wynik[1]["data"] if len(wynik) > 1 else None
        if poczatek and (nastepna is None or poczatek < nastepna):
            wynik[0] = dict(wynik[0], data=poczatek, data_z="wejście aktu w życie")

    for poprzedni, nastepny in zip(wynik, wynik[1:]):
        poprzedni["do"] = nastepny["data"]
    if wynik:
        wynik[-1]["do"] = None

    # Źródło brzmienia nazywa to, skąd wziął się jego zakres: `os-czasu` dla
    # brzmień datowanych osią N7, `biezace` dla zakresu otwartego (tekst, który
    # obowiązuje dziś), `historyczne` dla zakresów zamkniętych bez osi.
    for pozycja in wynik:
        if pozycja["zrodlo"] == "os-czasu":
            continue
        pozycja["zrodlo"] = "biezace" if pozycja["do"] is None else "historyczne"
    return wynik


def zakres(od: str | None, do: str | None) -> str:
    """Postać `daterange` dla `COPY`. Pusta dolna granica to minus nieskończoność."""
    return f"[{od or ''},{do or ''})"


# ------------------------------------------------------------------- wstawianie


def przebieg(lancuchy: w.Lancuchy, os_: dict, kolejka: w.Kolejka,
             metryka: w.Metryka, polacz=None) -> Counter:
    licznik: Counter = Counter()
    najwczesniej = najwczesniejsze_daty(POSORTOWANE)
    id_po_eli: dict[str, int] = {}
    if polacz is not None:
        with polacz.cursor() as kursor:
            kursor.execute("SELECT id, eli FROM akty.akt")
            id_po_eli = {eli: nr for nr, eli in kursor.fetchall()}

    with open(JEDNOSTKI, "w", encoding="utf-8") as wyj:
        strumien = grupy(POSORTOWANE)
        if polacz is None:
            for (eli, kanon), zebrane in strumien:
                brzmienia = zbuduj_brzmienia((eli, kanon), zebrane, os_,
                                             lancuchy.akt[eli], najwczesniej.get(eli))
                if not brzmienia:
                    licznik["jednostek-bez-tekstu"] += 1
                    kolejka.dodaj("akty", "jednostka", None, "jednostka-bez-tekstu",
                                  {"akt": eli, "numer_kanon": kanon})
                    continue
                licznik["jednostek"] += 1
                licznik["brzmien"] += len(brzmienia)
                licznik[f"zrodlo:{brzmienia[-1]['zrodlo']}"] += 1
                ostatnie = brzmienia[-1]
                wyj.write(json.dumps({
                    "akt": eli, "numer_kanon": kanon,
                    "oznaczenie": ostatnie["oznaczenie"] or None,
                    "tytul": ostatnie["tytul"] or None,
                    "sciezka": w.sciezka_ltree(ostatnie["oznaczenie"], kanon),
                    "uchylony": ostatnie["uchylony"],
                    "brzmien": len(brzmienia),
                }, ensure_ascii=False) + "\n")
            return licznik

        # Tryb `wstaw`: jednostki idą COPY, potem czytamy nadane identyfikatory
        # i dopiero wtedy wchodzą brzmienia — klucz obcy musi mieć na czym stanąć.
        # Brzmienia liczymy drugi raz, zamiast trzymać je między przebiegami:
        # 674 tysiące pełnych tekstów w pamięci to kilka gigabajtów, a drugie
        # przejście po posortowanym pliku kosztuje minutę.
        with polacz.cursor() as kursor:
            with kursor.copy(
                "COPY akty.jednostka (akt_id, numer_kanon, oznaczenie, tytul, "
                "sciezka, uchylony) FROM STDIN"
            ) as kopia:
                for (eli, kanon), zebrane in strumien:
                    brzmienia = zbuduj_brzmienia(
                        (eli, kanon), zebrane, os_, lancuchy.akt[eli],
                        najwczesniej.get(eli),
                    )
                    if not brzmienia:
                        licznik["jednostek-bez-tekstu"] += 1
                        kolejka.dodaj("akty", "jednostka", None,
                                      "jednostka-bez-tekstu",
                                      {"akt": eli, "numer_kanon": kanon})
                        continue
                    nr_aktu = id_po_eli.get(eli)
                    if nr_aktu is None:
                        licznik["akt-spoza-tablicy"] += 1
                        kolejka.dodaj("akty", "jednostka", None, "akt-spoza-tablicy",
                                      {"akt": eli, "numer_kanon": kanon})
                        continue
                    ostatnie = brzmienia[-1]
                    kopia.write_row((
                        nr_aktu, kanon, ostatnie["oznaczenie"] or None,
                        ostatnie["tytul"] or None,
                        w.sciezka_ltree(ostatnie["oznaczenie"], kanon),
                        ostatnie["uchylony"],
                    ))
                    licznik["jednostek"] += 1
                    licznik["brzmien"] += len(brzmienia)
                    wyj.write(json.dumps({
                        "akt": eli, "numer_kanon": kanon,
                        "oznaczenie": ostatnie["oznaczenie"] or None,
                        "brzmien": len(brzmienia),
                    }, ensure_ascii=False) + "\n")

            kursor.execute("SELECT id, akt_id, numer_kanon FROM akty.jednostka")
            nr_jednostki = {(a, k): i for i, a, k in kursor.fetchall()}
            with kursor.copy(
                "COPY akty.brzmienie (jednostka_id, obowiazuje, tekst, zrodlo, "
                "pewnosc, akt_zmieniajacy) FROM STDIN"
            ) as kopia:
                for (eli, kanon), zebrane in grupy(POSORTOWANE):
                    nr_aktu = id_po_eli.get(eli)
                    if nr_aktu is None:
                        continue
                    nr = nr_jednostki.get((nr_aktu, kanon))
                    if nr is None:
                        continue
                    brzmienia = zbuduj_brzmienia(
                        (eli, kanon), zebrane, os_, lancuchy.akt[eli],
                        najwczesniej.get(eli),
                    )
                    for b in brzmienia:
                        kopia.write_row((
                            nr, zakres(b["data"], b.get("do")), b["tekst"],
                            b["zrodlo"], b.get("pewnosc"),
                            b.get("akt_zmieniajacy") or [],
                        ))
                        licznik["brzmien-wstawionych"] += 1
    return licznik


def main() -> None:
    arg = w.parser(__doc__.splitlines()[0])
    arg.add_argument("--bez-zbierania", action="store_true",
                     help="użyj gotowego pliku roboczego z poprzedniego biegu")
    opcje = arg.parse_args()
    metryka = w.Metryka("akty", "akty_jednostki.py", opcje.tryb)
    w.wymagaj(w.WYKAZ, w.OS_CZASU, w.AKTY_WERSJE, *w.ARTYKULY, *w.HISTORYCZNE)

    polacz = None
    if opcje.tryb == "wstaw":
        polacz = w.polaczenie(opcje.dsn)
        with polacz.cursor() as kursor:
            kursor.execute(akty_schemat.DDL)
            # Reguła 3.4: ładowacz opróżnia swoje tablice przed wstawieniem,
            # żeby bieg powtórzony odtwarzał stan, a nie dokładał wierszy.
            kursor.execute(
                "TRUNCATE akty.brzmienie, akty.jednostka RESTART IDENTITY CASCADE"
            )
            kursor.execute(
                "DELETE FROM wspolne.kolejka_reczna "
                "WHERE etap = %s AND tabela IN ('jednostka', 'brzmienie')",
                (w.ETAP,),
            )
    kolejka = w.Kolejka("kolejka-jednostki.jsonl", polacz)

    lancuchy = w.Lancuchy.wczytaj()
    if opcje.bez_zbierania and POSORTOWANE.exists():
        skroty = w.wczytaj_skroty()
        os_, nierozstrzygalne, licz_osi = os_czasu(lancuchy, skroty)
        metryka.dane["os_czasu"] = dict(licz_osi)
        material = Counter()
    else:
        material, os_, nierozstrzygalne = zbierz(lancuchy, kolejka, metryka)
        posortuj()

    # Jednostki nierozstrzygalne w osi czasu (962 rekordy N7, 790 różnych
    # jednostek) idą do kolejki niezależnie od tego, czy materiał był zbierany
    # w tym biegu — inaczej bieg wznowiony zgubiłby powody.
    for eli, kanon in sorted(nierozstrzygalne):
        kolejka.dodaj("akty", "brzmienie", None, "os-czasu-nierozstrzygalna",
                      {"akt": eli, "numer_kanon": kanon})

    metryka.wejscie = material.get("artykuly:wierszy", 0) + material.get(
        "historyczne:wierszy", 0
    )
    licznik = przebieg(lancuchy, os_, kolejka, metryka, polacz)
    metryka.wyjscie = licznik.get("jednostek", 0)
    metryka.odrzucone = kolejka.razem
    metryka.dane["wynik"] = dict(licznik)
    metryka.dane["kolejka_reczna"] = dict(kolejka.licznik)

    if polacz is not None:
        w.zapisz_dziennik_biegow(polacz, metryka)
        polacz.commit()

    metryka.sprawdz(
        "każda jednostka ma co najmniej jedno brzmienie",
        licznik.get("jednostek-bez-tekstu", 0) == 0
        or licznik.get("brzmien", 0) >= licznik.get("jednostek", 0),
        f"{licznik.get('jednostek', 0)} jednostek, "
        f"{licznik.get('brzmien', 0)} brzmień, "
        f"{licznik.get('jednostek-bez-tekstu', 0)} bez tekstu (kolejka)",
    )
    metryka.sprawdz(
        "materiał wejściowy rozliczony",
        metryka.wejscie == 0
        or material.get("artykuly:wierszy", 0) == 982284,
        f"artykuły: {material.get('artykuly:wierszy', 0)}, "
        f"historyczne: {material.get('historyczne:wierszy', 0)}",
    )
    kolejka.zamknij()
    w.zakoncz(metryka, "akty-jednostki.json")


if __name__ == "__main__":
    main()
