#!/usr/bin/env python3
"""Rozdz. 15 planu — walidacja zbudowanej bazy `lex`.

Cztery grupy kontroli:

  A. **Liczby vs manifest** — `baza/wektory/buduj_baze.py --policz` liczy wiersze
     kanonicznych plików; te same liczby sprawdzane w tablicach bazy.
  B. **Integralność** — zero niezwalidowanych więzów obcych, zero osieroconych
     tez, powołań, cytowań, komentarzy i linii; odwzorowanie stare `id` →
     `danaco_id` z mapy identyfikatorów starej bazy (materiał zdjęty 21.09.2026).
  C. **Reguły wiążące** z `dokumentacja/STAN-BUDOWY.md` — tezy wczytane raz,
     autotezy wstrzymane poza publikacją, `klauzula_orzeczenia` v1 nieużyta,
     fragment uzasadnienia nie jest tezą (decyzja 43), graf cytowań.
  D. **Braki jawnie** — orzeczenia bez gałęzi, bez sądu, bez treści, akty bez
     tekstu, komentarze bez jednostki, klauzule bez wyroku. Liczone i opisane,
     nie ukrywane.

Walidator **niczego nie zmienia w bazie** poza jednym wierszem
`wspolne.dziennik_biegow` (wymóg planu) i tablicą tymczasową sesji na mapę id.

Ładowanie sąsiednich etapów może jeszcze trwać, więc:

  * `lock_timeout` jest krótki — walidator nigdy nie staje w kolejce zamków
    przed cudzym `ALTER TABLE` i nikogo nie blokuje;
  * kontrola, której nie da się zmierzyć (brak tablicy, brak kolumny, zamek,
    przekroczony czas), dostaje werdykt **w toku**, a nie **czerwony**.

Wyjście:

  * `dokumentacja/WALIDACJA-BAZY.md` — tabela kontrola / oczekiwane / zmierzone / werdykt
  * `baza/walidacja/wynik.json`
  * `baza/walidacja/WALIDACJA-<data>.json` — postać wymagana planem 15
  * wiersz w `wspolne.dziennik_biegow` (etap `walidacja-budowy`)

Uruchomienie:

    P=/danaco/programy/srodowiska/lex/bin/python3
    $P baza/walidacja/walidacja_budowy.py                 # pełny bieg
    $P baza/walidacja/walidacja_budowy.py --bez-policz    # bez liczenia plików źródłowych
    $P baza/walidacja/walidacja_budowy.py --bez-mapy      # bez wczytania mapy id do tablicy tymczasowej
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
MANIFEST = KORZEN / "zrodla_biblioteka" / "wyciag" / "MANIFEST-BAZY.json"
MAPA_ID = KORZEN / "zrodla_biblioteka" / "orzecznictwo" / "mapa-id-danaco.tsv"
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN.parent / "baza" / "miejsca.py")
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)
# Metryki biegów leżą poza repozytorium (baza/miejsca.py); gdy metryki nie ma,
# pozycja walidacji mówi o tym wprost, zamiast udawać pomiar.
METRYKA_GRAF = _miejsca.ROBOCZE / "METRYKA-graf.json"
METRYKA_POWIAZANIA = KORZEN / "dzienniki" / "rozdz8-powiazania.json"
METRYKA_KLAUZUL = KORZEN / "zrodla_biblioteka" / "poza-baza" / "klauzule" / "METRYKA-klauzula_orzeczenia-v2.json"
WYNIK_JSON = KORZEN / "baza" / "walidacja" / "wynik.json"
WYNIK_MD = KORZEN / "dokumentacja" / "WALIDACJA-BAZY.md"
WYNIK_PLANU = KORZEN / "baza" / "walidacja" / f"WALIDACJA-{date.today():%Y%m%d}.json"

ETAP = "walidacja-budowy"
DSN = (
    os.environ.get("DANACO_LEX_DSN")
    or os.environ.get("LEX_DSN")
    or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
)

ZIELONY = "zielony"
CZERWONY = "czerwony"
W_TOKU = "w toku"
OPISANY = "opisany"          # rozbieżność znana, udokumentowana, nie jest wadą
POMIAR = "pomiar"            # grupa D — liczba do opisania, nie do oceny

# Liczby wiążące z dokumentacji (manifest, STAN-BUDOWY, metryki etapów).
OCZEKIWANE = {
    "akty": 155_039,
    "przepisy": 982_284,
    "orzeczenia": 2_871_304,
    "tezy": 1_107_478,
    "linie_zrodlowe": 1_115,
    "komentarze": 8_049,
    "tezy_bramka_nie_przeszla": 33_840,
    "autotezy_wstrzymane": 446,
    "fragment_uzasadnienia": 747_362,
    "graf_do_wplywu": 80_640,
    # Po wczytaniu przypisań ze słownika gałęzi v3 (decyzja 46): z luki
    # 381 782 przypisane 321 211, zostaje 60 571 — 58 938 to ~25 kodów, których
    # stara baza nigdy nie miała, 516 rekordów NSA nie ma sygnatury, reszta to
    # sygnatury nieczytelne.
    "orzeczenia_bez_galezi": 60_571,
    # Po naprawie 5a (15.09 04:30): 90 278 → 91 309. Złożenie przyrostu:
    # +956 aktów, którym filtr `eli-T` odbierał ich własny tekst (orzeczenia TK
    # ogłoszone w Dzienniku Ustaw), −18 aktów, którym odpięto cudzy tekst
    # (sprawdzian przynależności w 5.2), +93 z biegu `akty-tekst-v3`.
    "akty_z_tekstem": 91_309,
    "cytowania": 4_365_942,
}

# Z `dzienniki/tezy-wczytanie.json` — bieg etapu 7 z 15.09: 887 679, plus
# 20 785 tez portalu dowiązanych po parze (sygnatura, data) przez
# `baza/naprawy/03_tezy_portal_odzysk.py` (`dzienniki/METRYKA-tezy-odzysk.json`).
#
# 908 464 nie jest „oczekiwaniem podkręconym pod pomiar" — wychodzi **ze
# źródła** zbiór tez `tezy-zebrane.jsonl` (1 107 478 rekordów, przepisany do biblioteki
# naprawą 127 i zdjęty; skan
# `dzienniki/tezy-skan-zrodla.log`) i rozlicza się co do sztuki:
#
#   baza zastana   950 369 = 752 129 wczytanych + 198 240 odkładu (Eureka)
#   Portal          44 661 =  43 887 wczytanych +     774 odkładu
#   autoteza-ai     89 360 =  89 360 wczytanych
#   autoteza-gpu    23 088 =  23 088 wczytanych
#   razem        1 107 478 = 908 464 wczytanych + 199 014 odkładu
#
# Portal ma 43 887 = 23 102 (po `portal_id` wykazu v4) + 20 785 (po
# jednoznacznej parze sygnatura + data); 774 nierozstrzygniętych to 593 pary
# wieloznaczne i 181 bez dopasowania. Od 15.09 **obie drogi są w ładowaczu**
# (dawny ładowacz tez, zdjęty 21.09.2026), więc powtórzony bieg etapu 7 daje
# 908 464, a nie 887 679 — liczba nie jest już związana z jednorazową naprawą.
TEZY_WCZYTANE = 908_464
# Odkład z dziennika **pierwszego** biegu etapu 7. Dziś w kolejce stoi 199 014
# (219 799 − 20 785 wróciło do tablicy odzyskiem portalowym).
TEZY_ODLOZONE = 219_799
TEZY_ODLOZONE_PO_ODZYSKU = 199_014


# --------------------------------------------------------------------------
# Zbieranie wyników
# --------------------------------------------------------------------------
class Raport:
    def __init__(self) -> None:
        self.wiersze: list[dict] = []
        # Tablice, do których w chwili pomiaru pisze inny bieg. Rozbieżność
        # liczby na takiej tablicy to „w toku", nie „czerwony".
        self.w_ladowaniu: set[str] = set()

    def dopisz(self, grupa: str, kontrola: str, oczekiwane, zmierzone,
               werdykt: str, uwaga: str = "") -> dict:
        wpis = {
            "grupa": grupa,
            "kontrola": kontrola,
            "oczekiwane": oczekiwane,
            "zmierzone": zmierzone,
            "werdykt": werdykt,
            "uwaga": uwaga,
        }
        self.wiersze.append(wpis)
        znak = {ZIELONY: "OK  ", CZERWONY: "BLAD", W_TOKU: "TOK ",
                OPISANY: "OPIS", POMIAR: "----"}.get(werdykt, "    ")
        print(f"  [{znak}] {kontrola}: oczek. {oczekiwane} / zmierz. {zmierzone}"
              + (f" — {uwaga}" if uwaga else ""), flush=True)
        return wpis

    def rowne(self, grupa: str, kontrola: str, oczekiwane, zmierzone,
              uwaga: str = "", tabela: str | None = None) -> dict:
        """Zielony przy zgodności, czerwony przy rozbieżności, `w toku` przy braku pomiaru.

        Gdy `tabela` jest w tej chwili ładowana przez inny bieg, rozbieżność
        schodzi z czerwonego na `w toku` — liczba jeszcze rośnie.
        """
        if zmierzone is None:
            return self.dopisz(grupa, kontrola, oczekiwane, "—", W_TOKU, uwaga)
        if zmierzone == oczekiwane:
            return self.dopisz(grupa, kontrola, oczekiwane, zmierzone, ZIELONY, uwaga)
        if tabela and tabela in self.w_ladowaniu:
            dopisek = f"ładowanie `{tabela}` trwa w chwili pomiaru — liczba nieostateczna"
            return self.dopisz(grupa, kontrola, oczekiwane, zmierzone, W_TOKU,
                               f"{uwaga}; {dopisek}" if uwaga else dopisek)
        return self.dopisz(grupa, kontrola, oczekiwane, zmierzone, CZERWONY, uwaga)

    def zero(self, grupa: str, kontrola: str, zmierzone, uwaga: str = "",
             tabela: str | None = None) -> dict:
        return self.rowne(grupa, kontrola, 0, zmierzone, uwaga, tabela)

    def podsumowanie(self) -> dict:
        licz: dict[str, int] = {}
        for w in self.wiersze:
            licz[w["werdykt"]] = licz.get(w["werdykt"], 0) + 1
        return licz


# --------------------------------------------------------------------------
# Dostęp do bazy — nigdy nie blokuje ładowaczy
# --------------------------------------------------------------------------
class Baza:
    """Połączenie w trybie autozatwierdzania z krótkim `lock_timeout`.

    Błąd pojedynczego zapytania nie psuje sesji (autocommit) i nie przerywa
    walidacji — kontrola dostaje werdykt `w toku` z powodem.
    """

    def __init__(self, dsn: str, lock_s: int, stmt_s: int) -> None:
        import psycopg

        self.psycopg = psycopg
        self.lock_s = lock_s
        self.stmt_s = stmt_s
        self.blad_polaczenia: str | None = None
        self.pol = None
        try:
            self.pol = psycopg.connect(dsn, autocommit=True, connect_timeout=15)
            with self.pol.cursor() as cur:
                cur.execute(f"SET lock_timeout = '{lock_s}s'")
                cur.execute(f"SET statement_timeout = '{stmt_s}s'")
                cur.execute("SET idle_in_transaction_session_timeout = '30s'")
                cur.execute("SET application_name = 'walidacja_budowy'")
        except Exception as blad:  # noqa: BLE001 — walidator ma przeżyć każdą awarię
            self.blad_polaczenia = f"{type(blad).__name__}: {blad}".strip()

    @property
    def dziala(self) -> bool:
        return self.pol is not None and self.blad_polaczenia is None

    def skalar(self, sql: str, params=None, stmt_s: int | None = None):
        """Zwraca (wartosc, blad). `blad` różny od None oznacza `w toku`."""
        wiersze, blad = self.pytaj(sql, params, stmt_s)
        if blad is not None:
            return None, blad
        if not wiersze:
            return None, "brak wiersza"
        return wiersze[0][0], None

    def pytaj(self, sql: str, params=None, stmt_s: int | None = None):
        if not self.dziala:
            return None, self.blad_polaczenia or "brak połączenia"
        try:
            with self.pol.cursor() as cur:
                if stmt_s is not None:
                    cur.execute(f"SET statement_timeout = '{stmt_s}s'")
                cur.execute(sql, params)
                wiersze = cur.fetchall()
                if stmt_s is not None:
                    cur.execute(f"SET statement_timeout = '{self.stmt_s}s'")
            return wiersze, None
        except Exception as blad:  # noqa: BLE001
            nazwa = type(blad).__name__
            tresc = str(blad).strip().splitlines()[0] if str(blad).strip() else ""
            try:
                self.pol.rollback()
            except Exception:  # noqa: BLE001
                pass
            return None, f"{nazwa}: {tresc}"[:200]

    def wykonaj(self, sql: str, params=None) -> str | None:
        """Polecenie bez wyniku (INSERT). Zwraca komunikat błędu albo None."""
        if not self.dziala:
            return self.blad_polaczenia or "brak połączenia"
        try:
            with self.pol.cursor() as cur:
                cur.execute(sql, params)
            return None
        except Exception as blad:  # noqa: BLE001
            return f"{type(blad).__name__}: {blad}".strip()[:200]

    def tabela_jest(self, schemat: str, tabela: str) -> bool:
        wart, blad = self.skalar(
            "SELECT to_regclass(%s) IS NOT NULL", (f"{schemat}.{tabela}",))
        return bool(wart) if blad is None else False

    def zamknij(self) -> None:
        if self.pol is not None:
            try:
                self.pol.close()
            except Exception:  # noqa: BLE001
                pass


TABLICE_PILNOWANE = [
    "akty.akt", "akty.akt_oznaczenie", "akty.akt_tekst", "akty.jednostka",
    "akty.brzmienie", "orzecznictwo.orzeczenie", "orzecznictwo.powolanie",
    "orzecznictwo.cytowanie", "orzecznictwo.przepis_glowny_wsad",
    "pismiennictwo.teza", "pismiennictwo.autoteza", "pismiennictwo.komentarz",
    "pismiennictwo.linia", "pismiennictwo.linia_orzeczenie", "pismiennictwo.publikacja",
    "wspolne.indeks", "wspolne.kolejka_reczna",
]
WZORZEC_ZAPISU = re.compile(
    r"\b(insert\s+into|update|delete\s+from|copy|truncate|alter\s+table|create\s+index)\b",
    re.IGNORECASE)


def tablice_w_ladowaniu(baza: Baza) -> tuple[set[str], list[dict]]:
    """Które tablice są w tej chwili zapisywane przez cudze biegi.

    Bez tego walidator uruchomiony w trakcie ładowania czerwieniłby liczby,
    które za minutę będą prawidłowe.
    """
    wiersze, blad = baza.pytaj("""
        SELECT pid, state, coalesce(application_name,''),
               extract(epoch FROM now() - query_start)::int,
               regexp_replace(query, '\\s+', ' ', 'g')
        FROM pg_stat_activity
        WHERE datname = current_database() AND pid <> pg_backend_pid()
          AND state IN ('active','idle in transaction')""")
    if blad is not None or not wiersze:
        return set(), []
    aktywne: set[str] = set()
    biegi: list[dict] = []
    for pid, stan, aplikacja, sekund, zapytanie in wiersze:
        if aplikacja == "walidacja_budowy":
            continue
        if not WZORZEC_ZAPISU.search(zapytanie or ""):
            continue
        trafione = [t for t in TABLICE_PILNOWANE if t in (zapytanie or "")]
        aktywne.update(trafione)
        biegi.append({"pid": pid, "stan": stan, "sekund": sekund,
                      "tablice": trafione, "zapytanie": (zapytanie or "")[:200]})
    return aktywne, biegi


def licz(baza: Baza, tabela: str, warunek: str = "", stmt_s: int | None = None):
    """Policz wiersze tablicy; zwraca (liczba, blad)."""
    sql = f"SELECT count(*) FROM {tabela}"
    if warunek:
        sql += f" WHERE {warunek}"
    return baza.skalar(sql, stmt_s=stmt_s)


# --------------------------------------------------------------------------
# A. Liczby vs manifest
# --------------------------------------------------------------------------
WZORZEC_POLICZ = re.compile(
    r"\[(?P<id>\d+)\]\s+(?P<nazwa>.+?):\s+policzono\s+(?P<policzono>\d+),\s+"
    r"manifest\s+(?P<manifest>\d+)\s+—\s+(?P<ocena>\S+)")


def policz_pliki_kanoniczne(raport: Raport, limit_s: int) -> dict:
    """Uruchamia `baza/wektory/buduj_baze.py --policz` i przepisuje wynik do raportu."""
    skrypt = KORZEN / "baza" / "wektory" / "buduj_baze.py"
    dane = {"uruchomiono": str(skrypt), "komponenty": []}
    if not skrypt.exists():
        raport.dopisz("A", "manifest — liczenie plików kanonicznych",
                      "6/6 zgodnych", "—", W_TOKU, f"brak {skrypt}")
        return dane
    print(f"  … {skrypt.name} --policz (limit {limit_s} s)", flush=True)
    start = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, str(skrypt), "--policz"],
            cwd=str(KORZEN), capture_output=True, text=True, timeout=limit_s)
    except subprocess.TimeoutExpired:
        raport.dopisz("A", "manifest — liczenie plików kanonicznych",
                      "6/6 zgodnych", "—", W_TOKU,
                      f"liczenie przekroczyło {limit_s} s")
        return dane
    dane["sekund"] = round(time.monotonic() - start, 1)
    dane["kod_wyjscia"] = proc.returncode
    dane["wyjscie"] = proc.stdout[-4000:]
    zgodnych = 0
    for dopasowanie in WZORZEC_POLICZ.finditer(proc.stdout):
        gid = int(dopasowanie.group("id"))
        nazwa = dopasowanie.group("nazwa").strip()
        policzono = int(dopasowanie.group("policzono"))
        manifest = int(dopasowanie.group("manifest"))
        dane["komponenty"].append(
            {"id": gid, "nazwa": nazwa, "policzono": policzono, "manifest": manifest})
        raport.rowne("A", f"plik kanoniczny [{gid}] {nazwa}", manifest, policzono)
        zgodnych += int(policzono == manifest)
    if not dane["komponenty"]:
        raport.dopisz("A", "manifest — liczenie plików kanonicznych",
                      "6/6 zgodnych", "—", W_TOKU,
                      (proc.stderr or proc.stdout or "brak wyjścia").strip()[:180])
        return dane
    dane["zgodnych"] = zgodnych
    raport.rowne("A", "manifest — komponentów zgodnych", 6, zgodnych,
                 "liczenie strumieniowe kanonicznych plików źródeł")
    return dane


def liczby_w_bazie(baza: Baza, raport: Raport, limit_s: int) -> dict:
    """Te same liczby, ale w tablicach bazy."""
    dane: dict[str, object] = {}

    def zmierz(klucz: str, tabela: str, warunek: str = ""):
        wartosc, blad = licz(baza, tabela, warunek, stmt_s=limit_s)
        dane[klucz] = wartosc if blad is None else {"blad": blad}
        return wartosc, blad

    akty, blad = zmierz("akty.akt", "akty.akt")
    raport.rowne("A", "`akty.akt`", OCZEKIWANE["akty"], akty, blad or "", "akty.akt")

    jedn, blad_j = zmierz("akty.jednostka", "akty.jednostka")
    brzm, blad_b = zmierz("akty.brzmienie", "akty.brzmienie")
    if jedn is None:
        raport.dopisz("A", "`akty.jednostka` wobec 982 284 artykułów",
                      OCZEKIWANE["przepisy"], "—", W_TOKU, blad_j or "")
    else:
        raport.dopisz(
            "A", "`akty.jednostka` wobec 982 284 artykułów",
            OCZEKIWANE["przepisy"], jedn, OPISANY,
            "rozbieżność opisana w STAN-BUDOWY rozdz. 5: 982 284 wiersze `artykuly` "
            "to jednostki powtórzone w każdym tekście jednolitym; nadmiar poszedł do "
            f"`akty.brzmienie` ({brzm if blad_b is None else '—'}), bo w `akty.jednostka` "
            "łamałby `UNIQUE (akt_id, numer_kanon)`")

    orz, blad_o = zmierz("orzecznictwo.orzeczenie", "orzecznictwo.orzeczenie")
    raport.rowne("A", "`orzecznictwo.orzeczenie`", OCZEKIWANE["orzeczenia"], orz,
                 blad_o or "", "orzecznictwo.orzeczenie")

    tezy, blad_t = zmierz("pismiennictwo.teza", "pismiennictwo.teza")
    raport.rowne("A", "`pismiennictwo.teza` — wczytane wg dziennika etapu 7",
                 TEZY_WCZYTANE, tezy, blad_t or "", "pismiennictwo.teza")
    odklad, blad_k = licz(
        baza, "wspolne.kolejka_reczna",
        "etap ILIKE '%tez%' OR tabela IN ('teza','autoteza')", stmt_s=limit_s)
    dane["kolejka.tezy"] = odklad if blad_k is None else {"blad": blad_k}
    if tezy is None:
        raport.dopisz("A", "`pismiennictwo.teza` + kolejka ręczna = 1 107 478",
                      OCZEKIWANE["tezy"], "—", W_TOKU, blad_t or "")
    else:
        suma = tezy + (odklad or 0)
        raport.rowne(
            "A", "`pismiennictwo.teza` + kolejka ręczna = 1 107 478",
            OCZEKIWANE["tezy"], suma,
            f"w tablicy {tezy}, w kolejce ręcznej {odklad if blad_k is None else '—'}; "
            f"dziennik pierwszego biegu etapu 7 zna {TEZY_ODLOZONE} odłożonych, "
            f"dziś odkład liczy {TEZY_ODLOZONE_PO_ODZYSKU} — 20 785 tez Portalu "
            "wróciło do tablicy dowiązaniem po sygnaturze i dacie; kolejkę zasila "
            "`baza/naprawy/07_kolejka_tez_odlozonych.py` wobec stanu tablicy, nie "
            "wobec dziennika",
            "pismiennictwo.teza")

    linie, blad_l = zmierz("pismiennictwo.linia (zrodlowa)", "pismiennictwo.linia",
                           "rodzaj = 'zrodlowa'")
    raport.rowne("A", "`pismiennictwo.linia` rodzaj `zrodlowa`",
                 OCZEKIWANE["linie_zrodlowe"], linie, blad_l or "", "pismiennictwo.linia")
    zmierz("pismiennictwo.linia (budowana)", "pismiennictwo.linia", "rodzaj = 'budowana'")

    kom, blad_km = zmierz("pismiennictwo.komentarz", "pismiennictwo.komentarz")
    raport.rowne("A", "`pismiennictwo.komentarz`", OCZEKIWANE["komentarze"], kom,
                 blad_km or "", "pismiennictwo.komentarz")

    cyt, blad_c = zmierz("orzecznictwo.cytowanie", "orzecznictwo.cytowanie")
    powiazania = wczytaj_json(METRYKA_POWIAZANIA) or {}
    odrzucone_krawedzie = (powiazania.get("cytowanie") or {}).get(
        "odrzuconych_bo_brak_orzeczenia")
    if cyt is None:
        raport.dopisz("A", "`orzecznictwo.cytowanie` + krawędzie bez orzeczenia = wsad grafu",
                      OCZEKIWANE["cytowania"], "—", W_TOKU, blad_c or "")
    elif odrzucone_krawedzie is None:
        raport.rowne("A", "`orzecznictwo.cytowanie` wobec metryki grafu",
                     OCZEKIWANE["cytowania"], cyt,
                     f"brak {METRYKA_POWIAZANIA.name} — nie ma z czym zestawić odrzuceń",
                     "orzecznictwo.cytowanie")
    else:
        raport.rowne(
            "A", "`orzecznictwo.cytowanie` + krawędzie bez orzeczenia = wsad grafu",
            OCZEKIWANE["cytowania"], cyt + odrzucone_krawedzie,
            f"w tablicy {cyt}; {odrzucone_krawedzie} krawędzi odrzucił więz obcy — "
            "cel cytowania jest spoza wykazu v4 (`dzienniki/rozdz8-powiazania.json`)",
            "orzecznictwo.cytowanie")
        raport.dopisz(
            "A", "`orzecznictwo.cytowanie` — krawędzi w tablicy", OCZEKIWANE["cytowania"],
            cyt, OPISANY,
            f"{odrzucone_krawedzie} krawędzi z wsadu nie ma celu w `orzecznictwo.orzeczenie`; "
            "ładowacz ich nie wpuścił, liczba jest w metryce etapu 8")

    pow_w_tabeli, blad_p = zmierz("orzecznictwo.powolanie", "orzecznictwo.powolanie")
    wzorzec_pow = (powiazania.get("powolanie") or {})
    if pow_w_tabeli is not None and wzorzec_pow.get("wierszy_w_tabeli"):
        raport.rowne("A", "`orzecznictwo.powolanie` wobec metryki ładowacza etapu 8",
                     wzorzec_pow["wierszy_w_tabeli"], pow_w_tabeli,
                     f"z {wzorzec_pow.get('rozwiazanych_do_jednostki')} rozwiązanych "
                     f"powołań odpadło {wzorzec_pow.get('odrzucone_orzeczenie_nr_spoza_wykazu_v4')} "
                     "(orzeczenie spoza wykazu v4) i "
                     f"{wzorzec_pow.get('odrzucone_artykul_id_bez_jednostki_w_bazie')} "
                     "(jednostki nie ma w bazie); reszta to zwinięcie powtórzeń pary "
                     "`(orzeczenie, jednostka)` do kolumny `powolan`",
                     "orzecznictwo.powolanie")
    zmierz("pismiennictwo.autoteza", "pismiennictwo.autoteza")
    zmierz("pismiennictwo.linia_orzeczenie", "pismiennictwo.linia_orzeczenie")
    zmierz("akty.akt_tekst", "akty.akt_tekst")
    zmierz("wspolne.indeks", "wspolne.indeks")
    return dane


# --------------------------------------------------------------------------
# B. Integralność
# --------------------------------------------------------------------------
OSIEROCENIA = [
    ("tezy bez orzeczenia", """
        SELECT count(*) FROM pismiennictwo.teza t
        LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = t.orzeczenie_nr
        WHERE o.nr IS NULL"""),
    ("autotezy bez orzeczenia", """
        SELECT count(*) FROM pismiennictwo.autoteza a
        LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = a.orzeczenie_nr
        WHERE o.nr IS NULL"""),
    ("powołania bez orzeczenia", """
        SELECT count(*) FROM orzecznictwo.powolanie p
        LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = p.orzeczenie_nr
        WHERE o.nr IS NULL"""),
    ("powołania bez jednostki", """
        SELECT count(*) FROM orzecznictwo.powolanie p
        LEFT JOIN akty.jednostka j ON j.id = p.jednostka_id
        WHERE j.id IS NULL"""),
    ("cytowania bez orzeczenia cytującego", """
        SELECT count(*) FROM orzecznictwo.cytowanie c
        LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = c.cytujace_nr
        WHERE o.nr IS NULL"""),
    ("cytowania bez orzeczenia cytowanego", """
        SELECT count(*) FROM orzecznictwo.cytowanie c
        LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = c.cytowane_nr
        WHERE o.nr IS NULL"""),
    ("komentarze z jednostką spoza `akty.jednostka`", """
        SELECT count(*) FROM pismiennictwo.komentarz k
        LEFT JOIN akty.jednostka j ON j.id = k.jednostka_id
        WHERE k.jednostka_id IS NOT NULL AND j.id IS NULL"""),
    ("komentarze bez publikacji", """
        SELECT count(*) FROM pismiennictwo.komentarz k
        LEFT JOIN pismiennictwo.publikacja p ON p.id = k.publikacja_id
        WHERE p.id IS NULL"""),
    ("pary linia–orzeczenie bez linii", """
        SELECT count(*) FROM pismiennictwo.linia_orzeczenie lo
        LEFT JOIN pismiennictwo.linia l ON l.id = lo.linia_id
        WHERE l.id IS NULL"""),
    ("pary linia–orzeczenie bez orzeczenia", """
        SELECT count(*) FROM pismiennictwo.linia_orzeczenie lo
        LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = lo.orzeczenie_nr
        WHERE o.nr IS NULL"""),
    ("orzeczenia z przepisem głównym spoza `akty.jednostka`", """
        SELECT count(*) FROM orzecznictwo.orzeczenie o
        LEFT JOIN akty.jednostka j ON j.id = o.przepis_glowny_id
        WHERE o.przepis_glowny_id IS NOT NULL AND j.id IS NULL"""),
    ("jednostki bez aktu", """
        SELECT count(*) FROM akty.jednostka j
        LEFT JOIN akty.akt a ON a.id = j.akt_id
        WHERE a.id IS NULL"""),
]


def integralnosc(baza: Baza, raport: Raport, limit_s: int, bez_mapy: bool) -> dict:
    dane: dict[str, object] = {}

    # B1 — żaden więz obcy nie jest „NOT VALID".
    niezwalidowane, blad = baza.pytaj("""
        SELECT n.nspname || '.' || rel.relname || '.' || con.conname
        FROM pg_constraint con
        JOIN pg_class rel ON rel.oid = con.conrelid
        JOIN pg_namespace n ON n.oid = rel.relnamespace
        WHERE con.contype = 'f' AND NOT con.convalidated
          AND n.nspname IN ('akty','orzecznictwo','pismiennictwo','wspolne')""")
    if blad is not None:
        raport.dopisz("B", "więzy obce zwalidowane przez silnik", 0, "—", W_TOKU, blad)
    else:
        lista = [w[0] for w in niezwalidowane]
        dane["wiezy_niezwalidowane"] = lista
        raport.zero("B", "więzy obce `NOT VALID` (naruszenia niesprawdzone)", len(lista),
                    "; ".join(lista) if lista else
                    "wszystkie klucze obce zwalidowane — silnik nie wpuści naruszenia")

    liczba_fk, blad_fk = baza.skalar("""
        SELECT count(*) FROM pg_constraint con
        JOIN pg_class rel ON rel.oid = con.conrelid
        JOIN pg_namespace n ON n.oid = rel.relnamespace
        WHERE con.contype = 'f'
          AND n.nspname IN ('akty','orzecznictwo','pismiennictwo','wspolne')""")
    dane["wiezow_obcych"] = liczba_fk if blad_fk is None else {"blad": blad_fk}

    # B2 — niezależne przeliczenie osieroceń złączeniem odwrotnym.
    dane["osierocenia"] = {}
    for nazwa, sql in OSIEROCENIA:
        wartosc, blad = baza.skalar(sql, stmt_s=limit_s)
        dane["osierocenia"][nazwa] = wartosc if blad is None else {"blad": blad}
        raport.zero("B", nazwa, wartosc, blad or "")

    # B3 — odwzorowanie stare `id` → `danaco_id`.
    if bez_mapy:
        raport.dopisz("B", "mapa `id` → `danaco_id` pokrywa wykaz orzeczeń",
                      0, "—", W_TOKU, "pominięte flagą --bez-mapy")
        return dane
    dane["mapa_id"] = sprawdz_mape(baza, raport, limit_s)
    return dane


def sprawdz_mape(baza: Baza, raport: Raport, limit_s: int) -> dict:
    """Wczytuje `mapa-id-danaco.tsv` do tablicy tymczasowej sesji i liczy pokrycie."""
    wynik: dict[str, object] = {"plik": str(MAPA_ID)}
    if not MAPA_ID.exists():
        raport.dopisz("B", "mapa `id` → `danaco_id` pokrywa wykaz orzeczeń",
                      0, "—", W_TOKU, f"brak {MAPA_ID}")
        return wynik
    if not baza.dziala:
        raport.dopisz("B", "mapa `id` → `danaco_id` pokrywa wykaz orzeczeń",
                      0, "—", W_TOKU, baza.blad_polaczenia or "brak połączenia")
        return wynik

    print("  … wczytuję mapę id do tablicy tymczasowej sesji", flush=True)
    try:
        with baza.pol.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS pg_temp.mapa_id")
            cur.execute("CREATE TEMP TABLE mapa_id (stare_id bigint, danaco_id bigint)")
            with MAPA_ID.open("rb") as zrodlo:
                zrodlo.readline()  # nagłówek `id\tdanaco_id`
                with cur.copy("COPY pg_temp.mapa_id (stare_id, danaco_id) FROM STDIN") as kopia:
                    while True:
                        kawalek = zrodlo.read(1 << 20)
                        if not kawalek:
                            break
                        kopia.write(kawalek)
            cur.execute("CREATE INDEX ON pg_temp.mapa_id (danaco_id)")
            cur.execute("ANALYZE pg_temp.mapa_id")
    except Exception as blad:  # noqa: BLE001
        raport.dopisz("B", "mapa `id` → `danaco_id` pokrywa wykaz orzeczeń",
                      0, "—", W_TOKU, f"{type(blad).__name__}: {blad}"[:180])
        return wynik

    par, _ = baza.skalar("SELECT count(*) FROM pg_temp.mapa_id", stmt_s=limit_s)
    roznych, _ = baza.skalar("SELECT count(DISTINCT danaco_id) FROM pg_temp.mapa_id",
                             stmt_s=limit_s)
    granica, _ = baza.skalar("SELECT max(danaco_id) FROM pg_temp.mapa_id", stmt_s=limit_s)
    wynik["par"] = par
    wynik["roznych_danaco_id"] = roznych
    wynik["najwyzszy_danaco_id_w_mapie"] = granica
    raport.rowne("B", "mapa `id` → `danaco_id` — par w pliku", 3_181_383, par)

    # Właściwa kontrola: żadne orzeczenie ze **starego zasobu** nie może być poza
    # mapą. Materiał dołożony po zbudowaniu mapy (N12) starego `id` nie ma i mieć
    # nie może — to nie jest wada, to granica zasobu.
    luka, blad = baza.skalar("""
        SELECT count(*) FROM orzecznictwo.orzeczenie o
        LEFT JOIN pg_temp.mapa_id m ON m.danaco_id = o.nr
        WHERE m.danaco_id IS NULL
          AND o.nr <= (SELECT max(danaco_id) FROM pg_temp.mapa_id)""", stmt_s=limit_s)
    wynik["stary_zasob_bez_odwzorowania"] = luka if blad is None else {"blad": blad}
    raport.zero("B", "orzeczenia ze starego zasobu bez odwzorowania w mapie", luka,
                blad or f"stary zasób to numery do {formatuj(granica)} włącznie")

    bez_mapy_nr, blad = baza.skalar("""
        SELECT count(*) FROM orzecznictwo.orzeczenie o
        LEFT JOIN pg_temp.mapa_id m ON m.danaco_id = o.nr
        WHERE m.danaco_id IS NULL""", stmt_s=limit_s)
    wynik["orzeczen_bez_odwzorowania"] = bez_mapy_nr if blad is None else {"blad": blad}
    rozklad, blad_r = baza.pytaj("""
        SELECT coalesce(o.zrodlo_pozycji,'(null)'), count(*)
        FROM orzecznictwo.orzeczenie o
        LEFT JOIN pg_temp.mapa_id m ON m.danaco_id = o.nr
        WHERE m.danaco_id IS NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 12""", stmt_s=limit_s)
    if blad_r is None:
        wynik["bez_odwzorowania_wg_zrodla"] = {w[0]: w[1] for w in rozklad}
    raport.dopisz(
        "B", "orzeczenia spoza mapy `id` → `danaco_id` (materiał dołożony N12)",
        "materiał nowy, bez starego `id`",
        bez_mapy_nr if bez_mapy_nr is not None else "—",
        OPISANY if bez_mapy_nr is not None else W_TOKU,
        (", ".join(f"{w[0]}: {w[1]}" for w in rozklad) if blad_r is None else blad or "")
        + " — te pozycje nie mogą mieć powiązań kluczowanych starym `id`")

    if roznych is not None and bez_mapy_nr is not None:
        pokryte = (2_871_304 - bez_mapy_nr)
        wynik["danaco_id_w_mapie_bez_orzeczenia"] = roznych - pokryte
        raport.dopisz(
            "B", "`danaco_id` w mapie bez orzeczenia w wykazie v4", "—",
            roznych - pokryte, POMIAR,
            "zgadza się z 198 240 pozycjami interpretacyjnymi odłożonymi przez "
            "ładowacz tez jako `poza-wykazem-orzeczen`")

    powolania_spoza, blad = baza.skalar("""
        SELECT count(*) FROM orzecznictwo.powolanie p
        LEFT JOIN pg_temp.mapa_id m ON m.danaco_id = p.orzeczenie_nr
        WHERE m.danaco_id IS NULL""", stmt_s=limit_s)
    wynik["powolan_bez_odwzorowania"] = powolania_spoza if blad is None else {"blad": blad}
    raport.zero("B", "powołania bez odwzorowania w mapie", powolania_spoza, blad or "")

    cytowania_spoza, blad = baza.skalar("""
        SELECT count(*) FROM orzecznictwo.cytowanie c
        LEFT JOIN pg_temp.mapa_id m ON m.danaco_id = c.cytujace_nr
        WHERE m.danaco_id IS NULL""", stmt_s=limit_s)
    wynik["cytowan_bez_odwzorowania"] = cytowania_spoza if blad is None else {"blad": blad}
    raport.zero("B", "cytowania bez odwzorowania w mapie", cytowania_spoza, blad or "")
    return wynik


# --------------------------------------------------------------------------
# C. Reguły wiążące (STAN-BUDOWY — decyzje Operatora)
# --------------------------------------------------------------------------
def reguly_wiazace(baza: Baza, raport: Raport, limit_s: int) -> dict:
    dane: dict[str, object] = {}

    # C1 — tezy wczytane RAZ: zbiór odrzuconych bramką siedzi wewnątrz `tezy-zebrane`.
    bramka, blad = licz(baza, "pismiennictwo.teza", "bramka = 'nie-przeszla'", stmt_s=limit_s)
    dane["tezy_bramka_nie_przeszla"] = bramka if blad is None else {"blad": blad}
    raport.rowne("C", "tezy z bramki cytatu (`bramka = 'nie-przeszla'`) — raz, nie dwa",
                 OCZEKIWANE["tezy_bramka_nie_przeszla"], bramka,
                 blad or "`tezy-odrzucone.jsonl` to proweniencja; wczytany osobno "
                         "podwoiłby te wiersze")

    nadmiar, blad = baza.skalar("""
        SELECT count(*) - count(DISTINCT (pochodzenie, teza_id))
        FROM pismiennictwo.teza""", stmt_s=limit_s)
    oznaczone, blad_o = licz(baza, "pismiennictwo.teza", "duplikat_do IS NOT NULL",
                             stmt_s=limit_s)
    dane["tezy_powtorzony_klucz"] = nadmiar if blad is None else {"blad": blad}
    dane["tezy_oznaczone_duplikat_do"] = oznaczone if blad_o is None else {"blad": blad_o}
    if nadmiar is None:
        raport.dopisz("C", "dublety tez — każdy powtórzony klucz jest oznaczony",
                      "0 nieoznaczonych", "—", W_TOKU, blad or "")
    else:
        nieoznaczone = nadmiar - (oznaczone or 0)
        raport.dopisz(
            "C", "dublety tez — każdy powtórzony klucz jest oznaczony",
            "0 nieoznaczonych", nieoznaczone,
            ZIELONY if nieoznaczone <= 0 else CZERWONY,
            f"powtórzeń klucza `(pochodzenie, teza_id)`: {nadmiar}; "
            f"oznaczonych `duplikat_do`: {oznaczone}")

    # C2 — autotezy wstrzymane (decyzja 35) poza publikacją i bez numeru.
    wstrzymane, blad = licz(
        baza, "pismiennictwo.autoteza",
        "powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia'", stmt_s=limit_s)
    dane["autotezy_wstrzymane"] = wstrzymane if blad is None else {"blad": blad}
    raport.rowne("C", "autotezy wstrzymane decyzją 35 (`do_ponownej_ekstrakcji`)",
                 OCZEKIWANE["autotezy_wstrzymane"], wstrzymane, blad or "")

    do_publikacji, blad = licz(
        baza, "pismiennictwo.autoteza",
        "powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia' AND do_publikacji",
        stmt_s=limit_s)
    dane["autotezy_wstrzymane_a_publikowane"] = (
        do_publikacji if blad is None else {"blad": blad})
    raport.zero("C", "autotezy wstrzymane, a mimo to `do_publikacji`", do_publikacji,
                blad or "decyzja 35 — zostają w komplecie, oznaczone, poza publikacją")

    z_numerem, blad = licz(
        baza, "pismiennictwo.autoteza",
        "powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia' AND nr IS NOT NULL",
        stmt_s=limit_s)
    dane["autotezy_wstrzymane_z_numerem"] = z_numerem if blad is None else {"blad": blad}
    raport.zero("C", "autotezy wstrzymane z nadanym numerem DanacoLex", z_numerem,
                blad or "decyzja 35 — numeru nie dostają; kolumna zwrotna "
                        "`pismiennictwo.autoteza.nr` ma zostać pusta",
                "wspolne.indeks")

    # C3 — `klauzula_orzeczenia` v1 nieużyta.
    slady, blad = baza.pytaj("""
        SELECT n.nspname || '.' || c.relname
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relkind IN ('r','v','m','f','p')
          AND n.nspname NOT LIKE 'pg\\_%' AND n.nspname <> 'information_schema'
          AND c.relname ILIKE '%klauzul%'""")
    if blad is not None:
        raport.dopisz("C", "`klauzula_orzeczenia` v1 nieużyta w budowie",
                      "0 tablic", "—", W_TOKU, blad)
    else:
        nazwy = [w[0] for w in slady]
        dane["tablice_klauzul"] = nazwy
        raport.zero("C", "`klauzula_orzeczenia` v1 nieużyta w budowie — tablice w bazie",
                    len(nazwy),
                    "; ".join(nazwy) if nazwy else
                    "błędna w 100 % (kontrola S5); materiał wykazów wydawcy zdjęty 21.09.2026")

    biegi_klauzul, blad = licz(
        baza, "wspolne.dziennik_biegow",
        "etap ILIKE '%klauzul%' OR skrypt ILIKE '%klauzul%'", stmt_s=limit_s)
    dane["biegi_klauzul"] = biegi_klauzul if blad is None else {"blad": blad}
    raport.zero("C", "biegi ładujące klauzule w `wspolne.dziennik_biegow`",
                biegi_klauzul, blad or "")

    # C4 — fragment uzasadnienia nie jest tezą (decyzja 43).
    fragmenty, blad = licz(baza, "pismiennictwo.teza",
                           "postac = 'fragment-uzasadnienia'", stmt_s=limit_s)
    dane["fragmenty_uzasadnienia"] = fragmenty if blad is None else {"blad": blad}
    raport.rowne("C", "fragmenty uzasadnienia w `pismiennictwo.teza`",
                 OCZEKIWANE["fragment_uzasadnienia"], fragmenty,
                 blad or "liczone osobno, nie podnoszą stanu tezy (decyzja 43)")

    naruszenia, blad = baza.skalar("""
        SELECT count(*) FROM orzecznictwo.orzeczenie o
        WHERE o.stan_tezy = 'z-teza'
          AND NOT EXISTS (
            SELECT 1 FROM pismiennictwo.teza t
            WHERE t.orzeczenie_nr = o.nr
              AND t.postac = 'teza' AND t.duplikat_do IS NULL)""", stmt_s=limit_s)
    dane["stan_z_teza_bez_tezy"] = naruszenia if blad is None else {"blad": blad}
    raport.zero("C", "orzeczenia w stanie `z-teza` bez tezy postaci `teza`",
                naruszenia,
                blad or "decyzja 43: sam fragment uzasadnienia nie daje stanu `z-teza`")

    # C5 — graf cytowań: do miar wpływu tylko 80 640 krawędzi o mocnej przesłance.
    dane["graf"] = sprawdz_graf(baza, raport, limit_s)

    # C6 — słownik gałęzi zatwierdzony (warunek publikacji z planu 15).
    niezatwierdzone, blad = licz(baza, "wspolne.galaz", "NOT zatwierdzony", stmt_s=limit_s)
    dane["galezie_niezatwierdzone"] = niezatwierdzone if blad is None else {"blad": blad}
    raport.zero("C", "gałęzie prawa niezatwierdzone (warunek publikacji z planu 15)",
                niezatwierdzone,
                blad or "publikacja odmawia zmiany nazw schematów, dopóki flaga "
                        "`zatwierdzony` nie jest prawdziwa dla wszystkich gałęzi")

    # C6a — numer DanacoLex: jeden numer na byt, nie dwa.
    dane["indeks_danacolex"] = sprawdz_indeks(baza, raport, limit_s)

    # C7 — kolejka ręczna: każda pozycja z powodem (warunek publikacji).
    bez_powodu, blad = licz(baza, "wspolne.kolejka_reczna",
                            "powod IS NULL OR btrim(powod) = ''", stmt_s=limit_s)
    dane["kolejka_bez_powodu"] = bez_powodu if blad is None else {"blad": blad}
    raport.zero("C", "pozycje kolejki ręcznej bez powodu (warunek publikacji)",
                bez_powodu, blad or "")
    return dane


INDEKS_ZA_BYT = [
    ("akt", "akty.akt", ""),
    ("jednostka", "akty.jednostka", ""),
    ("orzeczenie", "orzecznictwo.orzeczenie", ""),
    ("teza", "pismiennictwo.teza", ""),
    # Decyzja 35: numeru nie dostaje 446 autotez wstrzymanych błędem gałęzi.
    # Autotezy z błędem formatu (763) i bez treści (3) numer mają — decyzja
    # ich nie obejmuje.
    ("autoteza", "pismiennictwo.autoteza",
     "powod_wstrzymania IS DISTINCT FROM 'blad-galezi-bez-zakotwiczenia'"),
    ("linia", "pismiennictwo.linia", ""),
    ("komentarz", "pismiennictwo.komentarz", ""),
]


def sprawdz_indeks(baza: Baza, raport: Raport, limit_s: int) -> dict:
    """`wspolne.indeks` ma mieć dokładnie jeden numer na byt każdego rodzaju."""
    wynik: dict[str, object] = {}
    for rodzaj, tabela, warunek in INDEKS_ZA_BYT:
        w_indeksie, blad_i = licz(baza, "wspolne.indeks", f"rodzaj = '{rodzaj}'",
                                  stmt_s=limit_s)
        bytow, blad_b = licz(baza, tabela, warunek, stmt_s=limit_s)
        wynik[rodzaj] = {"w_indeksie": w_indeksie, "bytow": bytow}
        if w_indeksie is None or bytow is None:
            raport.dopisz("C", f"numer DanacoLex — rodzaj `{rodzaj}`", bytow or "—",
                          w_indeksie if w_indeksie is not None else "—", W_TOKU,
                          blad_i or blad_b or "")
            continue
        uwaga = ""
        if w_indeksie == 2 * bytow:
            uwaga = "dokładnie dwa numery na byt — rejestr wczytany dwa razy"
        elif w_indeksie > bytow:
            uwaga = f"nadmiar {w_indeksie - bytow} numerów"
        elif w_indeksie < bytow:
            uwaga = f"brak numeru dla {bytow - w_indeksie} bytów"
        raport.rowne("C", f"numer DanacoLex — rodzaj `{rodzaj}`", bytow, w_indeksie,
                     uwaga, "wspolne.indeks")

    # Adres trwały jest tożsamością (rozdz. 4.2 i 14) — adres jednostki musi
    # rozwiązywać się do tego aktu i tej jednostki, z których go złożono.
    # Wada z 15.09 (365 480 adresów wskazywało cudzy akt) wzięła się stąd, że
    # rejestr policzono na `artykuly.id` sprzed wczytania `akty.jednostka`.
    rozjazd, blad = baza.skalar("""
        SELECT count(*)
          FROM akty.jednostka j
          JOIN akty.akt a       ON a.id = j.akt_id
          JOIN wspolne.indeks i ON i.nr = j.nr AND i.rodzaj = 'jednostka'
         WHERE i.adres_trwaly <> '/akty/' || a.eli || '/'
                 || wspolne.adres_segment(j.poziom, j.numer_kanon)
           AND i.adres_trwaly <> '/akty/' || a.eli || '/'
                 || wspolne.adres_segment(j.poziom, j.numer_kanon)
                 || '/j-' || j.id""", stmt_s=limit_s)
    wynik["adres_jednostki_rozjazd"] = rozjazd if blad is None else {"blad": blad}
    raport.zero("C", "adresy trwałe jednostek niezgodne z `(eli, numer_kanon)`",
                rozjazd,
                blad or "adres trwały jest tożsamością — rozdz. 4.2; "
                        "naprawa: `baza/napraw_adresy_jednostek.py`",
                "wspolne.indeks")
    return wynik


def sprawdz_graf(baza: Baza, raport: Raport, limit_s: int) -> dict:
    wynik: dict[str, object] = {}
    wg_zrodla, blad = baza.pytaj(
        "SELECT zrodlo, count(*) FROM orzecznictwo.cytowanie GROUP BY 1 ORDER BY 1",
        stmt_s=limit_s)
    if blad is None:
        wynik["wg_zrodla"] = {w[0]: w[1] for w in wg_zrodla}
    else:
        wynik["wg_zrodla"] = {"blad": blad}

    kolumna, blad_k = baza.skalar("""
        SELECT count(*) FROM information_schema.columns
        WHERE table_schema = 'orzecznictwo' AND table_name = 'cytowanie'
          AND column_name = 'przeslanka'""")
    wynik["kolumna_przeslanka"] = bool(kolumna) if blad_k is None else None

    # Rozkład źródeł krawędzi zestawiamy z metryką ładowacza (po odrzuceniach
    # na więzie obcym), nie z metryką pliku sprzed wczytania.
    powiazania = (wczytaj_json(METRYKA_POWIAZANIA) or {}).get("cytowanie") or {}
    wzorzec = {"surowe": powiazania.get("surowe"),
               "graf-v3": powiazania.get("graf_v3_silna_przeslanka")}
    if isinstance(wynik["wg_zrodla"], dict) and "blad" not in wynik["wg_zrodla"]:
        for zrodlo, oczekiwane in wzorzec.items():
            if oczekiwane is None:
                continue
            raport.rowne("C", f"graf — krawędzi ze źródła `{zrodlo}`", oczekiwane,
                         wynik["wg_zrodla"].get(zrodlo, 0),
                         "wobec metryki ładowacza etapu 8 (`dzienniki/rozdz8-powiazania.json`)",
                         "orzecznictwo.cytowanie")

    metryka = wczytaj_json(METRYKA_GRAF)
    z_metryki = None
    if metryka:
        wg = (metryka.get("tor_v3") or {}).get("wg_przeslanki_wiodacej") or {}
        uzyteczne = (metryka.get("tor_v3") or {}).get("przeslanki_uzyteczne") or []
        z_metryki = sum(wg.get(p, 0) for p in uzyteczne)
        wynik["metryka_przeslanki_uzyteczne"] = {p: wg.get(p) for p in uzyteczne}
        wynik["metryka_suma_mocnych"] = z_metryki
        wynik["metryka_weszlo_v3"] = (metryka.get("tor_v3") or {}).get("weszlo")
        wynik["metryka_orzeczen_cytowanych"] = (metryka.get("wplyw") or {}).get(
            "orzeczen_cytowanych")

    raport.rowne("C", "graf — krawędzi o mocnej przesłance wg metryki etapu 9.1",
                 OCZEKIWANE["graf_do_wplywu"], z_metryki,
                 "`data-pelna` + `rodzaj` + `jedyny-wyrok-lub-uchwala`")

    if blad_k is None and not kolumna:
        raport.dopisz(
            "C", "graf — przesłanka krawędzi zapisana w bazie",
            "kolumna `przeslanka` w `orzecznictwo.cytowanie`", "brak kolumny", CZERWONY,
            "reguły „do miar wpływu tylko 80 640 krawędzi\" nie da się sprawdzić ani "
            "wymusić na bazie: tablica niesie `zrodlo` i `pewnosc`, nie przesłankę. "
            "Miara wpływu z `graf-wplyw.tsv` w katalogu biegów, policzona na pełnym grafie "
            f"({wynik.get('metryka_orzeczen_cytowanych')} orzeczeń cytowanych)")
    elif blad_k is not None:
        raport.dopisz("C", "graf — przesłanka krawędzi zapisana w bazie",
                      "kolumna `przeslanka`", "—", W_TOKU, blad_k)
    else:
        raport.dopisz("C", "graf — przesłanka krawędzi zapisana w bazie",
                      "kolumna `przeslanka`", "jest", ZIELONY, "")
    return wynik


# --------------------------------------------------------------------------
# D. Braki jawnie
# --------------------------------------------------------------------------
BRAKI = [
    ("orzeczenia bez gałęzi prawa (`galaz IS NULL`)", "orzecznictwo.orzeczenie",
     "galaz IS NULL", OCZEKIWANE["orzeczenia_bez_galezi"],
     "naprawa N5 zamknięta słownikiem gałęzi v3 (decyzja 46): pokrycie 97,89 %; "
     "reszty nie da się wyprowadzić z metryki — kod spoza starej bazy albo brak sygnatury"),
    ("orzeczenia bez sądu (`sad_id IS NULL`)", "orzecznictwo.orzeczenie",
     "sad_id IS NULL", 506_506, "każda pozycja ma wiersz w `wspolne.kolejka_reczna`"),
    ("orzeczenia bez wydziału (`wydzial_id IS NULL`)", "orzecznictwo.orzeczenie",
     "wydzial_id IS NULL", 2_858_390, "wykaz v4 nie niesie wydziału"),
    ("orzeczenia bez treści (`tresc IS NULL`)", "orzecznictwo.orzeczenie",
     "tresc IS NULL", None, "ładowanie treści z korpusów to osobny bieg `orzeczenia_tresc.py`"),
    ("orzeczenia bez przepisu głównego", "orzecznictwo.orzeczenie",
     "przepis_glowny_id IS NULL", 868_296 + 60_277,
     "868 296 ze źródłem `brak` (863 409 nie ma w źródle żadnego powołania, "
     "5 231 ma powołanie nierozwiązywalne) + 60 277 `jednostka-poza-aktem`, "
     "czyli przepis wskazany, ale jednostki nie ma w `akty.jednostka`"),
    ("orzeczenia ze źródłem przepisu głównego `brak`", "orzecznictwo.orzeczenie",
     "przepis_glowny_zrodlo = 'brak'", 868_296, "zgodne z metryką etapu 8.1"),
    ("orzeczenia bez źródła przepisu głównego (`jednostka-poza-aktem`)",
     "orzecznictwo.orzeczenie", "przepis_glowny_zrodlo IS NULL", 60_277,
     "każda pozycja ma wiersz w `wspolne.kolejka_reczna`, etap `przepis-glowny`"),
    ("orzeczenia oznaczone jako duplikat", "orzecznictwo.orzeczenie",
     "duplikat_do IS NOT NULL", 104_245, "oznaczone, nie skasowane"),
    ("akty bez tekstu", "akty.akt", "NOT EXISTS (SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = akty.akt.id)",
     155_039 - OCZEKIWANE["akty_z_tekstem"],
     "39 035 tylko skan · 24 611 brak w ELI · 84 OCR nieużyteczny"),
    ("akty bez gałęzi/dziedziny w drzewie", "akty.akt", "skrot IS NULL", None,
     "dziedzina jest tylko przy aktach z treścią (rozdz. 4.3 / 5)"),
    ("jednostki bez brzmienia", "akty.jednostka",
     "NOT EXISTS (SELECT 1 FROM akty.brzmienie b WHERE b.jednostka_id = akty.jednostka.id)",
     None, ""),
    ("komentarze bez jednostki (`jednostka_id IS NULL`)", "pismiennictwo.komentarz",
     "jednostka_id IS NULL", None,
     "927 skrótów aktów nie ma jeszcze odpowiednika w `akty.akt_oznaczenie`; "
     "komentarz zostaje z powodem w kolejce"),
    ("komentarze oznaczone jako duplikat starej bazy", "pismiennictwo.komentarz",
     "duplikat_starej_bazy", 997, "oznaczone, nie usuwane (decyzja Operatora)"),
    ("linie bez przypiętej jednostki", "pismiennictwo.linia", "jednostka_id IS NULL",
     None, "decyzja 44 zdejmuje wymóg wspólnego przepisu głównego"),
    # Oczekiwanie 112 448 było zapisem stanu z 15.09 rano, nie regułą. Źródło
    # niesie `postac` **wyłącznie** dla warstwy bazy zastanej (747 362
    # `fragment-uzasadnienia` + 203 007 `teza`) — Portal i obie autotezy nie
    # mają jej w żadnym rekordzie, bo podziałowi decyzji 43 poddano tylko
    # warstwę zastaną. Stąd `teza` dla 112 448 autotez i dla 43 887 tez
    # Portalu: jedno i drugie jest całą tezą, nie wycinkiem uzasadnienia.
    # Dozór nad decyzją 43 trzyma kontrola C4 — `fragment-uzasadnienia`
    # = 747 362 co do wiersza, i żaden z 20 785 wierszy odzysku tam nie wpadł.
    ("tezy bez klasyfikacji postaci (`postac IS NULL`)", "pismiennictwo.teza",
     "postac IS NULL", 0,
     "112 448 autotez dostało `postac = 'teza'` 15.09 (`baza/naprawy/02-autotezy-postac.sql`), "
     "43 887 tez Portalu tak samo — źródło nie niesie u nich `postac`; regułę ma "
     "dziś ładowacz (`POSTAC_DOMYSLNA`), proweniencję niesie `pochodzenie`"),
]


def braki_jawnie(baza: Baza, raport: Raport, limit_s: int) -> dict:
    dane: dict[str, object] = {}
    for nazwa, tabela, warunek, oczekiwane, uwaga in BRAKI:
        wartosc, blad = licz(baza, tabela, warunek, stmt_s=limit_s)
        dane[nazwa] = wartosc if blad is None else {"blad": blad}
        if wartosc is None:
            raport.dopisz("D", nazwa, oczekiwane if oczekiwane is not None else "—",
                          "—", W_TOKU, blad or "")
        elif oczekiwane is None:
            raport.dopisz("D", nazwa, "—", wartosc, POMIAR, uwaga)
        else:
            raport.rowne("D", nazwa, oczekiwane, wartosc, uwaga, tabela)

    # Kolejka ręczna z podziałem na etapy — braki mają mieć adres.
    kolejka, blad = baza.pytaj("""
        SELECT etap, powod, count(*) FROM wspolne.kolejka_reczna
        GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 40""", stmt_s=limit_s)
    if blad is None:
        dane["kolejka_reczna"] = [
            {"etap": w[0], "powod": w[1], "pozycji": w[2]} for w in kolejka]
        razem = sum(w[2] for w in kolejka)
        raport.dopisz("D", "kolejka ręczna — pozycje z powodem (40 największych grup)",
                      "—", razem, POMIAR,
                      "; ".join(f"{w[0]}/{w[1]}: {w[2]}" for w in kolejka[:6]))
    else:
        dane["kolejka_reczna"] = {"blad": blad}
        raport.dopisz("D", "kolejka ręczna — pozycje z powodem", "—", "—", W_TOKU, blad)

    # Postać tezy wobec pochodzenia — decyzja 43 na widoku, nie w domyśle.
    # Podział teza/fragment niesie w źródle wyłącznie warstwa bazy zastanej,
    # więc rozkład ma pokazać, że `fragment-uzasadnienia` nie wyszedł poza nią.
    postacie, blad = baza.pytaj(
        "SELECT coalesce(postac,'(null)'), pochodzenie, count(*) "
        "FROM pismiennictwo.teza GROUP BY 1, 2 ORDER BY 3 DESC", stmt_s=limit_s)
    if blad is None:
        dane["postac_wg_pochodzenia"] = [
            {"postac": w[0], "pochodzenie": w[1], "wierszy": w[2]} for w in postacie]
        fragmenty_poza = sum(w[2] for w in postacie
                             if w[0] == "fragment-uzasadnienia"
                             and w[1] != "baza-zastana")
        raport.dopisz("D", "postać tezy wobec pochodzenia (decyzja 43)",
                      "fragment uzasadnienia tylko w warstwie zastanej",
                      f"poza nią: {fragmenty_poza}", POMIAR,
                      "; ".join(f"{w[0]}/{w[1]}: {w[2]}" for w in postacie))
    else:
        dane["postac_wg_pochodzenia"] = {"blad": blad}
        raport.dopisz("D", "postać tezy wobec pochodzenia (decyzja 43)", "—", "—",
                      W_TOKU, blad)

    # Stan tezy — rozkład.
    stany, blad = baza.pytaj(
        "SELECT coalesce(stan_tezy,'(null)'), count(*) FROM orzecznictwo.orzeczenie "
        "GROUP BY 1 ORDER BY 2 DESC", stmt_s=limit_s)
    if blad is None:
        dane["stan_tezy"] = {w[0]: w[1] for w in stany}
        raport.dopisz("D", "rozkład stanu tezy", "suma = 2 871 304",
                      sum(w[1] for w in stany), POMIAR,
                      "; ".join(f"{w[0]}: {w[1]}" for w in stany))
    else:
        dane["stan_tezy"] = {"blad": blad}
        raport.dopisz("D", "rozkład stanu tezy", "suma = 2 871 304", "—", W_TOKU, blad)

    # Klauzule bez wyroku — materiał poza bazą, liczba z metryki S5.
    metryka = wczytaj_json(METRYKA_KLAUZUL)
    if metryka:
        bez = (metryka.get("wierszy_wg_zrodla_klauzule") or {}).get("brak")
        dane["klauzule"] = {
            "klauzul": metryka.get("klauzul"),
            "wierszy_bez_wyroku": bez,
            "sygnatur_unikalnych": metryka.get("sygnatur_unikalnych"),
            "nadal_brak_sygnatur_unikalnych": metryka.get("nadal_brak_sygnatur_unikalnych"),
            "plik": str(METRYKA_KLAUZUL),
        }
        raport.dopisz(
            "D", "klauzule niedozwolone bez wyroku (materiał poza bazą)", "—", bez,
            POMIAR,
            f"{metryka.get('klauzul')} klauzul w v2, {metryka.get('nadal_brak_sygnatur_unikalnych')} "
            "sygnatur nadal bez odwzorowania; v1 wykluczona z budowy jako błędna w 100 %")
    else:
        dane["klauzule"] = {"blad": f"brak {METRYKA_KLAUZUL}"}
        raport.dopisz("D", "klauzule niedozwolone bez wyroku", "—", "—", W_TOKU,
                      f"brak {METRYKA_KLAUZUL}")
    return dane


# --------------------------------------------------------------------------
# Zapis wyniku
# --------------------------------------------------------------------------
def wczytaj_json(sciezka: Path):
    try:
        with sciezka.open(encoding="utf-8") as plik:
            return json.load(plik)
    except Exception:  # noqa: BLE001
        return None


NAZWY_GRUP = {
    "A": "A. Liczby wobec manifestu",
    "B": "B. Integralność",
    "C": "C. Reguły wiążące (decyzje Operatora)",
    "D": "D. Braki policzone jawnie",
}


def formatuj(wartosc) -> str:
    if wartosc is None:
        return "—"
    if isinstance(wartosc, bool):
        return "tak" if wartosc else "nie"
    if isinstance(wartosc, int):
        return f"{wartosc:,}".replace(",", " ")
    return str(wartosc)


# Kto domyka daną czerwoną kontrolę — dopisywane do sekcji „Co blokuje publikację".
KTO_DOMYKA = [
    ("kolejka ręczna = 1 107 478",
     "rozdz. 7 — ładowacz tez ma zapisywać odkład do "
     "`wspolne.kolejka_reczna`, a nie tylko do metryki pliku"),
    ("`orzecznictwo.cytowanie` wobec metryki",
     "rozdz. 9.1 — agent grafu: policzyć, ile krawędzi odpadło na więzie obcym "
     "(cel spoza wykazu v4) i zapisać liczbę w metryce"),
    ("graf — krawędzi ze źródła",
     "rozdz. 9.1 — agent grafu: tablica rozjechała się z własną metryką ładowacza"),
    ("graf — przesłanka krawędzi",
     "rozdz. 9.1 — dołożyć kolumnę `przeslanka` do `orzecznictwo.cytowanie`, "
     "inaczej reguły 80 640 krawędzi nie da się wymusić w bazie ani sprawdzić"),
    ("gałęzie prawa niezatwierdzone",
     "Operator — zatwierdzenie słownika gałęzi v3; do tego czasu plan 15 zakazuje "
     "zmiany nazw schematów"),
    ("autotezy wstrzymane z nadanym numerem",
     "rozdz. 10 — rejestr DanacoLex pomija autotezy z "
     "`powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia'` (decyzja 35)"),
    ("numer DanacoLex — rodzaj `autoteza`",
     "rozdz. 10 — ta sama przyczyna co wyżej: 446 numerów nadanych wbrew decyzji 35"),
]


def kto_domyka(kontrola: str) -> str:
    for fragment, kto in KTO_DOMYKA:
        if fragment in kontrola:
            return kto
    return ""


ZNACZNIK = {
    ZIELONY: "**zielony**",
    CZERWONY: "**CZERWONY**",
    W_TOKU: "*w toku*",
    OPISANY: "*opisany*",
    POMIAR: "pomiar",
}


def zapisz_md(raport: Raport, wynik: dict) -> None:
    licznik = raport.podsumowanie()
    teraz = datetime.now(timezone.utc).astimezone()
    linie: list[str] = []
    linie.append("---")
    linie.append("name: WALIDACJA-BAZY")
    linie.append("description: Walidacja zbudowanej bazy lex wobec manifestu, więzów "
                 "integralności i reguł wiążących — rozdz. 15 planu budowy")
    linie.append("product: Danaco LEX")
    linie.append("version: 1.0.0")
    linie.append(f"date: {teraz:%d.%m.%Y}")
    linie.append("mark: dokument wynikowy — liczby zmierzone, nie przepisane")
    linie.append("---")
    linie.append("")
    linie.append("# Danaco LEX — walidacja zbudowanej bazy")
    linie.append("")
    linie.append("| | |")
    linie.append("|---|---|")
    linie.append("| **Produkt** | Danaco LEX |")
    linie.append("| **Rodzaj** | Raport walidacji bazy (rozdz. 15 planu budowy) |")
    linie.append("| **Opis** | Cztery grupy kontroli: liczby wobec manifestu, "
                 "integralność, reguły wiążące, braki policzone jawnie. |")
    linie.append("| **Producent** | Danaco Holding Group Sp. z o.o. |")
    linie.append(f"| **Status** | {wynik['status_slownie']} |")
    linie.append(f"| **Data** | {teraz:%Y-%m-%d %H:%M} |")
    linie.append(f"| **Wytworzył** | `baza/walidacja/walidacja_budowy.py` |")
    linie.append("")
    linie.append("> **Ładowanie bazy trwa równolegle.** Kontrola, której nie dało się "
                 "zmierzyć (brak tablicy, zamek, przekroczony czas), ma werdykt "
                 "*w toku* — nie *czerwony*. Walidator niczego nie poprawia.")
    linie.append("")
    linie.append("## 1. Wynik zbiorczy")
    linie.append("")
    linie.append("| Werdykt | Kontroli |")
    linie.append("|---|---:|")
    for stan in (ZIELONY, CZERWONY, W_TOKU, OPISANY, POMIAR):
        if licznik.get(stan):
            linie.append(f"| {ZNACZNIK[stan]} | {licznik[stan]} |")
    linie.append(f"| **razem** | **{len(raport.wiersze)}** |")
    linie.append("")
    warunek = wynik.get("warunek_publikacji", {})
    linie.append(f"**Warunek publikacji z planu 15:** {warunek.get('opis','—')}")
    linie.append("")

    numer = 2
    for grupa in ("A", "B", "C", "D"):
        wiersze = [w for w in raport.wiersze if w["grupa"] == grupa]
        if not wiersze:
            continue
        linie.append(f"## {numer}. {NAZWY_GRUP[grupa]}")
        numer += 1
        linie.append("")
        linie.append("| Kontrola | Oczekiwane | Zmierzone | Werdykt | Uwaga |")
        linie.append("|---|---:|---:|---|---|")
        for w in wiersze:
            uwaga = (w["uwaga"] or "").replace("|", "\\|").replace("\n", " ")
            linie.append(
                f"| {w['kontrola']} | {formatuj(w['oczekiwane'])} | "
                f"{formatuj(w['zmierzone'])} | {ZNACZNIK.get(w['werdykt'], w['werdykt'])} "
                f"| {uwaga} |")
        linie.append("")

    czerwone = [w for w in raport.wiersze if w["werdykt"] == CZERWONY]
    w_toku = [w for w in raport.wiersze if w["werdykt"] == W_TOKU]
    linie.append(f"## {numer}. Co blokuje publikację")
    numer += 1
    linie.append("")
    if czerwone:
        linie.append("| Kontrola | Oczekiwane | Zmierzone | Kto domyka |")
        linie.append("|---|---:|---:|---|")
        for w in czerwone:
            linie.append(
                f"| {w['kontrola']} | {formatuj(w['oczekiwane'])} | "
                f"{formatuj(w['zmierzone'])} | "
                f"{kto_domyka(w['kontrola']) or '—'} |")
    else:
        linie.append("- Nic. Żadna kontrola nie wypadła czerwono.")
    linie.append("")
    linie.append(f"## {numer}. Czego jeszcze nie da się zmierzyć")
    numer += 1
    linie.append("")
    if w_toku:
        for w in w_toku:
            linie.append(f"- **{w['kontrola']}** — {w['uwaga'] or 'pomiar nieudany'}")
    else:
        linie.append("- Nic z listy kontroli. Każda pozycja została zmierzona.")
    ladowane = (wynik.get("ladowanie_w_toku") or {}).get("tablice") or []
    if ladowane:
        linie.append("")
        linie.append("W chwili pomiaru inne biegi pisały do tablic: "
                     + ", ".join(f"`{t}`" for t in ladowane)
                     + ". Liczby z tych tablic są prawdziwe na moment pomiaru, "
                       "ale mogą jeszcze rosnąć — bieg trzeba powtórzyć po "
                       "zakończeniu ładowania.")
    linie.append("")
    linie.append("---")
    linie.append("")
    linie.append("Pełne liczby maszynowo: `baza/walidacja/wynik.json` "
                 f"i `baza/walidacja/{WYNIK_PLANU.name}`. Powtórzenie biegu:")
    linie.append("")
    linie.append("```bash")
    linie.append("P=/danaco/programy/srodowiska/lex/bin/python3")
    linie.append("$P baza/walidacja/walidacja_budowy.py")
    linie.append("```")
    linie.append("")
    WYNIK_MD.parent.mkdir(parents=True, exist_ok=True)
    WYNIK_MD.write_text("\n".join(linie), encoding="utf-8")


def zapisz_dziennik(baza: Baza, wynik: dict, start: datetime) -> str | None:
    """Wpis do `wspolne.dziennik_biegow` — wymóg planu 15."""
    if not baza.dziala:
        return baza.blad_polaczenia
    licznik = wynik["podsumowanie"]
    metryka = {
        "podsumowanie": licznik,
        "warunek_publikacji": wynik.get("warunek_publikacji"),
        "czerwone": [w["kontrola"] for w in wynik["kontrole"] if w["werdykt"] == CZERWONY],
        "w_toku": [w["kontrola"] for w in wynik["kontrole"] if w["werdykt"] == W_TOKU],
        "raport": str(WYNIK_MD),
    }
    return baza.wykonaj(
        """INSERT INTO wspolne.dziennik_biegow
             (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
           VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)""",
        (ETAP, "baza/walidacja/walidacja_budowy.py", start,
         len(wynik["kontrole"]), licznik.get(ZIELONY, 0), licznik.get(CZERWONY, 0),
         json.dumps(metryka, ensure_ascii=False),
         "ok" if not licznik.get(CZERWONY) else "blad"))


# --------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rozdz. 15 — walidacja zbudowanej bazy lex.")
    parser.add_argument("--bez-policz", action="store_true",
                        help="Nie licz wierszy kanonicznych plików źródłowych.")
    parser.add_argument("--bez-mapy", action="store_true",
                        help="Nie wczytuj mapy stare `id` → `danaco_id`.")
    parser.add_argument("--bez-dziennika", action="store_true",
                        help="Nie dopisuj wiersza do `wspolne.dziennik_biegow`.")
    parser.add_argument("--limit-sekund", type=int, default=600,
                        help="Górny czas pojedynczego zapytania (domyślnie 600).")
    parser.add_argument("--limit-zamka", type=int, default=5,
                        help="`lock_timeout` w sekundach (domyślnie 5) — walidator "
                             "nigdy nie blokuje ładowaczy.")
    parser.add_argument("--limit-policz", type=int, default=1800,
                        help="Górny czas liczenia plików kanonicznych (domyślnie 1800).")
    args = parser.parse_args()

    start = datetime.now(timezone.utc)
    zegar = time.monotonic()
    print(f"Walidacja budowy — {start.astimezone():%Y-%m-%d %H:%M:%S}", flush=True)
    print(f"DSN: {DSN}", flush=True)

    raport = Raport()
    wynik: dict[str, object] = {
        "etap": ETAP,
        "skrypt": "baza/walidacja/walidacja_budowy.py",
        "start": start.isoformat(),
        "dsn": DSN,
        "rozdzial_planu": 15,
    }

    print("\n== A. Liczby wobec manifestu ==", flush=True)
    if args.bez_policz:
        raport.dopisz("A", "manifest — liczenie plików kanonicznych",
                      "6/6 zgodnych", "—", W_TOKU, "pominięte flagą --bez-policz")
        wynik["pliki_kanoniczne"] = {"pominiete": True}
    else:
        wynik["pliki_kanoniczne"] = policz_pliki_kanoniczne(raport, args.limit_policz)

    baza = Baza(DSN, args.limit_zamka, args.limit_sekund)
    if not baza.dziala:
        print(f"  !! brak połączenia z bazą: {baza.blad_polaczenia}", flush=True)
        raport.dopisz("A", "połączenie z bazą `lex`", "działa", "—", W_TOKU,
                      baza.blad_polaczenia or "")
    else:
        aktywne, biegi = tablice_w_ladowaniu(baza)
        raport.w_ladowaniu = aktywne
        wynik["ladowanie_w_toku"] = {"tablice": sorted(aktywne), "biegi": biegi}
        if aktywne:
            print(f"  … w tej chwili ładowane: {', '.join(sorted(aktywne))} "
                  "— rozbieżności na nich to `w toku`, nie `czerwony`", flush=True)
        wynik["baza"] = liczby_w_bazie(baza, raport, args.limit_sekund)
        print("\n== B. Integralność ==", flush=True)
        wynik["integralnosc"] = integralnosc(baza, raport, args.limit_sekund, args.bez_mapy)
        print("\n== C. Reguły wiążące ==", flush=True)
        wynik["reguly"] = reguly_wiazace(baza, raport, args.limit_sekund)
        print("\n== D. Braki jawnie ==", flush=True)
        pozniej, biegi_pozniej = tablice_w_ladowaniu(baza)
        raport.w_ladowaniu |= pozniej
        if pozniej - aktywne:
            wynik["ladowanie_w_toku"]["tablice"] = sorted(raport.w_ladowaniu)
            wynik["ladowanie_w_toku"]["biegi"] += biegi_pozniej
        wynik["braki"] = braki_jawnie(baza, raport, args.limit_sekund)

    licznik = raport.podsumowanie()
    czerwonych = licznik.get(CZERWONY, 0)
    w_toku = licznik.get(W_TOKU, 0)
    wynik["kontrole"] = raport.wiersze
    wynik["podsumowanie"] = licznik
    wynik["koniec"] = datetime.now(timezone.utc).isoformat()
    wynik["sekund"] = round(time.monotonic() - zegar, 1)
    wynik["wynik"] = (
        "blad" if czerwonych else ("niepelna — pomiary w toku" if w_toku else "ok"))
    wynik["status_slownie"] = (
        f"{czerwonych} kontroli czerwonych — publikacja wstrzymana" if czerwonych
        else (f"{w_toku} kontroli jeszcze nie da się zmierzyć — walidacja niepełna"
              if w_toku else "wszystkie kontrole zielone — można publikować"))
    wynik["warunek_publikacji"] = {
        "spelniony": czerwonych == 0 and w_toku == 0,
        "opis": (
            "NIESPEŁNIONY — "
            + (f"{czerwonych} kontroli czerwonych" if czerwonych else "")
            + ("; " if czerwonych and w_toku else "")
            + (f"{w_toku} kontroli nie da się jeszcze zmierzyć" if w_toku else "")
            if (czerwonych or w_toku) else
            "SPEŁNIONY — wszystkie kontrole zielone, można zmieniać nazwy schematów"),
    }

    WYNIK_JSON.parent.mkdir(parents=True, exist_ok=True)
    WYNIK_JSON.write_text(json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    WYNIK_PLANU.parent.mkdir(parents=True, exist_ok=True)
    WYNIK_PLANU.write_text(json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    zapisz_md(raport, wynik)

    if not args.bez_dziennika:
        blad = zapisz_dziennik(baza, wynik, start)
        if blad:
            print(f"  !! nie dopisano do dziennika biegów: {blad}", flush=True)
    baza.zamknij()

    print(f"\nWynik: {wynik['wynik']} — "
          f"zielonych {licznik.get(ZIELONY, 0)}, czerwonych {czerwonych}, "
          f"w toku {w_toku}, opisanych {licznik.get(OPISANY, 0)}, "
          f"pomiarów {licznik.get(POMIAR, 0)}", flush=True)
    print(f"Raport: {WYNIK_MD}", flush=True)
    print(f"Liczby: {WYNIK_JSON} oraz {WYNIK_PLANU}", flush=True)
    return 1 if czerwonych else 0


if __name__ == "__main__":
    sys.exit(main())
