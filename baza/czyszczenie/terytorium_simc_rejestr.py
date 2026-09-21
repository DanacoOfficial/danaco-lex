#!/usr/bin/env python3
"""Bieg: rejestr miejscowosci SIMC i gmina niejednoznaczna rozstrzygnieta trescia aktu.

Grupa "nazwa wskazuje kilka gmin, powiatu nie ma w tresci aktu" (5 943 pozycje) nie da
sie ruszyc powiatem - tylko 19 % takich aktow w ogole wymienia wyraz "powiat". Rozstrzyga
ja dopiero rejestr miejscowosci: solectwa, obreby i miejscowosci wymienione w uchwale
naleza do jednej z gmin-kandydatek.

Tabela `prawo_miejscowe_budowa.miejscowosc` istniala i byla pusta. Bieg wczytuje do niej
urzedowy rejestr SIMC z katalogu biegow (`baza/miejsca.py`), a potem rozstrzyga kolejke.

Reguly rozstrzygania:

* kandydaci brani sa z powodu sprzed biegu v2, ktory wymienia je z kodem TERC;
* liczy sie wylacznie miejscowosc ROZROZNIAJACA - nalezaca do dokladnie jednej gminy
  z kandydatow i o nazwie innej niz sama nazwa gminy (miejscowosc o nazwie gminy nie
  rozstrzyga niczego, bo to nazwa z naglowka aktu);
* wymagane sa co najmniej DWIE rozne miejscowosci rozrozniajace wskazujace te sama gmine.
  Przy jednej precyzja przegladu recznego wynosila 13/14 - nazwa miejscowosci bywa
  zwyklym wyrazem ("Zrodla finansowania" wobec miejscowosci Zrodla). Przy dwoch: 12/12.

Zapisy addytywne. Slady biegow v2, v3 i v4 nie sa ruszane; ten bieg dokłada `bieg_v5`,
`powod_przed_v5`, `droga_v5` oraz wiersze `akt_miejscowosc` ze znacznikiem biegu.
Cofniecie w calosci:

    UPDATE prawo_miejscowe_budowa.akt_miejscowy a SET jednostka_teryt = NULL,
           poziom_obowiazywania = NULL
      FROM prawo_miejscowe_budowa.akt_miejscowosc m
     WHERE m.akt_id = a.id AND m.bieg = '<bieg>';
    DELETE FROM prawo_miejscowe_budowa.akt_miejscowosc WHERE bieg = '<bieg>';
    DELETE FROM prawo_miejscowe_budowa.miejscowosc WHERE bieg = '<bieg>';
    UPDATE prawo_miejscowe_budowa.kolejka_reczna
       SET stan = 'otwarte', powod = szczegoly->>'powod_przed_v5',
           szczegoly = szczegoly - 'bieg_v5' - 'powod_przed_v5' - 'droga_v5' - 'miejscowosci_v5'
     WHERE szczegoly->>'bieg_v5' = '<bieg>';
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import glob
import importlib.util
import json
import os
import re

import psycopg

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = "prawo_miejscowe_budowa"
POLACZENIE = os.environ["DANACO_LEX_DSN"]
BIEG = "terytorium-simc-2026-09-16"
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", os.path.join(KORZEN, "baza", "miejsca.py"))
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)
# Rejestr SIMC (GUS) to dane odniesienia — katalog biegów, nie biblioteka.
KATALOG_TERYT = str(_miejsca.roboczy("teryt"))
GRUPA = "nazwa wskazuje kilka gmin, powiatu nie ma w treści aktu"
# Kandydaci wypisani w powodzie sprzed biegu v2: "Czarna (1801032), Czarna (1803032)".
WZ_KANDYDAT = re.compile(r"([A-ZŁŚŻŹĆÓĄĘŃ][^(),]*?)\s*\((\d{7})\)")
# Miejscowosc krotsza nie rozroznia - zbyt latwo trafia w zwykly wyraz.
MIN_NAZWY = 4
# Ile roznych miejscowosci rozrozniajacych musi wskazac te sama gmine.
PROG_MIEJSCOWOSCI = 2
OKNO_TEKSTU = 60000

POWOD_ZAWEZONY = ("nazwa wskazuje kilka gmin; w treści aktu nie ma dwóch miejscowości "
                  "rejestru SIMC rozróżniających kandydatów")
POWOD_SPRZECZNY = ("nazwa wskazuje kilka gmin; miejscowości w treści aktu wskazują "
                   "więcej niż jedną gminę z kandydatów")


def domyslny_simc() -> str:
    pliki = sorted(glob.glob(os.path.join(KATALOG_TERYT, "SIMC_Urzedowy_*.csv")))
    if not pliki:
        raise FileNotFoundError(f"brak rejestru SIMC w {KATALOG_TERYT}")
    return pliki[-1]


def wczytaj_simc(baza, sciezka: str) -> int:
    """Rejestr SIMC do tabeli `miejscowosc`. Gmina spoza rejestru TERC jest pomijana."""
    with baza.cursor() as kur:
        kur.execute(f"SELECT teryt FROM {S}.jednostka_terytorialna WHERE poziom = 'gmina'")
        gminy = {t for (t,) in kur.fetchall()}
    wiersze, pominiete = [], 0
    with open(sciezka, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            gmina = r["WOJ"] + r["POW"] + r["GMI"] + r["RODZ_GMI"]
            if gmina not in gminy:
                # Rejestr rozroznia w gminie miejsko-wiejskiej czesc miejska (4) i wiejska (5),
                # a tabela jednostek zna tylko sama gmine (3). Miejscowosc idzie do gminy.
                gmina = gmina[:6] + "3" if r["RODZ_GMI"] in ("4", "5") else gmina
            if gmina not in gminy:
                pominiete += 1
                continue
            wiersze.append((r["SYM"], r["SYMPOD"] or None, gmina, r["NAZWA"],
                            r["RM"] or None, r["STAN_NA"] or None, BIEG))
    with baza.cursor() as kur:
        kur.executemany(
            f"INSERT INTO {S}.miejscowosc (sym, sym_pod, gmina_teryt, nazwa, rodzaj_kod,"
            f" stan_na, bieg) VALUES (%s, %s, %s, %s, %s, %s, %s)"
            f" ON CONFLICT (sym) DO NOTHING", wiersze)
    baza.commit()
    print(f"SIMC wczytany: {len(wiersze)} miejscowosci, pominietych {pominiete}", flush=True)
    return len(wiersze)


class Rozroznianie:
    """Miejscowosci rozrozniajace gminy o tej samej nazwie."""

    def __init__(self, baza):
        self.wg_gminy: dict[str, set[tuple[str, str]]] = collections.defaultdict(set)
        with baza.cursor() as kur:
            kur.execute(f"SELECT gmina_teryt, nazwa, sym FROM {S}.miejscowosc")
            for gmina, nazwa, sym in kur:
                self.wg_gminy[gmina].add((nazwa, sym))

    def wskazania(self, kandydaci: list[tuple[str, str]], tekst: str) -> dict[str, list]:
        """Gmina -> lista (nazwa, sym) miejscowosci rozrozniajacych znalezionych w tekscie."""
        nazwy_gmin = {n for n, _ in kandydaci}
        teryty = [t for _, t in kandydaci]
        ile = collections.Counter()
        for teryt in teryty:
            for nazwa, _sym in self.wg_gminy.get(teryt, ()):
                ile[nazwa] += 1
        wynik: dict[str, list] = {}
        for teryt in teryty:
            znalezione = []
            for nazwa, sym in self.wg_gminy.get(teryt, ()):
                if ile[nazwa] != 1 or len(nazwa) < MIN_NAZWY or nazwa in nazwy_gmin:
                    continue
                if re.search(r"\b" + re.escape(nazwa) + r"\b", tekst):
                    znalezione.append((nazwa, sym))
            if len(znalezione) >= PROG_MIEJSCOWOSCI:
                wynik[teryt] = znalezione
        return wynik


POBIERZ = f"""
SELECT k.id, k.powod, k.szczegoly->>'powod_przed', a.id, left(t.tekst, {OKNO_TEKSTU})
  FROM {S}.kolejka_reczna k
  JOIN {S}.akt_miejscowy a ON a.klucz = k.klucz
  LEFT JOIN {S}.tekst_aktu t ON t.akt_id = a.id
 WHERE k.obszar = 'terytorium' AND k.stan = 'otwarte'
   AND k.powod = %s AND NOT (k.szczegoly ? 'bieg_v5')
 ORDER BY k.id
 LIMIT %s
"""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=500)
    p.add_argument("--limit", type=int)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--bez-wczytania", action="store_true", help="rejestr SIMC juz w bazie")
    a = p.parse_args()
    start = datetime.datetime.now(datetime.timezone.utc)

    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        miejscowosci = 0
        if not a.bez_wczytania and not a.na_sucho:
            miejscowosci = wczytaj_simc(baza, domyslny_simc())
        rozr = Rozroznianie(baza)
        licz: collections.Counter = collections.Counter()
        wejscie = 0
        while True:
            ile = a.partia if not a.limit else min(a.partia, a.limit - wejscie)
            if ile <= 0:
                break
            with baza.cursor() as kur:
                kur.execute(POBIERZ, (GRUPA, ile))
                wiersze = kur.fetchall()
            if not wiersze:
                break
            with baza.cursor() as kur:
                for kid, powod, powod_przed, akt_id, tekst in wiersze:
                    kandydaci = [(m.group(1).split(":")[-1].strip(), m.group(2))
                                 for m in WZ_KANDYDAT.finditer(powod_przed or "")]
                    if len(kandydaci) < 2:
                        licz["bez-kandydatow"] += 1
                        wskazania = {}
                    else:
                        wskazania = rozr.wskazania(kandydaci, tekst or "")
                    if len(wskazania) == 1:
                        teryt, miejsca = next(iter(wskazania.items()))
                        for _nazwa, sym in miejsca:
                            kur.execute(
                                f"INSERT INTO {S}.akt_miejscowosc (akt_id, sym, zrodlo, pewnosc)"
                                f" VALUES (%s, %s, 'tresc-aktu', 0.9)"
                                f" ON CONFLICT (akt_id, sym) DO NOTHING", (akt_id, sym))
                        kur.execute(
                            f"UPDATE {S}.akt_miejscowy SET jednostka_teryt = %s,"
                            f" poziom_obowiazywania = 'gmina' WHERE id = %s"
                            f"   AND jednostka_teryt IS NULL", (teryt, akt_id))
                        kur.execute(
                            f"UPDATE {S}.kolejka_reczna SET stan = 'rozstrzygniete',"
                            f" powod = %s, szczegoly = coalesce(szczegoly, '{{}}'::jsonb) || %s::jsonb"
                            f" WHERE id = %s",
                            (f"gmina rozstrzygnięta miejscowościami z rejestru SIMC: {teryt}",
                             json.dumps({"bieg_v5": BIEG, "powod_przed_v5": powod,
                                         "droga_v5": "simc-miejscowosci",
                                         "miejscowosci_v5": [n for n, _ in miejsca][:10]},
                                        ensure_ascii=False), kid))
                        licz["rozstrzygniete"] += 1
                    else:
                        nowy = POWOD_SPRZECZNY if len(wskazania) > 1 else POWOD_ZAWEZONY
                        kur.execute(
                            f"UPDATE {S}.kolejka_reczna SET powod = %s,"
                            f" szczegoly = coalesce(szczegoly, '{{}}'::jsonb) || %s::jsonb"
                            f" WHERE id = %s",
                            (nowy, json.dumps({"bieg_v5": BIEG, "powod_przed_v5": powod,
                                               "droga_v5": ("sprzeczne-wskazania" if wskazania
                                                            else "brak-miejscowosci")},
                                              ensure_ascii=False), kid))
                        licz["otwarte-sprzeczne" if wskazania else "otwarte-brak-miejscowosci"] += 1
            if a.na_sucho:
                baza.rollback()
            else:
                baza.commit()
            wejscie += len(wiersze)
            print(f"{wejscie}: {dict(licz)}", flush=True)
            if a.na_sucho:
                break

        metryka = {"bieg": BIEG, "miejscowosci_wczytanych": miejscowosci,
                   "prog_miejscowosci": PROG_MIEJSCOWOSCI, "licznik": dict(licz),
                   "rejestr": os.path.basename(domyslny_simc())}
        if not a.na_sucho:
            baza.execute(
                "INSERT INTO wspolne.dziennik_biegow"
                " (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)"
                " VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
                ("terytorium-simc", "baza/czyszczenie/terytorium_simc_rejestr.py", start,
                 wejscie, licz["rozstrzygniete"], wejscie - licz["rozstrzygniete"],
                 json.dumps(metryka, ensure_ascii=False)))
            baza.commit()
    print(json.dumps(metryka, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
