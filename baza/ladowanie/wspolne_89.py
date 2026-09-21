"""Wspólne narzędzia ładowania rozdz. 8–9 (przepis główny, graf, piśmiennictwo).

Nic tu nie pisze do ``zrodla/``. Wyniki pośrednie idą do ``baza/dane-posrednie/``.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLA = KORZEN / "zrodla_biblioteka"
WYCIAG = ZRODLA / "wyciag"
ROBOCZE = KORZEN / "baza" / "dane-posrednie"
DZIENNIKI = KORZEN / "dzienniki"

ROBOCZE.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- czytanie


def czytaj_zst(sciezka: str | Path) -> Iterator[str]:
    """Strumień wierszy z pliku .zst (dowiązania symboliczne rozwijane)."""
    sciezka = Path(sciezka).resolve()
    proc = subprocess.Popen(
        ["zstd", "-dcq", str(sciezka)],
        stdout=subprocess.PIPE,
        text=True,
        bufsize=1 << 22,
    )
    assert proc.stdout is not None
    try:
        yield from proc.stdout
    finally:
        proc.stdout.close()
        proc.wait()


def czytaj_json_zst(sciezka: str | Path) -> Iterator[dict]:
    for wiersz in czytaj_zst(sciezka):
        if wiersz.strip():
            yield json.loads(wiersz)


def czytaj_jsonl(sciezka: str | Path) -> Iterator[dict]:
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            if wiersz.strip():
                yield json.loads(wiersz)


def zapisz_zst(sciezka: str | Path, wiersze: Iterator[str], poziom: int = 6) -> int:
    """Zapisuje strumień wierszy (bez znaku końca) do pliku .zst. Zwraca licznik."""
    sciezka = Path(sciezka)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    licznik = 0
    with open(sciezka, "wb") as wyj:
        proc = subprocess.Popen(
            ["zstd", f"-{poziom}", "-q", "-T4", "-c"],
            stdin=subprocess.PIPE,
            stdout=wyj,
            text=True,
            bufsize=1 << 22,
        )
        assert proc.stdin is not None
        for w in wiersze:
            proc.stdin.write(w)
            proc.stdin.write("\n")
            licznik += 1
        proc.stdin.close()
        proc.wait()
    return licznik


# ---------------------------------------------------- mapa starych id


def wczytaj_mape_id() -> dict[int, int]:
    """Stare ``id`` bazy zastanej → numer DanacoLex. 3 181 383 pary."""
    sciezka = WYCIAG / "mapa-id-danaco.tsv"
    mapa: dict[int, int] = {}
    with open(sciezka, encoding="utf-8") as plik:
        naglowek = next(plik)
        if not naglowek.startswith("id"):
            plik.seek(0)
        for wiersz in plik:
            stare, _, danaco = wiersz.partition("\t")
            try:
                mapa[int(stare)] = int(danaco)
            except ValueError:
                continue
    return mapa


# ------------------------------------------------- postać oznaczenia aktu

RE_ELI = re.compile(r"^(DU|MP)/\d{4}/\d+$")
RE_ISAP = re.compile(r"^W(DU|MP)\d{4}\d+$")


def postac_oznaczenia(oznaczenie: str | None) -> str:
    if oznaczenie is None or oznaczenie == "":
        return "brak"
    if RE_ELI.match(oznaczenie):
        return "adres-rejestru"
    if RE_ISAP.match(oznaczenie):
        return "adres-isap"
    if "-" in oznaczenie and oznaczenie == oznaczenie.upper():
        return "tytul-wersalikami"
    return "skrot"


RE_PRZYROSTEK = re.compile(r"-A\d+$")


def normalizuj_oznaczenie(oznaczenie: str) -> str:
    """Zdejmuje przyrostek rozróżniający ``-A136``, ``-A2026`` z postaci
    wersalikowej. Przyrostek nadała baza zastana przy rozszczepieniu tytułu;
    nie należy do tytułu aktu."""
    return RE_PRZYROSTEK.sub("", oznaczenie)


RE_DATA_TYTULU = re.compile(
    r"\s*z\s+dnia\s+\d{1,2}\s+[a-ząćęłńóśżź]+\s+\d{4}\s*r\.\s*", re.IGNORECASE
)
RE_ZMIENIAJACY = re.compile(r"o\s+zmianie|zmieniaj", re.IGNORECASE)


def warianty_tytulu(tytul: str) -> list[str]:
    """Postacie wersalikowe, w jakich powołania skracają tytuł aktu.

    ``Ustawa z dnia 26 lipca 1991 r. o podatku dochodowym od osób fizycznych.``
    → ``USTAWA-O-PODATKU-DOCHODOWYM-OD-OSOB-FIZYCZNYCH``
    ``Ustawa z dnia 10 kwietnia 1986 r. - Prawo atomowe.``
    → ``USTAWA-PRAWO-ATOMOWE`` oraz ``PRAWO-ATOMOWE``
    """
    warianty = [norm_wersaliki(tytul)]
    bez_daty = RE_DATA_TYTULU.sub(" ", tytul, count=1).strip()
    if bez_daty and bez_daty != tytul:
        warianty.append(norm_wersaliki(bez_daty))
        for mysl in ("- ", "\u2013 ", "\u2014 "):
            if mysl in bez_daty:
                ogon = bez_daty.split(mysl, 1)[1].strip()
                if ogon:
                    warianty.append(norm_wersaliki(ogon))
                break
    return [w for w in dict.fromkeys(warianty) if w]


def tytul_zmieniajacy(tytul: str) -> bool:
    return bool(RE_ZMIENIAJACY.search(tytul))


def norm_wersaliki(tekst: str) -> str:
    """Tytuł → postać wersalikowa z myślnikami, jak w powołaniach."""
    bez_ogonkow = (
        tekst.replace("ą", "a")
        .replace("ć", "c")
        .replace("ę", "e")
        .replace("ł", "l")
        .replace("ń", "n")
        .replace("ó", "o")
        .replace("ś", "s")
        .replace("ż", "z")
        .replace("ź", "z")
        .replace("Ą", "A")
        .replace("Ć", "C")
        .replace("Ę", "E")
        .replace("Ł", "L")
        .replace("Ń", "N")
        .replace("Ó", "O")
        .replace("Ś", "S")
        .replace("Ż", "Z")
        .replace("Ź", "Z")
    )
    bez_ogonkow = bez_ogonkow.upper()
    bez_ogonkow = re.sub(r"[^A-Z0-9]+", "-", bez_ogonkow)
    return bez_ogonkow.strip("-")


def wczytaj_oznaczenia() -> dict[str, str]:
    """oznaczenie → eli z ``baza/dane-posrednie/akt_oznaczenie.tsv``."""
    mapa: dict[str, str] = {}
    with open(ROBOCZE / "akt_oznaczenie.tsv", encoding="utf-8") as plik:
        next(plik)
        for wiersz in plik:
            oznaczenie, _rodzaj, eli = wiersz.rstrip("\n").split("\t")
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


# ------------------------------------------------- numer jednostki (kanon)

RE_NUMER = re.compile(r"^(\d+)\s*([a-zA-Z]*)$")


def numer_kanon(numer: str | None, paragraf: str | None = None) -> str | None:
    """Kanoniczna postać numeru jednostki redakcyjnej.

    Powołania niosą ``numer`` (np. ``284``) i osobno ``paragraf``. Jednostka
    w ``artykuly`` to poziom artykułu — paragraf jest niżej, więc do
    przypięcia przepisu głównego liczy się sam numer artykułu.
    """
    if numer is None:
        return None
    n = str(numer).strip().replace(" ", "")
    if not n:
        return None
    n = n.replace("(", "").replace(")", "")
    dop = RE_NUMER.match(n)
    if dop:
        return dop.group(1) + dop.group(2).lower()
    return n.lower()


# ------------------------------------------------------------- dziennik


def dziennik(nazwa: str, tresc: str) -> None:
    DZIENNIKI.mkdir(parents=True, exist_ok=True)
    with open(DZIENNIKI / nazwa, "a", encoding="utf-8") as plik:
        plik.write(tresc.rstrip() + "\n")
    print(tresc.rstrip(), file=sys.stderr, flush=True)


def metryka(nazwa: str, dane: dict) -> Path:
    sciezka = ROBOCZE / nazwa
    sciezka.write_text(
        json.dumps(dane, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return sciezka


def watki() -> int:
    return max(1, min(20, (os.cpu_count() or 4)))


# ------------------------------------------------------- parser normy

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


def _aliasy_numeru(podstawa: str, gorny: str | None, litera: str | None) -> list[str]:
    aliasy: list[str] = []
    if gorny:
        aliasy.append(f"{podstawa}^{gorny}")
        aliasy.append(f"{podstawa}{gorny}")
        aliasy.append(f"{podstawa}_{gorny}")
    elif litera:
        aliasy.append(f"{podstawa}{litera.lower()}")
        aliasy.append(podstawa)
    else:
        aliasy.append(podstawa)
    return list(dict.fromkeys(aliasy))


def rozbierz_norme(norma: str) -> tuple[list[str], str, str | None] | None:
    """``art. 767⁴ § 1 KPC w zw. z art. 394 § 1 KPC`` →
    (``['767^4', '7674', '767_4']``, ``'KPC'``, ``None``).

    Trzeci człon to litera przyklejona do numeru — w wadliwym zapisie
    ``art. 6k.c.`` wydobywacz starej bazy zabrał ``k`` ze skrótu do numeru.

    Norma złożona rozstrzyga się pierwszym członem — on jest normą wiodącą.
    Zwraca ``None``, gdy w tekście nie widać artykułu.
    """
    if not norma:
        return None
    pierwszy = RE_W_ZWIAZKU.split(norma, 1)[0].strip()
    dop = RE_ART.search(pierwszy)
    if not dop:
        return None
    podstawa = dop.group(1)
    gorny = dop.group(2) or dop.group(3)
    if not gorny and dop.group(4):
        gorny = dop.group(4).translate(GORNE)
    litera = dop.group(5)
    aliasy = _aliasy_numeru(podstawa, gorny, litera)

    surowy_ogon = pierwszy[dop.end():]
    # ``art. 178a KK`` — litera należy do numeru (po niej spacja).
    # ``art. 6k.c.``  — litera została zabrana ze skrótu (po niej kropka).
    sklejona = litera.lower() if (litera and surowy_ogon[:1] not in ("", " ")) else None
    ogon = surowy_ogon
    poprzedni = None
    while ogon != poprzedni:
        poprzedni = ogon
        ogon = RE_OGON_JEDNOSTKI.sub("", ogon, count=1)
    return aliasy, ogon.strip(" .,;"), sklejona


RE_GENETIW = re.compile(r"^\s*(ustawy|rozporządzenia|dekretu|konstytucji)\b", re.IGNORECASE)
_MIANOWNIK = {
    "ustawy": "Ustawa",
    "rozporządzenia": "Rozporządzenie",
    "dekretu": "Dekret",
    "konstytucji": "Konstytucja",
}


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
    tytul = ogon
    if dop:
        tytul = _MIANOWNIK[dop.group(1).lower()] + ogon[dop.end():]
    postacie.extend(warianty_tytulu(tytul))
    return list(dict.fromkeys(p for p in postacie if p))


def rozwiaz_jednostke(
    oznaczenia: dict[str, str],
    jednostki: dict[tuple[str, str], int],
    postacie_aktu: list[str],
    aliasy_numeru: list[str],
) -> tuple[str, str, int] | None:
    """(eli, alias, artykul_id) albo ``None``."""
    for postac in postacie_aktu:
        eli = rozwiaz_akt(oznaczenia, postac)
        if eli is None:
            continue
        for alias in aliasy_numeru:
            trafienie = jednostki.get((eli, alias))
            if trafienie is not None:
                return eli, alias, trafienie
        # ``art. 6k.c.`` — pierwsza litera skrótu przyklejona do numeru
        for alias in aliasy_numeru:
            if alias and alias[-1].isalpha():
                krotszy = alias[:-1]
                trafienie = jednostki.get((eli, krotszy))
                if trafienie is not None:
                    return eli, krotszy, trafienie
    return None


def wczytaj_jednostki() -> dict[tuple[str, str], int]:
    mapa: dict[tuple[str, str], int] = {}
    with open(ROBOCZE / "jednostka_klucz.tsv", encoding="utf-8") as plik:
        next(plik)
        for wiersz in plik:
            eli, alias, artykul_id, _uch = wiersz.rstrip("\n").split("\t")
            mapa[(eli, alias)] = int(artykul_id)
    return mapa
