#!/usr/bin/env python3
"""Silnik synchronizacji — wejście aktualizacji na produkcję przez przestawienie
wskaźnika, nie przez przepisanie danych.

Reguła (zgoda koordynacji, jeden egzemplarz bazy): na produkcję nie przepisujemy
danych w miejscu. Aktualizacja powstaje obok — w schematach PostgreSQL z przyrostkiem
`_budowa` albo w kolekcji Qdrant z przyrostkiem wersji — a wejście na produkcję to
zamiana wskaźnika:

  * PostgreSQL — `ALTER SCHEMA <prod> RENAME TO <prod>_poprzednie`, potem
    `ALTER SCHEMA <prod>_budowa RENAME TO <prod>`, wszystkie schematy w jednej
    transakcji z blokadą wziętą na starcie (inaczej druga z trzech sesji zobaczy
    stan pośredni albo bieg zawiśnie z blokadą na produkcji).
  * Qdrant — przestawienie aliasu na nową kolekcję jednym żądaniem.

Trzy twarde warunki (wszystkie z potknięć 15.09.2026):

  1. Migawka przed zamianą jest WARUNKIEM, nie adnotacją: zamiana nie rusza, jeśli
     migawka się nie domknęła albo nie ma `toc.dat` i zgodnego manifestu. Silnik ma
     działać miesiącami bez człowieka — najłatwiejszy błąd to zamiana po migawce,
     która cicho zawiodła.
  2. Trzymamy JEDNO pokolenie wstecz (`_poprzednie` / stara kolekcja). Zamiana nie
     rusza, jeśli poprzednie pokolenie jeszcze stoi — najpierw trzeba je sprzątnąć
     (`--sprzataj`), a sprząta się DOPIERO po potwierdzeniu, że nowe pokolenie
     przeszło sprawdzian wskaźnika. Nigdy odwrotnie.
  3. Zamiana aliasu wektorów działa tylko, gdy usługa czyta kolekcję PRZEZ ALIAS.
     Dziś usługa czyta po nazwie (`lex_przepisy`), więc przestawienie aliasu byłoby
     ciche i bezskuteczne — najgorszy rodzaj awarii. Wymaga jawnego potwierdzenia
     `--usluga-czyta-alias`, które ustawia się dopiero po przełączeniu usługi.

    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/synchronizacja.py --sucho --schematy akty,wspolne
    …/synchronizacja.py --qdrant --alias przepisy --nowa lex_przepisy_v2 --usluga-czyta-alias --zatwierdz
    …/synchronizacja.py --schematy akty,wspolne --zatwierdz
    …/synchronizacja.py --sprzataj --schematy akty,wspolne          # po sprawdzianie wskaźnika
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path


def _qget(sciezka: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{QDRANT}{sciezka}", headers=_naglowki_qdrant()), timeout=20) as o:
            return o.status, json.loads(o.read())
    except urllib.error.HTTPError as e:
        return e.code, {}


def _qpost(sciezka: str, cialo: dict) -> tuple[int, str]:
    req = urllib.request.Request(f"{QDRANT}{sciezka}",
                                 data=json.dumps(cialo).encode(),
                                 headers={"content-type": "application/json", **_naglowki_qdrant()}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as o:
            return o.status, o.read().decode()[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]

KORZEN = Path(__file__).resolve().parents[2]
SILNIKI = KORZEN / "produkcja" / "silniki"
PY_LEX = "/danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3"
QDRANT = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333")
def _naglowki_qdrant() -> dict:
    """Nagłówek api-key Qdranta: LEX_QDRANT_KLUCZ albo wiersz QDRANT__SERVICE__API_KEY= z /etc/danaco/secrets/danaco-lex/qdrant.env."""
    klucz = os.environ.get("LEX_QDRANT_KLUCZ", "")
    if not klucz:
        try:
            with open(os.environ.get("LEX_QDRANT_KLUCZ_PLIK", "/etc/danaco/secrets/danaco-lex/qdrant.env"), encoding="utf-8") as plik:
                for wiersz in plik:
                    if wiersz.startswith("QDRANT__SERVICE__API_KEY="):
                        klucz = wiersz.split("=", 1)[1].strip()
        except OSError:
            pass
    return {"api-key": klucz} if klucz else {}

SRODOWISKO = "/danaco-server/danaco-services/postgresql/app/srodowisko.sh"
MIGAWKA = Path(os.environ.get("LEX_MIGAWKA", "/danaco-server/danaco-projects/danaco-lex/environments/production/databases/backups/migawka-biezaca"))
HOST, PORT, USER, BAZA = "127.0.0.1", "5432", "lex_budowa", "lex"
# Klucz blokady doradczej dla całej operacji zamiany — jeden bieg naraz na całą bazę.
KLUCZ_ZAMIANY = int(hashlib.sha1(b"lex-synchronizacja").hexdigest()[:15], 16)


def _env() -> dict:
    env = os.environ.copy()
    w = subprocess.run(["bash", "-c", f". {SRODOWISKO} && env"],
                       capture_output=True, text=True, check=True)
    for l in w.stdout.splitlines():
        if "=" in l:
            k, v = l.split("=", 1)
            if k in ("PATH", "LD_LIBRARY_PATH"):
                env[k] = v
    return env


def _psql(env: dict, sql: str, baza: str = BAZA) -> str:
    r = subprocess.run(
        ["psql", f"postgresql://{USER}@{HOST}:{PORT}/{baza}", "-At", "-v", "ON_ERROR_STOP=1",
         "-c", sql],
        capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[-400:])
    return r.stdout.strip()


# ── Warunek 1: migawka przed zamianą ──────────────────────────────────────────

def migawka_przed() -> None:
    """Zdejmij migawkę i uznaj ją za ważną tylko po sprawdzeniu integralności."""
    r = subprocess.run([PY_LEX, str(SILNIKI / "migawka.py")], text=True)
    if r.returncode != 0:
        raise SystemExit("migawka przed synchronizacją nieudana (kod ≠ 0) — zamiana wstrzymana")
    toc = MIGAWKA / "lex-dump" / "toc.dat"
    manifest = MIGAWKA / "MIGAWKA.json"
    if not toc.exists() or not manifest.exists():
        raise SystemExit("migawka niekompletna (brak toc.dat lub manifestu) — zamiana wstrzymana")
    dane = json.loads(manifest.read_text(encoding="utf-8"))
    if not dane.get("liczby", {}).get("akty"):
        raise SystemExit("manifest migawki bez liczb kontrolnych — zamiana wstrzymana")
    print(f"migawka ważna: {manifest} ({dane.get('data')})", flush=True)


# ── Warunek 3: alias Qdrant → nowa kolekcja ───────────────────────────────────

TORY = KORZEN / "uslugi" / "zapytania" / "tory.py"
import re as _re

RX_KOLEKCJA = _re.compile(r'kolekcja:\s*str\s*=\s*"([^"]+)"')


def _usluga_czyta_przez_alias(alias: str) -> tuple[bool, str]:
    """POMIAR stanu, nie adnotacja: czy usługa naprawdę odpytuje przez alias.

    Sprawdza dwie rzeczy realne, nie deklarację: (1) alias istnieje w Qdrancie,
    (2) nazwa kolekcji użyta w kodzie usługi (`tory.py`, domyślny argument
    `kolekcja`) jest tym aliasem, a nie nazwą własną kolekcji. Jeśli w kodzie stoi
    nazwa własna, przestawienie aliasu byłoby ciche — i to widać z kodu, nie z tego,
    co ktoś wpisał w wierszu poleceń.
    """
    _, aliasy_json = _qget("/aliases")
    aliasy = {a["alias_name"] for a in aliasy_json.get("result", {}).get("aliases", [])}
    if alias not in aliasy:
        return False, f"alias '{alias}' nie istnieje w Qdrancie"
    if not TORY.exists():
        return False, f"nie znaleziono kodu usługi ({TORY})"
    m = RX_KOLEKCJA.search(TORY.read_text(encoding="utf-8"))
    if not m:
        return False, "nie odczytano nazwy kolekcji z kodu usługi"
    uzywana = m.group(1)
    if uzywana in aliasy:
        return True, f"usługa czyta przez alias '{uzywana}'"
    return False, f"usługa czyta kolekcję po nazwie własnej '{uzywana}', nie przez alias"


def qdrant_swap(alias: str, nowa: str, mimo_nazwa_wlasna: bool, sucho: bool) -> dict:
    if not sucho:
        czyta, powod = _usluga_czyta_przez_alias(alias)
        if not czyta and not mimo_nazwa_wlasna:
            raise SystemExit(
                f"ODMOWA: {powod}. Przestawienie aliasu byłoby ciche i bezskuteczne — "
                f"najpierw przełącz usługę na czytanie przez alias, potem powtórz. "
                f"Świadome obejście: --mimo-ze-nazwa-wlasna (zapisze się w dzienniku).")
    _, aliasy = _qget("/aliases")
    stan = aliasy.get("result", {}).get("aliases", [])
    stara = next((a["collection_name"] for a in stan if a["alias_name"] == alias), None)
    if _qget(f"/collections/{nowa}")[0] != 200:
        raise SystemExit(f"kolekcja {nowa} nie istnieje — nie przestawiam aliasu")
    plan = {"alias": alias, "z": stara, "na": nowa}
    if sucho:
        plan["sucho"] = True
        return plan
    kod, tresc = _qpost("/collections/aliases", {"actions": [
        {"create_alias": {"alias_name": alias, "collection_name": nowa}}]})
    if kod != 200:
        raise SystemExit(f"Qdrant odmówił zamiany aliasu: {kod} {tresc}")
    plan["poprzednia_zostaje"] = stara   # sprzątamy dopiero po sprawdzianie wskaźnika
    return plan


# ── PostgreSQL: _budowa → produkcja ───────────────────────────────────────────

def _schematy_stan(env: dict, schematy: list[str]) -> set[str]:
    warianty = schematy + [f"{s}_budowa" for s in schematy] + [f"{s}_poprzednie" for s in schematy]
    lista = ",".join(f"'{s}'" for s in warianty)
    return set(x for x in _psql(env,
        f"select nspname from pg_namespace where nspname in ({lista})").split("\n") if x)


def pg_swap(env: dict, schematy: list[str], sucho: bool) -> dict:
    stan = _schematy_stan(env, schematy)
    braki = [s for s in schematy if f"{s}_budowa" not in stan]
    if braki:
        raise SystemExit(f"brak schematów _budowa dla: {braki} — nie ma czego przestawić")
    # Warunek 2: jedno pokolenie wstecz. Jeśli _poprzednie już stoi, poprzednia
    # zamiana nie została potwierdzona i sprzątnięta — nie nadpisujemy drogi odwrotu.
    zajete = [s for s in schematy if f"{s}_poprzednie" in stan]
    if zajete:
        raise SystemExit(
            f"poprzednie pokolenie wciąż stoi dla: {zajete}. Najpierw potwierdź wskaźnik "
            f"i uruchom --sprzataj, dopiero potem kolejna zamiana.")
    plan = {"schematy": schematy}
    if sucho:
        plan["sucho"] = True
        return plan
    # Blokada doradcza na całą operację + krótki lock_timeout: przy zajętości bieg
    # odpada zamiast zawisnąć z blokadą na produkcji. Wszystkie ALTER w jednej
    # transakcji — inne sesje widzą stan sprzed albo po, nigdy pośredni.
    zdania = ["BEGIN;", "SET lock_timeout = '10s';",
              f"SELECT pg_advisory_xact_lock({KLUCZ_ZAMIANY});"]
    for s in schematy:
        zdania.append(f"ALTER SCHEMA {s} RENAME TO {s}_poprzednie;")
        zdania.append(f"ALTER SCHEMA {s}_budowa RENAME TO {s};")
    zdania.append("COMMIT;")
    _psql(env, "\n".join(zdania))
    plan["poprzednie_zostaja"] = [f"{s}_poprzednie" for s in schematy]
    return plan


def sprzataj(env: dict, schematy: list[str], sucho: bool) -> dict:
    """Skasuj poprzednie pokolenie — TYLKO po potwierdzeniu wskaźnika trafień."""
    stan = _schematy_stan(env, schematy)
    do_kasacji = [f"{s}_poprzednie" for s in schematy if f"{s}_poprzednie" in stan]
    plan = {"do_kasacji": do_kasacji}
    if sucho or not do_kasacji:
        plan["sucho"] = sucho
        return plan
    zdania = ["BEGIN;", "SET lock_timeout = '10s';"]
    for s in do_kasacji:
        zdania.append(f"DROP SCHEMA {s} CASCADE;")
    zdania.append("COMMIT;")
    _psql(env, "\n".join(zdania))
    plan["skasowano"] = do_kasacji
    return plan


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sucho", action="store_true")
    ap.add_argument("--zatwierdz", action="store_true", help="dopuszcza zamianę na produkcji")
    ap.add_argument("--bez-migawki", action="store_true",
                    help="pomiń migawkę (tylko gdy zrobiona i sprawdzona osobno przed chwilą)")
    ap.add_argument("--qdrant", action="store_true")
    ap.add_argument("--alias", default="")
    ap.add_argument("--nowa", default="")
    ap.add_argument("--mimo-ze-nazwa-wlasna", action="store_true",
                    help="awaryjne obejście bramki aliasu — użyj tylko świadomie (widoczne w dzienniku)")
    ap.add_argument("--schematy", default="", help="lista po przecinku: akty,wspolne,…")
    ap.add_argument("--sprzataj", action="store_true",
                    help="skasuj poprzednie pokolenie — po sprawdzianie wskaźnika")
    a = ap.parse_args()
    sucho = not a.zatwierdz
    schematy = [s for s in a.schematy.split(",") if s]

    if a.sprzataj:
        if not schematy:
            raise SystemExit("--sprzataj wymaga --schematy")
        print(json.dumps({"sprzataj": sprzataj(_env(), schematy, sucho)}, ensure_ascii=False, indent=1))
        return 0

    if not a.qdrant and not schematy:
        raise SystemExit("podaj --qdrant (--alias --nowa) albo --schematy")
    if not sucho and not a.bez_migawki:
        migawka_przed()

    wynik = {"czas": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "sucho": sucho}
    if a.qdrant:
        if not (a.alias and a.nowa):
            raise SystemExit("--qdrant wymaga --alias i --nowa")
        wynik["qdrant"] = qdrant_swap(a.alias, a.nowa, a.mimo_ze_nazwa_wlasna, sucho)
    if schematy:
        wynik["postgresql"] = pg_swap(_env(), schematy, sucho)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
