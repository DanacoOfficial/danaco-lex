#!/usr/bin/env python3
"""Most MCP Pana Paragrafa — dostęp WYŁĄCZNIE do bazy prawa Danaco LEX.

Od 05.09.2026 (konsolidacja): most NIE buduje własnego nawigatora ani nie
ładuje indeksu do pamięci. Wszystkie narzędzia pytają jedyny proces z indeksem —
usługę danaco-lex-api (api_lex.py, 10.66.0.2:8761) — przez cienkiego klienta
`klient_lex_api.KlientLexApi`. Dzięki temu most waży ~50 MB zamiast ~4,8 GB,
a odpowiedź przychodzi w sekundach zamiast 140 s pierwszego ładowania.

Jeden plik obsługuje trzy jednostki (MOST_NAZWA odróżnia je w dzienniku API):
  danaco-lex-most-pp          127.0.0.1:8012  — czat Pana Paragrafa (serwer_czat.py)
  danaco-lex-most-ekancelaria 10.66.0.2:8013  — silnik e-kancelaria (mcp-lex.json)
  danaco-lex-most-witryna     10.66.0.2:8014  — wyszukiwarka danaco-lex.pl

Granica systemów bez zmian:
  • Danaco LEX      — prawo powszechne (akty, orzeczenia, komentarze)  → most MA dostęp
  • Danaco LexAI Pro — akta spraw, dokumenty kancelaryjne, graf sprawy → most NIE MA
Dostęp wyłącznie do odczytu. Transport: HTTP (streamable) na /mcp.

Narzędzia (nazwy i sygnatury niezmienione — kontrakt z klientami MCP):
lex_szukaj, lex_pakiet, lex_artykul, lex_orzecznictwo, lex_komentarz, lex_wiernosc_cytatu.

Pełne nazwy aktów (krok 2, 05.09.2026, decyzja Operatora): model dostaje
w rekordach przepisów i komentarzy WYŁĄCZNIE pola bez skrótu — `akt` (pełna
nazwa), `jednostka`, `cytat` („art. 556 Kodeksu cywilnego"), `publikator`.
Skróty (`akt_skrot`, `oznaczenie`, `kodeks`, `_id_wewnetrzny`) most zdejmuje
rekurencyjnie (`_bez_skrotow`) — na wejściu narzędzia nadal je przyjmują.
"""
import os
import re
import sys
from typing import Annotated

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pydantic import Field             # noqa: E402
from fastmcp import FastMCP            # noqa: E402
from klient_lex_api import KlientLexApi  # noqa: E402
from lex_wspolne import TYP_NA_SEKCJE, typ_zakresu  # noqa: E402

HOST = os.environ.get("MOST_HOST", "127.0.0.1")
PORT = int(os.environ.get("MOST_PORT", "8012"))
NAZWA = os.environ.get("MOST_NAZWA", f"most-lex-{PORT}")

mcp = FastMCP("danaco-lex")
klient = KlientLexApi(NAZWA)      # brak tokenu → wyjątek przy starcie (fail-closed)

# Typy narzędzia lex_szukaj (bez linii orzeczniczych — kontrakt z klientami MCP);
# nazwy zakresów dla /szukaj z jednej tabeli lex_wspolne.ZAKRESY (4.4, 05.09.2026)
_TYPY = {"orzeczenie", "artykul", "komentarz"}
_BRAK = {"blad": "Nie znaleziono w bazie Danaco LEX."}


_POLA_SKROTOW = ("_id_wewnetrzny", "akt_skrot", "oznaczenie", "kodeks",
                 "oznaczenie_druk")   # etap 3: „art. 385¹ KC" też niesie skrót


def _bez_skrotow(obiekt):
    """Zdejmuje pola ze skrótem aktu z każdego rekordu, który ma już pełną
    formę (`cytat`); rekurencyjnie po listach i słownikach. Rekord bez
    `cytat` zostaje nietknięty — lepiej skrót niż brak identyfikacji."""
    if isinstance(obiekt, list):
        return [_bez_skrotow(x) for x in obiekt]
    if isinstance(obiekt, dict):
        nowy = {}
        for k, v in obiekt.items():
            if k in _POLA_SKROTOW and obiekt.get("cytat"):
                continue
            nowy[k] = _bez_skrotow(v)
        return nowy
    return obiekt


def _bez_znaleziono(odp: dict) -> dict:
    """API dokleja pole `znaleziono`; klienci MCP dostawali dotąd sam rekord."""
    odp = dict(odp)
    odp.pop("znaleziono", None)
    return _bez_skrotow(odp)


# ZMIANA 07.09.2026 (W-21): pomiar mostu 8013 — fraza pusta, „i", „w o z",
# „a", „nie", „asdfqwerty zxcvb", „zzzqqqxxx" oddawały 10–48 rekordów; próg
# stał wyłącznie w lex-web (`_odsiej_nietrafne`). Te same stałe i ta sama
# logika stają w moście, bez dotykania kolejności liczonej przez API.
PROG_RANGA = 0.02          # ranga jednowarstwowa 1/61 = 0,01639 — pod progiem
PROG_LEKSYKALNY = 0.5
_ZNAKI_OCENY = 20000       # znaki treści brane DO OCENY, nie do zwrotu
_MIN_TOKEN_WEJSCIA = 3     # „art. 415 kc" ma tokeny 'art' i '415' — przechodzi
_MIN_TOKEN_OCENY = 4

_STOP = {
    "aby", "albo", "ale", "bez", "być", "czy", "dla", "gdy", "iii", "ile", "jak",
    "jest", "kto", "lub", "mnie", "nie", "oraz", "pod", "przez", "przy", "sie",
    "się", "tego", "tym", "was", "według", "właśnie", "który", "która", "które",
    "moge", "mogę", "mozna", "można", "musze", "muszę", "cos", "coś", "ktos",
    "ktoś", "jego", "jej", "ich", "ten", "ta", "to", "co", "na", "do", "od", "za",
    "we", "ze", "po", "przed", "nad", "czym", "tylko", "juz", "już",
}
_ODMIANA = str.maketrans("ąćęłńóśźż", "acelnoszz")
_POLA_OCENY = ("cytat", "oznaczenie", "tytul", "akt", "jednostka", "sygnatura",
               "sad", "autor", "zagadnienie", "teza", "tekst", "tresc",
               "migawka", "_migawka", "tresc_pelna")

_BRAK_SLOWA = {
    "blad": "Zapytanie bez słowa znaczącego — most Danaco LEX go nie wykonuje.",
    "powod": "Fraza jest pusta albo złożona wyłącznie ze słów pełniących "
             "funkcję gramatyczną. Podaj pojęcie prawne, przepis "
             "(„art. 415 kc”) albo sygnaturę.",
}
_PONIZEJ_PROGU = {
    "blad": "Brak trafień powyżej progu istotności w bazie Danaco LEX.",
    "powod": f"Żadne trafienie nie osiągnęło rangi {PROG_RANGA} ani pokrycia "
             f"słów zapytania {PROG_LEKSYKALNY}. Zwrócenie takiej listy byłoby "
             "podaniem pozycji przypadkowych.",
}


def _norm_txt(tekst) -> str:
    return str(tekst or "").lower().translate(_ODMIANA)


def _tokeny(fraza: str, min_dlugosc: int) -> list[str]:
    """Słowa znaczące frazy: bez ogonków, bez słów pustych."""
    wzor = r"[0-9a-z]{%d,}" % min_dlugosc
    return [t for t in re.findall(wzor, _norm_txt(fraza)) if t not in _STOP]


def _trigramy(tekst: str) -> set:
    tekst = f"  {tekst} "
    return {tekst[i:i + 3] for i in range(len(tekst) - 2)}


def _pokrycie(tokeny: list[str], tekst: str) -> float:
    """Udział słów zapytania obecnych w treści trafienia; literówkę uznaje za
    trafienie przy podobieństwie trigramowym do słowa treści od 0,5."""
    if not tokeny:
        return 1.0
    tresc = _norm_txt(tekst)[:_ZNAKI_OCENY]
    slowa = set(re.findall(r"[0-9a-z]{4,}", tresc))
    trafione = 0
    for token in tokeny:
        if token in tresc:
            trafione += 1
            continue
        wzorzec = _trigramy(token)
        for slowo in slowa:
            if abs(len(slowo) - len(token)) > 4:
                continue
            if len(wzorzec & _trigramy(slowo)) / len(wzorzec | _trigramy(slowo)) >= 0.5:
                trafione += 1
                break
    return trafione / len(tokeny)


def _tekst_oceny(rekord: dict) -> str:
    return " ".join(str(rekord[p]) for p in _POLA_OCENY if rekord.get(p))


def _listy_rekordow(odp: dict):
    """Listy rekordów odpowiedzi, także zagnieżdżone w `trafienia`."""
    for wartosc in (odp or {}).values():
        zrodla = ([wartosc] if isinstance(wartosc, list)
                  else list(wartosc.values()) if isinstance(wartosc, dict) else [])
        for lista in zrodla:
            if isinstance(lista, list):
                yield lista


def _istotne(fraza: str, odp: dict) -> bool:
    """Czy odpowiedź ma choć jedno trafienie powyżej progu. Trasa klucza
    (`klucz-przepis`, `klucz-sygnatura`) to trafienie wprost — bez oceny."""
    if str((odp or {}).get("trasa") or "").startswith("klucz-"):
        return True
    tokeny = _tokeny(fraza, _MIN_TOKEN_OCENY)
    for lista in _listy_rekordow(odp):
        for rekord in lista:
            if not isinstance(rekord, dict):
                continue
            ranga = rekord.get("ranga", rekord.get("_ranga"))
            if ranga is not None and float(ranga) >= PROG_RANGA:
                return True
            if _pokrycie(tokeny, _tekst_oceny(rekord)) >= PROG_LEKSYKALNY:
                return True
    return False


def _bez_slowa(fraza: str) -> bool:
    """Bramka wejściowa — zapytanie bez słowa znaczącego nie idzie do API."""
    return not _tokeny(fraza, _MIN_TOKEN_WEJSCIA)


def _z_progiem(fraza: str, odp: dict) -> dict:
    """Odpowiedź API albo odmowa z powodem. Kolejności ani zestawu trafień
    nie zmienia — rozstrzyga tylko, czy lista ma się w ogóle pokazać."""
    if isinstance(odp, dict) and "blad" in odp:
        return odp
    return odp if _istotne(fraza, odp) else dict(_PONIZEJ_PROGU)


@mcp.tool
def lex_szukaj(fraza: str, typ: str = "orzeczenie", limit: int = 10) -> dict:
    """Wyszukiwanie w bazie Danaco LEX. typ: 'orzeczenie' | 'artykul' | 'komentarz'
    ('artykul' = przepisy). Zwraca trafienia z bazy prawa Danaco LEX."""
    typ = typ_zakresu(typ)            # przyjmuje też 'przepisy', 'orzecznictwo'
    if typ not in _TYPY:
        return {"blad": f"typ musi być jednym z: {sorted(_TYPY)}"}
    if _bez_slowa(fraza):
        return dict(_BRAK_SLOWA)
    # ZMIANA 07.09.2026 (W-24): sufit własny mostu wynosił 25, a API przyjmuje
    # 50 (lex_narzedzie.MAKS_LIMIT, /szukaj_pakiet `_liczba(..., 1, 50)`).
    # Most nie ustala teraz własnej górnej granicy innej niż API.
    odp = _bez_skrotow(klient.szukaj(fraza, TYP_NA_SEKCJE[typ],
                                     max(1, min(int(limit), 50))))
    return _z_progiem(fraza, odp)


@mcp.tool
def lex_pakiet(fraza: str, limit_przepisy: int | None = None,
               limit_orzeczenia: int | None = None,
               limit_komentarze: int | None = None) -> dict:
    """Pakiet materiału do jednego zagadnienia: przepisy + orzecznictwo + komentarze
    z bazy Danaco LEX, gotowe do zacytowania ze źródłem."""
    # ZMIANA 07.09.2026 (W-24): most narzucał 3/3/2, gdy API bez limitów liczy
    # 5/8/3 — pomiar: 7 z 8 fraz („zachowek" 3 zamiast 8 orzeczeń) dawało inny
    # zestaw niż /szukaj_pakiet przy identycznej kolejności. Brak limitu idzie
    # teraz do API, które ustala domyślne dla wszystkich klientów tak samo.
    if _bez_slowa(fraza):
        return dict(_BRAK_SLOWA)
    odp = _bez_skrotow(klient.szukaj_pakiet(fraza, limit_przepisy=limit_przepisy,
                                            limit_orzeczenia=limit_orzeczenia,
                                            limit_komentarze=limit_komentarze))
    return _z_progiem(fraza, odp)


@mcp.tool
def lex_artykul(akt: str, numer: str) -> dict:
    """Dokładne brzmienie artykułu z bazy Danaco LEX. akt = pełna nazwa aktu, taka jak
    w polu `akt` wyniku poprzedniego narzędzia (np. 'Kodeks cywilny', 'Ustawa o księgach
    wieczystych i hipotece', 'Prawo budowlane'); numer = numer artykułu. Skróty (KC, k.c.)
    są przyjmowane, ale nigdy nie są zwracane — w odpowiedzi jest `akt` (pełna nazwa)
    i `cytat` („art. 415 Kodeksu cywilnego"). Bez parafrazy — treść normy ze źródłem."""
    odp = klient.artykul(akt.strip(), numer.strip())
    if "blad" in odp:
        return odp
    if not odp.get("znaleziono"):
        return _BRAK
    return _bez_znaleziono(odp)


@mcp.tool
def lex_orzecznictwo(sygnatura: str = "", fraza: str = "", limit: int = 10) -> dict:
    """Orzecznictwo z bazy Danaco LEX. Podaj sygnaturę (dokładne orzeczenie) albo frazę
    (wyszukiwanie tematyczne)."""
    if sygnatura.strip():
        odp = klient.orzeczenie(sygnatura=sygnatura.strip())
        if "blad" in odp:
            return odp
        if not odp.get("znaleziono"):
            return {"blad": "Nie znaleziono orzeczenia w bazie Danaco LEX."}
        return _bez_znaleziono(odp)
    # ZMIANA 07.09.2026 (W-24): domyślna mostu wynosiła 8, API /orzecznictwo
    # liczy 10 — pomiar na 8 frazach dawał 8 pozycji zamiast 10 przy tej samej
    # kolejności. Domyślna i sufit zrównane z API.
    if _bez_slowa(fraza):
        return dict(_BRAK_SLOWA)
    odp = _bez_skrotow(klient.szukaj(fraza, "orzeczenia",
                                     max(1, min(int(limit), 50))))
    return _z_progiem(fraza, odp)


@mcp.tool
def lex_komentarz(akt: str = "", numer: str = "", fraza: str = "") -> dict:
    """Komentarze z bazy Danaco LEX. Podaj akt (pełna nazwa, np. 'Kodeks cywilny')
    + numer (komentarz do artykułu) albo frazę."""
    if akt.strip() and numer.strip():
        return _bez_skrotow(klient.komentarz(akt.strip(), numer.strip()))
    if _bez_slowa(fraza):
        return dict(_BRAK_SLOWA)
    return _z_progiem(fraza, _bez_skrotow(klient.szukaj(fraza, "komentarze", 10)))


@mcp.tool
def lex_szukaj_z_parametrami(
    zapytanie: Annotated[str, Field(description=(
        "Fraza TEJ rundy przeszukania — nie zdanie użytkownika. Formułuj ją "
        "jak zapytanie do wyszukiwarki prawniczej: pojęcia i instytucje "
        "(„zachowek uprawniony trwale niezdolny do pracy”), nie pytanie "
        "(„czy wnukowi należy się zachowek”). Każda runda ma własną frazę."))],
    zbiory: Annotated[list[str], Field(description=(
        "Które repozytoria odpytać: 'przepisy' | 'orzecznictwo' | 'komentarze' "
        "| 'linie'. Każde jest osobnym zapytaniem z własnym limitem, więc "
        "wskazuj TYLKO potrzebne — zapytanie o jeden zbiór jest kilka razy "
        "szybsze niż o cztery. Ustalanie treści normy → 'przepisy'; "
        "stanowisko sądów → 'orzecznictwo'; wykładnia doktryny → 'komentarze'; "
        "spór w orzecznictwie → 'linie'. KOSZT ZMIERZONY (05.09.2026): "
        "'orzecznictwo' 0,31 s, 'komentarze' 0,04 s, 'linie' 0,01 s, "
        "'przepisy' 4,1 s (mediana) — zbiór 'przepisy' dokładaj wtedy, gdy "
        "naprawdę ustalasz treść normy, nie „na wszelki wypadek”."))] = None,
    filtry: Annotated[dict, Field(description=(
        "Zawężenie wyniku. Wartości bierz WYŁĄCZNIE z pola `fasety` "
        "poprzedniej odpowiedzi — filtr o wartości spoza faset odrzuci "
        "materiał, którego w bazie nie ma pod tą nazwą. Pola: "
        "`akt` (skrót aktu, np. 'KC' — przepisy i komentarze), "
        "`sad_typ` ('SN','SA','SO','NSA','WSA','TK' — orzecznictwo), "
        "`sad` (fragment pełnej nazwy sądu), "
        "`rodzaj` ('wyrok','postanowienie','uchwała'), "
        "`dziedzina` ('cywilne','karne','podatkowe'…), "
        "`status`, `autor`, `wydawnictwo`, `rok`, "
        "`data_od`/`data_do` ('RRRR-MM-DD' albo sam rok). "
        "Każde pole przyjmuje tekst albo listę. UWAGA: rekord bez wartości "
        "w polu filtru NIE przechodzi — a kolumna `dziedzina` jest wypełniona "
        "wybiórczo, więc filtr po dziedzinie potrafi odciąć większość "
        "materiału. Gdy faseta pokazuje pozycję 'bez wskazania' z dużą "
        "liczbą — nie filtruj po tym polu."))] = None,
    limit: Annotated[int, Field(ge=1, le=50, description=(
        "Ile trafień na KAŻDY zbiór (nie łącznie). 5–8 przy rozpoznaniu "
        "tematu, 15–25 gdy budujesz pełny wykaz do jednego wątku."))] = 12,
    od: Annotated[int, Field(ge=0, le=1000, description=(
        "Przesunięcie strony w obrębie zbioru. Kolejna strona tego samego "
        "zapytania: `od` = poprzednie `od` + `limit`. Zanim sięgniesz po "
        "stronę drugą, rozważ zawężenie filtrem — będzie trafniejsze."))] = 0,
    sortowanie: Annotated[str, Field(description=(
        "'trafnosc' (domyślnie), 'data_malejaco' (najnowsze orzeczenia "
        "i komentarze), 'data_rosnaco', 'kolejnosc_w_akcie' (wyłącznie dla "
        "zbioru 'przepisy' — porządek redakcyjny aktu)."))] = "trafnosc",
) -> dict:
    """Przeszukanie bazy Danaco LEX Z PARAMETRAMI — narzędzie do prowadzenia
    wielorundowego wyszukiwania, w którym sam zawężasz i rozszerzasz zakres.

    Zwraca:
      • `trafienia`         — rekordy w podziale na repozytoria; każdy niesie
                              `identyfikator_stabilny` (do przypisu w omówieniu)
                              i PEŁNĄ treść (`tresc_pelna`) bez ucinania;
      • `liczba_wszystkich` — ile rekordów spełnia zapytanie i filtry,
                              OSOBNO od liczby zwróconych (`liczba_zwroconych`);
      • `zakres_liczby`     — 'baza' = policzone na całej bazie, 'okno' =
                              tylko na oknie kandydatów. Przy 'okno' NIE pisz
                              użytkownikowi „z N”, pisz „z co najmniej N”;
      • `fasety`            — rozkład trafień po sądzie, rodzaju, dziedzinie
                              i roku. TO JEST TWOJE ŹRÓDŁO DECYZJI: widzisz,
                              czy zawęzić do Sądu Najwyższego, czy poszerzyć
                              zakres lat, i ile materiału każdy wybór zostawi;
      • `material_niepelny` — gdy true, część treści nie zmieściła się
                              w budżecie; masz to nazwać w omówieniu.

    Jak prowadzić rundy: runda 1 — szeroko, bez filtrów, żeby zobaczyć fasety;
    runda 2 — zawężenie filtrem dobranym z faset; kolejne — osobne frazy dla
    wątków, których pierwsza runda nie pokryła. Cytuj wyłącznie sygnatury
    i artykuły obecne w `trafienia`."""
    zbiory = [z for z in (zbiory or []) if isinstance(z, str)] or None
    if _bez_slowa(zapytanie):
        return dict(_BRAK_SLOWA)
    odp = klient.narzedzie_szukaj(
        zapytanie=zapytanie, zbiory=zbiory, filtry=filtry or None,
        limit=int(limit), od=int(od), sortowanie=sortowanie)
    return _z_progiem(zapytanie, _bez_skrotow(odp))


@mcp.tool
def lex_akt_spis(
    akt: Annotated[str, Field(description=(
        "Akt: pełna nazwa ('Kodeks cywilny'), skrót ('KC') albo alias."))],
    wokol: Annotated[str, Field(description=(
        "Jednostka, wokół której ma być okno spisu — np. '385', '385^1', "
        "'art. 446a'. Podana, zwraca `promien` jednostek przed i po niej "
        "(czytnik aktu). Pominięta — spis od `od` w kolejności redakcyjnej."))] = "",
    promien: Annotated[int, Field(ge=0, le=500, description=(
        "Ile jednostek przed i po `wokol`. Domyślnie 25."))] = 25,
    od: Annotated[int, Field(ge=0, description=(
        "Numer kolejny jednostki w akcie (`kolejnosc_w_akcie`), od którego "
        "zaczyna się spis, gdy nie podano `wokol`."))] = 0,
    ile: Annotated[int, Field(ge=1, le=2000, description=(
        "Ile jednostek zwrócić, gdy nie podano `wokol`. Domyślnie 100."))] = 100,
) -> dict:
    """Spis jednostek aktu w KOLEJNOŚCI REDAKCYJNEJ z bazy Danaco LEX.

    Kolejność bierze się z `kolejnosc_w_akcie`, nie z liczby w numerze —
    dlatego art. 385¹ stoi po art. 385, a nie po art. 3850. Każda jednostka
    niesie `slug_jednostki` (stabilny adres, 'art-385-1'), `numer_norm`
    (klucz kanoniczny) i znacznik `uchylony`. Używaj, gdy potrzebujesz
    kontekstu przepisu: sąsiednich artykułów, zakresu rozdziału, sprawdzenia,
    czy przepis nie jest uchylony."""
    return klient.akt_spis(akt.strip(), wokol.strip() or None,
                           int(promien), int(od), int(ile))


@mcp.tool
def lex_akt_nawigacja(
    akt: Annotated[str, Field(description=(
        "Akt: pełna nazwa ('Kodeks cywilny'), skrót ('KC') albo alias."))],
    jednostka: Annotated[str, Field(description=(
        "Jednostka wyjściowa: '385', 'art. 385', '385^1', '385¹', "
        "'art-385-1'. Wszystkie te postacie są przyjmowane."))],
) -> dict:
    """Jednostka POPRZEDNIA i NASTĘPNA wobec wskazanej, w obrębie tego samego
    aktu (baza Danaco LEX).

    Do przechodzenia po akcie krok po kroku i do sprawdzenia, czy przepis nie
    ma sąsiada z indeksem górnym (art. 385¹ tuż po art. 385), którego łatwo
    przeoczyć. Gdy pole `wieloznaczna` jest true, ten sam numer w akcie mają
    dwie różne jednostki (np. art. 22¹ i art. 221) — wtedy `warianty` niosą
    obie i rozróżnia je `kolejnosc_w_akcie`."""
    return klient.akt_nawigacja(akt.strip(), jednostka.strip())


@mcp.tool
def lex_wiernosc_cytatu(teza_pisma: str, sygnatura: str) -> dict:
    """Weryfikacja, czy teza jest wierna treści orzeczenia z bazy Danaco LEX
    (kontrola przed zacytowaniem)."""
    return klient.wiernosc(teza_pisma, sygnatura)


if __name__ == "__main__":
    print(f"[{NAZWA}] http://{HOST}:{PORT}/mcp — baza prawa LEX przez API "
          f"{klient.url}, bez narzedzi LexAI Pro", flush=True)
    mcp.run(transport="http", host=HOST, port=PORT)
