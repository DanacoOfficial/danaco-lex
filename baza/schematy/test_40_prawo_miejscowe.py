"""Sprawdzian pliku `40_prawo_miejscowe.sql`.

Dwie warstwy kontroli. Pierwsza czyta sam tekst pliku: czy nic nie kasuje danych,
czy wszystko powstaje w schemacie budowy i czy zachowana jest addytywność biegu.
Druga zakłada jednorazowy klaster PostgreSQL w katalogu tymczasowym i wykonuje
plik naprawdę — błąd składni albo brakująca zależność wychodzi tu, nie na produkcji.
Produkcyjnej bazy sprawdzian nie dotyka.
"""

import contextlib
import os
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest

PLIK = Path(__file__).resolve().parent / "40_prawo_miejscowe.sql"
TRESC = PLIK.read_text(encoding="utf-8")
BEZ_KOMENTARZY = "\n".join(w.split("--", 1)[0] for w in TRESC.splitlines())

SCHEMAT = "prawo_miejscowe_budowa"
POSTGRES = Path("/danaco/programy/postgresql-18")
BIBLIOTEKI = POSTGRES / "usr/lib/x86_64-linux-gnu"

NIEBEZPIECZNE = re.compile(
    r"\b(DROP\s+TABLE|DROP\s+SCHEMA|DROP\s+DATABASE|TRUNCATE|DELETE\s+FROM|"
    r"ALTER\s+TABLE|UPDATE\s+)\b", re.IGNORECASE)

TABELE = [
    "jednostka_terytorialna", "miejscowosc", "organ", "akt_miejscowy",
    "akt_miejscowosc", "tekst_aktu", "jednostka_redakcyjna", "podstawa_prawna",
    "powiazanie_aktu", "kolejka_reczna",
]


def test_plik_nic_nie_kasuje_i_nie_przepisuje():
    """Etap zakłada nowy schemat. Na zastanych tabelach nie wolno mu nic zmienić."""
    assert not NIEBEZPIECZNE.findall(BEZ_KOMENTARZY)


def test_wszystko_powstaje_w_schemacie_budowy():
    """Produkcyjny `prawo_miejscowe` powstaje przemianowaniem, nie tym plikiem."""
    assert f"CREATE SCHEMA IF NOT EXISTS {SCHEMAT}" in BEZ_KOMENTARZY
    assert re.search(r"CREATE\s+SCHEMA[^;]*\bprawo_miejscowe\b(?!_budowa)",
                     BEZ_KOMENTARZY) is None
    for nazwa in TABELE:
        assert f"{SCHEMAT}.{nazwa}" in BEZ_KOMENTARZY, f"brak tabeli {nazwa}"


def test_plik_jest_wznawialny():
    tworzenia = re.findall(r"CREATE\s+(?:UNIQUE\s+)?(TABLE|INDEX|SCHEMA)\s+(IF\s+NOT\s+EXISTS)?",
                           BEZ_KOMENTARZY, re.IGNORECASE)
    assert all(warunek for _, warunek in tworzenia), "tworzenie bez IF NOT EXISTS"


def test_kazda_tabela_niesie_bieg():
    """Kopii bazy nie ma — bieg musi dać się cofnąć jednym DELETE po kolumnie `bieg`."""
    bez_biegu = {"akt_miejscowosc"}  # tabela wiążąca, znika z aktem
    for nazwa in TABELE:
        if nazwa in bez_biegu:
            continue
        blok = re.search(rf"CREATE TABLE IF NOT EXISTS {SCHEMAT}\.{nazwa}\s*\((.+?)\n\);",
                         BEZ_KOMENTARZY, re.DOTALL)
        assert blok, f"nie znaleziono definicji {nazwa}"
        assert re.search(r"\bbieg\s+text\s+NOT NULL", blok.group(1)), f"{nazwa}: brak kolumny bieg"


def test_akt_ma_klucz_wojewodztwo_rok_pozycja():
    assert re.search(
        rf"CREATE UNIQUE INDEX IF NOT EXISTS \S+\s+ON {SCHEMAT}\.akt_miejscowy\s*"
        r"\(wojewodztwo, rok, pozycja", BEZ_KOMENTARZY)


def test_powiazanie_z_ustawa_wskazuje_akty_akt():
    """Podstawa prawna wiąże prawo miejscowe z aktem powszechnym, który już w bazie jest."""
    assert "REFERENCES akty.akt(id)" in BEZ_KOMENTARZY


def test_rozstrzygniecie_nadzorcze_ma_swoja_role():
    assert "stwierdza-niewaznosc" in BEZ_KOMENTARZY


def test_bez_znakow_niewidocznych():
    assert "\t" not in TRESC
    assert " " not in TRESC


def _wolny_port() -> int:
    with contextlib.closing(socket.socket()) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def klaster(tmp_path_factory):
    """Jednorazowy klaster PostgreSQL w katalogu tymczasowym."""
    initdb, pg_ctl, psql = (POSTGRES / "bin" / n for n in ("initdb", "pg_ctl", "psql"))
    if not all(p.exists() for p in (initdb, pg_ctl, psql)):
        pytest.skip("brak binariów PostgreSQL 18")
    katalog = tmp_path_factory.mktemp("pg")
    dane = katalog / "dane"
    srodowisko = {**os.environ, "LD_LIBRARY_PATH": str(BIBLIOTEKI)}
    port = _wolny_port()
    subprocess.run([str(initdb), "-D", str(dane), "-U", "probny", "--auth=trust"],
                   check=True, capture_output=True, env=srodowisko)
    subprocess.run([str(pg_ctl), "-D", str(dane), "-l", str(katalog / "log"), "-w", "start",
                    "-o", f"-p {port} -c listen_addresses=127.0.0.1 -c unix_socket_directories=''"],
                   check=True, capture_output=True, env=srodowisko)
    try:
        for _ in range(20):
            gotowy = subprocess.run(
                [str(POSTGRES / "bin/pg_isready"), "-h", "127.0.0.1", "-p", str(port)],
                capture_output=True, env=srodowisko, check=False)
            if gotowy.returncode == 0:
                break
            time.sleep(0.5)
        yield lambda *a: subprocess.run(
            [str(psql), "-h", "127.0.0.1", "-p", str(port), "-U", "probny", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-Atq", *a],
            capture_output=True, text=True, env=srodowisko, check=False)
    finally:
        subprocess.run([str(pg_ctl), "-D", str(dane), "-m", "immediate", "stop"],
                       capture_output=True, env=srodowisko, check=False)
        shutil.rmtree(katalog, ignore_errors=True)


@pytest.fixture(scope="module")
def zalozony(klaster):
    """Plik wykonany na pustym klastrze, z zależnościami odtworzonymi w minimalnym kształcie."""
    wynik = klaster("-c", "CREATE ROLE lex_budowa; CREATE SCHEMA akty; "
                          "CREATE TABLE akty.akt(id bigint PRIMARY KEY);")
    assert wynik.returncode == 0, wynik.stderr
    wynik = klaster("-f", str(PLIK))
    assert wynik.returncode == 0, wynik.stderr
    return klaster


def test_plik_wykonuje_sie_na_pustej_bazie(zalozony):
    wynik = zalozony("-c", "select table_name from information_schema.tables "
                           f"where table_schema='{SCHEMAT}' order by 1")
    assert sorted(wynik.stdout.split()) == sorted(TABELE)


def test_plik_jest_wznawialny_w_praktyce(zalozony):
    """Powtórne uruchomienie niczego nie psuje — etap bywa wznawiany po przerwaniu."""
    wynik = zalozony("-f", str(PLIK))
    assert wynik.returncode == 0, wynik.stderr


def test_klucz_adresu_publikacyjnego_jest_wymuszony(zalozony):
    wstaw = ("insert into {s}.akt_miejscowy (klucz, wojewodztwo, rok, pozycja, bieg) "
             "values ('malopolskie-2026-1932','małopolskie',2026,1932,'proba')")
    assert zalozony("-c", wstaw.format(s=SCHEMAT)).returncode == 0
    powtorka = zalozony("-c", wstaw.format(s=SCHEMAT))
    assert powtorka.returncode != 0
    assert "akt_miejscowy_adres_idx" in powtorka.stderr or "unique" in powtorka.stderr.lower()


def test_stan_prawny_ogranicza_sie_do_czterech_wartosci(zalozony):
    wynik = zalozony("-c", f"insert into {SCHEMAT}.akt_miejscowy "
                           "(klucz, wojewodztwo, rok, pozycja, stan_prawny, bieg) "
                           "values ('x-2026-1','małopolskie',2026,1,'byle co','proba')")
    assert wynik.returncode != 0
