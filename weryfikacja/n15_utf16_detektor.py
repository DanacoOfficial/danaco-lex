#!/usr/bin/env python3
"""Wykrywanie i odzysk tresci zapisanej w UTF-16, ktorej detektor mojibake nie widzi.

Detektor z `wspolne.RE_MOJIBAKE` szuka znakow typowych dla podwojnego przekodowania
UTF-8 przez stronę kodową jednobajtową (Ã, Â, â€, litery łotewskie). Plik w UTF-16
wczytany jako strona jednobajtowa nie daje takich znakow — daje znak NUL co drugą
pozycję i ewentualnie znacznik kolejnosci bajtow FF FE na poczatku. Taka tresc
przechodzila dotad jako poprawna albo jako „kadlubkowa", bo po odcieciu NUL zostaje
polowa dlugosci.

Rozpoznajemy trzy slady, kazdy osobno wystarczajacy:
- znacznik kolejnosci bajtow: U+FEFF, albo „ÿþ"/„þÿ" (FF FE / FE FF odczytane bajt po bajcie);
- przeplot NUL: udzial znakow U+0000 powyzej 20% dlugosci — w tekscie polskim NUL nie wystepuje;
- blok obcego pisma: ponad polowa znakow poza alfabetem lacinskim i interpunkcja, przy
  jednoczesnym braku sensownych slow — tak wyglada UTF-16 odczytany z odwrotna kolejnoscia bajtow.

Odzysk polega na odtworzeniu bajtow (kodowanie latin-1 jest tu przezroczyste) i dekodowaniu
utf-16-le oraz utf-16-be; wygrywa wariant o wiekszym udziale liter polskich. Wynik uznajemy
za odzyskany dopiero, gdy niesie co najmniej dwa znaki jezyka prawniczego — inaczej
odzysk bylby zgadywaniem.
"""
import re

ZNACZNIKI_PRAWNICZE = ("sąd", "wyrok", "postanowien", "art.", "uzasadnien", "skarg",
                       "odwołan", "izba", "orzek", "sygn", "zamawiając", "wykonawc")
RE_LITERY = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]")
RE_POLSKIE = re.compile(r"[ĄĆĘŁŃÓŚŹŻąćęłńóśźż]")


def _udzial(wzorzec, tekst):
    if not tekst:
        return 0.0
    return len(wzorzec.findall(tekst)) / len(tekst)


def slad_utf16(tekst):
    """Zwraca nazwe sladu UTF-16 albo None. Sam slad nie przesadza o odzysku."""
    if not tekst:
        return None
    if tekst[:1] == "﻿":
        return "znacznik-kolejnosci-bajtow"
    if tekst[:2] in ("ÿþ", "þÿ"):
        return "znacznik-kolejnosci-bajtow-bajt-po-bajcie"
    udzial_nul = tekst.count("\x00") / len(tekst)
    if udzial_nul > 0.20:
        return "przeplot-nul"
    if _udzial(RE_LITERY, tekst[:4000]) < 0.30 and len(tekst) > 200:
        obce = sum(1 for z in tekst[:4000] if ord(z) > 0x2FF)
        if obce > len(tekst[:4000]) * 0.4:
            return "blok-obcego-pisma"
    return None


def odzyskaj(tekst):
    """Zwraca (tekst odzyskany albo None, opis proby)."""
    if not tekst:
        return None, "brak-tresci"
    try:
        bajty = tekst.encode("latin-1")
    except UnicodeEncodeError:
        bajty = tekst.encode("utf-8")
    if bajty[:1] == b"\xff" or bajty[:2] == b"\xfe\xff":
        pass
    najlepszy, opis, ocena = None, "nie-odzyskano", -1.0
    for kodowanie in ("utf-16-le", "utf-16-be", "utf-16"):
        try:
            kandydat = bajty.decode(kodowanie, errors="strict")
        except (UnicodeDecodeError, UnicodeError):
            try:
                kandydat = bajty.decode(kodowanie, errors="ignore")
            except (UnicodeDecodeError, UnicodeError):
                continue
        kandydat = kandydat.replace("﻿", "")
        if not kandydat.strip():
            continue
        maly = kandydat.lower()
        trafienia = sum(1 for z in ZNACZNIKI_PRAWNICZE if z in maly)
        punkty = _udzial(RE_LITERY, kandydat[:4000]) + trafienia
        if punkty > ocena:
            najlepszy, opis, ocena = kandydat, kodowanie, punkty
    if najlepszy is None:
        return None, "nie-odzyskano"
    maly = najlepszy.lower()
    trafienia = sum(1 for z in ZNACZNIKI_PRAWNICZE if z in maly)
    if trafienia >= 2 and _udzial(RE_LITERY, najlepszy[:4000]) > 0.45:
        return najlepszy, opis
    return None, "odrzucony-" + opis


def zbadaj(tekst):
    """Pelne rozpoznanie: (slad, tekst odzyskany, opis). Slad None oznacza brak UTF-16."""
    slad = slad_utf16(tekst)
    if slad is None:
        return None, None, "brak-sladu"
    odzyskany, opis = odzyskaj(tekst)
    return slad, odzyskany, opis
