#!/usr/bin/env python3
"""Warstwa dostępu do bazy `lex` dla rozdz. 10 i 11 planu budowy.

Na serwerze nie ma sterownika Pythona do PostgreSQL (ani `psycopg`, ani `psycopg2`),
a PostgreSQL 18 leży w `/danaco-server/danaco-services/postgresql/app` rozpakowany z pakietu, więc
`psql` nie widzi `libpq.so.5` bez `LD_LIBRARY_PATH`. Ten moduł jest jedynym miejscem,
które o tym wie: reszta kodu wywołuje `skalar`, `wiersze`, `wykonaj`.

Zmienne środowiska:
  DANACO_LEX_DSN        — połączenie (domyślnie postgresql://lex_budowa@127.0.0.1:5432/lex)
  DANACO_PG_BIN         — katalog binariów PostgreSQL
  DANACO_LEX_SCHEMATY   — podmiana nazw schematów na czas budowy,
                          np. "akty=akty_budowa,wspolne=wspolne_budowa"
  DANACO_LEX_DZIENNIKI  — katalog na metryki i zrzuty (domyślnie katalog biegów, baza/miejsca.py)
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
INDEKSY = Path(__file__).resolve().parent
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)
# Metryki i zrzuty biegów nie leżą w repozytorium (decyzja z 21.09.2026).
DZIENNIKI = Path(os.environ.get("DANACO_LEX_DZIENNIKI", _miejsca.roboczy("dzienniki")))

PG_BIN = Path(os.environ.get("DANACO_PG_BIN", "/danaco-server/danaco-services/postgresql/app/bin"))
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")

SCHEMATY = ("wspolne", "akty", "orzecznictwo", "pismiennictwo", "repozytorium",
             "prawo_miejscowe")


class BladBazy(RuntimeError):
    """Polecenie SQL zakończyło się błędem — treść błędu jest w komunikacie."""


def _podmiana_schematow() -> dict[str, str]:
    wpis = os.environ.get("DANACO_LEX_SCHEMATY", "").strip()
    if not wpis:
        return {}
    mapa = {}
    for para in wpis.split(","):
        if "=" not in para:
            raise ValueError(f"DANACO_LEX_SCHEMATY: zła para {para!r}, oczekuję nazwa=nazwa")
        skad, dokad = (c.strip() for c in para.split("=", 1))
        if skad not in SCHEMATY:
            raise ValueError(f"DANACO_LEX_SCHEMATY: nieznany schemat {skad!r}")
        mapa[skad] = dokad
    return mapa


def przystosuj(sql: str) -> str:
    """Podmienia nazwy schematów, gdy budowa idzie do schematów z przyrostkiem (plan 4.1).

    Podmieniana jest i postać kwalifikowana (`akty.akt`), i literał (`'akty'`), bo
    kolumna `wspolne.indeks.schemat` ma wskazywać schemat, w którym byt naprawdę leży.
    """
    mapa = _podmiana_schematow()
    if not mapa:
        return sql
    wzor = re.compile(r"(?<![\w.])(" + "|".join(mapa) + r")(?=\.[a-z_]|')")
    return wzor.sub(lambda m: mapa[m.group(1)], sql)


def _srodowisko() -> dict[str, str]:
    env = dict(os.environ)
    kandydaci = [
        PG_BIN.parent / "usr" / "lib" / "x86_64-linux-gnu",
        PG_BIN.parent / "lib" / "x86_64-linux-gnu",
        PG_BIN.parent / "lib",
    ]
    sciezki = [str(k) for k in kandydaci if (k / "libpq.so.5").exists()]
    if sciezki:
        if env.get("LD_LIBRARY_PATH"):
            sciezki.append(env["LD_LIBRARY_PATH"])
        env["LD_LIBRARY_PATH"] = ":".join(sciezki)
    env.setdefault("PGCONNECT_TIMEOUT", "10")
    env.setdefault("PGAPPNAME", "danaco-lex-indeksy")
    return env


def _psql() -> str:
    sciezka = PG_BIN / "psql"
    if not sciezka.exists():
        raise BladBazy(f"Brak {sciezka} — PostgreSQL 18 nie jest jeszcze postawiony (plan 3.1).")
    return str(sciezka)


def wykonaj(sql: str, *, param: dict[str, object] | None = None, csv_wyjscie: bool = False,
            timeout: int | None = None, dsn: str | None = None) -> str:
    """Wykonuje SQL przez `psql` i zwraca wyjście. Błąd SQL przerywa (ON_ERROR_STOP)."""
    polecenie = [_psql(), dsn or DSN, "-X", "-q", "-v", "ON_ERROR_STOP=1",
                 "-P", "pager=off", "--no-psqlrc"]
    polecenie += ["--csv"] if csv_wyjscie else ["-A", "-t"]
    for klucz, wartosc in (param or {}).items():
        polecenie += ["-v", f"{klucz}={wartosc}"]
    polecenie += ["-f", "-"]
    wynik = subprocess.run(polecenie, input=przystosuj(sql), env=_srodowisko(),
                           capture_output=True, text=True, timeout=timeout, check=False)
    if wynik.returncode != 0:
        raise BladBazy((wynik.stderr or wynik.stdout).strip()[:4000])
    return wynik.stdout


def skalar(sql: str, **kw) -> str:
    """Pierwsza kolumna pierwszego wiersza, jako tekst. Pusty wynik → pusty łańcuch."""
    tekst = wykonaj(sql, **kw).strip()
    return tekst.splitlines()[0].strip() if tekst else ""


def liczba(sql: str, **kw) -> int:
    tekst = wykonaj(sql, **kw).strip()
    return int(tekst.splitlines()[0]) if tekst else 0


def wiersze(sql: str, **kw) -> list[dict[str, str]]:
    """Wynik zapytania jako lista słowników (nagłówek z CSV)."""
    tekst = wykonaj(sql, csv_wyjscie=True, **kw)
    if not tekst.strip():
        return []
    return list(csv.DictReader(io.StringIO(tekst)))


def plik(sciezka: Path, **kw) -> str:
    return wykonaj(sciezka.read_text(encoding="utf-8"), **kw)


RX_BLOK = re.compile(r"^--\s*@blok:\s*(\S+)\s*$", re.MULTILINE)


def bloki(sciezka: Path) -> dict[str, str]:
    """Dzieli plik .sql na nazwane bloki po znacznikach `-- @blok: nazwa`."""
    tresc = sciezka.read_text(encoding="utf-8")
    znaleziska = list(RX_BLOK.finditer(tresc))
    if not znaleziska:
        raise ValueError(f"{sciezka}: brak znaczników `-- @blok:`")
    wynik: dict[str, str] = {}
    for i, m in enumerate(znaleziska):
        koniec = znaleziska[i + 1].start() if i + 1 < len(znaleziska) else len(tresc)
        nazwa = m.group(1)
        if nazwa in wynik:
            raise ValueError(f"{sciezka}: blok {nazwa!r} powtórzony")
        wynik[nazwa] = tresc[m.end():koniec].strip()
    return wynik


def rownolegle(zadania: list[tuple[str, str]], watkow: int,
               timeout: int | None = None) -> list[tuple[str, str]]:
    """Uruchamia zadania (nazwa, sql) w `watkow` osobnych połączeniach `psql`."""
    def jedno(z: tuple[str, str]) -> tuple[str, str]:
        nazwa, sql = z
        start = time.monotonic()
        wyjscie = wykonaj(sql, timeout=timeout)
        pisz(f"  zakres {nazwa}: {time.monotonic() - start:.1f} s")
        return nazwa, wyjscie.strip()

    with ThreadPoolExecutor(max_workers=watkow) as pula:
        return list(pula.map(jedno, zadania))


def pisz(tekst: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {tekst}", flush=True)


def serwer_odpowiada() -> bool:
    try:
        return wykonaj("SELECT 1;", timeout=20).strip() == "1"
    except (BladBazy, OSError, subprocess.SubprocessError):
        return False


def istnieje_tabela(schemat: str, tabela: str) -> bool:
    return liczba(
        "SELECT count(*) FROM information_schema.tables "
        f"WHERE table_schema = '{schemat}' AND table_name = '{tabela}';") == 1


def kolumny(schemat: str, tabela: str) -> set[str]:
    tekst = wykonaj("SELECT column_name FROM information_schema.columns "
                    f"WHERE table_schema = '{schemat}' AND table_name = '{tabela}';")
    return {w.strip() for w in tekst.splitlines() if w.strip()}


@contextmanager
def bieg(etap: str, skrypt: str):
    """Wpis do `wspolne.dziennik_biegow` (plan 4.4) wokół etapu; metrykę uzupełnia ciało."""
    metryka: dict[str, object] = {}
    start = time.time()
    wynik = "blad"
    try:
        yield metryka
        wynik = "ok"
    finally:
        trwanie = round(time.time() - start, 1)
        metryka.setdefault("sekund", trwanie)
        tresc = json.dumps(metryka, ensure_ascii=False)
        try:
            wykonaj(
                "INSERT INTO wspolne.dziennik_biegow "
                "(etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik) "
                f"VALUES ('{etap}', '{skrypt}', now() - make_interval(secs => {trwanie}), now(), "
                f"{int(metryka.get('wejscie') or 0)}, {int(metryka.get('wyjscie') or 0)}, "
                f"{int(metryka.get('odrzucone') or 0)}, $metryka${tresc}$metryka$::jsonb, '{wynik}');")
        except BladBazy as blad:
            pisz(f"UWAGA: nie zapisano metryki do wspolne.dziennik_biegow: {blad}")
        (DZIENNIKI / f"{skrypt}-metryka.json").write_text(
            json.dumps({"etap": etap, "wynik": wynik, **metryka}, ensure_ascii=False, indent=1),
            encoding="utf-8")


if __name__ == "__main__":
    print(f"psql:     {PG_BIN / 'psql'}")
    print(f"DSN:      {DSN}")
    print(f"schematy: {_podmiana_schematow() or 'bez podmiany'}")
    print(f"serwer:   {'odpowiada' if serwer_odpowiada() else 'NIE ODPOWIADA'}")
    sys.exit(0)
