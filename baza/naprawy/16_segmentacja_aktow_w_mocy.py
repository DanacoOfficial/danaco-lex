#!/usr/bin/env python3
"""Poziom NAJWYŻSZY (art./§) z cięcia własnego tekstu aktu w mocy.

43 120 aktów w mocy ma pobrany tekst (`akty.akt_tekst`), ale zero jednostek
(`akty.jednostka`) — tor adresowy ich nie zna. Główny ładowacz
`baza/ladowanie/akty_jednostki.py` konsumuje wykaz `artykuly`, w którym aktów
z dziury nie ma. Ten skrypt dokłada JEDEN najwyższy poziom na akt, tnąc sam
tekst z `akty.akt_tekst`. Głębsze poziomy (ust./pkt) domykają potem 15 i 13 na
już wstawionych art./par — bez duplikacji (ON CONFLICT + NOT EXISTS dziecka).

Znacznik wg typu aktu (spec badacza):
  * Rozporządzenie / Zarządzenie / Uchwała → cięcie na „§ N." (poziom 'par').
    Rozporządzeń NIE tniemy na „art." — „Na podstawie art. … ustawy …" w
    preambule to cytat cudzego aktu; § pomija go z natury.
  * Ustawa / Dekret → cięcie na „Art. N." (poziom 'art').

Preambuła do pierwszego znacznika (§ 1 / Art. 1) nie jest jednostką.

BRAMKI — akt przyjęty tylko, gdy WSZYSTKIE spełnione; inaczej cały akt idzie
do `wspolne.kolejka_reczna` z jawnym powodem (nigdy „na siłę", nigdy NULL):
  * pierwszy znacznik to numer 1;
  * numeracja ciągła i rosnąca 1..k (k≥2), bez dziur i restartów — sygnał
    plików obejmujących kilka pozycji Dziennika;
  * żaden znacznik z literą (§ 2a) ani indeksem górnym (§ 12¹) — pierwszy bieg
    ich nie obejmuje (jak 15 odrzuca „ustep-z-litera"), rozszerzyć później;
  * w treści jednostki (po 40 znakach) nie zaczyna się inny akt: nagłówek
    wersalikami ani „Poz. N" (RE_NOWY_AKT z 09) — ochrona przed przeciekiem
    skanu strona-po-stronie;
  * każdy fragment ma litery;
  * sklejenie fragmentów odtwarza dosłownie ogon oryginału.

Pre-filtr: akt, któremu N6 (`akty.jsonl`) nadał wadę numeracji albo powód
„naglowki-tylko-w-cytatach", idzie do kolejki bez cięcia.

Zastane uzasadnienie brzmiało „bramka ciągłości i tak by go odrzuciła" i jest
**liczbowo fałszywe** (pomiar 16.09.2026): bez pre-filtru bramka przepuszcza
3 431 aktów zamiast 13, bo sama zdejmuje żywą paginę i ogon następnej pozycji,
czego N6 nie robił. Pre-filtr zostaje z innego powodu: przepuszczone akty są
błędne. Precyzja na materiale, który zdjęcie pre-filtru dokłada, to **0,75**
(12 z 16 aktów z prawdą) — plik niesie głowę pozycji sąsiedniej i bramka bierze
jej paragrafy za własne. Opis i liczby w
`dokumentacja/SEGMENTACJA-AKTOW-CENTRALNYCH.md`. Nie zdejmować.

FLAGI OPT-IN (domyślnie wszystkie wyłączone, zachowanie bez zmiany):
  * `--takze-nieobowiazujace` — bierz też akty uchylone; `w_mocy` było
    kolejnością pracy, nie warunkiem poprawności.
  * `--typy` — ogranicz bieg do wybranych typów aktu.
  * `--przytnij-glowe` — zdejmij ogon poprzedniej pozycji Dziennika stojący
    przed własnym `Art. 1` / `§ 1` (skan niesie całą stronę, nie sam akt).
    **Zmierzone i wycofane** (16.09.2026): precyzja na aktach, które ta flaga
    dokłada, to 0,4195 (`par` 0,3649) na 329 aktach z prawdą. „Ostatni powrót
    do 1" zwykle należy do pozycji NASTĘPNEJ, a warunek ciągłości spełnia byle
    dwuelementowy ogon, więc cięcie zabiera początek własnego aktu. Bieg z tą
    flagą (9 410 aktów) cofnięto w całości. Nie włączać.
  * `--poziomy-nizsze` — dla aktu bez `Art.`/`§` tnij na `ust.`/`pkt`.
    **Zmierzone i odrzucone** (16.09.2026): precyzja 0,4–0,6 przy progu 0,98,
    bo znacznik ustępu ma ten sam kształt, co wyliczenie w treści. Opis
    w `dokumentacja/SEGMENTACJA-AKTOW-CENTRALNYCH.md`. Nie włączać.

Zapis (tryb --wczytaj): nowe wiersze do `akty.jednostka`, `wspolne.indeks`,
`akty.brzmienie` jednym CTE, partiami po aktach (atomowo, wznawialnie — kandydat
wymaga zera jednostek aktu). Brzmienie: obowiazuje = daterange(od, do, '[)'),
od = coalesce(wejscie_w_zycie, data_aktu), do = data_uchylenia; zrodlo 'biezace'
gdy tekst odpowiada stanowi bieżącemu, inaczej 'historyczne'; pewnosc
'ciecie-aktu'. Akt z pustym zakresem (uchylenie ≤ wejście) idzie do kolejki.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/16_segmentacja_aktow_w_mocy.py --na-sucho [--probka N]
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/16_segmentacja_aktow_w_mocy.py --wczytaj [--partia N]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import re
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
DZIENNIK = KORZEN / "dzienniki"
N6 = KORZEN / "zrodla/02-przepisy/przepisy-v2/pelny"
PEWNOSC = "ciecie-aktu"

POZIOM = {"Rozporządzenie": "par", "Zarządzenie": "par", "Uchwała": "par",
          "Ustawa": "art", "Dekret": "art"}
PRIORYTET = ("Rozporządzenie", "Ustawa", "Dekret")

# Znacznik jednostki na początku wiersza; przed cyfrą nie stoi litera/cyfra (§
# albo „Art." to gwarantują), po numerze kropka — postać redakcyjna „§ 1.",
# „Art. 1.". Grupa 2 łapie ewentualną literę (2a) do odrzutu.
RE_PAR = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*§[ \t]*(\d{1,4})([a-z]?)\.")
RE_ART = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*Art\.[ \t]*(\d{1,4})([a-z]?)\.")
# Poziom najwyzszy z ustepow albo punktow — akt, ktoremu wydawca nie nadal ani
# artykulu, ani paragrafu (krotkie rozporzadzenie zmieniajace, uchwala z sama
# numeracja ustepow). Znacznik musi stac na poczatku wiersza i miec po sobie
# odstep, a przed soba nic procz odstepu — inaczej wyliczenie w srodku zdania
# ("...spelnia warunki: 1) ...") udawaloby poziom najwyzszy.
RE_UST = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*(\d{1,4})([a-z]?)\.[ \t]+(?=[^\d\s])")
RE_PKT = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*(\d{1,4})([a-z]?)\)[ \t]+(?=\S)")
RE_UST_GORNY = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*\d{1,4}[⁰¹²³⁴⁵⁶⁷⁸⁹^]\.")
RE_PKT_GORNY = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*\d{1,4}[⁰¹²³⁴⁵⁶⁷⁸⁹^]\)")
# Znacznik z indeksem górnym / daszkiem — pierwszy bieg takich aktów nie tnie.
RE_PAR_GORNY = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*§[ \t]*\d{1,4}[⁰¹²³⁴⁵⁶⁷⁸⁹^]")
RE_ART_GORNY = re.compile(r"(?:(?<=\n)|(?<=\A))[ \t]*Art\.[ \t]*\d{1,4}[⁰¹²³⁴⁵⁶⁷⁸⁹^]")
# Początek kolejnego aktu w treści jednostki — przeciek skanu strona-po-stronie
# (kalka RE_NOWY_AKT z 09_n6_jednostki_bezpieczne.py).
RE_NOWY_AKT = re.compile(
    r"\n\s*(?:USTAWA|ROZPORZĄDZENIE|ZARZĄDZENIE|UCHWAŁA|OBWIESZCZENIE|POSTANOWIENIE"
    r"|KOMUNIKAT|DECYZJA|DEKRET|OKÓLNIK|INSTRUKCJA)\b"
    r"|\n\s*Poz\.\s*\d+")
RE_LITERY = re.compile(r"[A-Za-zĄąĆćĘꣳŃńÓóŚśŻżŹź]")
# Początek KOLEJNEJ pozycji tego samego numeru dziennika: wiersz z samym numerem
# pozycji, a pod nim rodzaj aktu wersalikami. Tak Dziennik otwiera każdą pozycję,
# więc ten układ jest podpisem końca aktu bieżącego, nie cytatem w treści.
RE_KOLEJNA_POZYCJA = re.compile(
    r"\n[ \t]*(\d{1,4})[ \t]*\n[ \t]*"
    r"(?:USTAWA|ROZPORZĄDZENIE|ZARZĄDZENIE|UCHWAŁA|OBWIESZCZENIE|POSTANOWIENIE"
    r"|KOMUNIKAT|DECYZJA|DEKRET|OKÓLNIK|INSTRUKCJA)\b")


class Odrzut(Exception):
    def __init__(self, powod: str):
        self.powod = powod


def bez_wlasnego_naglowka(tekst: str, wlasna_pozycja: int | None) -> str:
    """Usuwa żywą paginę wydawnictwa urzędowego z tekstu przed sprawdzeniem.

    Dziennik Ustaw powtarza na każdej stronie nagłówek „Dziennik Ustaw Nr 196 —
    14363 — Poz. 1299", a Monitor Polski swój odpowiednik. Dla `RE_NOWY_AKT`
    człon „Poz. 1299" wygląda jak początek innego aktu, więc **każdy akt dłuższy
    niż jedna strona** trafiał do odrzutu `w-tekscie-inny-akt` — 943 akty w biegu
    z 15.09.2026. To nie przeciek cudzego tekstu, tylko własna pagina.

    Usuwamy wyłącznie paginę z **własnym** numerem pozycji. Pozycja cudza
    zostaje i nadal odrzuca akt, bo tam ochrona ma sens.
    """
    if wlasna_pozycja is None:
        return tekst
    poz = str(wlasna_pozycja)
    rodzaje = (r"(?:USTAWA|ROZPORZĄDZENIE|ZARZĄDZENIE|UCHWAŁA|OBWIESZCZENIE"
               r"|POSTANOWIENIE|KOMUNIKAT|DECYZJA|DEKRET)")
    # Cały blok nagłówka własnego naraz: pagina z numerem pozycji, numer pozycji
    # w osobnym wierszu i wiersz z rodzajem aktu wersalikami. Wydobycie tekstu
    # z PDF-u powtarza ten blok na każdej stronie, więc w dłuższym akcie wraca
    # w środku jednostki. Usuwanie po kawałku nie wystarcza: po zdjęciu numeru
    # sam wiersz „ROZPORZĄDZENIE MINISTRA…" nadal pasuje do RE_NOWY_AKT.
    #
    # Numer musi być **własny**. Cudzy zostaje i nadal odrzuca akt, bo tam
    # w Dzienniku naprawdę zaczyna się następna pozycja — tak wyszło przy
    # DU/2002/1202, gdzie w środku stoi „1203 OBWIESZCZENIE PREZESA RADY MINISTRÓW".
    tekst = re.sub(
        r"\n[^\n]{0,80}?Poz\.\s*0*" + poz + r"[^\n]*"
        # Zamykające `[ \t]*`, nie `\s*`: `\s` obejmuje znak nowej linii, więc
        # greedy `\s*` zjadał go razem z numerem i trzeci człon niżej nie miał
        # już przed sobą `\n`. Wiersz „ROZPORZĄDZENIE MINISTRA…" zostawał
        # w tekście i nadal odrzucał akt jako `w-tekscie-inny-akt` — mimo
        # zdjętej paginy. Wiodące `\s*` zostaje: między paginą a numerem
        # bywają puste wiersze.
        r"(?:\n\s*0*" + poz + r"[ \t]*)?"
        r"(?:\n\s*" + rodzaje + r"[^\n]*)?",
        "\n", tekst)
    # Sam powtórzony numer z nagłówkiem, bez paginy nad nim.
    return re.sub(
        r"\n\s*0*" + poz + r"\s*\n\s*" + rodzaje + r"[^\n]*", "\n", tekst)


def bez_ogona_kolejnej_pozycji(tekst: str, wlasna_pozycja: int | None) -> str:
    """Ucina tekst tam, gdzie zaczyna się następna pozycja tego samego dziennika.

    Wydobycie tekstu z PDF-u nie kończy się na akcie — leci dalej przez resztę
    numeru dziennika, więc do `akty.akt_tekst` trafia akt własny ze sklejonym
    ogonem aktów sąsiednich. Po własnych „§ 1..5" idzie cudze „§ 1..2", co bramka
    ciągłości opisuje jako `numeracja-nierosnaca-lub-restart`, a gdy sąsiad nie ma
    znaczników — jako `w-tekscie-inny-akt`.

    Ucinamy WYŁĄCZNIE na jednoznacznym podpisie numerowym: wiersz z samym numerem
    pozycji (różnym od własnego) i pod nim rodzaj aktu wersalikami. Cytat cudzego
    aktu w treści takiego układu nie ma — nie stoi pod gołym numerem w osobnym
    wierszu. Numer własny nie ucina: to powtórzona pagina, którą zdejmuje
    `bez_wlasnego_naglowka`.
    """
    wlasny = str(wlasna_pozycja).lstrip("0") if wlasna_pozycja is not None else None
    for m in RE_KOLEJNA_POZYCJA.finditer(tekst):
        if wlasny is not None and m.group(1).lstrip("0") == wlasny:
            continue
        return tekst[:m.start()]
    return tekst


def poziom_aktu(typ: str, tekst: str) -> str:
    """Poziom najwyzszy aktu: znacznik wlasciwy typowi, a gdy go brak — ust/pkt.

    Struktura pochodzi od wydawcy. Gdy wydawca nie oznaczyl ani artykulu, ani
    paragrafu, poziomem najwyzszym jest ta numeracja, ktora oznaczyl: ustepy,
    a gdy i ich nie ma — punkty. Kolejnosc jest hierarchiczna, nigdy odwrotna:
    akt z paragrafami nie zostanie pociety na ustepy.
    """
    wlasciwy = POZIOM[typ]
    re_wlasciwy = RE_PAR if wlasciwy == "par" else RE_ART
    if re_wlasciwy.search(tekst):
        return wlasciwy
    # Drugi znacznik wlasciwego poziomu tez sie liczy: akt z jednym "§ 1."
    # i reszta w ustepach nadal jest aktem paragrafowym.
    inny = RE_ART if wlasciwy == "par" else RE_PAR
    if inny.search(tekst):
        return "art" if wlasciwy == "par" else "par"
    if len(RE_UST.findall(tekst)) >= 2:
        return "ust"
    if len(RE_PKT.findall(tekst)) >= 2:
        return "pkt"
    return wlasciwy


def przytnij_glowe(kand: list[tuple], tekst: str) -> tuple[list[tuple], str]:
    """Zdejmuje ogon pozycji poprzedniej, stojacy na tej samej stronie skanu.

    Plik niesie cala strone Dziennika, wiec przed wlasnym aktem stoi koniec
    poprzedniego ("Art. 28, 29, 31", a potem wlasne "Art. 1, 2, 3"). Ciecie
    zapada TYLKO wtedy, gdy po ostatnim powrocie do numeru 1 leci ciag 1..k bez
    dziur i bez liter — inaczej nie wiadomo, gdzie konczy sie cudzy akt, a
    zgadywac nie wolno. Gdy warunek nie zachodzi, zwracamy wejscie bez zmiany
    i akt odpada na zwyklej bramce.
    """
    starty = [i for i, (n, lit, _) in enumerate(kand) if n == 1 and not lit]
    if not starty:
        return kand, tekst
    i = starty[-1]
    ogon = kand[i:]
    if len(ogon) < 2:
        return kand, tekst
    if any(lit for _, lit, _ in ogon):
        return kand, tekst
    if [n for n, _, _ in ogon] != list(range(1, len(ogon) + 1)):
        return kand, tekst
    przesuniecie = ogon[0][2]
    return ([(n, lit, poz - przesuniecie) for n, lit, poz in ogon],
            tekst[przesuniecie:])


def potnij(poziom: str, tekst: str, wlasna_pozycja: int | None = None) -> list[tuple[int, str]]:
    """[(numer, fragment ze znacznikiem)] albo Odrzut(powod). Cięcie całego aktu."""
    # Wysuw strony (`\x0c`) na granicy stron zamiast znaku nowej linii — tak
    # wychodzi 2 119 z 2 308 tekstów w tej paczce. Zarówno pagina zdejmowana
    # niżej, jak i RE_NOWY_AKT kotwiczą się na `\n`, więc żywa pagina wpięta po
    # `\x0c` nie była ani zdejmowana, ani wykrywana: 218 aktów niosło taką
    # paginę, a w 6 z 84 przepuszczonych wchodziła wprost w treść brzmienia
    # (np. MP/1994/326 § 2 z „Monitor Polski Nr 39 - 482 - Poz. 326 i 327").
    tekst = tekst.replace("\x0c", "\n")
    tekst = bez_wlasnego_naglowka(tekst, wlasna_pozycja)
    # Po zdjęciu własnej paginy ucinamy sklejony ogon następnej pozycji dziennika
    # (podpis numerowy). Kotwiczy na `\n`, więc musi iść po normalizacji `\x0c`.
    tekst = bez_ogona_kolejnej_pozycji(tekst, wlasna_pozycja)
    re_znak = {"par": RE_PAR, "art": RE_ART, "ust": RE_UST, "pkt": RE_PKT}[poziom]
    re_gorny = {"par": RE_PAR_GORNY, "art": RE_ART_GORNY,
                "ust": RE_UST_GORNY, "pkt": RE_PKT_GORNY}[poziom]
    if re_gorny.search(tekst):
        raise Odrzut("znacznik-indeks-gorny")
    kand = [(int(m.group(1)), m.group(2), m.start()) for m in re_znak.finditer(tekst)]
    if not kand:
        raise Odrzut("brak-znacznika")
    if PRZYTNIJ_GLOWE and (kand[0][0] != 1 or kand[0][1]):
        kand, tekst = przytnij_glowe(kand, tekst)
    # Pierwszy znacznik musi być numerem 1 bez litery; tekst przed nim to
    # preambuła i nie jest jednostką.
    if kand[0][0] != 1 or kand[0][1]:
        raise Odrzut("pierwszy-znacznik-nie-jest-1")

    wybrane = [kand[0]]
    oczek = 2
    for num, litera, start in kand[1:]:
        if litera:
            raise Odrzut("znacznik-z-litera")
        if num == oczek:
            wybrane.append((num, litera, start))
            oczek += 1
        elif num < oczek:
            raise Odrzut("numeracja-nierosnaca-lub-restart")
        else:
            raise Odrzut("numeracja-nieciagla")
    if len(wybrane) < 2:
        raise Odrzut("mniej-niz-dwa-znaczniki")

    fragmenty = []
    for i, (num, _, start) in enumerate(wybrane):
        koniec = wybrane[i + 1][2] if i + 1 < len(wybrane) else len(tekst)
        frag = tekst[start:koniec].rstrip()
        if not RE_LITERY.search(frag):
            raise Odrzut("fragment-pusty")
        if RE_NOWY_AKT.search(frag[40:]):
            raise Odrzut("w-tekscie-inny-akt")
        fragmenty.append((num, frag))

    sklej = tekst[wybrane[0][2]:].rstrip()
    zlozone = "".join(
        tekst[w[2]:(wybrane[i + 1][2] if i + 1 < len(wybrane) else len(tekst))]
        for i, w in enumerate(wybrane)).rstrip()
    if zlozone != sklej:
        raise Odrzut("sklejenie-niezgodne")
    return fragmenty


_N6_ROZBIOR = None


def rozbior_n6(tekst: str, poziom: str):
    """Zbior numerow poziomu najwyzszego wg niezaleznego rozbioru N6 (`segmentuj_przepisy`).

    Druga, starsza implementacja cieca: inny tokenizator, wlasna obsluga cudzyslowow,
    przypisow i indeksow gornych. Sluzy za miare zastepcza tam, gdzie zbioru z prawda
    nie ma — regule bez wlasnej miary mierzy sie regula juz dowiedziona.
    """
    global _N6_ROZBIOR
    if _N6_ROZBIOR is None:
        sp = importlib.util.spec_from_file_location(
            "segmentuj_przepisy", KORZEN / "baza/segmentacja/segmentuj_przepisy.py")
        _N6_ROZBIOR = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(_N6_ROZBIOR)
    try:
        jedn = _N6_ROZBIOR.segmentuj(tekst or "")
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, re.error):
        return None
    return {j["numer"] for j in jedn if j["typ"] == poziom}


def sygnaly_n6() -> dict[str, str]:
    """eli → powód odrzutu z N6 (`akty.jsonl`): wada numeracji albo cytaty."""
    plik = N6 / "akty.jsonl"
    if not plik.exists():
        return {}
    mapa: dict[str, str] = {}
    for linia in plik.open(encoding="utf-8"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        wady = r.get("wady") or {}
        if wady.get("numeracja-nierosnaca") or wady.get("numeracja-nieciagla"):
            mapa[r["eli"]] = "n6-numeracja-nieciagla"
        elif r.get("powod_braku_jednostek") == "naglowki-tylko-w-cytatach":
            mapa[r["eli"]] = "n6-naglowki-tylko-w-cytatach"
    return mapa


# Paczka pracy: `a.id %% MODUL = RESZTA`. Pięć paczek biegnie równolegle w
# osobnych sesjach, a wszystkie piszą do `akty.jednostka`. Rozłączność po id
# gwarantuje, że dwie paczki nie sięgną po ten sam akt.
RESZTA: int | None = None
MODUL = 5
# Rejestr aktow, ktorym bieg rozciecia stron dziennika podmienil tekst. Dla nich
# zapisany sygnal N6 opisuje tekst, ktorego juz nie ma — liczy sie od nowa.
REJESTR_ROZCIECIA = ""
IDY_ROZCIECIA: set[int] = set()
# Dwa akty ze sladem sasiada w tresci — do przegladu recznego, nie przez bramke.
SLAD_SASIADA = {"MP/1947/759", "MP/1946/104"}
# Zdjęcie dwóch zastanych wyłączeń (`O-ocr`, `MP/` sprzed 2000) — patrz komentarz
# w zapytaniu niżej. Domyślnie wyłączone: to decyzja, nie zmiana cicha.
PELNY_ZAKRES = False
# Akt uchylony nadal ma przepisy i zakres obowiazywania w `akty.brzmienie`;
# zastane `a.w_mocy` bylo kolejnoscia pracy, nie warunkiem poprawnosci.
# Domyslnie bez zmiany — zdejmuje sie jawnie flaga.
TAKZE_NIEOBOWIAZUJACE = False
# Poziom najwyzszy z ustepow albo punktow dla aktow bez art./§. Opt-in: ryzyko
# pomylki z wyliczeniem w tresci jest tu inne niz przy art./§ i mierzy sie je
# osobno (dowod bramki rozbija precyzje na poziomy).
POZIOMY_NIZSZE = False
# Przyciecie glowy: tekst przed ostatnim powrotem do numeru 1. Skan strony
# Dziennika niesie ogon pozycji poprzedniej, wiec plik zaczyna sie od cudzych
# "Art. 28, 29, 31", a dopiero potem leci wlasne "Art. 1, 2, 3". Opt-in: zdjecie
# glowy jest bezpieczne tylko wtedy, gdy po powrocie do 1 idzie ciag 1..k.
PRZYTNIJ_GLOWE = False
TYPY: tuple[str, ...] = ("Rozporządzenie", "Ustawa", "Dekret", "Zarządzenie", "Uchwała")
PRZYROSTEK = ""


def kandydaci(pol, probka: int = 0):
    """Akty w mocy z tekstem non-OCR i zerem jednostek; priorytet art./§-typów."""
    limit = f"LIMIT {int(probka)}" if probka else ""
    paczka = "" if RESZTA is None else f"AND a.id %% {MODUL} = {RESZTA}"
    warunek_mocy = "true" if TAKZE_NIEOBOWIAZUJACE else "a.w_mocy"
    wylaczenia = "" if PELNY_ZAKRES else (
        "AND coalesce(t.sposob_wydobycia, '') <> 'ocr'\n"
        "               AND NOT (left(a.eli, 3) = 'MP/' AND a.rok < 2000)")
    with pol.cursor(name="kand") as k:
        k.itersize = 500
        k.execute(f"""
            SELECT a.id, a.eli, a.typ, a.pozycja,
                   coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
                   a.data_uchylenia AS do_,
                   coalesce(t.odpowiada_stanowi_biezacemu, false) AS biez,
                   t.tekst
              FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
             -- Dwa wyłączenia zastane, bez zapisanego uzasadnienia. Pomiar
             -- z 15.09.2026 mówi, ile kosztują: `O-ocr` zabiera 2 239 aktów,
             -- z których po bramkach przeszłoby kilkadziesiąt (przewaga to
             -- `brak-znacznika` i sygnał N6), a `MP` sprzed 2000 zabiera 6 411,
             -- z których **przeszłyby 354**. Zdjęcie drugiego wyłączenia jest
             -- więc realną wartością — ale dowód bramki stoi na zbiorze z prawdą
             -- z `akty.jednostka`, a te akty jednostek nie mają, więc precyzji
             -- dla nich nikt nie zmierzył. Do decyzji, nie do cichej zmiany.
             WHERE {warunek_mocy}
               {wylaczenia}
               AND NOT EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.akt_id = a.id)
               AND a.typ = ANY(%s)
               {paczka}
             ORDER BY (a.typ = ANY(%s)) DESC, a.typ, a.id
             {limit}
        """, (list(TYPY), list(PRIORYTET)))
        kolumny = [c.name for c in k.description]
        for r in k:
            yield dict(zip(kolumny, r))


def wybrany_poziom(row: dict) -> str:
    return (poziom_aktu(row["typ"], row["tekst"] or "")
            if POZIOMY_NIZSZE else POZIOM[row["typ"]])


def zbadaj(row: dict, n6: dict) -> tuple[list[tuple[int, str]] | None, str | None]:
    """Zwraca (fragmenty, None) gdy akt przechodzi bramkę, inaczej (None, powod)."""
    if row["eli"] in SLAD_SASIADA:
        return None, "slad-sasiada-do-przegladu"
    powod_n6 = n6.get(row["eli"])
    # Akt z rejestru rozciecia ma inny tekst niz ten, na ktorym N6 liczyl swoj
    # sygnal — zapisany powod opisuje plik, ktorego juz nie ma. Liczymy od nowa:
    # pre-filtr pomijamy, a poprawnosc ciecia sprawdzamy zgodnoscia z niezaleznym
    # rozbiorem N6 na tekscie biezacym.
    po_rozcieciu = row["id"] in IDY_ROZCIECIA
    # Tani pre-filtr N6 opieral sie na zdaniu "bramka ciaglosci i tak by ten akt
    # odrzucila". Przy zdejmowaniu glowy zdanie przestaje byc prawdziwe: wada
    # numeracji, ktora N6 zobaczyl, to wlasnie cudzy ogon na poczatku pliku.
    # Sygnal o naglowkach w cytatach zostaje — mowi o czym innym.
    if powod_n6 and not po_rozcieciu and not (
            PRZYTNIJ_GLOWE and powod_n6 == "n6-numeracja-nieciagla"):
        return None, powod_n6
    poziom = (poziom_aktu(row["typ"], row["tekst"] or "")
              if POZIOMY_NIZSZE else POZIOM[row["typ"]])
    try:
        frag = potnij(poziom, row["tekst"] or "", row.get("pozycja"))
    except Odrzut as o:
        return None, o.powod
    if po_rozcieciu and powod_n6:
        # Miara zastepcza dla materialu bez zbioru z prawdą: rozbior N6 na tym samym
        # tekscie nie moze widziec wiecej jednostek poziomu najwyzszego niz bramka.
        # Gdy widzi — akt jest podciety i idzie do kolejki, nie do bazy.
        zbior_n6 = rozbior_n6(row["tekst"], poziom)
        if zbior_n6 is None:
            return None, "n6-biezacy-blad-rozbioru"
        if zbior_n6 and not zbior_n6 <= {str(n) for n, _ in frag}:
            return None, "n6-biezacy-widzi-wiecej-jednostek"
    od, do_ = row["od"], row["do_"]
    if od is not None and do_ is not None and do_ <= od:
        # Cały akt uchylony nie później, niż wszedł w życie — zakres pusty dla
        # wszystkich jednostek. Dat nie zgadujemy (reguła z 09).
        return None, "uchylenie-nie-pozniej-niz-wejscie"
    return frag, None


def analiza(pol, probka: int, n6: dict):
    licz = {"kandydatow": 0, "przepuszczonych": 0, "jednostek": 0}
    odrzuty: dict[str, int] = {}
    per_poziom = {"par": 0, "art": 0, "ust": 0, "pkt": 0}
    per_typ: dict[str, int] = {}
    przyklady: list[dict] = []
    zebrane: list[dict] = []
    for row in kandydaci(pol, probka):
        licz["kandydatow"] += 1
        frag, powod = zbadaj(row, n6)
        if frag is None:
            odrzuty[powod] = odrzuty.get(powod, 0) + 1
            continue
        licz["przepuszczonych"] += 1
        licz["jednostek"] += len(frag)
        poziom = wybrany_poziom(row)
        per_poziom[poziom] += 1
        per_typ[row["typ"]] = per_typ.get(row["typ"], 0) + 1
        row["_frag"] = frag
        zebrane.append(row)
        wpis = {"eli": row["eli"], "typ": row["typ"], "poziom": poziom,
                "jednostek": len(frag),
                "fragmenty": [f"{n}: {t[:70]}" for n, t in frag[:5]]}
        if len(przyklady) < 60:
            przyklady.append(wpis)
        elif random.random() < 60 / licz["przepuszczonych"]:
            przyklady[random.randrange(60)] = wpis
    return licz, odrzuty, per_poziom, per_typ, przyklady, zebrane


def dowod_bramki(pol, n6: dict) -> dict:
    """Miara #1: cutter+bramka na zbiorze z prawdą (`porownanie-artykuly.jsonl`).

    Porównanie WPROST z autorytatywnymi jednostkami (`akty.jednostka`, poziom
    art/par), a nie z liczbami N6 — te ostatnie liczą cięcie N6, nie to. Uwaga:
    sam wykaz `artykuly` bywa niepełny (ma dziury w numeracji, np. DU/1999/226
    ma 1..22, autorytatywny gubi 4,5,7,15,21,22) i niesie artefakty ('0',
    nazwa załącznika). Mój wynik jest z konstrukcji ciągły 1..k, więc:
      * dokładny  — zbiór mój == autorytatywny (bez '0'/nienumerycznych);
      * pełny     — autorytatywny ⊆ mój (nic nie gubię; nadmiar wypełnia dziury
                    niepełnego wykazu, cięcie ciągłe → poprawny);
      * podcięty  — mój ⊂ autorytatywny (urwane, ale bez błędnej jednostki);
      * rozjazd   — zbiory rozłączne inaczej (jedyny nośnik błędnej jednostki).
    precyzja_aktu (dokładny + pełny) musi być ≥0,98.
    """
    plik = N6 / "porownanie-artykuly.jsonl"
    if not plik.exists():
        return {"blad": "brak porownanie-artykuly.jsonl"}
    prawda = {}
    for linia in plik.open(encoding="utf-8"):
        if linia.strip():
            r = json.loads(linia)
            prawda[r["eli"]] = r
    with pol.cursor() as k:
        k.execute("CREATE TEMP TABLE dowod_eli(eli text)")
        with k.copy("COPY dowod_eli(eli) FROM STDIN") as kopia:
            for e in prawda:
                kopia.write_row((e,))
        k.execute("""
            SELECT a.id, a.eli, a.typ, a.pozycja,
                   coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
                   a.data_uchylenia AS do_,
                   coalesce(t.odpowiada_stanowi_biezacemu, false) AS biez, t.tekst
              FROM dowod_eli d JOIN akty.akt a ON a.eli = d.eli
              JOIN akty.akt_tekst t ON t.akt_id = a.id
             WHERE coalesce(t.sposob_wydobycia, '') <> 'ocr' AND a.typ = ANY(%s)
        """, (list(POZIOM),))
        kolumny = [c.name for c in k.description]
        wiersze = [dict(zip(kolumny, r)) for r in k.fetchall()]
        ident = [w["id"] for w in wiersze]
        # Poziom najwyzszy prawdy to jednostka bez rodzica w numerze kanonicznym,
        # a nie z gory ustalone art/par — inaczej akt, ktorego wydawca oznaczyl
        # sam ustep, mialby prawde pusta i nie dalby sie ocenic.
        k.execute("SELECT akt_id, numer_kanon FROM akty.jednostka "
                  "WHERE akt_id = ANY(%s) AND numer_kanon NOT LIKE %s "
                  "AND poziom IN ('art', 'par', 'ust', 'pkt')",
                  (ident, r"%\_%"))
        autor: dict[int, set] = {}
        for aid, kanon in k.fetchall():
            autor.setdefault(aid, set()).add(kanon)

    ocenionych = przepuszczonych = 0
    kat = {"dokladny": 0, "pelny": 0, "podciety": 0, "rozjazd": 0}
    # Ryzyko pomylki jest inne na kazdym poziomie: wyliczenie "1) ..." w tresci
    # wyglada jak punkt, a "1." jak ustep — dlatego precyzja liczona osobno.
    wg_poziomu: dict[str, dict[str, int]] = {}
    surowo_perfekcyjnych = sum(
        1 for e in prawda if not prawda[e]["tylko_nowe"] and not prawda[e]["tylko_obecne"])
    rozjazd_przyklady: list[dict] = []
    for row in wiersze:
        ocenionych += 1
        frag, _ = zbadaj(row, n6)
        if frag is None:
            continue
        przepuszczonych += 1
        p_akt = wybrany_poziom(row)
        w = wg_poziomu.setdefault(p_akt, {"przepuszczonych": 0, "poprawnych": 0,
                                          "rozjazd": 0, "podciety": 0})
        w["przepuszczonych"] += 1
        moje = {str(n) for n, _ in frag}
        # tylko numeryczne znaczniki najwyższego poziomu; '0' i nazwy załączników
        # to artefakty wykazu, których cutter (słusznie) nie tworzy
        a = {x for x in autor.get(row["id"], set()) if x.isdigit() and x != "0"}
        if moje == a:
            kat["dokladny"] += 1
            w["poprawnych"] += 1
        elif a <= moje:
            kat["pelny"] += 1
            w["poprawnych"] += 1
        elif moje < a:
            kat["podciety"] += 1
            w["podciety"] += 1
        else:
            kat["rozjazd"] += 1
            w["rozjazd"] += 1
            if len(rozjazd_przyklady) < 20:
                rozjazd_przyklady.append({
                    "eli": row["eli"], "typ": row["typ"],
                    "moje_nadmiar": sorted(moje - a)[:6],
                    "autor_nadmiar": sorted(a - moje)[:6]})
    poprawnych = kat["dokladny"] + kat["pelny"]
    return {
        "aktow_z_prawda_ocenionych": ocenionych,
        "przepuszczonych_przez_bramke": przepuszczonych,
        "rozklad": kat,
        "precyzja_aktu": round(poprawnych / przepuszczonych, 4) if przepuszczonych else None,
        "precyzja_aktu_dokladny": round(kat["dokladny"] / przepuszczonych, 4)
        if przepuszczonych else None,
        "precyzja_bez_blednej_jednostki": round(
            (przepuszczonych - kat["rozjazd"]) / przepuszczonych, 4) if przepuszczonych else None,
        "surowa_precyzja_bez_bramki": round(surowo_perfekcyjnych / len(prawda), 4),
        "bar": 0.98,
        "precyzja_per_poziom": {
            p: {**w, "precyzja": round(w["poprawnych"] / w["przepuszczonych"], 4)}
            for p, w in sorted(wg_poziomu.items()) if w["przepuszczonych"]},
        "rozjazd_przyklady": rozjazd_przyklady,
    }


def na_sucho(pol, probka: int, dowod: bool) -> int:
    t0 = time.time()
    pol.execute("SET default_transaction_read_only = on")
    n6 = sygnaly_n6()
    licz, odrzuty, per_poziom, per_typ, przyklady, _ = analiza(pol, probka, n6)
    metr = {
        "tryb": "na-sucho",
        "paczka": "wszystkie" if RESZTA is None else f"id %% {MODUL} = {RESZTA}",
        "pelny_zakres": PELNY_ZAKRES,
        "takze_nieobowiazujace": TAKZE_NIEOBOWIAZUJACE,
        "poziomy_nizsze": POZIOMY_NIZSZE,
        "przytnij_glowe": PRZYTNIJ_GLOWE,
        "rejestr_rozciecia": REJESTR_ROZCIECIA,
        "typy": list(TYPY),
        "probka_kandydatow": probka or "wszystkie",
        "kandydatow_zbadanych": licz["kandydatow"],
        "aktow_przepuszczonych": licz["przepuszczonych"],
        "jednostek_spodziewanych": licz["jednostek"],
        "przepuszczonych_per_poziom": per_poziom,
        "przepuszczonych_per_typ": dict(sorted(per_typ.items(), key=lambda x: -x[1])),
        "odrzuty_per_powod": dict(sorted(odrzuty.items(), key=lambda x: -x[1])),
        "sygnalow_n6_wczytano": len(n6),
        "sekund": round(time.time() - t0, 1),
    }
    if dowod:
        metr["dowod_bramki"] = dowod_bramki(pol, n6)
    metr["przyklady"] = przyklady
    DZIENNIK.mkdir(parents=True, exist_ok=True)
    # Nazwa z numerem paczki: pięć paczek biegnie równolegle i wspólny plik
    # metryki nadpisywałyby sobie nawzajem.
    (DZIENNIK / f"METRYKA-segmentacja-aktow-sucho{PRZYROSTEK}.json").write_text(
        json.dumps(metr, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in metr.items() if k != "przyklady"},
                     ensure_ascii=False, indent=1))
    print("PRZYKŁADY:", json.dumps(przyklady[:8], ensure_ascii=False, indent=1))
    return 0


def przygotuj_rejestr(pol) -> None:
    """Tabela biegu i indeks na kolumnie `bieg` — CONCURRENTLY, bez blokady."""
    with pol.cursor() as k:
        k.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        k.execute("""CREATE TABLE IF NOT EXISTS naprawy.podjednostki_wstawione (
                       id bigint, nr bigint, rodzaj text, bieg text,
                       wstawiono timestamptz default now())""")
    pol.commit()
    stare = pol.autocommit
    pol.autocommit = True
    with pol.cursor() as k:
        k.execute("CREATE INDEX CONCURRENTLY IF NOT EXISTS podjednostki_wstawione_bieg_idx "
                  "ON naprawy.podjednostki_wstawione (bieg)")
    pol.autocommit = stare


CTE = """
  WITH nowe AS (
    INSERT INTO akty.jednostka
      (akt_id, numer_kanon, oznaczenie, sciezka, uchylony, poziom, pozycja, nr)
    SELECT akt_id, numer_kanon, oznaczenie, sciezka::ltree, uchylony, poziom, pozycja,
           nextval('wspolne.danacolex_nr_seq')
      FROM wsad
     -- Ten sam warunek, co przy brzmieniu niżej. Bez niego akt o zwyrodniałym
     -- zakresie obowiązywania (uchylony tego samego dnia, w którym wszedł w życie,
     -- albo wcześniej) dostawał jednostki bez ani jednego brzmienia: adres
     -- rozwiązywał się na byt, pod którym nie ma tekstu. Tak powstały 73 takie
     -- jednostki w ośmiu aktach, wykryte 15.09.2026.
     WHERE do_ IS NULL OR do_ > od
    ON CONFLICT (akt_id, numer_kanon) DO NOTHING
    RETURNING id, nr, akt_id, numer_kanon, poziom
  ), adresy AS (
    SELECT n.id, n.nr, w.eli, w.od, w.do_, w.tekst, w.zrodlo,
           '/akty/' || w.eli || '/' || wspolne.adres_segment(n.poziom, n.numer_kanon) AS podstawa
      FROM nowe n JOIN wsad w ON w.akt_id = n.akt_id AND w.numer_kanon = n.numer_kanon
  ), ii AS (
    INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
    SELECT a.nr, 'jednostka', 'akty', 'jednostka', a.id,
           CASE WHEN EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.adres_trwaly = a.podstawa)
                  OR count(*) OVER (PARTITION BY a.podstawa) > 1
                THEN a.podstawa || '/j-' || a.id ELSE a.podstawa END
      FROM adresy a
    RETURNING nr
  ), ib AS (
    INSERT INTO akty.brzmienie (jednostka_id, obowiazuje, tekst, zrodlo, pewnosc, akt_zmieniajacy)
    SELECT a.id, daterange(a.od, a.do_, '[)'), a.tekst, a.zrodlo, %(pewnosc)s, '{}'
      FROM adresy a
     WHERE a.do_ IS NULL OR a.do_ > a.od
    RETURNING jednostka_id
  )
  INSERT INTO naprawy.podjednostki_wstawione (id, nr, rodzaj, bieg)
  SELECT a.id, a.nr, 'jednostka', %(bieg)s FROM adresy a
"""


# Oznaczenie jednostki — ta sama postac, co w torze HTML i w zastanej bazie.
OZNACZENIE = {"art": "art. {}", "par": "§ {}", "ust": "ust. {}", "pkt": "pkt {}"}


def wiersze_aktu(row: dict) -> list[tuple]:
    poziom = wybrany_poziom(row)
    zrodlo = "biezace" if row["biez"] else "historyczne"
    out = []
    for pozycja, (num, frag) in enumerate(row["_frag"], start=1):
        kanon = str(num)
        out.append((row["id"], kanon, OZNACZENIE[poziom].format(num), f"{poziom}.{kanon}",
                    False, poziom, pozycja, row["eli"], row["od"], row["do_"],
                    frag, zrodlo))
    return out


def wczytaj(pol, partia: int, maks_aktow: int = 0) -> int:
    bieg = time.strftime("%Y%m%dT%H%M%S") + PRZYROSTEK
    log = (DZIENNIK / f"segmentacja-aktow-wczytanie{PRZYROSTEK}-{bieg}.log").open("w", encoding="utf-8")

    def wpisz(x: str) -> None:
        log.write(x + "\n"); log.flush(); print(x, flush=True)

    przygotuj_rejestr(pol)
    with pol.cursor() as k:
        k.execute("""INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka)
                     VALUES ('segmentacja-aktow', %s, now(), %s) RETURNING id""",
                  ("baza/naprawy/16_segmentacja_aktow_w_mocy.py",
                   json.dumps({"bieg": bieg, "typy": list(TYPY),
                               "pelny_zakres": PELNY_ZAKRES,
                               "takze_nieobowiazujace": TAKZE_NIEOBOWIAZUJACE,
                               "poziomy_nizsze": POZIOMY_NIZSZE,
                               "przytnij_glowe": PRZYTNIJ_GLOWE,
                               "rejestr_rozciecia": REJESTR_ROZCIECIA,
                               "aktow_w_rejestrze_rozciecia": len(IDY_ROZCIECIA),
                               "rejestr_cofniecia":
                               f"naprawy.podjednostki_wstawione WHERE bieg='{bieg}'"},
                              ensure_ascii=False)))
        bieg_id = k.fetchone()[0]
    pol.commit()
    n6 = sygnaly_n6()

    # Kandydatów i cięcie liczymy raz do pamięci — akt trzyma wszystkie swoje
    # jednostki razem, więc partia idzie po AKTACH (atomowo, wznawialnie:
    # kandydat wymaga zera jednostek aktu, akt domknięty nie wróci).
    zebrane: list[dict] = []
    do_kolejki: list[tuple[int, str, dict]] = []
    for row in kandydaci(pol, 0):
        frag, powod = zbadaj(row, n6)
        if frag is None:
            do_kolejki.append((row["id"], powod, {"eli": row["eli"], "typ": row["typ"]}))
        else:
            row["_frag"] = frag
            zebrane.append(row)
    if maks_aktow and len(zebrane) > maks_aktow:
        # Pierwszy bieg na małej partii, żeby sprawdzić cofnięcie na żywych
        # wierszach. Odrzuty do kolejki też przycinamy — inaczej bieg próbny
        # zapisałby adnotacje o całej paczce.
        zebrane = zebrane[:maks_aktow]
        do_kolejki = []
        wpisz(f"OGRANICZENIE: bieg próbny na {maks_aktow} aktach, bez wpisów do kolejki")
    wpisz(f"aktów do wstawienia: {len(zebrane)}, do kolejki: {len(do_kolejki)}")

    wstawionych = 0
    for i in range(0, len(zebrane), partia):
        blok = zebrane[i:i + partia]
        wiersze = [w for row in blok for w in wiersze_aktu(row)]
        with pol.cursor() as k:
            k.execute("""CREATE TEMP TABLE wsad (
                           akt_id bigint, numer_kanon text, oznaczenie text,
                           sciezka text, uchylony boolean, poziom text, pozycja int,
                           eli text, od date, do_ date, tekst text, zrodlo text)
                         ON COMMIT DROP""")
            with k.copy("COPY wsad FROM STDIN") as kopia:
                for w in wiersze:
                    kopia.write_row(w)
            k.execute("ANALYZE wsad")
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            przed = k.fetchone()[0]
            k.execute(CTE, {"pewnosc": PEWNOSC, "bieg": bieg})
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            wstawionych = k.fetchone()[0]
        pol.commit()
        wpisz(f"partia {i // partia + 1}: +{wstawionych - przed}, łącznie {wstawionych}")

    # Odrzuty do kolejki — jawny powód, bez duplikatów po kluczu jednostki=akt_id.
    with pol.cursor() as k:
        for akt_id, powod, dane in do_kolejki:
            k.execute("""INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)
                         SELECT 'segmentacja-aktow', 'akty', 'akt', %s, %s, %s
                          WHERE NOT EXISTS (SELECT 1 FROM wspolne.kolejka_reczna q
                                             WHERE q.etap='segmentacja-aktow' AND q.klucz=%s
                                               AND q.powod=%s)""",
                      (akt_id, powod, json.dumps(dane, ensure_ascii=False), akt_id, powod))
    pol.commit()

    dane = {"bieg": bieg, "bieg_id": bieg_id, "jednostek_wstawionych": wstawionych,
            "aktow_wstawionych": len(zebrane), "aktow_do_kolejki": len(do_kolejki)}
    with pol.cursor() as k:
        k.execute("""UPDATE wspolne.dziennik_biegow
                        SET koniec = now(), wejscie = %s, wyjscie = %s,
                            odrzucone = %s, wynik = 'ok',
                            metryka = metryka || %s::jsonb
                      WHERE id = %s""",
                  (len(zebrane) + len(do_kolejki), wstawionych, len(do_kolejki),
                   json.dumps(dane, ensure_ascii=False), bieg_id))
    pol.commit()
    (DZIENNIK / f"METRYKA-segmentacja-aktow{PRZYROSTEK}.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    wpisz(json.dumps(dane, ensure_ascii=False))
    log.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--probka", type=int, default=0,
                    help="ogranicz kandydatów do N (tylko na-sucho)")
    ap.add_argument("--partia", type=int, default=500, help="aktów na partię (wczytaj)")
    ap.add_argument("--bez-dowodu", action="store_true",
                    help="pomiń dowód bramki na zbiorze z prawdą")
    ap.add_argument("--reszta", type=int, default=None,
                    help="paczka pracy: bierz tylko akty o a.id %% modul = reszta")
    ap.add_argument("--modul", type=int, default=5, help="dzielnik paczki (domyślnie 5)")
    ap.add_argument("--maks-aktow", type=int, default=0,
                    help="ogranicz bieg do N aktów (bieg próbny pod cofnięcie)")
    ap.add_argument("--pelny-zakres", action="store_true",
                    help="zdejmij wyłączenia OCR i 'MP/' sprzed 2000")
    ap.add_argument("--przytnij-glowe", action="store_true",
                    help="zdejmij ogon poprzedniej pozycji sprzed własnego Art./§ 1")
    ap.add_argument("--poziomy-nizsze", action="store_true",
                    help="dla aktów bez art./§ tnij na ust./pkt (poziom z treści)")
    ap.add_argument("--takze-nieobowiazujace", action="store_true",
                    help="bierz też akty uchylone (domyślnie tylko w mocy)")
    ap.add_argument("--rejestr-rozciecia", default="",
                    help="tabela rejestru rozciecia stron; dla jej aktow zapisany "
                         "sygnal N6 zastapiony rozbiorem na tekscie biezacym")
    ap.add_argument("--typy", default="",
                    help="ogranicz do typów po przecinku, np. 'Ustawa'")
    a = ap.parse_args()
    global RESZTA, MODUL, PELNY_ZAKRES, PRZYROSTEK, TAKZE_NIEOBOWIAZUJACE, TYPY, POZIOMY_NIZSZE, PRZYTNIJ_GLOWE, REJESTR_ROZCIECIA, IDY_ROZCIECIA
    RESZTA, MODUL, PELNY_ZAKRES = a.reszta, a.modul, a.pelny_zakres
    TAKZE_NIEOBOWIAZUJACE = a.takze_nieobowiazujace
    POZIOMY_NIZSZE = a.poziomy_nizsze
    PRZYTNIJ_GLOWE = a.przytnij_glowe
    REJESTR_ROZCIECIA = a.rejestr_rozciecia
    if a.typy:
        wybrane = tuple(t.strip() for t in a.typy.split(",") if t.strip())
        nieznane = [t for t in wybrane if t not in POZIOM]
        if nieznane:
            ap.error("typy spoza obsługiwanych: " + ", ".join(nieznane))
        TYPY = wybrane
    PRZYROSTEK = "" if RESZTA is None else f"-p{RESZTA}z{MODUL}"
    if RESZTA is not None and not 0 <= RESZTA < MODUL:
        ap.error("--reszta musi mieścić się w [0, --modul)")
    random.seed(16)
    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    if REJESTR_ROZCIECIA:
        if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", REJESTR_ROZCIECIA):
            ap.error("--rejestr-rozciecia: nazwa postaci schemat.tabela")
        with pol.cursor() as k:
            k.execute(f"SELECT akt_id FROM {REJESTR_ROZCIECIA}")
            IDY_ROZCIECIA = {r[0] for r in k.fetchall()}
    if a.wczytaj:
        return wczytaj(pol, a.partia, a.maks_aktow)
    return na_sucho(pol, a.probka, not a.bez_dowodu)


if __name__ == "__main__":
    raise SystemExit(main())
