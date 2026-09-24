#!/usr/bin/env python3
"""Naprawa 152: data i rodzaj orzeczenia sprzeczne z nagłówkiem treści (24.09.2026).

Zakres: gałąź `orzeczenia`, wszystkie instancje poza `europejski-trybunal-praw-czlowieka`
i `trybunal-sprawiedliwosci-ue`, wyłącznie pliki z treścią (bez „Treści nie ma u źródła”).

Wada 1 — `Data:` w metryczce i data w nazwie pliku nie są datą orzeczenia (odczyt próbki:
data pozwu, zaskarżonego wyroku, wniosku). Dowodem jest formuła wydania w nagłówku treści —
w pierwszych ~600 znakach, przed uzasadnieniem, przed składem sądu i sentencją:
  * „WYROK / POSTANOWIENIE / UCHWAŁA / ZARZĄDZENIE … z dnia <data>” na początku wiersza
    (z dopiskami w rodzaju „W IMIENIU RZECZYPOSPOLITEJ POLSKIEJ”, „ŁĄCZNY”, „SA we Wrocławiu”),
  * wiersz „Dnia <data>” albo „z dnia <data>” tuż pod wierszem z rodzajem orzeczenia,
  * wiersz z miejscowością i datą („Warszawa, 18 listopada 2024 r.”, „Katowice, dnia …”),
  * „Data orzeczenia” z datą w nagłówku portalu orzeczeń sądów administracyjnych.
Gdy formuła jest jedna (albo kilka o tej samej dacie), data jest poprawna, nie wcześniejsza
niż rok z sygnatury i nie późniejsza niż dziś, a różni się od `Data:` — `Data:` dostaje datę
z formuły, plik dostaje nazwę z tą datą (numer DanacoLex zostaje) i przechodzi do katalogu
roku tej daty. Dwie różne daty w formułach, formuła z datą nieczytelną („Dnia 13 lutego
(...)”) albo brak formuły — plik zostaje. Plik zostaje też, gdy sygnatura w nagłówku treści
jest inna niż w metryczce (treść innej sprawy), i gdy daty różnią się tak, jak różni je
omyłka pisarska — samym rokiem, samym miesiącem albo dniem o jedną cyfrę / przestawienie
cyfr — chyba że treść podaje datę formuły drugi raz („po rozpoznaniu w dniu …”), a daty
z metryczki nie podaje wcale.

Wada 2 — `Rodzaj:` („wyrok”, „postanowienie”, „uchwała”, „zarządzenie”) sprzeczny
z pierwszym słowem nagłówka treści (po sygnaturze, numerze strony, „Metryka”, „SN”).
Etykieta portalu sądów powszechnych („Wyrok+Uzasadnienie”) też jest pierwszym słowem.
„UZASADNIENIE” daje rodzaj „wyrok” tylko wtedy, gdy tekst sam mówi, że uzasadnia wyrok
(„orzekł jak w sentencji wyroku”, „o czym orzeczono w pkt 2 wyroku”, „niniejszego wyroku”),
a nie mówi tego o postanowieniu, uchwale ani zarządzeniu. Nagłówek z dwoma różnymi
rodzajami (etykieta i nagłówek, dwa wiersze-nagłówki) — plik zostaje.

Pliku nie nadpisuje się w miejscu. Zmiana w miejscu: kopia oryginału do katalogu zdjętych,
nowa postać przez plik tymczasowy na tym samym dysku (poza biblioteką) i os.replace.
Zmiana nazwy: oryginał przeniesiony (os.rename) do katalogu zdjętych, nowa postać wchodzi
przez os.link (nie nadpisze pliku, który w międzyczasie powstał). Zbieg nazw z plikiem o tej
samej treści (po normalizacji białych znaków): zmieniany plik jest kopią — schodzi jako kopia,
a jego teza i autoteza przechodzą do pliku, który zostaje, jeśli tam ich nie ma. Zbieg z inną
treścią: do nazwy dochodzi odcisk treści (blake2b 4 bajty, „odc-” przed samymi cyframi).
Plik zmieniony w ostatnich 10 minutach (przez inny tor) jest pomijany i wypisany.
Każdy ruch ma wiersz w MANIFEST.tsv; cofnięcie = przeniesienie pliku z katalogu zdjętych
z powrotem i zdjęcie pliku pod nową ścieżką.

Pętla poprawkowa 2 (po weryfikacji) poprawiła tu wykrywanie nagłówka i dodała straże; opis zmian i bieg:
`n152_petla2.py` (wersja z pętli 1 leży w katalogu naprawy jako n152_data_rodzaj_orzeczen.petla-1.py).

    python-lex baza/naprawy/n152_data_rodzaj_orzeczen.py              # próba na sucho, cała gałąź
    python-lex baza/naprawy/n152_data_rodzaj_orzeczen.py --wykonaj    # wykonanie wg planu próby
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import os
import re
import shutil
import sys
import time
from collections import Counter
from datetime import date
from multiprocessing import Pool
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBL = KORZEN / "zrodla_biblioteka"
ORZ = BIBL / "orzeczenia"
POZA_ZAKRESEM = {"europejski-trybunal-praw-czlowieka", "trybunal-sprawiedliwosci-ue"}
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-data-rodzaj-orzeczen")
TMP = ZDJETE / ".tmp"
PLAN = ZDJETE / "PLAN.na-sucho.tsv"
DZIS = date(2026, 9, 24)
SWIEZOSC_S = 600
PROCESY = 8
OKNO = 600
ZNACZNIK = "\nTreść:"
BRAK_TRESCI = "Treści nie ma u źródła"
RODZAJE = {"wyrok", "postanowienie", "uchwała", "zarządzenie"}

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "września": 9, "wrzesnia": 9, "października": 10,
    "pazdziernika": 10, "listopada": 11, "grudnia": 12,
}
RZYMSKIE = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8,
            "IX": 9, "X": 10, "XI": 11, "XII": 12}
DUZE = "A-ZĄĆĘŁŃÓŚŹŻ"
MALE = "a-ząćęłńóśźż"
LITERA = f"{DUZE}{MALE}"
W_DATA = re.compile(
    rf"(?P<d>\d{{1,2}})\s*\.?\s*(?:(?P<ms>(?i:{'|'.join(MIESIACE)}))(?![{LITERA}])\s*,?"
    r"|(?P<mr>[IVX]{1,4})(?:\s*\.|\s+(?=\d{4}))|(?P<mn>\d{1,2})\s*[.\-/])\s*(?P<y>\d{4})(?!\d)"
    r"|(?P<iy>\d{4})-(?P<im>\d{2})-(?P<id>\d{2})(?!\d)")
SLOWA_RODZAJU = {"WYROK": "wyrok", "POSTANOWIENIE": "postanowienie", "UCHWAŁA": "uchwała",
                 "ZARZĄDZENIE": "zarządzenie", "UZASADNIENIE": "uzasadnienie"}
KW = r"(?:WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|Wyrok|Postanowienie|Uchwała|Zarządzenie)"
NIE_LITERA = rf"(?![{LITERA}])"
PREF_SYGN = r"(?:(?:SN\s+)?(?i:sygn)\.?\s*(?:akt)?\.?:?\s*[^\n]{2,30}?\s+)?"
# „KW … z dnia <data>” na początku wiersza; między rodzajem a datą bez odesłań do innego
# orzeczenia („od wyroku …”, „na skutek …”, „w sprawie …”).
W_KW_DNIA = re.compile(rf"^{PREF_SYGN}(?P<kw>{KW}){NIE_LITERA}(?P<mid>[^\n]{{0,90}}?)"
                       rf"(?:^|(?<=[\s,]))(?:[Zz]\s+(?:dnia|DNIA)|[Dd]nia|DNIA|z|Z)\s+", re.M)
ZAKAZANE_W_SRODKU = re.compile(r"\b(?:od|na skutek|w sprawie|sprawy|wyroku|postanowienia|uchwały|"
                               r"zarządzenia|wyrokiem|postanowieniem|dnia)\b", re.I)
W_IMIENIU = re.compile(r"^W IMIENIU RZECZYPOSPOLITEJ POLSKIEJ\b(?P<mid>[^\n]{0,60}?)\s*(?:(?:[Dd]nia|DNIA)\s+)?(?=\d)", re.M)
# Nagłówek portalu: „Postanowienie Wojewódzki Sąd Administracyjny w Kielcach 2014-07-18 II SA/Ke 120/14”.
W_PORTAL = re.compile(rf"^(?P<kw>{KW}){NIE_LITERA}(?P<mid>[^\n]{{0,100}}?)\s(?=\d{{4}}-\d{{2}}-\d{{2}}\s)", re.M)
# „Dnia <data>” (także za „Sentencja”) albo „z dnia <data>” — to drugie tylko pod wierszem z rodzajem.
W_WIERSZ_DNIA = re.compile(r"^(?:Sentencja\s+)?(?:,\s*)?(?:(Dnia|DNIA)|[Zz] (?:dnia|DNIA)|dnia)\s+")
W_WIERSZ_KW = re.compile(rf"^{PREF_SYGN}{KW}{NIE_LITERA}[^\n]{{0,60}}$")
W_WIERSZ_IMIENIU = re.compile(r"^W IMIENIU RZECZYPOSPOLITEJ POLSKIEJ\.?$")
MIEJSCE = rf"[{DUZE}][{MALE}]+\.?(?:(?:\s|-)(?:[{DUZE}][{MALE}]+\.?|nad|n\.|Zdr\.|Maz\.|Wlkp\.|Śl\.|Lub\.))" \
          r"{0,3}"
W_MIEJSCE = re.compile(rf"^{PREF_SYGN}(?:{KW}\s+)?(?P<m>{MIEJSCE}),\s*(?:dnia\s+|dn\.\s*)?(?=\d)", re.M)
NIE_MIEJSCE = {"Sygn", "Data", "Sąd", "Dnia", "Przewodniczący", "Sędzia", "Sędziowie", "Protokolant",
               "Wyrok", "Postanowienie", "Uchwała", "Zarządzenie", "Warszawie"}
W_CBOSA = re.compile(r"(?:^|\s)Data orzeczenia\s*\n?\s*(?=\d{4}-\d{2}-\d{2})")
W_CIECIE = re.compile(r"(?<![+\w])(?:UZASADNIENIE|Uzasadnienie|U Z A S A D N I E N I E)(?![\w,])"
                      r"|\bw składzie\b|(?<![a-ząćęłńóśźż])po rozpoznaniu\b"
                      r"|\bTezy?\b(?=\s)")
W_ROZSTRZELONE = re.compile(rf"^(?:[{DUZE}] ){{3,}}[{DUZE}]$")
# Etykieta portalu sądów powszechnych: części dokumentu, pierwsza jest główna („Wyrok+Uzasadnienie+Zarządzenie”).
W_ETYKIETA = re.compile(r"^(Wyrok|Postanowienie|Uchwała|Zarządzenie|Uzasadnienie)(?:\+(?:Wyrok|Postanowienie|Uchwała|Zarządzenie|Uzasadnienie))+(?!\w)\s*")
# Sygnatura w nagłówku treści — do sprawdzenia, czy treść jest tą sprawą, co metryczka.
W_SYGN_KAND = re.compile(r"(?<![\w/])(?:[IVXL]{1,5}\s+)?[A-Z][A-Za-z]{0,6}\.?(?:/[A-Za-z]{1,4})?\s+\d{1,6}\s?/\s?\d{2,4}(?![\w/])")
W_SLOWO = re.compile(rf"[{LITERA}]+")
W_POMIJANE_NA_POCZATKU = re.compile(
    r"^(?:Metryka|SN|Sentencja|\||\[pic\]|\(\.\.\.\)(?:\s*\d{1,6}/\d{2,4})?|(?i:syg)\.?\s*akt\.?:?|"
    r"(?i:sygn)\.?\s*akt\.?:?|(?i:sygn)\.?:?|(?i:sygnatura)(?:\s+akt)?:?|\d{1,4}(?=\s|$)|[-–—]|/)\s*")
# Pętla 2 — rozklejanie nagłówka, numeracja wierszy, tytuł CBOSA, etykieta portalu na początku okna.
_LIT = f"{LITERA}"
_KW_ROZKLEJ = (r"(?:W Y R O K|P O S T A N O W I E N I E|U C H W A Ł A|Z A R Z Ą D Z E N I E|"
               r"U Z A S A D N I E N I E|WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|UZASADNIENIE)")
W_ROZKLEJ_START = re.compile(r"^[\w|(\[]")
W_KONIEC_GLOWY = re.compile(r"[Ww] składzie|[Ww] następującym|S[ąa]d\b|Naczelny|Wojewódzki|[Pp]o rozpoznaniu|"
                            r"[Pp]rzy udziale")
W_KW_W_GLOWIE = re.compile(rf"(?<![{_LIT}]){_KW_ROZKLEJ}(?=W IMIENIU|[^{_LIT}]|$)"
                           r"|(?<=\s)(?:Wyrok|Postanowienie|Uchwała|Zarządzenie)(?=\s)|W IMIENIU RZECZ")
W_PRZED_KW_DOZWOLONE = re.compile(r"Sentencja|\[pic\]|(?i:sygnatura|sygn|syg)\.?|(?i:akt)\.?:?|upr\.?|\bSN\b|\|")
W_SLOWO_TRESCI = re.compile(r"[a-ząćęłńóśźż]{3,}")
W_ROZKLEJ_PRZED = re.compile(
    r"\s*\|\s*|(?:\s*,){2,}\s*"
    rf"|(?<![{_LIT}])(?={_KW_ROZKLEJ}(?:W IMIENIU|[^{_LIT}]|$))"
    r"|(?<=\s)(?=(?:Wyrok|Postanowienie|Uchwała|Zarządzenie)\s)"
    r"|(?=W IMIENIU RZECZ)"
    rf"|(?<![{_LIT}])(?<![Zz]\s)(?=(?:Dnia|DNIA)\s*\d)")
W_ROZKLEJ_PO = re.compile(r"RZECZ\w*POSPOLITEJ\s+POLSKIEJ[\s,.]*")
W_NUMERACJA = re.compile(
    r"^(?:(?:\d{1,2}|[IVX]{1,4})\.)+(?:\d{1,2}|[a-z]\.)?"
    r"(?=[A-ZĄĆĘŁŃÓŚŹŻ]|\s+(?:W Y R O K|WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|UZASADNIENIE|W IMIENIU|"
    r"Dnia|DNIA|Sygn)|$)")
W_TYLKO_NUMERACJA = re.compile(r"^(?:(?:\d{1,3}|[IVX]{1,4}|[a-z])[.)]\s*)+$|^\d{1,3}$|^\(\.\.\.\)$")
W_ETYKIETA_WIERSZ = re.compile(r"^(?:Wyrok|Postanowienie|Uchwała|Zarządzenie|Uzasadnienie)"
                               r"(?:\+(?:Wyrok|Postanowienie|Uchwała|Zarządzenie|Uzasadnienie))*$")
# Tytuł strony CBOSA: „IV SA/Po 50/10 - Postanowienie WSA w Poznaniu z 2010-07-20”.
W_TYTUL_CBOSA = re.compile(r"^(?P<s>[^\n]{3,45}?) - (?P<kw>Wyrok|Postanowienie|Uchwała|Zarządzenie)\s+(?:WSA|NSA)\b"
                           r"[^\n]{0,60}?\sz\s+(?=\d{4}-\d{2}-\d{2}\s*$)", re.M)
W_TYTUL_CBOSA_POCZATEK = re.compile(r"^(?P<s>[^\n]{3,45}?) - (?P<kw>Wyrok|Postanowienie|Uchwała|Zarządzenie)\s+(?:WSA|NSA)\b")
# Wiersz samej daty („Dnia 11 kwietnia 2013 roku”, „Kraków, dnia 3 czerwca 2013”) — przed rodzajem, nie jest nim.
W_WIERSZ_SAMEJ_DATY = re.compile(rf"^(?:{MIEJSCE},\s*)?(?:(?:Dnia|DNIA|dnia|dn\.)\s*)?(?=\d)")
# Sygnatura na początku wiersza w dowolnej pisowni („I A Cz 2234/13”, „II SA/Po 252/24”, „IIISA/Wa 1947/05”).
W_SYGN_LUZNA = re.compile(r"^(?:[IVXL]{1,5}\s*)?(?:[A-ZĄĆĘŁŃÓŚŹŻ][A-Za-ząćęłńóśźż]{0,6}\.?\s*){1,3}"
                          r"(?:/\s*[A-Za-zŁł]{1,4}\s*)?\d{1,6}\s*(?:[-–]\s*\d{1,6}\s*)?/\s*\d{2,4}(?![\w/])\s*")
W_KW_SKLEJONY = re.compile(r"(WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|UZASADNIENIE)"
                           r"(?=[a-ząćęłńóśźż]|[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż])")
# Nagłówek portalu pisany małą literą („wyrok Sąd Okręgowy we Wrocławiu 2013-02-04 I C 1333/12 Stan prawny …”):
# data portalu bywa datą dokumentu, nie wydania (sentencja niżej podaje wtedy inną) — nie jest formułą.
W_PORTAL_MALY = re.compile(r"^(?:wyrok|postanowienie|uchwała|zarządzenie)(?: zaoczny| częściowy| łączny)?\s"
                           r"[^\n]{0,100}?\s(?P<iso>\d{4}-\d{2}-\d{2})\s")
# „UZASADNIENIE (do) wyroku (Sądu …) z (dnia) <data>” — data wyroku, którego treść jest uzasadnieniem.
W_UZAS_WYROKU = re.compile(
    r"(?<![+\w])(?:UZASADNIENIE|Uzasadnienie|U Z A S A D N I E N I E)(?![+\w])\s+(?:do\s+)?wyroku"
    r"(?:\s+(?:zaocznego|częściowego|końcowego|łącznego|wstępnego))?(?P<mid>[^\n]{0,140}?)"
    r"(?:^|(?<=[\s,]))(?:[Zz]\s+dnia|[Zz]|dnia|w\s+dniu)\s+(?=\d)")
# Między „wyroku” a datą: nazwa sądu, wydział, „zaocznego”, „wydanego na posiedzeniu niejawnym” — bez cyfr (inna
# data, sygnatura) i bez słów, od których zaczyna się już treść („Pozwem z dnia …”, „wniósł …”).
ZAKAZANE_UZAS = re.compile(r"\d|\b(?:od|na skutek|w sprawie|sprawy|postanowienia|uchwały|zarządzenia|wyrokiem|"
                           r"postanowieniem|dnia|dniu|pozw\w*|wni\w+)\b", re.I)
# Wiersz kończący się samym „Dnia” — data stoi w następnym wierszu.
W_DNIA_NA_KONCU = re.compile(r"(?:^|\s)(?:[Zz]\s+)?(?:[Dd]nia|DNIA)$")
# Rodzaj z datą w środku wiersza (poza formułą wydania) — do wypisania, nie do zmiany.
W_RODZAJ_DATA_W_WIERSZU = re.compile(rf"(?:{KW}){NIE_LITERA}[^\n]{{0,60}}?\b(?:[Zz]\s+)?(?:dnia|DNIA|Dnia)\s+(?=\d)")
# Uzasadnienie mówi, czego jest uzasadnieniem.
W_DOWOD_RODZAJU = [
    re.compile(r"\b(?:jak|o\s+czym)\s+(?:(?:też\s+)?(?:orzeczono|orzekł\w*|postanowiono|rozstrzygnięto)\s+)?"
               r"w\s+(?:sentencji|punkcie|punktach|pkt\.?|pkcie)(?![a-ząćęłńóśźż])[^.;]{0,40}?"
               r"\b(wyroku|postanowienia|uchwały|zarządzenia)\b"),
    re.compile(r"\bjak\s+w\s+(wyroku|postanowieniu|uchwale|zarządzeniu)\b"),
    re.compile(r"\bniniejsz\w*\s+(wyroku|wyrok|postanowienia|postanowienie|uchwały|uchwała|"
               r"zarządzenia|zarządzenie)\b"),
    re.compile(r"\bo\s+czym\s+orzeczono\b[^.;]{0,60}?\b(wyroku|postanowienia|uchwały|zarządzenia)\b"),
]
DOWOD_NA_RODZAJ = {"wyroku": "wyrok", "wyrok": "wyrok", "postanowienia": "postanowienie",
                   "postanowieniu": "postanowienie", "postanowienie": "postanowienie",
                   "uchwały": "uchwała", "uchwale": "uchwała", "uchwała": "uchwała",
                   "zarządzenia": "zarządzenie", "zarządzeniu": "zarządzenie", "zarządzenie": "zarządzenie"}
W_NAZWA = re.compile(r"^(?P<sygn>.+?)_(?P<data>\d{4}-\d{2}-\d{2}|bez-daty)(?P<ogon>_.+)?\.txt$")
W_ROK_SYGN = re.compile(r"/\s*(\d{4}|\d{2})\s*$")


def data_z_dopasowania(m: re.Match) -> str | None:
    """Zwraca datę ISO albo None, gdy dzień, miesiąc albo rok są niemożliwe."""
    if m.group("iy"):
        r, mi, d = int(m.group("iy")), int(m.group("im")), int(m.group("id"))
    else:
        d, r = int(m.group("d")), int(m.group("y"))
        if m.group("ms"):
            mi = MIESIACE[m.group("ms").lower()]
        elif m.group("mr"):
            mi = RZYMSKIE.get(m.group("mr"), 0)
        else:
            mi = int(m.group("mn"))
    if not (1918 <= r and 1 <= mi <= 12 and 1 <= d <= calendar.monthrange(r, mi)[1]):
        return None
    iso = f"{r:04d}-{mi:02d}-{d:02d}"
    return iso if date(r, mi, d) <= DZIS else None


def rozklej(s: str) -> list[str]:
    """Nagłówek sklejony w jeden wiersz (CBOSA „Sentencja … WYROKW IMIENIU … POLSKIEJDnia …”,
    „SN I ZI 70/24 POSTANOWIENIE Dnia …”, „WYROK W IMIENIU … 13 października 2020 r. Sąd …”)
    rozkłada na wiersze: rodzaj, „W IMIENIU …”, data. Tnie wyłącznie głowę wiersza — do nazwy sądu,
    składu albo „po rozpoznaniu” — i tylko wtedy, gdy przed rodzajem stoi sama sygnatura."""
    if not W_ROZKLEJ_START.match(s) or W_TYTUL_CBOSA_POCZATEK.match(s):
        return [s]
    cbosa = s.startswith(("Sentencja", "|"))
    k = W_KONIEC_GLOWY.search(s)
    koniec = min(k.start() if k else len(s), 320)
    glowa, reszta = s[:koniec], s[koniec:]
    kw = W_KW_W_GLOWIE.search(glowa)
    if not kw or kw.start() > 120 or (
            not cbosa and W_SLOWO_TRESCI.search(W_PRZED_KW_DOZWOLONE.sub(" ", glowa[:kw.start()]))):
        return [s]
    glowa = glowa.replace("[pic]", " ")
    glowa = W_ROZKLEJ_PRZED.sub("\n", glowa)
    glowa = W_ROZKLEJ_PO.sub(lambda m: m.group(0).rstrip(" ,.") + "\n", glowa)
    czesci = [c.strip(" |,") for c in glowa.split("\n")]
    czesci = [c for c in czesci if c]
    if not czesci:
        return [s]
    czesci[-1] = (czesci[-1] + reszta).strip()
    return czesci


def wiersze_tresci(tresc: str, ile: int = 6000) -> list[str]:
    wynik = []
    for nr, w in enumerate(tresc[:ile].replace("​", "").replace("﻿", "").split("\n")):
        s = " ".join(w.split())
        if not s:
            continue
        kawalki = rozklej(s) if len(wynik) < 8 else [s]
        for s in kawalki:
            if len(wynik) < 15:
                s = W_NUMERACJA.sub("", s, count=1).strip()
                if not s or W_TYLKO_NUMERACJA.match(s):
                    continue
            if W_ROZSTRZELONE.match(s):
                s = s.replace(" ", "")
            if len(wynik) < 15 and wynik and W_DNIA_NA_KONCU.search(wynik[-1]):
                wynik[-1] = wynik[-1] + " " + s
                continue
            wynik.append(s)
    return wynik


def formuly(wiersze: list[str]) -> tuple[list[tuple[str, str | None]], str]:
    """Formuły wydania w nagłówku: lista (rodzaj formuły, data albo None = nieczytelna)."""
    tekst = "\n".join(wiersze)[:OKNO + 200]
    # Etykieta portalu w pierwszym wierszu („Uzasadnienie”, „Uzasadnienie+Zarządzenie”) nie kończy nagłówka.
    od = len(wiersze[0]) + 1 if wiersze and W_ETYKIETA_WIERSZ.match(wiersze[0]) else 0
    c = W_CIECIE.search(tekst, od)
    koniec = min(c.start() if c else OKNO, OKNO)
    wynik: list[tuple[int, str, str | None]] = []

    def data_od(poz: int, rodzaj: str, wymagana: bool) -> None:
        m = W_DATA.match(tekst, poz)
        iso = data_z_dopasowania(m) if m else None
        if iso or wymagana:
            wynik.append((poz, rodzaj, iso))

    for m in W_KW_DNIA.finditer(tekst):
        if m.start("kw") >= koniec or ZAKAZANE_W_SRODKU.search(m.group("mid")):
            continue
        # „z <data>” bez „dnia” liczy się tylko, gdy data się czyta.
        data_od(m.end(), "rodzaj-z-dnia", wymagana=not m.group(0).rstrip().endswith((" z", "\nz")) and
                not re.search(r"(?:^|\s)z\s+$", m.group(0)))
    for m in W_IMIENIU.finditer(tekst):
        if m.start() < koniec and not ZAKAZANE_W_SRODKU.search(m.group("mid")):
            # Bez „Dnia” cyfra za formułą bywa numeracją („POLSKIEJ 3Sąd Okręgowy”) — wtedy się nie liczy.
            data_od(m.end(), "w-imieniu-dnia", "nia" in m.group(0)[30:].lower())
    for m in W_PORTAL.finditer(tekst):
        if m.start() < koniec and not ZAKAZANE_W_SRODKU.search(m.group("mid")):
            data_od(m.end(), "naglowek-portalu", True)
    linie = tekst.split("\n")
    poz = 0
    for i, s in enumerate(linie):
        if poz >= koniec:
            break
        pop = linie[i - 1] if i else ""
        pod_naglowkiem = bool(W_WIERSZ_KW.match(pop) or W_WIERSZ_IMIENIU.match(pop)) and "dnia" not in pop.lower()
        d = W_WIERSZ_DNIA.match(s)
        if d and (d.group(1) or pod_naglowkiem):
            data_od(poz + d.end(), "wiersz-dnia", True)
        elif pod_naglowkiem and W_DATA.match(s):
            data_od(poz, "wiersz-daty", False)
        poz += len(s) + 1
    for m in W_MIEJSCE.finditer(tekst):
        if m.start() >= koniec or m.group("m").split()[0].split("-")[0].rstrip(".") in NIE_MIEJSCE:
            continue
        data_od(m.end(), "miejscowosc-data", False)
    for m in W_CBOSA.finditer(tekst):
        if m.start() < koniec:
            data_od(m.end(), "data-orzeczenia", True)
    for m in W_TYTUL_CBOSA.finditer(tekst):
        if m.start() < koniec:
            data_od(m.end(), "tytul-cbosa", True)
    # Ta sama pozycja złapana dwoma wzorami liczy się raz.
    widziane, lista = set(), []
    for p, r, d in sorted(wynik):
        if p not in widziane:
            widziane.add(p)
            lista.append((r, d))
    return lista, tekst[:koniec]


def rodzaj_naglowka(wiersze: list[str], sygn: str) -> tuple[str | None, str | None, str]:
    """(etykieta portalu, pierwsze słowo nagłówka jako rodzaj albo None, powód None)."""
    etykieta = None
    w_sygn = None
    znaki = [re.escape(z) for z in sygn if not z.isspace()]
    if len(znaki) >= 3:
        w_sygn = re.compile(r"^" + r"\s*".join(znaki) + r"(?![\w/])\s*")
    # Strona CBOSA: rodzaj stoi w tytule „<sygn> - Postanowienie WSA … z <data>” (przed nim bywa wiersz haseł).
    for oryg in wiersze[:3]:
        t = W_TYTUL_CBOSA.match(oryg + "\n") or re.match(
            r"^(?P<s>[^\n]{3,45}?) - (?P<kw>Wyrok|Postanowienie|Uchwała|Zarządzenie)\s+(?:WSA|NSA)\b", oryg)
        if t and W_SYGN_KAND.search(t.group("s")):
            return None, SLOWA_RODZAJU[t.group("kw").upper()], ""
    for oryg in wiersze[:8]:
        s = oryg
        m = W_ETYKIETA.match(s)
        if m:
            etykieta = m.group(1).lower()
            s = s[m.end():]
        for _ in range(6):
            przed = s
            s = W_POMIJANE_NA_POCZATKU.sub("", s, count=1)
            if w_sygn:
                s = w_sygn.sub("", s, count=1)
            if s == przed:
                # Sygnatura w innej pisowni (okrojona, cudza): zdejmowana tak samo — cudzą wyłapie kontrola „obca”.
                k = W_SYGN_LUZNA.match(s)
                if k:
                    s = s[k.end():]
            if s == przed:
                break
        if not s or W_TYLKO_NUMERACJA.match(s):
            continue
        d = W_WIERSZ_SAMEJ_DATY.match(s)
        if d and W_DATA.match(s, d.end()) and len(s) - W_DATA.match(s, d.end()).end() <= 12:
            continue
        sl = W_SLOWO.match(s)
        slowo = sl.group(0) if sl else ""
        if slowo.upper() in SLOWA_RODZAJU and (slowo.isupper() or slowo == slowo.capitalize()):
            return etykieta, SLOWA_RODZAJU[slowo.upper()], ""
        # Rodzaj sklejony z następnym słowem („ZARZĄDZENIEpo rozpoznaniu”, „POSTANOWIENIEWojewódzki Sąd”).
        k = W_KW_SKLEJONY.match(s)
        if k:
            return etykieta, SLOWA_RODZAJU[k.group(1)], ""
        # Resztka sklejonego wiersza CBOSA przed rodzajem („Sentencja / połączona z 264/07 …”, a w następnym
        # wierszu „WYROK”) — tylko gdy następny wiersz zaczyna się rodzajem.
        i = wiersze.index(oryg)
        if oryg.startswith("Sentencja") and len(s) <= 80 and i + 1 < len(wiersze) and \
                re.match(r"(?:WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|Dnia\s+\d)", wiersze[i + 1]):
            continue
        # Wiersz sygnatury z inną pisownią niż w metryczce: rodzaj stoi za nią w tym samym wierszu,
        # a gdy go tam nie ma — nagłówek zaczyna się w następnym wierszu.
        if oryg.startswith(("Sygn", "SN Sygn")):
            k = re.search(rf"(?<![{LITERA}])(WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|UZASADNIENIE)"
                          rf"(?![{LITERA}])", s[:40])
            if k:
                return etykieta, SLOWA_RODZAJU[k.group(1)], ""
            if len(s) <= 30:
                continue
        return etykieta, None, f"pierwsze słowo: {slowo[:20] or s[:10]}"
    return etykieta, None, "nagłówek pusty"


def dowod_uzasadnienia(tresc: str) -> set[str]:
    t = " ".join(tresc.split())
    rodzaje = set()
    for w in W_DOWOD_RODZAJU:
        for m in w.finditer(t):
            rodzaje.add(DOWOD_NA_RODZAJ[m.group(1)])
    return rodzaje


def rok_sygnatury(sygn: str) -> int | None:
    m = W_ROK_SYGN.search(sygn)
    if not m:
        return None
    r = int(m.group(1))
    if len(m.group(1)) == 2:
        r += 1900 if r > DZIS.year % 100 else 2000
    return r if 1918 <= r <= DZIS.year else None


def jedna_skladowa(stara: str, nowa: str) -> str | None:
    """Nazwa jedynej różniącej się składowej daty, gdy różnica wygląda na omyłkę pisarską.

    Sam rok albo sam miesiąc — zawsze podejrzane (np. stary rok w styczniu). Sam dzień — tylko
    gdy liczby dnia różnią się jedną cyfrą albo przestawieniem cyfr (2/12, 3/8, 12/21);
    dzień odległy o tygodnie („16” / „30”) to już inna data (np. uzasadnienia), nie omyłka.
    """
    s, n = stara.split("-"), nowa.split("-")
    if len(s) != 3:
        return None
    rozne = [i for i in range(3) if s[i] != n[i]]
    if len(rozne) != 1:
        return None
    if rozne[0] < 2:
        return ("rokiem", "miesiącem")[rozne[0]]
    a, b = str(int(s[2])), str(int(n[2]))
    przestawione = len(a) == len(b) == 2 and a == b[::-1]
    jedna_cyfra = (len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1) or \
                  (abs(len(a) - len(b)) == 1 and (a in b or b in a))
    return "dniem" if przestawione or jedna_cyfra else None


def niedziela(iso: str) -> bool:
    try:
        return date.fromisoformat(iso).weekday() == 6
    except ValueError:
        return False


def potwierdzona(tresc: str, nowa: str, stara: str) -> bool:
    """Data formuły stoi w początku treści jeszcze raz (np. „po rozpoznaniu w dniu …”),
    a daty z metryczki tam nie ma — wtedy różnica jednej składowej nie jest omyłką formuły."""
    daty = Counter()
    for m in W_DATA.finditer(" ".join(tresc[:4000].split())):
        d = data_z_dopasowania(m)
        if d:
            daty[d] += 1
    return daty[nowa] >= 2 and daty[stara] == 0


def norm_sygn(s: str) -> str:
    """Sygnatura bez odstępów i kropek, rok czterocyfrowy skrócony do dwóch cyfr."""
    s = re.sub(r"[\s.]", "", s).upper()
    return re.sub(r"/(?:19|20)(\d{2})$", r"/\1", s)


def ta_sama_sygnatura(a: str, b: str) -> bool:
    """Ten sam numer i rok, a oznaczenie wydziału jednej pisowni jest początkiem drugiej
    („II SA/K 1083/13” wobec „II SA/Kr 1083/13”) — literówka w nagłówku, nie inna sprawa."""
    ma, mb = re.match(r"^(\D+)(\d+/\d+)$", a), re.match(r"^(\D+)(\d+/\d+)$", b)
    if not (ma and mb) or ma.group(2) != mb.group(2):
        return False
    pa, pb = ma.group(1), mb.group(1)
    return len(min(pa, pb, key=len)) >= 3 and (pa.startswith(pb) or pb.startswith(pa))


def rozloz(tekst: str) -> tuple[str, str] | None:
    p = tekst.find(ZNACZNIK)
    if p < 0:
        return None
    k = p + len(ZNACZNIK)
    return tekst[:k], tekst[k:]


def pole(glowa: str, klucz: str) -> str | None:
    metryka = re.split(r"\n(?:Teza|Autoteza):", glowa, maxsplit=1)[0]
    m = re.search(rf"^{re.escape(klucz)}:[ \t]?(.*)$", metryka, re.M)
    return m.group(1).strip() if m else None


def podmien_pole(glowa: str, klucz: str, wartosc: str) -> str:
    czesci = re.split(r"(\n(?:Teza|Autoteza):)", glowa, maxsplit=1)
    metryka = czesci[0]
    nowa, n = re.subn(rf"^{re.escape(klucz)}:[ \t]?.*$", f"{klucz}: {wartosc}", metryka, count=1, flags=re.M)
    if n != 1:
        raise ValueError(f"brak pola {klucz}")
    return nowa + "".join(czesci[1:])


def zbadaj(rel: str, z_rodzajem_uzasadnienia: bool = True, z_petla2: bool = True) -> dict:
    """Plan dla jednego pliku, bez zapisu. Klucze: akcja (None/zmiana/przemianowanie), pomin [(wada, powód)]."""
    w: dict = {"rel": rel, "akcja": None, "pomin": [], "stat": []}
    sc = BIBL / rel
    try:
        tekst = sc.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        w["stat"].append("nieczytelny")
        w["pomin"].append(("oba", f"nieczytelny: {type(e).__name__}"))
        return w
    r = rozloz(tekst)
    if r is None:
        w["stat"].append("bez-znacznika-tresci")
        return w
    glowa, tresc = r
    if tresc.lstrip().startswith(BRAK_TRESCI):
        w["stat"].append("bez-tresci")
        return w
    w["stat"].append("z-trescia")
    czesci = Path(rel).parts
    inst, nazwa = czesci[1], czesci[-1]
    data_m = pole(glowa, "Data") or ""
    rodzaj_m = pole(glowa, "Rodzaj") or ""
    sygn = pole(glowa, "Sygnatura") or ""
    mn = W_NAZWA.match(nazwa)
    wiersze = wiersze_tresci(tresc)
    nowa_glowa = glowa
    nowy_rel = rel
    powody = []

    lista, okno = formuly(wiersze)
    # Okno ucięte do zera (etykieta, „Uzasadnienie” na początku) — sygnatury z początku treści.
    kandydaci = {norm_sygn(k.group(0)) for k in W_SYGN_KAND.finditer(okno if okno.strip() else "\n".join(wiersze)[:300])}
    ms = norm_sygn(sygn)
    obca = bool(kandydaci) and not any(k in ms or ms in k or ta_sama_sygnatura(k, ms) for k in kandydaci)

    # Pętla 2: nagłówek „UZASADNIENIE wyroku z dnia X” — „Dnia …” / „Miasto, dnia …” nad nim to data uzasadnienia,
    # nie formuła wydania; datę wyroku takich plików prowadzi WER-3 (n152_petla2), nie wada 1.
    if lista and z_petla2:
        nagl = " ".join(wiersze)[:700]  # „… Sądu Rejonowego dla | W. M. w W. z dnia …” bywa w dwóch wierszach
        mu = W_UZAS_WYROKU.search(nagl)
        if mu and mu.start() < 250 and not ZAKAZANE_UZAS.search(mu.group("mid")):
            inne = sorted({d for _, d in lista if d and d != data_m})
            if inne:
                w["pomin"].append(("data", f"nagłówek „UZASADNIENIE wyroku z dnia …”: data {','.join(inne)} z wiersza nad "
                                           "nim to data uzasadnienia, nie formuła wydania"))
            w["stat"].append("d:naglowek-uzasadnienia-wyroku")
            lista = []
    # Wada 1: data.
    daty = {d for _, d in lista}
    w["formuly"] = ";".join(f"{r}={d or '?'}" for r, d in lista)
    if not lista:
        w["stat"].append("d:brak-formuly")
        tekst_g = okno
        pm = W_PORTAL_MALY.match("\n".join(wiersze)[:300])
        if pm and data_m and pm.group("iso") != data_m:
            w["pomin"].append(("data", f"nagłówek portalu małą literą z datą {pm.group('iso')} — data dokumentu w portalu, "
                                       "nie formuła wydania (sentencja bywa z datą z metryczki)"))
        for m in W_RODZAJ_DATA_W_WIERSZU.finditer(tekst_g):
            dd = W_DATA.match(tekst_g, m.end())
            iso = data_z_dopasowania(dd) if dd else None
            if iso and data_m and iso != data_m and not ZAKAZANE_W_SRODKU.search(m.group(0)[len(m.group(0).split()[0]):-6]):
                w["pomin"].append(("data", f"brak formuły wydania; „{m.group(0).split()[0]} … {iso}” stoi w środku "
                                           "wiersza (np. oznaczenie wyroku I instancji w formularzu, zapis protokołu) — "
                                           "to nie formuła tego orzeczenia"))
                break
    elif None in daty:
        w["stat"].append("d:formula-nieczytelna")
        if data_m and any(d and d != data_m for d in daty):
            w["pomin"].append(("data", "formuła z datą nieczytelną obok formuły z inną datą"))
    elif len(daty) > 1:
        w["stat"].append("d:dwie-rozne-formuly")
        w["pomin"].append(("data", f"różne daty w formułach: {','.join(sorted(daty))}"))
    else:
        nowa = daty.pop()
        if nowa == data_m:
            w["stat"].append("d:zgodna")
        else:
            rs = rok_sygnatury(sygn)
            if not mn:
                w["pomin"].append(("data", "nazwa pliku poza wzorem"))
            elif rs and int(nowa[:4]) < rs:
                w["pomin"].append(("data", f"data z formuły {nowa} przed rokiem sygnatury {rs}"))
            elif not data_m:
                w["stat"].append("d:brak-daty-w-metryczce")
                w["pomin"].append(("data", f"metryczka bez daty, formuła {nowa} (poza wadą 1)"))
            elif (jedna := jedna_skladowa(data_m, nowa)) and not potwierdzona(tresc, nowa, data_m):
                w["stat"].append(f"d:tylko-{jedna}-bez-potwierdzenia")
                w["pomin"].append(("data", f"daty różnią się tylko {jedna}: {data_m} / {nowa} — wygląda na omyłkę "
                                           "pisarską, a treść nie potwierdza formuły drugą datą"))
            elif jedna and niedziela(nowa) and not niedziela(data_m):
                # Pętla 2: omyłka „potwierdzona” powtórzeniem daty (np. „23 stycznia 2011” dwa razy w styczniu 2012),
                # a data z formuły wypada w niedzielę — powtórzona jest ta sama omyłka, nie data wydania.
                w["stat"].append("d:omylka-niedziela")
                w["pomin"].append(("data", f"daty różnią się tylko {jedna}: {data_m} / {nowa}; data z formuły wypada "
                                           "w niedzielę — powtórzona omyłka pisarska, nie data wydania"))
            else:
                w["stat"].append("d:zmiana")
                if jedna_skladowa(data_m, nowa):
                    w["stat"].append("d:omylka-potwierdzona-druga-data")
                nowa_glowa = podmien_pole(nowa_glowa, "Data", nowa)
                ogon = mn.group("ogon") or ""
                nowy_rel = str(Path(czesci[0], inst, nowa[:4], f"{mn.group('sygn')}_{nowa}{ogon}.txt"))
                powody.append(f"data:{data_m}->{nowa}")
                w["data"] = (data_m, nowa)
                if mn.group("data") != data_m:
                    w["stat"].append("d:nazwa-niezgodna-z-metryczka")

    # Wada 2: rodzaj.
    if rodzaj_m in RODZAJE:
        etykieta, naglowek, pow = rodzaj_naglowka(wiersze, sygn)
        glowne = {SLOWA_RODZAJU[k.group(1)] for k in re.finditer(
            r"^(WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE)(?![A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż])", okno or "\n".join(wiersze)[:OKNO], re.M)}
        nowy_rodzaj = None
        if naglowek is None and etykieta is None:
            w["stat"].append("r:brak-rodzaju-w-naglowku")
        elif etykieta and naglowek and naglowek not in (etykieta, "uzasadnienie"):
            w["stat"].append("r:etykieta-sprzeczna")
            if rodzaj_m not in (etykieta, naglowek):
                w["pomin"].append(("rodzaj", f"etykieta {etykieta}, nagłówek {naglowek}"))
            elif True:
                w["pomin"].append(("rodzaj", f"etykieta {etykieta}, nagłówek {naglowek}, metryczka {rodzaj_m}"))
        elif len(glowne - {etykieta or naglowek}) > 0 and (etykieta or naglowek) != "uzasadnienie":
            w["stat"].append("r:dwa-naglowki")
            if rodzaj_m != (etykieta or naglowek) or len(glowne) > 1:
                w["pomin"].append(("rodzaj", f"dwa rodzaje w nagłówku: {','.join(sorted(glowne | {etykieta or naglowek}))}"))
        else:
            kand = etykieta or naglowek
            if kand == "uzasadnienie":
                if rodzaj_m == "wyrok":
                    w["stat"].append("r:uzasadnienie-wyrok-w-metryczce")
                elif not z_rodzajem_uzasadnienia:
                    pass
                else:
                    dowody = dowod_uzasadnienia(tresc)
                    if dowody == {"wyrok"} and z_petla2:
                        # Pętla 2 (WER-3): rodzaj „wyrok” dla samego uzasadnienia tylko wtedy, gdy nagłówek podaje
                        # datę wyroku i jest nią `Data:` — inaczej para rodzaj–data przestałaby się zgadzać.
                        naglowek = " ".join(wiersze)[:700]
                        mu = W_UZAS_WYROKU.search(naglowek)
                        xu = None
                        if mu and mu.start() < 250 and not ZAKAZANE_UZAS.search(mu.group("mid")):
                            du = W_DATA.match(naglowek, mu.end())
                            xu = data_z_dopasowania(du) if du else None
                        if xu and xu == data_m:
                            nowy_rodzaj = "wyrok"
                            w["stat"].append("r:uzasadnienie-wyroku-data-zgodna")
                        else:
                            w["stat"].append("r:uzasadnienie-wyroku-data-nieustalona")
                            w["pomin"].append(("rodzaj", f"UZASADNIENIE wyroku, metryczka {rodzaj_m}; data wyroku "
                                                         f"{'w nagłówku ' + xu + ' inna niż Data' if xu else 'nieustalona'}"
                                                         " — rodzaj „wyrok” z tą datą byłby sprzeczny (WER-3)"))
                    elif dowody == {"wyrok"}:
                        nowy_rodzaj = "wyrok"
                        w["stat"].append("r:uzasadnienie-wyroku")
                    elif not dowody:
                        w["stat"].append("r:uzasadnienie-bez-dowodu")
                        w["pomin"].append(("rodzaj", f"UZASADNIENIE, metryczka {rodzaj_m}, tekst nie mówi, czego"))
                    elif rodzaj_m in dowody and len(dowody) == 1:
                        w["stat"].append("r:uzasadnienie-zgodne")
                    else:
                        w["stat"].append("r:uzasadnienie-dowod-niejednoznaczny")
                        w["pomin"].append(("rodzaj", f"UZASADNIENIE, metryczka {rodzaj_m}, tekst mówi: "
                                                     f"{','.join(sorted(dowody))}"))
            elif kand == rodzaj_m:
                w["stat"].append("r:zgodny")
            else:
                nowy_rodzaj = kand
                w["stat"].append(f"r:{rodzaj_m}->{kand}")
        if nowy_rodzaj and nowy_rodzaj != rodzaj_m:
            nowa_glowa = podmien_pole(nowa_glowa, "Rodzaj", nowy_rodzaj)
            powody.append(f"rodzaj:{rodzaj_m}->{nowy_rodzaj}")
            w["rodzaj"] = (rodzaj_m, nowy_rodzaj)

    if powody and obca:
        w["stat"].append("obca-sygnatura-w-naglowku")
        w["pomin"].append(("oba", f"sygnatura w nagłówku treści inna niż w metryczce ({sygn}): "
                                  f"{','.join(sorted(kandydaci))[:80]}; plan był: {';'.join(powody)}"))
        powody = []
    if powody:
        w["akcja"] = "przemianowanie" if nowy_rel != rel else "zmiana"
        w["nowy_rel"] = nowy_rel
        w["nowy_tekst"] = nowa_glowa + tresc
        w["powod"] = ";".join(powody)
        w["okno"] = " ".join(okno.split())[:300] if okno else " ".join(" ".join(wiersze)[:200].split())
    return w


def praca(zadanie: tuple[str, list[str]]) -> tuple[Counter, list[str], list[str]]:
    katalog, nazwy = zadanie
    licz: Counter = Counter()
    plan, pom = [], []
    for n in nazwy:
        rel = f"{katalog}/{n}"
        w = zbadaj(rel)
        for s in w["stat"]:
            licz[s] += 1
        for wada, powod in w["pomin"]:
            pom.append(f"{rel}\t{wada}\t{powod}")
            licz[f"pominiete-{wada}:" + re.sub(r"[:\d].*$", "", powod).strip()] += 1
        if w["akcja"]:
            licz[f"akcja:{w['akcja']}"] += 1
            if w["akcja"] == "przemianowanie" and (BIBL / w["nowy_rel"]).exists():
                inny = rozloz((BIBL / w["nowy_rel"]).read_text(encoding="utf-8"))
                ta_sama = bool(inny) and normuj(inny[1]) == normuj(rozloz(w["nowy_tekst"])[1])
                licz["zbieg-nazw:" + ("ta-sama-tresc (kopia)" if ta_sama else "inna-tresc (odcisk)")] += 1
            if "data" in w and "rodzaj" in w:
                licz["akcja:obie-wady"] += 1
            plan.append("\t".join((rel, w["nowy_rel"], w["powod"], w.get("formuly", ""), w["okno"])))
    return licz, plan, pom


def zadania() -> list[tuple[str, list[str]]]:
    wynik = []
    for inst in sorted(os.listdir(ORZ)):
        if inst in POZA_ZAKRESEM or not (ORZ / inst).is_dir():
            continue
        for rok in sorted(os.listdir(ORZ / inst)):
            k = ORZ / inst / rok
            if not k.is_dir():
                continue
            nazwy = sorted(x for x in os.listdir(k) if x.endswith(".txt"))
            for i in range(0, len(nazwy), 2000):
                wynik.append((f"orzeczenia/{inst}/{rok}", nazwy[i:i + 2000]))
    return wynik


def proba() -> int:
    ZDJETE.mkdir(parents=True, exist_ok=True)
    zad = zadania()
    print(f"paczek: {len(zad)}, plików: {sum(len(n) for _, n in zad)}", flush=True)
    licz: Counter = Counter()
    plan, pom = [], []
    with Pool(PROCESY) as pula:
        for i, (a, b, c) in enumerate(pula.imap_unordered(praca, zad, chunksize=1), 1):
            licz += a
            plan += b
            pom += c
            if i % 200 == 0:
                print(f"  {i}/{len(zad)}  zmian {len(plan)}", flush=True)
    PLAN.write_text("sciezka\tnowa_sciezka\tpowod\tformuly\tnaglowek\n" + "\n".join(sorted(plan)) + "\n",
                    encoding="utf-8")
    (ZDJETE / "POMINIETE.na-sucho.tsv").write_text("sciezka\twada\tpowod\n" + "\n".join(sorted(pom)) + "\n",
                                                   encoding="utf-8")
    print("PRÓBA NA SUCHO")
    for k, v in sorted(licz.items()):
        print(f"  {k}\t{v}")
    print(f"plan: {PLAN}")
    return 0


# ---- wykonanie ----

def normuj(t: str) -> str:
    return "".join(t.split())


def odcisk(tresc: str) -> str:
    h = hashlib.blake2b(tresc.encode("utf-8"), digest_size=4).hexdigest()
    return "odc-" + h if h.isdigit() else h


def sekcje_tez(glowa: str) -> dict[str, str]:
    """Sekcje „Teza:” i „Autoteza:” z głowy pliku (tekst sekcji z nagłówkiem)."""
    wynik = {}
    for m in re.finditer(r"\n(Teza|Autoteza):.*?(?=\n(?:Teza|Autoteza):|\nTreść:|\Z)", glowa, re.S):
        wynik[m.group(1)] = m.group(0)
    return wynik


def swiezy(p: Path) -> bool:
    try:
        return time.time() - p.stat().st_mtime < SWIEZOSC_S
    except FileNotFoundError:
        return False


def zapisz_tmp(tekst: str, wzor: Path) -> Path:
    tmp = TMP / f"{os.getpid()}-{time.monotonic_ns()}.tmp"
    tmp.write_text(tekst, encoding="utf-8")
    # Plik tymczasowy powstaje poza biblioteką: grupę i ACL bierze od pliku-wzoru, nie od katalogu.
    shutil.copymode(wzor, tmp)
    os.chown(tmp, -1, wzor.stat().st_gid)
    try:
        os.setxattr(tmp, "system.posix_acl_access", os.getxattr(wzor, "system.posix_acl_access"))
    except OSError:
        pass
    return tmp


def w_zdjete(rel: str) -> Path:
    zd = ZDJETE / rel
    if zd.exists():
        i = 2
        while (ZDJETE / f"{rel}.{i}").exists():
            i += 1
        zd = ZDJETE / f"{rel}.{i}"
    zd.parent.mkdir(parents=True, exist_ok=True)
    return zd


def katalog_roku(cel: Path) -> list[str]:
    if cel.parent.is_dir():
        return []
    cel.parent.mkdir()
    sasiad = next((p for p in cel.parent.parent.iterdir() if p.is_dir() and p != cel.parent), None)
    if sasiad:
        shutil.copymode(sasiad, cel.parent)
    return [str(cel.parent.relative_to(BIBL))]


def wykonaj_jeden(w: dict) -> tuple[str, list[str]]:
    rel, nowy_rel = w["rel"], w["nowy_rel"]
    sc = BIBL / rel
    powod = w["powod"]
    man = []
    if w["akcja"] == "zmiana":
        zd = w_zdjete(rel)
        shutil.copy2(sc, zd)
        tmp = zapisz_tmp(w["nowy_tekst"], sc)
        os.replace(tmp, sc)
        return "zmiana", [f"zmiana\t{rel}\t{zd}\t{rel}\t{powod}"]
    cel = BIBL / nowy_rel
    nowe_katalogi = katalog_roku(cel)
    for k in nowe_katalogi:
        man.append(f"katalog-utworzony\t{k}\t\t{k}\trok nowej daty")
    if cel.exists():
        if swiezy(cel):
            return "pominiety-cel-swiezy", man
        inny = cel.read_text(encoding="utf-8")
        ri = rozloz(inny)
        _, tresc = rozloz(w["nowy_tekst"])
        if ri and normuj(ri[1]) == normuj(tresc):
            # Kopia: zmieniany plik schodzi, jego tezy przechodzą do pliku, który zostaje.
            moje = sekcje_tez(rozloz(w["nowy_tekst"])[0][:-len(ZNACZNIK)])
            jego = sekcje_tez(ri[0][:-len(ZNACZNIK)])
            brak = [k for k in ("Teza", "Autoteza") if k in moje and k not in jego]
            zd = w_zdjete(rel)
            os.rename(sc, zd)
            man.append(f"zdjecie-kopii\t{rel}\t{zd}\t{nowy_rel}\tkopia pliku pod nazwą z datą formuły; {powod}")
            if brak:
                glowa_jego = ri[0][:-len(ZNACZNIK)]
                glowa_nowa = glowa_jego + "".join(moje[k] for k in brak)
                zd2 = w_zdjete(nowy_rel)
                shutil.copy2(cel, zd2)
                tmp = zapisz_tmp(glowa_nowa + ZNACZNIK + ri[1], cel)
                os.replace(tmp, cel)
                man.append(f"zmiana\t{nowy_rel}\t{zd2}\t{nowy_rel}\tprzejęte z kopii {rel}: {','.join(brak)}")
            return "zdjecie-kopii", man
        mn = W_NAZWA.match(cel.name)
        if mn.group("ogon"):
            return "pominiety-zbieg-inna-tresc-z-przyrostkiem", man
        cel = cel.with_name(f"{mn.group('sygn')}_{mn.group('data')}_{odcisk(tresc)}.txt")
        nowy_rel = str(cel.relative_to(BIBL))
        if cel.exists():
            return "pominiety-zbieg-z-odciskiem", man
        powod += ";zbieg nazw z inną treścią: odcisk"
    zd = w_zdjete(rel)
    tmp = zapisz_tmp(w["nowy_tekst"], sc)
    os.rename(sc, zd)
    try:
        os.link(tmp, cel)
    except FileExistsError:
        os.rename(zd, sc)
        tmp.unlink()
        return "pominiety-kolizja-w-biegu", man
    tmp.unlink()
    man.append(f"przemianowanie\t{rel}\t{zd}\t{nowy_rel}\t{powod}")
    stary = sc.parent
    if not any(stary.iterdir()):
        stary.rmdir()
        man.append(f"katalog-pusty-zdjety\t{stary.relative_to(BIBL)}\t\t\tpo przeniesieniu ostatniego pliku")
    return "przemianowanie", man


def wykonanie() -> int:
    if not PLAN.exists():
        raise SystemExit("najpierw próba na sucho (bez --wykonaj)")
    TMP.mkdir(parents=True, exist_ok=True)
    rels = [w.split("\t", 1)[0] for w in PLAN.read_text(encoding="utf-8").splitlines()[1:] if w]
    manifest = ZDJETE / "MANIFEST.tsv"
    nowy = not manifest.exists()
    licz: Counter = Counter()
    pom = []
    with open(manifest, "a", encoding="utf-8") as fm:
        if nowy:
            fm.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
        for i, rel in enumerate(rels, 1):
            sc = BIBL / rel
            if not sc.exists():
                licz["pominiety-brak-pliku"] += 1
                pom.append(f"{rel}\tbrak pliku przy wykonaniu")
                continue
            if swiezy(sc):
                licz["pominiety-swiezy"] += 1
                pom.append(f"{rel}\tzmieniony w ostatnich 10 minutach")
                continue
            w = zbadaj(rel)
            if not w["akcja"]:
                licz["pominiety-plan-nieaktualny"] += 1
                pom.append(f"{rel}\tponowne badanie nie daje zmiany")
                continue
            wynik, man = wykonaj_jeden(w)
            licz[wynik] += 1
            if wynik.startswith("pominiety"):
                pom.append(f"{rel}\t{wynik}")
            for m in man:
                fm.write(m + "\n")
            fm.flush()
            if i % 2000 == 0:
                print(f"  {i}/{len(rels)} {dict(licz)}", flush=True)
    (ZDJETE / "POMINIETE-wykonanie.tsv").write_text("\n".join(pom) + "\n", encoding="utf-8")
    try:
        TMP.rmdir()
    except OSError:
        pass
    print("WYKONANIE")
    for k, v in sorted(licz.items()):
        print(f"  {k}\t{v}")
    return 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--plik", action="append", help="zbadaj tylko te pliki (ścieżka względem biblioteki)")
    a.add_argument("--petla-1", action="store_true", help="świadome powtórzenie biegu pętli 1 (nadpisuje jej plan)")
    arg = a.parse_args()
    if arg.plik:
        for rel in arg.plik:
            w = zbadaj(rel)
            print(rel, w["akcja"], w.get("nowy_rel"), w.get("powod"), w.get("formuly"), w["stat"], w["pomin"])
        return 0
    if not arg.petla_1:
        raise SystemExit("Pętla 1 wykonana; bieg na całej gałęzi prowadzi n152_petla2.py (ten plik nadpisałby "
                         "PLAN.na-sucho.tsv z pętli 1). Pojedyncze pliki: --plik <ścieżka>.")
    return wykonanie() if arg.wykonaj else proba()


if __name__ == "__main__":
    sys.exit(main())
