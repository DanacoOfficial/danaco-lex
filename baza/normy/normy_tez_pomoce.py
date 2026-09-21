#!/usr/bin/env python3
"""Pomoce rozbioru normy tezy: postacie oznaczeń aktu i aliasy numeru jednostki.

Wydzielone z `wspolne_89.py` — modułu ładowania rozdz. 8–9, który zdjęto razem
z materiałem pośrednim, na którym stał. Rozbiór normy tezy stoi w architekturze
Operatora (orzeczenie odpowiada normą tezy, nie treścią), więc te funkcje zostają,
tylko mapę oznaczeń czytają z bazy, nie z nieistniejącego już `akt_oznaczenie.tsv`.
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]


def czytaj_zst(sciezka: str | Path) -> Iterator[str]:
    """Strumień wierszy z pliku .zst (dowiązania symboliczne rozwijane)."""
    sciezka = Path(sciezka).resolve()
    proc = subprocess.Popen(["zstd", "-dcq", str(sciezka)], stdout=subprocess.PIPE,
                            text=True, bufsize=1 << 22)
    assert proc.stdout is not None
    try:
        yield from proc.stdout
    finally:
        proc.stdout.close()
        proc.wait()


RE_PRZYROSTEK = re.compile(r"-A\d+$")


def normalizuj_oznaczenie(oznaczenie: str) -> str:
    """Zdejmuje przyrostek rozróżniający `-A136`, `-A2026` z postaci wersalikowej.
    Przyrostek nadała baza zastana przy rozszczepieniu tytułu; nie należy do tytułu."""
    return RE_PRZYROSTEK.sub("", oznaczenie)


def norm_wersaliki(tekst: str) -> str:
    """Tytuł → postać wersalikowa z myślnikami, jak w powołaniach."""
    pary = ["ąa", "ćc", "ęe", "łl", "ńn", "óo", "śs", "żz", "źz", "ĄA", "ĆC", "ĘE", "ŁL", "ŃN", "ÓO", "ŚS", "ŻZ", "ŹZ"]
    for para in pary:
        tekst = tekst.replace(para[0], para[1])
    return re.sub(r"[^A-Z0-9]+", "-", tekst.upper()).strip("-")


RE_DATA_TYTULU = re.compile(
    r"\s*z\s+dnia\s+\d{1,2}\s+[a-ząćęłńóśżź]+\s+\d{4}\s*r\.\s*", re.IGNORECASE)


def warianty_tytulu(tytul: str) -> list[str]:
    """Postacie wersalikowe, w jakich powołania skracają tytuł aktu.

    `Ustawa z dnia 26 lipca 1991 r. o podatku dochodowym od osób fizycznych.`
    → `USTAWA-O-PODATKU-DOCHODOWYM-OD-OSOB-FIZYCZNYCH`
    `Ustawa z dnia 10 kwietnia 1986 r. - Prawo atomowe.`
    → `USTAWA-PRAWO-ATOMOWE` oraz `PRAWO-ATOMOWE`
    """
    warianty = [norm_wersaliki(tytul)]
    bez_daty = RE_DATA_TYTULU.sub(" ", tytul, count=1).strip()
    if bez_daty and bez_daty != tytul:
        warianty.append(norm_wersaliki(bez_daty))
        for mysl in ("- ", "– ", "— "):
            if mysl in bez_daty:
                ogon = bez_daty.split(mysl, 1)[1].strip()
                if ogon:
                    warianty.append(norm_wersaliki(ogon))
                break
    return [w for w in dict.fromkeys(warianty) if w]


def wczytaj_oznaczenia() -> dict[str, str]:
    """oznaczenie → ELI, czytane z `akty.akt_oznaczenie` w bazie."""
    spec = importlib.util.spec_from_file_location(
        "polaczenie", KORZEN / "baza" / "indeksy" / "polaczenie.py")
    polaczenie = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(polaczenie)
    mapa: dict[str, str] = {}
    for oznaczenie, eli in polaczenie.wiersze(
            "select o.oznaczenie, a.eli from akty.akt_oznaczenie o "
            "join akty.akt a on a.id = o.akt_id"):
        mapa.setdefault(oznaczenie, eli)
    return mapa


def rozwiaz_akt(oznaczenia: dict[str, str], oznaczenie: str | None) -> str | None:
    """Oznaczenie w dowolnej z czterech postaci → adres rejestru ELI."""
    if not oznaczenie:
        return None
    eli = oznaczenia.get(oznaczenie)
    if eli is not None:
        return eli
    bez_przyrostka = normalizuj_oznaczenie(oznaczenie)
    if bez_przyrostka != oznaczenie:
        return oznaczenia.get(bez_przyrostka)
    return None


def _aliasy_numeru(podstawa: str, gorny: str | None, litera: str | None) -> list[str]:
    aliasy: list[str] = []
    if gorny:
        aliasy += [f"{podstawa}^{gorny}", f"{podstawa}{gorny}", f"{podstawa}_{gorny}"]
    elif litera:
        aliasy += [f"{podstawa}{litera.lower()}", podstawa]
    else:
        aliasy.append(podstawa)
    return list(dict.fromkeys(aliasy))


GORNE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")

RE_ART = re.compile(
    r"art(?:\.|ykul|ykuł)?\s*"
    r"(\d+)"
    r"(?:\(\s*(\d+)\s*\)|\^\s*(\d+)|([⁰¹²³⁴⁵⁶⁷⁸⁹]+))?"
    r"([a-z])?",
    re.IGNORECASE,
)
RE_W_ZWIAZKU = re.compile(r"\s+w\s+(?:zw\.|związku)\s+z\s+", re.IGNORECASE)
RE_OGON_JEDNOSTKI = re.compile(
    r"^\s*(?:§+\s*[\w¹²³⁴⁵⁶⁷⁸⁹]+|ust\.\s*[\w]+|ust\s+\d+|pkt\.?\s*[\w]+"
    r"|lit\.?\s*[\w]+|zd\.?\s*[\w]+|zdanie\s+\w+|in\s+fine|i|oraz|,|;|\.)\s*",
    re.IGNORECASE,
)
RE_SKROT_AKTU = re.compile(r"^[A-Za-z][A-Za-z.\s]{0,20}$")
RE_GENETIW = re.compile(r"^\s*(ustawy|rozporządzenia|dekretu|konstytucji)\b", re.IGNORECASE)
_MIANOWNIK = {"ustawy": "Ustawa", "rozporządzenia": "Rozporządzenie",
              "dekretu": "Dekret", "konstytucji": "Konstytucja"}


def oznaczenia_aktu_z_normy(ogon: str, litera_sklejona: str | None = None) -> list[str]:
    """Człon aktu z normy → lista postaci do odpytania słownika oznaczeń."""
    ogon = (ogon or "").strip(" .,;")
    if not ogon or "[...]" in ogon:
        return []
    postacie: list[str] = []
    if litera_sklejona and len(ogon.replace(".", "").replace(" ", "")) <= 4:
        postacie.append((litera_sklejona + ogon).replace(".", "").replace(" ", "").upper())
    if RE_SKROT_AKTU.match(ogon) and len(ogon.replace(".", "").replace(" ", "")) <= 8:
        postacie.append(ogon.replace(".", "").replace(" ", "").upper())
        postacie.append(ogon.strip())
    dop = RE_GENETIW.match(ogon)
    tytul = _MIANOWNIK[dop.group(1).lower()] + ogon[dop.end():] if dop else ogon
    postacie.extend(warianty_tytulu(tytul))
    return list(dict.fromkeys(p for p in postacie if p))
