#!/usr/bin/env python3
"""Węzły dwóch drzew repozytorium z licznikami — rozdz. 14 planu.

Rozstrzygnięcie z Projektu architektury bazy rozdz. 8 obowiązuje: **drzewo jest
widokiem, adres trwały jest tożsamością**. Węzły gałęziowe leżą w tabeli, liście
powstają zapytaniem po indeksie, a liczniki są policzone **raz po biegu**, nie
przy odsłonie.

  DRZEWO AKTÓW (14.1)
    gałąź prawa ─► rodzaj aktu ─► akt ─► jednostka
    Akt bez tekstu zostaje w drzewie z etykietą powodu braku, żeby przeglądający
    widział, że akt istnieje, a nie że go pominięto. Akt bez gałęzi idzie do
    węzła „bez przypisanej gałęzi" z licznikiem.

  DRZEWO ORZECZNICTWA (14.2)
    rodzaj organu ─► apelacja ─► okręg ─► sąd ─► wydział ─► rocznik ─► orzeczenie
    Orzeczenie bez rozpoznanego sądu idzie do węzła „sąd nieustalony" pod
    rodzajem organu; orzeczenie z `data_pewna = false` do węzła „data niepewna".

  PRZEKRÓJ STANU TEZ (14.3)
    Każdy węzeł obu drzew niesie cztery liczniki: razem, z tezą, z autotezą,
    bez tezy. Wymóg Operatora: orzeczenia posegregowane na te trzy stany.

Uruchomienie (ciężkie — w tle):
    nohup /danaco/programy/srodowiska/wiedza/bin/python -m uslugi.repozytorium.buduj_drzewa \
        > dzienniki/repozytorium-drzewa.log 2>&1 &
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania.buduj_indeksy import BAZA, zapisz_metryke

STANY = ("z-teza", "z-autoteza", "bez-tezy")

SCHEMAT = """
CREATE TABLE IF NOT EXISTS wezel (
  sciezka             TEXT PRIMARY KEY,
  drzewo              TEXT NOT NULL,
  rodzic              TEXT,
  poziom              TEXT NOT NULL,
  etykieta            TEXT NOT NULL,
  kolejnosc           INTEGER DEFAULT 0,
  pozycji             INTEGER NOT NULL DEFAULT 0,
  pozycji_z_teza      INTEGER NOT NULL DEFAULT 0,
  pozycji_z_autoteza  INTEGER NOT NULL DEFAULT 0,
  pozycji_bez_tezy    INTEGER NOT NULL DEFAULT 0,
  adres_trwaly        TEXT,
  uwaga               TEXT
);
CREATE INDEX IF NOT EXISTS wezel_rodzic ON wezel(drzewo, rodzic);
-- Bez tego indeksu dopisanie przekroju do 34 tysięcy węzłów aktów
-- przechodzi 155 tysięcy wierszy dla każdego aktu z osobna.
CREATE INDEX IF NOT EXISTS wezel_adres ON wezel(adres_trwaly);

CREATE TABLE IF NOT EXISTS jednostka_przekroj (
  id                  INTEGER PRIMARY KEY,
  orzeczen            INTEGER NOT NULL DEFAULT 0,
  orzeczen_z_teza     INTEGER NOT NULL DEFAULT 0,
  orzeczen_z_autoteza INTEGER NOT NULL DEFAULT 0,
  orzeczen_bez_tezy   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS akt_przekroj (
  eli                 TEXT PRIMARY KEY,
  jednostek           INTEGER NOT NULL DEFAULT 0,
  orzeczen            INTEGER NOT NULL DEFAULT 0,
  orzeczen_z_teza     INTEGER NOT NULL DEFAULT 0,
  orzeczen_z_autoteza INTEGER NOT NULL DEFAULT 0,
  orzeczen_bez_tezy   INTEGER NOT NULL DEFAULT 0
);
"""

RX_NIEBEZPIECZNE = re.compile(r"[^\w\-.]+", re.UNICODE)


def czlon(etykieta: str | None) -> str:
    """Człon ścieżki węzła — czytelny, ale bez znaków rozbijających adres."""
    goly = RX_NIEBEZPIECZNE.sub("-", (etykieta or "brak").strip()).strip("-")
    return (goly or "brak")[:80]


class Budowniczy:
    """Zbiera liczniki w pamięci, potem zapisuje węzły jednym przejściem."""

    def __init__(self, db: sqlite3.Connection, drzewo: str) -> None:
        self.db = db
        self.drzewo = drzewo
        self.wezly: dict[str, dict] = {}

    def dolicz(self, sciezka_czlony: list[str], etykiety: list[str], poziomy: list[str],
               stan: str | None, adres: str | None = None,
               uwaga: str | None = None) -> None:
        """Dolicza jedną pozycję do węzła i do wszystkich jego przodków.

        Licznik rodzica jest sumą liczników dzieci — sprawdzenie z rozdz. 14.3
        (suma dzieci = licznik rodzica) wychodzi z konstrukcji, nie z osobnego
        przeliczenia.
        """
        sciezka = ""
        rodzic = None
        for glebokosc, czlon_sciezki in enumerate(sciezka_czlony):
            sciezka = f"{sciezka}/{czlon_sciezki}" if sciezka else czlon_sciezki
            wezel = self.wezly.get(sciezka)
            if wezel is None:
                wezel = {
                    "sciezka": sciezka, "drzewo": self.drzewo, "rodzic": rodzic,
                    "poziom": poziomy[glebokosc], "etykieta": etykiety[glebokosc],
                    "pozycji": 0, "z-teza": 0, "z-autoteza": 0, "bez-tezy": 0,
                    "adres": None, "uwaga": None,
                }
                self.wezly[sciezka] = wezel
            wezel["pozycji"] += 1
            if stan in STANY:
                wezel[stan] += 1
            if glebokosc == len(sciezka_czlony) - 1:
                if adres:
                    wezel["adres"] = adres
                if uwaga:
                    wezel["uwaga"] = uwaga
            rodzic = sciezka

    def zapisz(self) -> int:
        self.db.execute("DELETE FROM wezel WHERE drzewo = ?", (self.drzewo,))
        partia = [
            (w["sciezka"], w["drzewo"], w["rodzic"], w["poziom"], w["etykieta"], 0,
             w["pozycji"], w["z-teza"], w["z-autoteza"], w["bez-tezy"],
             w["adres"], w["uwaga"])
            for w in self.wezly.values()
        ]
        for poczatek in range(0, len(partia), 20000):
            self.db.executemany(
                "INSERT OR REPLACE INTO wezel VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                partia[poczatek:poczatek + 20000])
        self.db.commit()
        return len(partia)


# ───────────────────────────── drzewo orzecznictwa ──────────────────────────


def mapa_sadow() -> dict[str, tuple[str | None, str | None]]:
    """Nazwa sądu → (apelacja, okręg) z `drzewo-sadow.json`.

    Apelacja i okręg to nie osobne pola źródła, tylko **położenie sądu w drzewie
    sądownictwa**: przodek szczebla apelacyjnego i przodek szczebla okręgowego.
    """
    drzewo = wspolne.wczytaj_json(wspolne.P_SADY, [])
    wynik: dict[str, tuple[str | None, str | None]] = {}

    def zejdz(wezel: dict, apelacja: str | None, okreg: str | None) -> None:
        nazwa = wezel.get("nazwa")
        szczebel = (wezel.get("szczebel") or "").lower()
        if szczebel == "apelacyjny":
            apelacja = nazwa
        elif szczebel == "okregowy":
            okreg = nazwa
        if nazwa:
            wynik[nazwa] = (apelacja, okreg)
        for dziecko in wezel.get("podlegle") or []:
            zejdz(dziecko, apelacja, okreg)

    for korzen in drzewo if isinstance(drzewo, list) else []:
        zejdz(korzen, None, None)
    return wynik


def buduj_orzecznictwo(db: sqlite3.Connection) -> None:
    start = time.time()
    sady = mapa_sadow()
    print(f"  sądów z położeniem w drzewie: {len(sady):,}".replace(",", " "), flush=True)

    b = Budowniczy(db, "orzecznictwo")
    przetworzonych = 0
    for organ, sad, wydzial, data, data_pewna, stan in db.execute(
            "SELECT organ, sad, wydzial, data, data_pewna, stan_tezy FROM orzeczenie"):
        organ = organ or "inny"
        apelacja, okreg = sady.get(sad or "", (None, None))

        czlony = [czlon(organ)]
        etykiety = [organ]
        poziomy = ["organ"]

        if sad:
            if apelacja:
                czlony.append(czlon(apelacja))
                etykiety.append(apelacja)
                poziomy.append("apelacja")
            if okreg:
                czlony.append(czlon(okreg))
                etykiety.append(okreg)
                poziomy.append("okreg")
            czlony.append(czlon(sad))
            etykiety.append(sad)
            poziomy.append("sad")
            if wydzial:
                czlony.append(czlon(str(wydzial)))
                etykiety.append(str(wydzial))
                poziomy.append("wydzial")
        else:
            # Orzeczenie z pustym sądem nie znika z drzewa — ma własny węzeł.
            czlony.append("sad-nieustalony")
            etykiety.append("sąd nieustalony")
            poziomy.append("sad")

        if data_pewna and data:
            rocznik = str(data)[:4]
            czlony.append(rocznik)
            etykiety.append(rocznik)
        else:
            czlony.append("data-niepewna")
            etykiety.append("data niepewna")
        poziomy.append("rocznik")

        b.dolicz(czlony, etykiety, poziomy, stan)
        przetworzonych += 1
        if przetworzonych % 500_000 == 0:
            print(f"  orzeczeń {przetworzonych:,}".replace(",", " "), flush=True)

    wezlow = b.zapisz()
    print(f"  węzłów drzewa orzecznictwa: {wezlow:,}".replace(",", " "), flush=True)
    zapisz_metryke(db, "drzewo-orzecznictwa", wezlow, time.time() - start)


# ─────────────────────────────── drzewo aktów ───────────────────────────────


def buduj_akty(db: sqlite3.Connection) -> None:
    start = time.time()
    b = Budowniczy(db, "akty")
    przetworzonych = 0
    for eli, skrot, tytul, typ, dziedzina, powod in db.execute(
            "SELECT eli, skrot, tytul, typ, dziedzina, powod_braku_tekstu FROM akt"):
        galaz = dziedzina if dziedzina and dziedzina != "_nieprzypisane" else None
        czlony = [czlon(galaz) if galaz else "bez-przypisanej-galezi"]
        etykiety = [galaz or "bez przypisanej gałęzi"]
        poziomy = ["galaz"]
        rodzaj = typ or "bez rodzaju"
        czlony.append(czlon(rodzaj))
        etykiety.append(rodzaj)
        poziomy.append("rodzaj")
        czlony.append(czlon(eli))
        etykiety.append(tytul or eli)
        poziomy.append("akt")
        # Akt bez tekstu zostaje w drzewie z etykietą powodu braku (rozdz. 14.1).
        b.dolicz(czlony, etykiety, poziomy, None,
                 adres=f"/akty/{eli}", uwaga=powod)
        przetworzonych += 1
    wezlow = b.zapisz()
    print(f"  węzłów drzewa aktów: {wezlow:,} (aktów {przetworzonych:,})"
          .replace(",", " "), flush=True)
    zapisz_metryke(db, "drzewo-aktow", wezlow, time.time() - start)


# ──────────────────────── przekrój stanu tez na jednostce ───────────────────


def buduj_przekroje(db: sqlite3.Connection) -> None:
    """Liczniki stanu tez na jednostce i na akcie — rozdz. 14.3.

    Dla jednostki: liczba orzeczeń z tym przepisem głównym w trzech stanach.
    Dla aktu: suma po jednostkach plus liczba jednostek redakcyjnych.
    """
    start = time.time()
    db.execute("DELETE FROM jednostka_przekroj")
    db.execute("DELETE FROM akt_przekroj")

    klucz_stan: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"z-teza": 0, "z-autoteza": 0, "bez-tezy": 0})
    for skrot, numer, stan, ile in db.execute(
            """SELECT p.akt_skrot, p.numer_norm, o.stan_tezy, count(*)
               FROM przepis_glowny p JOIN orzeczenie o ON o.nr = p.nr
               GROUP BY p.akt_skrot, p.numer_norm, o.stan_tezy"""):
        if skrot and numer:
            klucz_stan[(skrot, numer)][stan] = ile
    print(f"  kluczy przepisu głównego: {len(klucz_stan):,}".replace(",", " "), flush=True)

    partia: list[tuple] = []
    po_akcie: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
    for jid, skrot, numer, eli in db.execute(
            "SELECT id, akt_skrot, numer_norm, eli FROM jednostka WHERE historyczna = 0"):
        stany = klucz_stan.get((skrot, numer)) if skrot and numer else None
        z_teza = stany["z-teza"] if stany else 0
        z_auto = stany["z-autoteza"] if stany else 0
        bez = stany["bez-tezy"] if stany else 0
        razem = z_teza + z_auto + bez
        partia.append((jid, razem, z_teza, z_auto, bez))
        if eli:
            pozycja = po_akcie[eli]
            pozycja[0] += 1
            pozycja[1] += razem
            pozycja[2] += z_teza
            pozycja[3] += z_auto
            pozycja[4] += bez
        if len(partia) >= 20000:
            db.executemany("INSERT OR REPLACE INTO jednostka_przekroj VALUES (?,?,?,?,?)",
                           partia)
            partia.clear()
    if partia:
        db.executemany("INSERT OR REPLACE INTO jednostka_przekroj VALUES (?,?,?,?,?)", partia)

    db.executemany(
        "INSERT OR REPLACE INTO akt_przekroj VALUES (?,?,?,?,?,?)",
        [(eli, p[0], p[1], p[2], p[3], p[4]) for eli, p in po_akcie.items()],
    )
    db.commit()

    # Licznik stanu tez wchodzi też na węzły drzewa aktów — przekrój ma być
    # dostępny „na każdej jednostce drzewa aktów" (rozdz. 14.3).
    db.execute("CREATE INDEX IF NOT EXISTS wezel_adres ON wezel(adres_trwaly)")
    db.executemany(
        """UPDATE wezel SET pozycji_z_teza = ?, pozycji_z_autoteza = ?,
                            pozycji_bez_tezy = ?
           WHERE drzewo = 'akty' AND adres_trwaly = ?""",
        [(p[2], p[3], p[4], f"/akty/{eli}") for eli, p in po_akcie.items()],
    )
    db.commit()

    # Zwinięcie w górę: rodzaj aktu, potem gałąź. Bez tego przekrój stanu tez
    # kończyłby się na akcie, a plan wymaga go na każdym węźle drzewa.
    for poziom in ("rodzaj", "galaz"):
        db.execute(
            """UPDATE wezel SET
                 pozycji_z_teza = (SELECT coalesce(sum(d.pozycji_z_teza), 0)
                                   FROM wezel d WHERE d.rodzic = wezel.sciezka),
                 pozycji_z_autoteza = (SELECT coalesce(sum(d.pozycji_z_autoteza), 0)
                                       FROM wezel d WHERE d.rodzic = wezel.sciezka),
                 pozycji_bez_tezy = (SELECT coalesce(sum(d.pozycji_bez_tezy), 0)
                                     FROM wezel d WHERE d.rodzic = wezel.sciezka)
               WHERE drzewo = 'akty' AND poziom = ?""",
            (poziom,),
        )
        db.commit()
    zapisz_metryke(db, "przekroj-stanu-tez", len(po_akcie), time.time() - start)


def sprawdz(db: sqlite3.Connection) -> None:
    """Sprawdzenie z rozdz. 14.3 — sumy liczników muszą się domykać."""
    print("\n— sprawdzenie (rozdz. 14.3) —", flush=True)
    orzeczen = db.execute("SELECT count(*) FROM orzeczenie").fetchone()[0]
    korzenie = db.execute(
        """SELECT coalesce(sum(pozycji), 0), coalesce(sum(pozycji_z_teza), 0),
                  coalesce(sum(pozycji_z_autoteza), 0), coalesce(sum(pozycji_bez_tezy), 0)
           FROM wezel WHERE drzewo = 'orzecznictwo' AND rodzic IS NULL""").fetchone()
    suma_stanow = korzenie[1] + korzenie[2] + korzenie[3]
    print(f"  orzeczeń w indeksie:          {orzeczen:,}".replace(",", " "))
    print(f"  suma korzeni drzewa:          {korzenie[0]:,}".replace(",", " "))
    print(f"  suma trzech stanów w korzeniach: {suma_stanow:,}".replace(",", " "))
    print(f"  domyka się: {'TAK' if orzeczen == korzenie[0] == suma_stanow else 'NIE'}")

    niezgodne = 0
    sprawdzonych = 0
    for sciezka, pozycji in db.execute(
            "SELECT sciezka, pozycji FROM wezel WHERE drzewo = 'orzecznictwo' "
            "ORDER BY random() LIMIT 100"):
        dzieci = db.execute(
            "SELECT coalesce(sum(pozycji), 0) FROM wezel WHERE rodzic = ?",
            (sciezka,)).fetchone()[0]
        if dzieci:
            sprawdzonych += 1
            if dzieci != pozycji:
                niezgodne += 1
    print(f"  100 losowych węzłów: z dziećmi {sprawdzonych}, niezgodnych {niezgodne}")


ETAPY = {
    "orzecznictwo": buduj_orzecznictwo,
    "akty": buduj_akty,
    "przekroje": buduj_przekroje,
}


def main() -> int:
    p = argparse.ArgumentParser(description="Węzły drzew repozytorium z licznikami.")
    p.add_argument("--etap", action="append", choices=list(ETAPY))
    p.add_argument("--bez-sprawdzenia", action="store_true")
    a = p.parse_args()
    if not BAZA.exists():
        sys.exit(f"Brak indeksu usługi ({BAZA}). Uruchom najpierw "
                 "python -m uslugi.zapytania.buduj_indeksy")
    db = sqlite3.connect(BAZA)
    db.executescript(SCHEMAT)
    for nazwa in a.etap or list(ETAPY):
        print(f"\n=== drzewo/etap {nazwa} ===", flush=True)
        ETAPY[nazwa](db)
    if not a.bez_sprawdzenia:
        sprawdz(db)
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
