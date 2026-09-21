"""Wspólne narzędzia ładowania rozdz. 8–9 planu budowy.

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


# ------------------------------------------------- kontrola wpisu w indeksie


class RozjazdIndeksu(RuntimeError):
    """Wstawiono akt, ale nie przybyło wpisu w ``wspolne.indeks``."""


def sprawdz_indeks(kursor, schemat: str, wstawione: int, przed: int,
                   adres_ostatni: str | None = None) -> int:
    """Przerywa bieg, gdy liczba nowych wpisów w indeksie nie zgadza się z liczbą
    wstawionych aktów.

    Po co: wpis do ``wspolne.indeks`` robi się z ``ON CONFLICT DO NOTHING``, bo to
    chroni przy wznowieniu biegu. Przy kilku biegach naraz ta sama klauzula milczy
    także wtedy, gdy adres trwały zajął inny bieg — akt ląduje wtedy w tabeli bez
    numeru DanacoLex i bez indeksu, a bieg kończy się komunikatem o sukcesie.
    Zdarzyło się to 16.09.2026 przy samorządach zawodowych: 7 690 aktów siedziało
    w bazie bez indeksu, a wyszło to na jaw dopiero z porównania liczby wierszy
    z liczbą plików.

    ``ON CONFLICT DO NOTHING`` zostaje — ma tylko przestać być niewidzialny.

    Zwraca bieżącą liczbę wpisów w indeksie dla schematu, żeby wywołujący mógł
    jej użyć jako ``przed`` dla następnej partii.
    """
    kursor.execute("SELECT count(*) FROM wspolne.indeks WHERE schemat = %s", (schemat,))
    po = kursor.fetchone()[0]
    przybylo = po - przed
    if przybylo != wstawione:
        gdzie = f", ostatni adres trwały: {adres_ostatni}" if adres_ostatni else ""
        raise RozjazdIndeksu(
            f"{schemat}: wstawiono {wstawione} aktów, a w wspolne.indeks przybyło "
            f"{przybylo} wpisów (różnica {wstawione - przybylo}). Adres trwały zajął "
            f"innym biegiem albo numer jest już w rejestrze{gdzie}. Bieg przerwany — "
            f"akt bez wpisu w indeksie nie ma numeru DanacoLex i nie da się go "
            f"odszukać. Sprawdź, czy ten sam materiał nie jest właśnie ładowany "
            f"drugim biegiem."
        )
    return po


def stan_indeksu(kursor, schemat: str) -> int:
    """Liczba wpisów w indeksie dla schematu — punkt odniesienia przed partią."""
    kursor.execute("SELECT count(*) FROM wspolne.indeks WHERE schemat = %s", (schemat,))
    return kursor.fetchone()[0]


def rozjazd_numerowania(kursor, schemat: str, tabela: str, rodzaj: str,
                        kolumna_nr: str = "nr", przykladow: int = 5) -> dict:
    """Rozróżnia dwa stany, które wyglądają tak samo w prostym zliczeniu.

    ``kolejka``  — akt wczytany, ale jeszcze nienumerowany (``nr IS NULL``). Stan
                   normalny, gdy ładowacz dopiero pracuje: przebieg numerujący go
                   domknie. To NIE jest ubytek.
    ``ubytek``   — akt ma numer DanacoLex, a mimo to nie ma wiersza w rejestrze.
                   To jedyny prawdziwy sygnał: ``ON CONFLICT DO NOTHING`` przemilczał
                   zajęty adres trwały i akt przepadł dla wyszukiwania.

    Pomylenie tych dwóch stanów kosztowało już dwie pomyłki w jednym dniu — raz
    wzięto kolejkę za ubytek, raz ubytek za sukces. Stąd osobne liczby i przykłady
    adresów, a nie jedna suma.
    """
    kursor.execute(
        f"SELECT count(*) FROM {schemat}.{tabela} WHERE {kolumna_nr} IS NULL")
    kolejka = kursor.fetchone()[0]
    kursor.execute(
        f"""SELECT count(*) FROM {schemat}.{tabela} t
             LEFT JOIN wspolne.indeks i
               ON i.schemat = %s AND i.tabela = %s AND i.klucz = t.id
            WHERE t.{kolumna_nr} IS NOT NULL AND i.nr IS NULL""",
        (schemat, tabela))
    ubytek = kursor.fetchone()[0]
    przyklady: list = []
    if ubytek:
        kursor.execute(
            f"""SELECT t.id, t.{kolumna_nr} FROM {schemat}.{tabela} t
                 LEFT JOIN wspolne.indeks i
                   ON i.schemat = %s AND i.tabela = %s AND i.klucz = t.id
                WHERE t.{kolumna_nr} IS NOT NULL AND i.nr IS NULL
                ORDER BY t.id LIMIT %s""",
            (schemat, tabela, przykladow))
        przyklady = kursor.fetchall()
    return {"kolejka": kolejka, "ubytek": ubytek, "przyklady": przyklady,
            "rodzaj": rodzaj}


def opisz_rozjazd(w: dict, schemat: str) -> str:
    """Komunikat, który sam mówi, który ze stanów zaszedł i co z nim zrobić."""
    czesci = []
    if w["kolejka"]:
        czesci.append(
            f"KOLEJKA: {w['kolejka']} aktów czeka na numer DanacoLex "
            f"(kolumna nr pusta). To stan normalny, gdy ładowacz jeszcze pracuje — "
            f"uruchom ten przebieg ponownie, gdy skończy. To NIE jest ubytek.")
    if w["ubytek"]:
        czesci.append(
            f"UBYTEK: {w['ubytek']} aktów ma numer DanacoLex, ale nie ma wiersza "
            f"w wspolne.indeks — adres trwały zajął inny wiersz i ON CONFLICT DO "
            f"NOTHING to przemilczał. Te akty są niewyszukiwalne. "
            f"Przykłady (id, nr): {w['przyklady']}. "
            f"Sprawdź powtórzone adresy trwałe w {schemat}.")
    if not czesci:
        czesci.append("Rozjazd zerowy — każdy akt ma numer i wiersz w rejestrze.")
    return " | ".join(czesci)
