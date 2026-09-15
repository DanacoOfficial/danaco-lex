#!/usr/bin/env python3
"""Sucha próba rozdz. 10 i 11 na własnym, jednorazowym klastrze PostgreSQL.

Prawdziwe schematy i dane stawia inny agent. Żeby nie czekać z kodem indeksacji
do tego czasu — i żeby nie wykryć literówki w pliku SQL po godzinie budowy GIN-a
na 45 miliardach znaków — ten skrypt stawia osobny klaster w katalogu roboczym,
wypełnia go atrapą schematu i garścią wierszy, i przepuszcza przez niego całą
drogę: numery DanacoLex, sprawdzenia 10.3, indeksy rozdz. 11, zapytania wzorcowe
i zgodność normalizacji numeru z Pythonem.

Klaster słucha wyłącznie na gnieździe w katalogu roboczym — nie zajmuje portu
5432 i nie dotyka klastra budowy.

Użycie:
    sucha_proba.py                 # postaw, przejdź całą drogę, posprzątaj
    sucha_proba.py --zostaw        # zostaw klaster do obejrzenia
    sucha_proba.py --sprzataj      # zatrzymaj i usuń klaster z poprzedniego biegu
"""
from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import polaczenie as pol

INDEKSY = Path(__file__).resolve().parent
ROBOCZY = Path(os.environ.get(
    "DANACO_LEX_PROBA",
    os.environ.get("TMPDIR", "/tmp").rstrip("/") + "/danaco-lex-sucha-proba"))
DANE = ROBOCZY / "dane"
DZIENNIK = ROBOCZY / "postgres.log"
PLIK_PORTU = ROBOCZY / "port"


def wolny_port() -> int:
    """Gniazdo uniksowe odpada — ścieżka katalogu roboczego przekracza 107 bajtów,
    na które pozwala jądro. Klaster próby słucha więc na 127.0.0.1 na wolnym porcie
    wysokim, nigdy na 5432, żeby nie wejść w drogę klastrowi budowy."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def dsn(port: int) -> str:
    return f"postgresql://lex_budowa@127.0.0.1:{port}/lex"


def narzedzie(nazwa: str) -> str:
    sciezka = pol.PG_BIN / nazwa
    if not sciezka.exists():
        raise SystemExit(f"Brak {sciezka}")
    return str(sciezka)


def uruchom(polecenie: list[str], **kw) -> subprocess.CompletedProcess:
    wynik = subprocess.run(polecenie, env=pol._srodowisko(), capture_output=True,
                           text=True, check=False, **kw)
    if wynik.returncode != 0:
        raise SystemExit(f"{polecenie[0]} zawiodło:\n{wynik.stderr or wynik.stdout}")
    return wynik


def zatrzymaj(cicho: bool = True) -> None:
    if not (DANE / "postmaster.pid").exists():
        return
    subprocess.run([narzedzie("pg_ctl"), "-D", str(DANE), "-m", "immediate", "stop"],
                   env=pol._srodowisko(), capture_output=True, text=True, check=False)
    if not cicho:
        pol.pisz("klaster zatrzymany")


def postaw() -> int:
    if ROBOCZY.exists():
        zatrzymaj()
        shutil.rmtree(ROBOCZY)
    DANE.mkdir(parents=True)
    (ROBOCZY / "dzienniki").mkdir(parents=True, exist_ok=True)
    pol.pisz(f"initdb w {DANE}")
    uruchom([narzedzie("initdb"), "-D", str(DANE), "-U", "lex_budowa",
             "--encoding=UTF8", "--locale-provider=builtin", "--builtin-locale=C.UTF-8",
             "-A", "trust"])
    port = wolny_port()
    PLIK_PORTU.write_text(str(port), encoding="utf-8")
    pol.pisz(f"start klastra na 127.0.0.1:{port}")
    uruchom([narzedzie("pg_ctl"), "-D", str(DANE), "-l", str(DZIENNIK), "-w", "start",
             "-o", (f"-p {port} -c listen_addresses=127.0.0.1 -c unix_socket_directories= "
                    "-c maintenance_work_mem=256MB -c max_parallel_maintenance_workers=2")])
    uruchom([narzedzie("createdb"), "-h", "127.0.0.1", "-p", str(port),
             "-U", "lex_budowa", "lex"])
    return port


def krok(opis: str, polecenie: list[str], musi_zdac: bool = True) -> None:
    pol.pisz(f"--- {opis}")
    srodowisko = dict(pol._srodowisko(),
                      DANACO_LEX_DSN=dsn(int(PLIK_PORTU.read_text(encoding="utf-8"))),
                      DANACO_LEX_DZIENNIKI=str(ROBOCZY / "dzienniki"))
    wynik = subprocess.run(polecenie, env=srodowisko, cwd=str(INDEKSY), text=True,
                           check=False)
    if wynik.returncode != 0:
        if not musi_zdac:
            pol.pisz(f"    (krok informacyjny, kod {wynik.returncode} — atrapa ma tylko "
                     "cztery akty, więc rozbieżność z pełnym plikiem jest oczekiwana)")
            return
        zatrzymaj()
        raise SystemExit(f"sucha próba przerwana na kroku: {opis}")


def main() -> int:
    p = argparse.ArgumentParser(description="Sucha próba rozdz. 10 i 11.")
    p.add_argument("--zostaw", action="store_true", help="nie sprzątaj klastra po biegu")
    p.add_argument("--sprzataj", action="store_true", help="tylko zatrzymaj i usuń klaster")
    a = p.parse_args()

    if a.sprzataj:
        zatrzymaj(cicho=False)
        shutil.rmtree(ROBOCZY, ignore_errors=True)
        pol.pisz(f"usunięte: {ROBOCZY}")
        return 0

    port = postaw()
    try:
        psql = [narzedzie("psql"), dsn(port), "-X", "-q", "-v", "ON_ERROR_STOP=1",
                "--no-psqlrc", "-f"]
        krok("atrapa schematu", [*psql, str(INDEKSY / "testy" / "atrapa-schematu.sql")])
        krok("atrapa danych", [*psql, str(INDEKSY / "testy" / "atrapa-dane.sql")])
        krok("rozdz. 10 — gotowość", [sys.executable, "danacolex_nr.py", "--sprawdz-schemat"])
        krok("rozdz. 10 — nadanie numerów", [sys.executable, "danacolex_nr.py", "--nadaj"])
        krok("rozdz. 10 — powtórzone nadanie (ma nie zmienić niczego)",
             [sys.executable, "danacolex_nr.py", "--nadaj"])
        krok("kolumny zwrotne wyzerowane, rejestr nietknięty",
             [*psql, str(INDEKSY / "testy" / "atrapa-zeruj-numery.sql")])
        krok("rozdz. 10 — przejęcie numerów z rejestru (ta sama suma SHA-256)",
             [sys.executable, "danacolex_nr.py", "--nadaj"])
        krok("rozdz. 11 — gotowość", [sys.executable, "buduj_indeksy.py", "--sprawdz-schemat"])
        krok("rozdz. 11 — budowa indeksów", [sys.executable, "buduj_indeksy.py", "--buduj"])
        krok("normalizacja numeru: Python wobec bazy",
             [sys.executable, "sprawdz_zgodnosc_normalizacji.py"])
        krok("tor dosłowny: plik wobec bazy", [sys.executable, "porownaj_tor_doslowny.py"],
             musi_zdac=False)
        pol.pisz("SUCHA PRÓBA PRZESZŁA")
    finally:
        if a.zostaw:
            pol.pisz(f"klaster zostaje: {dsn(port)}")
        else:
            zatrzymaj(cicho=False)
            shutil.rmtree(ROBOCZY, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
