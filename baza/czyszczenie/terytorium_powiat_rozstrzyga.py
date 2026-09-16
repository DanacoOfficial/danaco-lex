"""Rozstrzygnięcie gminy niejednoznacznej wskazaniem powiatu.

Nazwa gminy bywa w województwie niejednoznaczna (Biskupiec, Wiśniewo, Czarna).
Rozstrzyga powiat. Powiat bywa podany w dwóch miejscach:

1. **w samym napisie organu** — dopisek `(pow. bieszczadzki)`, który `oczysc`
   zdejmuje razem z nawiasem, zanim nazwa trafi do porównania;
2. **w treści aktu** — `w powiecie bieszczadzkim`, `Starostwo Powiatowe w ...`.

Przyjmowane jest wyłącznie wskazanie, które pasuje do DOKŁADNIE JEDNEGO
z kandydatów wskazanych przez nazwę. Wskazanie pasujące do kilku albo do żadnego
zostawia pozycję otwartą.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "segmentacja"))

import lokalne_terytorium as lt
from lokalne_naglowek import bez_znakow

# Powiat dopisany w nawiasie przy nazwie organu.
WZ_POWIAT_W_NAWIASIE = re.compile(r"\(\s*(?:pow\.?|powiat)\s*(?P<nazwa>[^)]{3,40})\)", re.IGNORECASE)
# Powiat wskazany w treści aktu.
# `powiat\w*` obejmuje wszystkie formy odmiany (powiatu, powiatem, powiatach),
# bo pominiecie jednej z nich robi pozorna jednomyslnosc: w zdaniu
# „porozumienie powiatu debickiego z powiatem lancuckim" widac wtedy sam Debica.
WZ_POWIAT_W_TRESCI = re.compile(
    r"(?i)\bpowiat\w*\s+(?P<nazwa>[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]{4,30})\b")

KANDYDACI = re.compile(r"(?P<nazwa>[^,(]+)\s*\((?P<teryt>\d{7})\)")


def kandydaci(powod_przed: str) -> list[str]:
    """Teryty gmin, między którymi rozstrzyga powiat — z powodu sprzed biegu."""
    return [t.group("teryt") for t in KANDYDACI.finditer(powod_przed or "")]


def _rdzen(nazwa: str) -> str:
    """Rdzeń nazwy powiatu bez końcówki przymiotnikowej i bez odmiany."""
    czysty = bez_znakow(nazwa)
    czysty = re.sub(r"(?:iego|ego|im|ym|ie|i|y)$", "", czysty)
    return lt.KONCOWKA_PRZYMIOTNIKA.sub("", re.sub(r"(?:owsk|sk|ck|dzk)$", "", czysty))


def rozstrzygnij(drzewo, teryty: list[str], organ: str, tekst: str):
    """Jednostka wskazana jednoznacznie przez powiat; None, gdy nie rozstrzyga."""
    gminy = [drzewo.jednostki[t] for t in teryty if t in drzewo.jednostki]
    if len(gminy) < 2:
        return None, "kandydatow-mniej-niz-dwoch"
    rodzice = {g.teryt: drzewo.jednostki.get(g.rodzic_teryt) for g in gminy}
    if any(r is None for r in rodzice.values()):
        return None, "brak-powiatu-rodzica"
    if len({r.teryt for r in rodzice.values()}) < len(gminy):
        return None, "kandydaci-w-tym-samym-powiecie"

    for zrodlo, napisy in (("nawias", [t.group("nazwa") for t in WZ_POWIAT_W_NAWIASIE.finditer(organ or "")]),
                           ("tresc", [t.group("nazwa") for t in WZ_POWIAT_W_TRESCI.finditer(tekst[:20000])])):
        wskazane = set()
        for napis in napisy:
            rdzen = _rdzen(napis)
            if len(rdzen) < 4:
                continue
            for g in gminy:
                if _rdzen(rodzice[g.teryt].nazwa) == rdzen:
                    wskazane.add(g.teryt)
        if len(wskazane) == 1:
            return drzewo.jednostki[wskazane.pop()], f"powiat-z-{zrodlo}"
        if len(wskazane) > 1:
            return None, f"powiat-z-{zrodlo}-wskazuje-kilku"
    return None, "powiat-nie-wskazany"
