#!/usr/bin/env python3
"""Indeksy usługi na czas, zanim stanie PostgreSQL — skład przejściowy w SQLite.

Rozdz. 13.2 wymaga, żeby do przepisu dopiąć orzeczenia po przepisie głównym,
linie z grafu i wszystkie komentarze. W składzie docelowym robią to złączenia
w PostgreSQL. Dopóki go nie ma, usługa czyta ten sam materiał z kanonicznych
plików `zrodla/`, ale przeszukiwanie 2,87 mln orzeczeń i 17,4 mln powołań przy
każdym żądaniu jest nie do przyjęcia — dlatego powstaje indeks w SQLite.

Indeks **niczego nie interpretuje**: przepisuje pola źródeł jeden do jednego.
Jedyna reguła, którą stosuje, to kolejność wyboru przepisu głównego z rozdz. 8.1
ograniczona do tego, co niosą pliki `orzeczenie_przepisy` (źródła 3 i 4);
źródła 1 i 2 (norma tezy i autotezy) wypełnia budowa bazy. Każdy wiersz niesie
`zrodlo`, więc widać, skąd przyszedł.

Gdy PostgreSQL stanie, ten plik przestaje być potrzebny: `wspolne.tryb()` wybiera
PostgreSQL, a `uslugi/indeksy/lex.sqlite` można skasować.

Uruchomienie (ciężkie — w tle):
    nohup /danaco/programy/srodowiska/wiedza/bin/python -m uslugi.zapytania.buduj_indeksy \
        > dzienniki/indeksy-uslugi.log 2>&1 &

Etapy osobno:  --etap jednostki|akty|orzeczenia|przepis-glowny|tezy|komentarze|linie
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz

BAZA = wspolne.INDEKSY / "lex.sqlite"
RX_NUMER_JEDNOSTKI = re.compile(r"(?:art\.?|§)\s*([0-9]+[a-z]*(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]|\^\d+|_\d+)?)", re.IGNORECASE)

SCHEMAT = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = OFF;

CREATE TABLE IF NOT EXISTS jednostka (
  id            INTEGER PRIMARY KEY,
  akt_skrot     TEXT,
  eli           TEXT,
  numer_norm    TEXT,
  oznaczenie    TEXT,
  tytul         TEXT,
  tekst         TEXT,
  uchylony      INTEGER,
  pozycja       INTEGER,
  historyczna   INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS jednostka_klucz ON jednostka(akt_skrot, numer_norm);
CREATE INDEX IF NOT EXISTS jednostka_eli ON jednostka(eli);

CREATE TABLE IF NOT EXISTS akt (
  eli              TEXT PRIMARY KEY,
  skrot            TEXT,
  tytul            TEXT,
  nazwa_potoczna   TEXT,
  typ              TEXT,
  rok              INTEGER,
  status           TEXT,
  w_mocy           INTEGER,
  data_aktu        TEXT,
  wejscie_w_zycie  TEXT,
  data_uchylenia   TEXT,
  dziedzina        TEXT,
  adres_publikacyjny TEXT,
  powod_braku_tekstu TEXT
);
CREATE INDEX IF NOT EXISTS akt_skrot ON akt(skrot);
CREATE INDEX IF NOT EXISTS akt_dziedzina ON akt(dziedzina, typ);

CREATE TABLE IF NOT EXISTS orzeczenie (
  nr           INTEGER PRIMARY KEY,
  sygnatura      TEXT,
  sygnatura_norm TEXT,
  organ        TEXT,
  sad          TEXT,
  wydzial      TEXT,
  data         TEXT,
  data_pewna   INTEGER,
  galaz        TEXT,
  rodzaj       TEXT,
  stan_tezy    TEXT,
  plik         TEXT
);
CREATE INDEX IF NOT EXISTS orzeczenie_sygnatura ON orzeczenie(sygnatura_norm);
CREATE INDEX IF NOT EXISTS orzeczenie_drzewo ON orzeczenie(organ, sad, data);
CREATE INDEX IF NOT EXISTS orzeczenie_stan ON orzeczenie(stan_tezy);

CREATE TABLE IF NOT EXISTS przepis_glowny (
  nr         INTEGER PRIMARY KEY,
  akt_skrot  TEXT,
  numer_norm TEXT,
  zrodlo     TEXT,
  pewnosc    REAL
);
CREATE INDEX IF NOT EXISTS przepis_glowny_klucz ON przepis_glowny(akt_skrot, numer_norm);

CREATE TABLE IF NOT EXISTS cytowania (
  nr       INTEGER PRIMARY KEY,
  cytowan  INTEGER
);

CREATE TABLE IF NOT EXISTS teza (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  nr            INTEGER,
  sygnatura_norm TEXT,
  postac        TEXT,
  pochodzenie   TEXT,
  pewnosc       TEXT,
  plik          TEXT,
  przesuniecie  INTEGER,
  dlugosc       INTEGER
);
CREATE INDEX IF NOT EXISTS teza_nr ON teza(nr);
CREATE INDEX IF NOT EXISTS teza_sygnatura ON teza(sygnatura_norm);

CREATE TABLE IF NOT EXISTS komentarz (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  zrodlo_id   INTEGER,
  akt_skrot   TEXT,
  numer_norm  TEXT,
  tytul       TEXT,
  autor       TEXT,
  publikacja  TEXT,
  rok_wydania INTEGER,
  stan_prawny TEXT,
  kompletnosc TEXT,
  znakow      INTEGER,
  tresc       TEXT
);
CREATE INDEX IF NOT EXISTS komentarz_klucz ON komentarz(akt_skrot, numer_norm);

CREATE TABLE IF NOT EXISTS linia (
  id          INTEGER PRIMARY KEY,
  rodzaj      TEXT,
  tytul       TEXT,
  autor       TEXT,
  dziedzina   TEXT,
  status      TEXT,
  rok         INTEGER,
  orzeczen    INTEGER,
  akt_skrot   TEXT,
  numer_norm  TEXT,
  orzeczenie_wiodace INTEGER,
  sciezka     TEXT
);
CREATE INDEX IF NOT EXISTS linia_klucz ON linia(akt_skrot, numer_norm);

CREATE TABLE IF NOT EXISTS linia_orzeczenie (
  linia_id       INTEGER,
  sygnatura_norm TEXT,
  nr             INTEGER
);
CREATE INDEX IF NOT EXISTS linia_orzeczenie_linia ON linia_orzeczenie(linia_id);
CREATE INDEX IF NOT EXISTS linia_orzeczenie_nr ON linia_orzeczenie(nr);

CREATE TABLE IF NOT EXISTS danacolex (
  nr           INTEGER PRIMARY KEY,
  rodzaj       TEXT,
  klucz        INTEGER,
  adres_trwaly TEXT
);
CREATE INDEX IF NOT EXISTS danacolex_byt ON danacolex(rodzaj, klucz);
CREATE INDEX IF NOT EXISTS danacolex_adres ON danacolex(adres_trwaly);

CREATE TABLE IF NOT EXISTS metryka (
  etap      TEXT PRIMARY KEY,
  wierszy   INTEGER,
  sekund    REAL,
  zbudowano TEXT
);
"""


def polacz() -> sqlite3.Connection:
    wspolne.INDEKSY.mkdir(parents=True, exist_ok=True)
    polaczenie = sqlite3.connect(BAZA)
    polaczenie.executescript(SCHEMAT)
    return polaczenie


def zapisz_metryke(db: sqlite3.Connection, etap: str, wierszy: int, sekund: float) -> None:
    db.execute(
        "INSERT OR REPLACE INTO metryka (etap, wierszy, sekund, zbudowano) VALUES (?,?,?,?)",
        (etap, wierszy, round(sekund, 1), time.strftime("%Y-%m-%dT%H:%M:%S%z")),
    )
    db.commit()
    print(f"[{etap}] {wierszy:,} wierszy w {sekund:.1f} s".replace(",", " "), flush=True)


def numer_norm(oznaczenie: str | None, numer: str | int | None) -> str | None:
    """Numer jednostki do postaci porównywalnej — ta sama, której używa rozbiór."""
    if numer not in (None, ""):
        return rz.norm_jednostka(str(numer))
    m = RX_NUMER_JEDNOSTKI.search(oznaczenie or "")
    return rz.norm_jednostka(m.group(1)) if m else None


# ───────────────────────────────── etapy ────────────────────────────────────


def etap_jednostki(db: sqlite3.Connection) -> None:
    """Jednostki redakcyjne w pełnym brzmieniu — z nich bierze się `brzmienie`."""
    start = time.time()
    db.execute("DELETE FROM jednostka")
    skrot_eli = wspolne.mapa_skrot_eli()
    print(f"  skrótów rozwiązanych do ELI: {len(skrot_eli):,}".replace(",", " "), flush=True)
    wierszy = 0
    partia: list[tuple] = []
    for sciezka in wspolne.P_ARTYKULY:
        historyczna = 1 if "historyczne" in sciezka.name else 0
        for r in wspolne.czytaj_jsonl(sciezka):
            skrot = r.get("akt_skrot")
            partia.append((
                r.get("id"), skrot, skrot_eli.get(skrot),
                numer_norm(r.get("oznaczenie"), r.get("numer")),
                r.get("oznaczenie"), r.get("tytul"), r.get("tekst"),
                r.get("uchylony") or 0, r.get("pozycja"), historyczna,
            ))
            if len(partia) >= 5000:
                db.executemany(
                    "INSERT OR REPLACE INTO jednostka VALUES (?,?,?,?,?,?,?,?,?,?)", partia)
                wierszy += len(partia)
                partia.clear()
                if wierszy % 200_000 == 0:
                    print(f"  jednostki {wierszy:,}".replace(",", " "), flush=True)
    if partia:
        db.executemany("INSERT OR REPLACE INTO jednostka VALUES (?,?,?,?,?,?,?,?,?,?)", partia)
        wierszy += len(partia)
    db.commit()
    zapisz_metryke(db, "jednostki", wierszy, time.time() - start)


def etap_akty(db: sqlite3.Connection) -> None:
    """Akty: rejestr ELI (155 039) wzbogacony o skrót i dziedzinę z wykazu treści."""
    start = time.time()
    db.execute("DELETE FROM akt")
    skrot_eli = wspolne.mapa_skrot_eli()
    # Jednemu ELI odpowiada czasem więcej niż jeden skrót (kodeksowy i „ELI jako
    # skrót"). Do aktu wchodzi ten, którym posługują się powołania w orzeczeniach.
    eli_skrot: dict[str, str] = {}
    for skrot, eli in skrot_eli.items():
        eli_skrot[eli] = wspolne.lepszy_skrot(eli_skrot.get(eli), skrot)
    print(f"  skrótów rozwiązanych do ELI: {len(skrot_eli):,}".replace(",", " "), flush=True)

    # Dziedzina i nazwa potoczna są przy aktach z treścią (43 004 pozycje).
    dziedzina: dict[str, tuple[str | None, str | None]] = {}
    for r in wspolne.czytaj_jsonl(wspolne.P_AKTY):
        skrot = r.get("skrot")
        if skrot:
            dziedzina[skrot] = (r.get("dziedzina"), r.get("nazwa"))

    partia: list[tuple] = []
    wierszy = 0
    for r in wspolne.czytaj_jsonl(wspolne.P_AKTY_WYKAZ):
        eli = r.get("eli")
        skrot = eli_skrot.get(eli)
        dz, nazwa = dziedzina.get(skrot or "", (None, None))
        wady = r.get("wady") or []
        powod = None
        if "brak-pliku-tresci" in wady:
            powod = r.get("powod_oceny_stanu") or "brak pliku treści"
        elif wady:
            powod = ", ".join(wady)
        partia.append((
            eli, skrot, r.get("tytul"), nazwa, r.get("typ"), r.get("rok"),
            r.get("status"), 1 if r.get("w_mocy") else 0, r.get("data_aktu"),
            r.get("wejscie_w_zycie"), r.get("data_uchylenia"),
            dz or "_nieprzypisane", r.get("adres_publikacyjny"), powod,
        ))
        if len(partia) >= 5000:
            db.executemany(
                "INSERT OR REPLACE INTO akt VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", partia)
            wierszy += len(partia)
            partia.clear()
    if partia:
        db.executemany("INSERT OR REPLACE INTO akt VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", partia)
        wierszy += len(partia)
    db.commit()
    zapisz_metryke(db, "akty", wierszy, time.time() - start)


def etap_danacolex(db: sqlite3.Connection) -> None:
    """Rejestr numerów DanacoLex z `zrodla/wyciag/indeks-danacolex.tsv` (rozdz. 4.2).

    Ten sam plik ładuje do `wspolne.indeks` budowa bazy, więc numer widziany
    w odpowiedzi usługi w trybie plikowym jest **tym samym numerem**, który
    poda PostgreSQL. Bez tego etapu jednostki, akty, linie i komentarze
    wychodziłyby z pustym `nr` — numer jest ich jedyną tożsamością na zewnątrz.
    """
    start = time.time()
    plik = wspolne.ZRODLA / "wyciag" / "indeks-danacolex.tsv"
    if not plik.exists():
        print(f"  brak {plik} — etap pominięty", flush=True)
        zapisz_metryke(db, "danacolex", 0, time.time() - start)
        return
    db.execute("DELETE FROM danacolex")
    wierszy = 0
    partia: list[tuple] = []
    with plik.open(encoding="utf-8") as strumien:
        naglowek = strumien.readline()
        if not naglowek.startswith("nr\t"):
            strumien.seek(0)
        for linia in strumien:
            czesci = linia.rstrip("\n").split("\t")
            if len(czesci) < 6 or not czesci[0].isdigit():
                continue
            partia.append((int(czesci[0]), czesci[1], int(czesci[4]), czesci[5]))
            if len(partia) >= 20000:
                db.executemany("INSERT OR REPLACE INTO danacolex VALUES (?,?,?,?)", partia)
                wierszy += len(partia)
                partia.clear()
                if wierszy % 1_000_000 == 0:
                    print(f"  numerów {wierszy:,}".replace(",", " "), flush=True)
    if partia:
        db.executemany("INSERT OR REPLACE INTO danacolex VALUES (?,?,?,?)", partia)
        wierszy += len(partia)
    db.commit()
    zapisz_metryke(db, "danacolex", wierszy, time.time() - start)


def _mapa_id() -> dict[int, int]:
    """`id` z bazy zastanej → `danaco_id`. Pliki powołań i grafu niosą to pierwsze."""
    mapa: dict[int, int] = {}
    with wspolne.P_MAPA_ID.open(encoding="utf-8") as plik:
        naglowek = plik.readline()
        if "danaco_id" not in naglowek:
            plik.seek(0)
        for linia in plik:
            czesci = linia.split("\t")
            if len(czesci) >= 2 and czesci[0].strip().isdigit():
                mapa[int(czesci[0])] = int(czesci[1])
    return mapa


def _stan_tezy_z_autotez() -> set[int]:
    """Numery orzeczeń, dla których autoteza jest gotowa (rozdz. 14.3)."""
    gotowe: set[int] = set()
    for r in wspolne.czytaj_jsonl(wspolne.P_AUTOTEZY):
        if r.get("status") == "gotowa" and r.get("danaco_id"):
            gotowe.add(int(r["danaco_id"]))
    return gotowe


def etap_orzeczenia(db: sqlite3.Connection) -> None:
    """Wykaz v4 — metryka orzeczenia i stan tezy w trzech wartościach."""
    start = time.time()
    db.execute("DELETE FROM orzeczenie")
    z_autoteza = _stan_tezy_z_autotez()
    print(f"  autotez gotowych: {len(z_autoteza):,}".replace(",", " "), flush=True)

    partia: list[tuple] = []
    wierszy = 0
    for r in wspolne.czytaj_jsonl(wspolne.P_ORZECZENIA_WYKAZ):
        nr = r.get("danaco_id")
        if nr is None:
            continue
        nr = int(nr)
        if r.get("ma_teze"):
            stan = "z-teza"
        elif nr in z_autoteza:
            stan = "z-autoteza"
        else:
            stan = "bez-tezy"
        partia.append((
            nr, r.get("sygnatura"), r.get("sygnatura_norm") or r.get("sygnatura"),
            r.get("organ"), r.get("sad"), r.get("wydzial"),
            r.get("data_wyroku"), 1 if r.get("data_pewna") else 0,
            r.get("galaz"), r.get("rodzaj"), stan, r.get("plik"),
        ))
        if len(partia) >= 20000:
            db.executemany(
                "INSERT OR REPLACE INTO orzeczenie VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", partia)
            wierszy += len(partia)
            partia.clear()
            if wierszy % 500_000 == 0:
                print(f"  orzeczenia {wierszy:,}".replace(",", " "), flush=True)
    if partia:
        db.executemany(
            "INSERT OR REPLACE INTO orzeczenie VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", partia)
        wierszy += len(partia)
    db.commit()
    zapisz_metryke(db, "orzeczenia", wierszy, time.time() - start)


def etap_przepis_glowny(db: sqlite3.Connection) -> None:
    """Przepis główny wg rozdz. 8.1, źródła 3 i 4 — to, co niosą pliki powołań.

    3. powołanie o `zrodlo = 'teza-yaml'` i `pewnosc = 1.0` — jednoznaczne
    4. powołanie najczęstsze w treści orzeczenia

    Źródeł 1 i 2 (norma tezy i autotezy) ten indeks nie odtwarza: wymagają
    rozwiązania normy przez `akty.akt_oznaczenie`, co należy do budowy bazy.
    Wiersz zawsze niesie `zrodlo`, więc widać, która reguła zadziałała.
    """
    start = time.time()
    db.execute("DELETE FROM przepis_glowny")

    mapa = _mapa_id()
    print(f"  mapa id→danaco_id: {len(mapa):,}".replace(",", " "), flush=True)

    pewne: dict[int, tuple[str, str]] = {}
    liczniki: dict[int, dict[tuple[str, str], int]] = defaultdict(lambda: defaultdict(int))
    powolan = 0
    for sciezka in sorted(wspolne.P_POWIAZANIA.glob("orzeczenie_przepisy.*.jsonl.zst")):
        for r in wspolne.czytaj_jsonl(sciezka):
            skrot = r.get("akt_skrot")
            numer = r.get("numer")
            if not skrot or numer in (None, ""):
                continue
            nr = mapa.get(r.get("orzeczenie_id"))
            if nr is None:
                continue
            klucz = (skrot, rz.norm_jednostka(str(numer)))
            powolan += 1
            if r.get("zrodlo") == "teza-yaml" and (r.get("pewnosc") or 0) >= 1.0:
                pewne.setdefault(nr, klucz)
            else:
                liczniki[nr][klucz] += 1
        print(f"  powołań narastająco {powolan:,} (plik {sciezka.name})".replace(",", " "),
              flush=True)

    partia: list[tuple] = []
    wierszy = 0
    for nr, klucz in pewne.items():
        partia.append((nr, klucz[0], klucz[1], "powolanie-teza-yaml", 1.0))
    for nr, liczba in liczniki.items():
        if nr in pewne:
            continue
        klucz, ile = max(liczba.items(), key=lambda x: (x[1], -len(x[0][1])))
        wszystkie = sum(liczba.values())
        partia.append((nr, klucz[0], klucz[1], "powolanie-najczestsze",
                       round(ile / wszystkie, 2)))
    for poczatek in range(0, len(partia), 20000):
        db.executemany("INSERT OR REPLACE INTO przepis_glowny VALUES (?,?,?,?,?)",
                       partia[poczatek:poczatek + 20000])
        wierszy += len(partia[poczatek:poczatek + 20000])
    db.commit()
    # Kolejka ręczna z rozdz. 8.1: orzeczenia bez żadnego rozwiązanego powołania.
    # Licznik idzie do metryki, bo odpowiedź usługi nie może go liczyć na żywo
    # (rozdz. 14: liczniki policzone raz po biegu, nie przy odsłonie).
    bez_glownego = db.execute(
        "SELECT count(*) FROM orzeczenie o LEFT JOIN przepis_glowny p ON p.nr = o.nr "
        "WHERE p.nr IS NULL").fetchone()[0]
    zapisz_metryke(db, "kolejka-bez-przepisu-glownego", bez_glownego, 0.0)
    zapisz_metryke(db, "przepis-glowny", wierszy, time.time() - start)


def etap_cytowania(db: sqlite3.Connection) -> None:
    """Ile razy orzeczenie jest cytowane — trzecie kryterium porządku z rozdz. 13.2.

    Liczone z grafu `orzeczenie_cytuje` po stronie celu. Krawędź bez `cel_id`
    (cytowanie nierozwiązane do bytu bazy) nie jest liczona — inaczej licznik
    rósłby o powołania, których nie da się wskazać.
    """
    start = time.time()
    db.execute("DELETE FROM cytowania")
    mapa = _mapa_id()
    liczba: dict[int, int] = defaultdict(int)
    krawedzi = 0
    for sciezka in sorted(wspolne.P_POWIAZANIA.glob("orzeczenie_cytuje.*.jsonl.zst")):
        for r in wspolne.czytaj_jsonl(sciezka):
            cel = r.get("cel_id")
            if cel is None:
                continue
            nr = mapa.get(int(cel))
            if nr is not None:
                liczba[nr] += int(r.get("wystapien") or 1)
                krawedzi += 1
        print(f"  krawędzi narastająco {krawedzi:,} ({sciezka.name})".replace(",", " "),
              flush=True)
    pozycje = list(liczba.items())
    for poczatek in range(0, len(pozycje), 20000):
        db.executemany("INSERT OR REPLACE INTO cytowania VALUES (?,?)",
                       pozycje[poczatek:poczatek + 20000])
    db.commit()
    zapisz_metryke(db, "cytowania", len(pozycje), time.time() - start)


def etap_tezy(db: sqlite3.Connection) -> None:
    """Tezy urzędowe i autotezy — w indeksie przesunięcie, treść zostaje w pliku.

    Same tezy to 1,26 GB; kopiowanie ich do indeksu nic nie wnosi, bo plik
    źródłowy i tak musi istnieć. Indeks trzyma `plik`, `przesuniecie`, `dlugosc`
    i czyta treść dopiero przy złożeniu odpowiedzi.
    """
    start = time.time()
    db.execute("DELETE FROM teza")
    wierszy = 0

    for sciezka, postac in ((wspolne.P_TEZY, "teza"), (wspolne.P_AUTOTEZY, "autoteza")):
        if not sciezka.exists():
            print(f"  brak pliku {sciezka} — pomijam", flush=True)
            continue
        partia: list[tuple] = []
        with sciezka.open("rb") as plik:
            przesuniecie = 0
            for surowa in plik:
                dlugosc = len(surowa)
                if surowa.strip():
                    try:
                        r = json.loads(surowa)
                    except json.JSONDecodeError:
                        przesuniecie += dlugosc
                        continue
                    if postac == "autoteza" and r.get("status") != "gotowa":
                        przesuniecie += dlugosc
                        continue
                    nr = r.get("danaco_id")
                    partia.append((
                        int(nr) if nr else None,
                        rz.norm_sygnatura(r.get("sygnatura") or "").lower() or None,
                        postac, r.get("pochodzenie") or r.get("model"),
                        r.get("pewnosc") or r.get("status"),
                        sciezka.name, przesuniecie, dlugosc,
                    ))
                przesuniecie += dlugosc
                if len(partia) >= 20000:
                    db.executemany(
                        "INSERT INTO teza (nr, sygnatura_norm, postac, pochodzenie, "
                        "pewnosc, plik, przesuniecie, dlugosc) VALUES (?,?,?,?,?,?,?,?)",
                        partia)
                    wierszy += len(partia)
                    partia.clear()
        if partia:
            db.executemany(
                "INSERT INTO teza (nr, sygnatura_norm, postac, pochodzenie, pewnosc, "
                "plik, przesuniecie, dlugosc) VALUES (?,?,?,?,?,?,?,?)", partia)
            wierszy += len(partia)
        db.commit()
        print(f"  {sciezka.name}: narastająco {wierszy:,}".replace(",", " "), flush=True)
    zapisz_metryke(db, "tezy", wierszy, time.time() - start)


def etap_komentarze(db: sqlite3.Connection) -> None:
    """Komentarze w pełnej treści — rozdz. 13.2 wymaga wszystkich, bez skracania."""
    start = time.time()
    db.execute("DELETE FROM komentarz")

    # `pismiennictwo.jsonl` niesie rozwiązanie komentarza do jednostki; gdy
    # numeru brak, zostaje kandydat z pola `kandydaci` z zaznaczoną pewnością.
    przypisanie: dict[int, tuple[str | None, str | None, str]] = {}
    for r in wspolne.czytaj_jsonl(wspolne.P_PISMIENNICTWO):
        if r.get("rodzaj") != "komentarz":
            continue
        skrot = r.get("akt_skrot")
        numer = r.get("numer_artykulu")
        pewnosc = r.get("pewnosc") or "ustalona"
        if numer in (None, "") and r.get("przepis_oznaczenie"):
            numer = numer_norm(r.get("przepis_oznaczenie"), None)
        if numer in (None, ""):
            kandydaci = r.get("kandydaci") or []
            if len(kandydaci) == 1:
                numer = numer_norm(kandydaci[0].get("oznaczenie"), None)
                pewnosc = "propozycja"
        if r.get("id") is not None:
            przypisanie[int(r["id"])] = (
                skrot, rz.norm_jednostka(str(numer)) if numer else None, pewnosc)

    wierszy = 0
    for sciezka in (wspolne.P_KOMENTARZE, wspolne.P_KOMENTARZE_ZAKUP):
        if not sciezka.exists():
            continue
        partia: list[tuple] = []
        for r in wspolne.czytaj_jsonl(sciezka):
            zrodlo_id = r.get("id")
            skrot, numer, _pewnosc = przypisanie.get(
                int(zrodlo_id) if zrodlo_id is not None else -1,
                (r.get("kodeks"), numer_norm(None, r.get("numer_artykulu")), "z-pliku"),
            )
            partia.append((
                zrodlo_id, skrot or r.get("kodeks"),
                numer or numer_norm(None, r.get("numer_artykulu")),
                r.get("tytul_artykulu"), r.get("autor"), r.get("publikacja"),
                r.get("rok_wydania"), r.get("stan_prawny"), r.get("kompletnosc"),
                r.get("liczba_znakow"), r.get("tresc"),
            ))
            if len(partia) >= 500:
                db.executemany(
                    "INSERT INTO komentarz (zrodlo_id, akt_skrot, numer_norm, tytul, "
                    "autor, publikacja, rok_wydania, stan_prawny, kompletnosc, znakow, "
                    "tresc) VALUES (?,?,?,?,?,?,?,?,?,?,?)", partia)
                wierszy += len(partia)
                partia.clear()
        if partia:
            db.executemany(
                "INSERT INTO komentarz (zrodlo_id, akt_skrot, numer_norm, tytul, autor, "
                "publikacja, rok_wydania, stan_prawny, kompletnosc, znakow, tresc) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)", partia)
            wierszy += len(partia)
        db.commit()
    zapisz_metryke(db, "komentarze", wierszy, time.time() - start)


def etap_linie(db: sqlite3.Connection) -> None:
    """Linie orzecznicze i ich przypięcie do jednostki wg rozdz. 9.

    Plan przypina linię źródłową do jednostki, gdy 60 % orzeczeń linii ma ten
    sam przepis główny. Ta sama reguła liczona jest tutaj na indeksie
    `przepis_glowny`, więc etap wymaga, żeby `--etap przepis-glowny` był już
    wykonany. Linia bez większości zostaje bez przypięcia — nie zgadujemy.
    """
    start = time.time()
    db.execute("DELETE FROM linia")
    db.execute("DELETE FROM linia_orzeczenie")

    sygnatura_nr: dict[str, int] = {}
    for nr, syg in db.execute(
            "SELECT nr, sygnatura_norm FROM orzeczenie WHERE sygnatura_norm IS NOT NULL"):
        sygnatura_nr.setdefault(syg.strip().lower(), nr)
    print(f"  sygnatur w indeksie: {len(sygnatura_nr):,}".replace(",", " "), flush=True)

    czlonkowie: dict[int, list[tuple[str, int | None]]] = defaultdict(list)
    for r in wspolne.czytaj_jsonl(wspolne.P_LINIA_ORZ):
        syg = rz.norm_sygnatura(r.get("sygnatura") or "")
        czlonkowie[int(r["linia_id"])].append((syg, sygnatura_nr.get(syg.lower())))

    glowny: dict[int, tuple[str, str]] = {}
    for nr, skrot, numer in db.execute(
            "SELECT nr, akt_skrot, numer_norm FROM przepis_glowny"):
        glowny[nr] = (skrot, numer)

    wierszy = 0
    for r in wspolne.czytaj_jsonl(wspolne.P_LINIE):
        linia_id = int(r["id"])
        czlonki = czlonkowie.get(linia_id, [])
        liczba: dict[tuple[str, str], int] = defaultdict(int)
        for _syg, nr in czlonki:
            if nr is not None and nr in glowny:
                liczba[glowny[nr]] += 1
        akt_skrot = numer = None
        if liczba and czlonki:
            klucz, ile = max(liczba.items(), key=lambda x: x[1])
            if ile / len(czlonki) >= 0.6:
                akt_skrot, numer = klucz
        wiodace = None
        if czlonki:
            z_numerem = [nr for _s, nr in czlonki if nr is not None]
            wiodace = z_numerem[0] if z_numerem else None
        db.execute(
            "INSERT OR REPLACE INTO linia VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (linia_id, "zrodlowa", r.get("tytul"), r.get("autor"), r.get("dziedzina"),
             r.get("status"), r.get("rok"), len(czlonki), akt_skrot, numer,
             wiodace, r.get("sciezka")),
        )
        db.executemany(
            "INSERT INTO linia_orzeczenie VALUES (?,?,?)",
            [(linia_id, syg, nr) for syg, nr in czlonki],
        )
        wierszy += 1
    db.commit()
    zapisz_metryke(db, "linie", wierszy, time.time() - start)


ETAPY = {
    "danacolex": etap_danacolex,
    "jednostki": etap_jednostki,
    "akty": etap_akty,
    "orzeczenia": etap_orzeczenia,
    "przepis-glowny": etap_przepis_glowny,
    "cytowania": etap_cytowania,
    "tezy": etap_tezy,
    "komentarze": etap_komentarze,
    "linie": etap_linie,
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--etap", action="append", choices=list(ETAPY),
                   help="tylko wskazany etap; można podać wielokrotnie")
    a = p.parse_args()
    db = polacz()
    kolejnosc = a.etap or list(ETAPY)
    print(f"indeks usługi: {BAZA}", flush=True)
    for nazwa in kolejnosc:
        print(f"\n=== etap {nazwa} ===", flush=True)
        ETAPY[nazwa](db)
    print("\n— metryka —", flush=True)
    for etap, wierszy, sekund, kiedy in db.execute(
            "SELECT etap, wierszy, sekund, zbudowano FROM metryka ORDER BY zbudowano"):
        print(f"  {etap:18s} {wierszy:>10,}  {sekund:>8.1f} s  {kiedy}".replace(",", " "))
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
