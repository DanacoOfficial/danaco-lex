"""Wspólne elementy ładowaczy rozdziałów 6 i 7 planu budowy.

Trzyma w jednym miejscu to, co każdy ładowacz robi tak samo: ścieżki kanoniczne
z manifestu, odmowę startu przy braku pliku, połączenie z bazą, metrykę biegu
i kolejkę ręczną. Reguła planu (3.4): ładowacz czyta jeden plik kanoniczny,
odmawia startu, gdy pliku nie ma, opróżnia swoją tabelę, wstawia przez COPY,
zapisuje metrykę i kończy się kodem 1, gdy sprawdzenie etapu zawiedzie.

Tryb `na-sucho` liczy wszystko na plikach źródłowych i nie dotyka bazy — dzięki
temu etap da się sprawdzić, zanim inny agent postawi schematy.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import io
import json
import os
import subprocess
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLA = KORZEN / "zrodla"
DZIENNIKI = KORZEN / "dzienniki"

# --- Pliki kanoniczne (manifest bazy, 15.09.2026) ---------------------------
# Ścieżki podajemy w postaci ustalonej przez drzewo źródeł (decyzja 36).
# Stare ścieżki `zrodla/wyciag/...` są dowiązaniami do tych samych plików.

WYKAZ_V4 = ZRODLA / "03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl"
KORPUS = ZRODLA / "03-orzecznictwo/korpus"
MAPA_ID = ZRODLA / "03-orzecznictwo/mapa-id-danaco.tsv"
INDEKS_SADOW = ZRODLA / "03-orzecznictwo/pomocnicze/indeks-sadow.jsonl"
GALEZIE_ORZECZEN = ZRODLA / "03-orzecznictwo/pomocnicze/galezie-orzeczen.jsonl.zst"
MAPA_PRZEPIEC = ZRODLA / "03-orzecznictwo/naprawy/mapa-przepiec-duplikaty-WSA-NSA.jsonl"
TAKSONOMIA = ZRODLA / "03-orzecznictwo/pomocnicze/taksonomia"
SADY = TAKSONOMIA / "sady.jsonl"
WYDZIALY = TAKSONOMIA / "wydzialy.jsonl"
DRZEWO_SADOW = TAKSONOMIA / "drzewo-sadow.json"

TEZY_ZEBRANE = ZRODLA / "04-tezy/tezy-zebrane.jsonl"
AUTOTEZY_KOMPLET = ZRODLA / "04-tezy/autotezy-komplet-20260915.jsonl"

# Katalogi nowego materiału N12 — treść orzeczeń spoza wyciągu starej bazy.
NOWY_MATERIAL = {
    "portal-ms-indeks": ZRODLA / "03-orzecznictwo/portal-ms-tresc",
    "kio-uzp": ZRODLA / "03-orzecznictwo/kio-uzp",
    "tk-ipo": ZRODLA / "03-orzecznictwo/tk-ipo",
    "tsue-cellar": ZRODLA / "03-orzecznictwo/tsue-cellar",
    "etpcz-hudoc": ZRODLA / "03-orzecznictwo/etpcz-hudoc",
    "sn": ZRODLA / "03-orzecznictwo/sn",
}

# Katalogi korpusu wyciągu starej bazy — pierwszy człon pola `plik`.
ORGANY_KORPUSU = {
    "KIO", "NSA", "SA", "SN", "SO", "SR", "TK", "TSUE", "WSA", "inny",
    "powszechny", "interpretacja",
}

# --- Odmowa startu ----------------------------------------------------------


class BrakPliku(RuntimeError):
    """Ładowacz odmawia startu, gdy pliku kanonicznego nie ma na dysku."""


def wymagaj(*sciezki: Path) -> None:
    brakujace = [str(s) for s in sciezki if not s.exists()]
    if brakujace:
        raise BrakPliku(
            "Brak plików kanonicznych, ładowacz nie startuje:\n  "
            + "\n  ".join(brakujace)
        )


# --- Czytanie strumieniowe --------------------------------------------------


def wiersze_jsonl(sciezka: Path):
    """Wiersze JSONL, także spod .zst. Dzielimy po bajcie 0x0A, nie przez
    splitlines(): w treści orzeczeń są U+0085 i U+2028, które splitlines()
    traktuje jak koniec wiersza i cicho rozrywa rekord JSON w połowie."""
    if str(sciezka).endswith(".zst"):
        proces = subprocess.Popen(
            ["zstdcat", str(sciezka)], stdout=subprocess.PIPE
        )
        strumien = proces.stdout
        zamknij = lambda: (strumien.close(), proces.wait())  # noqa: E731
    else:
        strumien = open(sciezka, "rb")
        zamknij = strumien.close
    try:
        for surowy in strumien:
            surowy = surowy.strip()
            if not surowy:
                continue
            yield json.loads(surowy.decode("utf-8", "replace"))
    finally:
        zamknij()


def policz_wiersze(sciezka: Path) -> int:
    if str(sciezka).endswith(".zst"):
        polecenie = f"zstdcat {sciezka!s} | wc -l"
    else:
        polecenie = f"wc -l < {sciezka!s}"
    wyjscie = subprocess.run(
        polecenie, shell=True, capture_output=True, text=True, check=True
    )
    return int(wyjscie.stdout.split()[0])


# --- Słowniki pomocnicze ----------------------------------------------------


def wczytaj_mape_id() -> dict[int, int]:
    """Stare `id` bazy zastanej → `danaco_id`. Wada S3: rekordy treści i
    powiązań niosą stare `id`, nie `danaco_id` — bez tej mapy złączenie
    dowiązałoby cudze orzeczenie."""
    wymagaj(MAPA_ID)
    mapa: dict[int, int] = {}
    with open(MAPA_ID, encoding="utf-8") as plik:
        naglowek = plik.readline().rstrip("\n").split("\t")
        if naglowek[:2] != ["id", "danaco_id"]:
            raise ValueError(f"Nieoczekiwany nagłówek mapy S3: {naglowek}")
        for linia in plik:
            czesci = linia.rstrip("\n").split("\t")
            if len(czesci) < 2:
                continue
            mapa[int(czesci[0])] = int(czesci[1])
    return mapa


def wczytaj_indeks_sadow() -> dict[str, int]:
    """Nazwa znormalizowana sądu → `jednostka_id` rejestru taksonomii."""
    wymagaj(INDEKS_SADOW)
    indeks: dict[str, int] = {}
    for rekord in wiersze_jsonl(INDEKS_SADOW):
        jednostka = rekord.get("jednostka_id")
        if jednostka is not None:
            indeks[rekord["sad_norm"]] = jednostka
    return indeks


def wczytaj_wydzialy() -> dict[tuple[int, str], int]:
    """(`jednostka_id`, nazwa wydziału małymi literami) → `wydzial_id`."""
    wymagaj(WYDZIALY)
    mapa: dict[tuple[int, str], int] = {}
    for rekord in wiersze_jsonl(WYDZIALY):
        jednostka = rekord.get("jednostka_id")
        nazwa = (rekord.get("nazwa") or "").strip().lower()
        if jednostka is None or not nazwa:
            continue
        mapa.setdefault((jednostka, nazwa), rekord["id"])
        numer = (rekord.get("numer") or "").strip()
        if numer:
            mapa.setdefault((jednostka, f"{numer} {nazwa}".lower()), rekord["id"])
    return mapa


def poprawna_data(tekst) -> bool:
    """Czy napis jest datą, która w kalendarzu istnieje.

    Źródła niosą daty w rodzaju „2010-09-31" i „2003-02-30" — dnia takiego nie
    było. Kolumna `date` ich nie przyjmie, a podmiana na dzień sąsiedni byłaby
    zmyśleniem daty orzeczenia, więc wchodzi NULL z jawną wadą.
    """
    try:
        _dt.date.fromisoformat(tekst)
    except (ValueError, TypeError):
        return False
    return True


# Pole `sposob_odczytu_daty` wykazu v4 → wartości `data_zrodlo` z rozdz. 6.1.
ZRODLO_DATY = {
    "kotwica": "naglowek-tresci",
    "zrzut": "naglowek-tresci",
    "rozpoznanie": "naglowek-tresci",
    "metryka-zrodla": "kolumna-zastana",
    "metryka-portalu": "kolumna-zastana",
    "nie-znaleziono": "kolumna-zastana",
    "brak-tresci": "kolumna-zastana",
}


# --- Metryka biegu ----------------------------------------------------------


class Metryka:
    """Metryka JSON biegu — rozdz. 3.4 i 4.4. Zapisuje się do `dzienniki/`
    i, gdy baza stoi, do `wspolne.dziennik_biegow`."""

    def __init__(self, etap: str, skrypt: str, tryb: str):
        self.etap = etap
        self.skrypt = skrypt
        self.tryb = tryb
        self.start = _dt.datetime.now(_dt.timezone.utc)
        self.wejscie = 0
        self.wyjscie = 0
        self.odrzucone = 0
        self.dane: dict = {}
        self.sprawdzenia: list[dict] = []

    def sprawdz(self, nazwa: str, warunek: bool, szczegol=None) -> bool:
        self.sprawdzenia.append(
            {"nazwa": nazwa, "wynik": "ok" if warunek else "blad",
             "szczegol": szczegol}
        )
        return warunek

    @property
    def wszystko_ok(self) -> bool:
        return all(s["wynik"] == "ok" for s in self.sprawdzenia)

    def zapisz(self, nazwa_pliku: str) -> Path:
        koniec = _dt.datetime.now(_dt.timezone.utc)
        tresc = {
            "etap": self.etap,
            "skrypt": self.skrypt,
            "tryb": self.tryb,
            "start": self.start.isoformat(timespec="seconds"),
            "koniec": koniec.isoformat(timespec="seconds"),
            "sekund": round((koniec - self.start).total_seconds(), 1),
            "wejscie": self.wejscie,
            "wyjscie": self.wyjscie,
            "odrzucone": self.odrzucone,
            "sprawdzenia": self.sprawdzenia,
            "wynik": "ok" if self.wszystko_ok else "blad",
            "dane": self.dane,
        }
        DZIENNIKI.mkdir(parents=True, exist_ok=True)
        sciezka = DZIENNIKI / nazwa_pliku
        sciezka.write_text(
            json.dumps(tresc, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        return sciezka


# --- Baza -------------------------------------------------------------------


DSN_DOMYSLNY = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"


def polaczenie(dsn: str | None = None):
    """Połączenie z PostgreSQL. Import sterownika jest tutaj, a nie na górze
    modułu, żeby tryb `na-sucho` działał także tam, gdzie psycopg nie ma.
    Hasło bierze się z `~/.pgpass` — w repozytorium haseł nie ma."""
    try:
        import psycopg
    except ImportError as blad:  # pragma: no cover - zależne od środowiska
        raise RuntimeError(
            "Brak sterownika psycopg w tym interpreterze. Uruchom ładowacz "
            "przez `python-lex` (środowisko opisane w baza/POLACZENIE.md)."
        ) from blad
    return psycopg.connect(dsn or os.environ.get("LEX_DSN") or DSN_DOMYSLNY)


def bieg_start(polacz, etap: str, skrypt: str) -> int:
    """Otwiera wiersz `wspolne.dziennik_biegow` (rozdz. 4.4)."""
    with polacz.cursor() as kursor:
        kursor.execute("SELECT wspolne.bieg_start(%s, %s)", (etap, skrypt))
        return kursor.fetchone()[0]


def bieg_koniec(polacz, bieg_id: int, wynik: str, wejscie: int, wyjscie: int,
                odrzucone: int, metryka: dict) -> None:
    with polacz.cursor() as kursor:
        kursor.execute(
            "SELECT wspolne.bieg_koniec(%s, %s, %s, %s, %s, %s::jsonb)",
            (bieg_id, wynik, wejscie, wyjscie, odrzucone,
             json.dumps(metryka, ensure_ascii=False)),
        )


def dziennik_biegu(dsn, etap: str, skrypt: str, start, wynik: str,
                   wejscie: int, wyjscie: int, odrzucone: int,
                   metryka: dict) -> None:
    """Domknięty wiersz `wspolne.dziennik_biegow` na osobnym połączeniu.
    Biegi naprawcze pracują w jednej transakcji, którą przy niezgodności
    wycofują w całości — `bieg_start` wewnątrz tej transakcji zniknąłby razem
    z nią, a ślad po odmowie ma zostać."""
    polacz = polaczenie(dsn)
    try:
        with polacz.cursor() as kursor:
            kursor.execute(
                "INSERT INTO wspolne.dziennik_biegow "
                "(etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, "
                " metryka, wynik) "
                "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)",
                (etap, skrypt, start, wejscie, wyjscie, odrzucone,
                 json.dumps(metryka, ensure_ascii=False, default=str), wynik))
        polacz.commit()
    finally:
        polacz.close()


def schemat_gotowy(polacz, schemat: str, tabela: str) -> bool:
    with polacz.cursor() as kursor:
        kursor.execute(
            "SELECT to_regclass(%s) IS NOT NULL", (f"{schemat}.{tabela}",)
        )
        return bool(kursor.fetchone()[0])


def kolejka_reczna(polacz, etap: str, schemat: str, tabela: str,
                   pozycje) -> int:
    """Pozycje bez rozstrzygnięcia idą do kolejki z jawnym powodem, nigdy do
    NULL po cichu (zasada z rozdz. 4.4). `pozycje` to ciąg krotek
    (klucz, powód, dane)."""
    ile = 0
    with polacz.cursor() as kursor:
        kursor.execute(
            "DELETE FROM wspolne.kolejka_reczna "
            "WHERE etap = %s AND rozstrzygnieto IS NULL", (etap,))
        with kursor.copy(
            "COPY wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane) "
            "FROM STDIN"
        ) as kopia:
            for klucz, powod, dane in pozycje:
                kopia.write_row(
                    [etap, schemat, tabela, klucz, powod,
                     json.dumps(dane, ensure_ascii=False)])
                ile += 1
    return ile


# --- Wspólna linia poleceń --------------------------------------------------


def parser(opis: str) -> argparse.ArgumentParser:
    arg = argparse.ArgumentParser(description=opis)
    arg.add_argument(
        "--tryb", choices=("na-sucho", "wstaw"), default="na-sucho",
        help="na-sucho: liczy na plikach, nie dotyka bazy; wstaw: ładuje do bazy",
    )
    arg.add_argument("--dsn", default=None, help="DSN PostgreSQL (albo DANACO_LEX_DSN)")
    arg.add_argument(
        "--probka", type=int, default=0,
        help="ogranicz do pierwszych N rekordów wejścia (tylko na-sucho)",
    )
    return arg


def zakoncz(metryka: Metryka, nazwa_pliku: str) -> None:
    sciezka = metryka.zapisz(nazwa_pliku)
    print(f"\nMetryka: {sciezka}", file=sys.stderr)
    for s in metryka.sprawdzenia:
        znak = "OK  " if s["wynik"] == "ok" else "BŁĄD"
        print(f"  [{znak}] {s['nazwa']}: {s['szczegol']}", file=sys.stderr)
    sys.exit(0 if metryka.wszystko_ok else 1)
