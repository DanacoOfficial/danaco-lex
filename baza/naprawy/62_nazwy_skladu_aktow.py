#!/usr/bin/env python3
"""Jeden schemat nazw w składzie aktów: <publikator>_<rok>_<pozycja>.txt, bez zer wiodących.

Decyzja Operatora z 19.09.2026. Zmienia wyłącznie nazwy plików, nigdy treść:
  dzienniki wojewódzkie, resortowe, urzędów centralnych, Dz.U., M.P.:
      pozycja bez zer (`_2025_01853` → `_2025_1853`, `_2011_124-01472` → `_2011_124-1472`);
      siedmiocyfrowe identyfikatory rejestru ELI starych roczników M.P. zostają (decyzja 50);
  prawo UE: CELEX na miejscu pozycji (`2016/32016R0679.txt` → `DzUrzUE_2016_32016R0679.txt`).

Nazwa docelowa już zajęta = kolizja: plik zostaje nietknięty i trafia do wykazu.
Rejestr `naprawy.nazwy_skladu_aktow_20260919` (katalog, stara, nowa) pozwala cofnąć.

    python-lex baza/naprawy/62_nazwy_skladu_aktow.py --na-sucho
    python-lex baza/naprawy/62_nazwy_skladu_aktow.py --wykonaj
    python-lex baza/naprawy/62_nazwy_skladu_aktow.py --cofnij
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla" / "akty"
GALEZIE = ("DzU", "MP", "DzUrzWoj", "DzUrzMin", "DzUrzCentr", "DzUrzUE", "SamorzadZaw")
WYKAZY = ("POCHODZENIE.tsv", "POCHODZENIE-v2.tsv", "KWARANTANNA.tsv")
REJESTR = "naprawy.nazwy_skladu_aktow_20260919"
KOSZ = "/danaco/programy/bin/rm"

RX_POLSKA = re.compile(r"^(?P<pub>[A-Za-z]+(?:-[a-z0-9-]+)?)_(?P<rok>\d{4})_(?P<poz>\d+(?:-\d+)?)\.txt$")
RX_ELI_MP = re.compile(r"^MP_\d{4}_\d{7}\.txt$")


def bez_zer(pozycja: str) -> str:
    return "-".join(str(int(czesc)) for czesc in pozycja.split("-"))


def nowa_nazwa(galaz: str, rok_katalogu: str, nazwa: str) -> str | None:
    if galaz == "DzUrzUE":
        return None if nazwa.startswith("DzUrzUE_") else f"DzUrzUE_{rok_katalogu}_{nazwa}"
    if RX_ELI_MP.match(nazwa):
        return None
    m = RX_POLSKA.match(nazwa)
    if not m:
        return None
    nowa = f"{m['pub']}_{m['rok']}_{bez_zer(m['poz'])}.txt"
    return None if nowa == nazwa else nowa


def plan() -> tuple[list[tuple[str, str, str]], list[str], list[str], Counter]:
    zmiany, kolizje, poza_wzorcem, liczby = [], [], [], Counter()
    for galaz in GALEZIE:
        for katalog, _, pliki in os.walk(SKLAD / galaz):
            rok = Path(katalog).name
            zajete = set(pliki)
            docelowe: set[str] = set()
            for nazwa in pliki:
                if not nazwa.endswith(".txt") or nazwa == "_puste.txt":
                    continue
                liczby[galaz, "plikow"] += 1
                nowa = nowa_nazwa(galaz, rok, nazwa)
                wzgledny = os.path.relpath(katalog, SKLAD)
                if nowa is None:
                    if galaz != "DzUrzUE" and not RX_POLSKA.match(nazwa) and not RX_ELI_MP.match(nazwa):
                        poza_wzorcem.append(f"{wzgledny}/{nazwa}")
                    continue
                if nowa in zajete or nowa in docelowe:
                    kolizje.append(f"{wzgledny}/{nazwa} → {nowa}")
                    continue
                docelowe.add(nowa)
                zmiany.append((wzgledny, nazwa, nowa))
                liczby[galaz, "zmian"] += 1
    return zmiany, kolizje, poza_wzorcem, liczby


def przepisz_wykazy(mapa: dict[str, str]) -> None:
    for nazwa in WYKAZY:
        sciezka = ROBOCZE / "akty" / nazwa
        if not sciezka.exists():
            continue
        kopia = sciezka.with_name(sciezka.stem + ".przed-62" + sciezka.suffix)
        shutil.copy2(sciezka, kopia)
        zmienionych = 0
        tymczasowy = sciezka.with_suffix(".tmp")
        with sciezka.open(encoding="utf-8") as we, tymczasowy.open("w", encoding="utf-8") as wy:
            for linia in we:
                pola = linia.rstrip("\n").split("\t")
                for i, pole in enumerate(pola):
                    baza_nazwy = pole.rsplit("/", 1)
                    if baza_nazwy[-1] in mapa:
                        baza_nazwy[-1] = mapa[baza_nazwy[-1]]
                        pola[i] = "/".join(baza_nazwy)
                        zmienionych += 1
                wy.write("\t".join(pola) + "\n")
        os.replace(tymczasowy, sciezka)
        subprocess.run([KOSZ, str(kopia)], check=True)
        print(f"  wykaz {nazwa}: podmienionych nazw {zmienionych}")


def wykonaj(zmiany: list[tuple[str, str, str]]) -> None:
    with psycopg.connect(DSN) as c:
        c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (
                        katalog text NOT NULL, stara text NOT NULL, nowa text NOT NULL,
                        zapisano timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (katalog, stara))""")
        with c.cursor().copy(f"COPY {REJESTR} (katalog, stara, nowa) FROM STDIN") as kopia:
            for wiersz in zmiany:
                kopia.write_row(wiersz)
    przeniesiono = 0
    for katalog, stara, nowa in zmiany:
        os.rename(SKLAD / katalog / stara, SKLAD / katalog / nowa)
        przeniesiono += 1
        if przeniesiono % 200_000 == 0:
            print(f"  … {przeniesiono}", flush=True)
    print(f"przemianowano: {przeniesiono}")
    przepisz_wykazy({stara: nowa for _, stara, nowa in zmiany})


def cofnij() -> None:
    with psycopg.connect(DSN) as c:
        wiersze = c.execute(f"SELECT katalog, stara, nowa FROM {REJESTR}").fetchall()
    cofnieto = 0
    for katalog, stara, nowa in wiersze:
        cel, zrodlo = SKLAD / katalog / stara, SKLAD / katalog / nowa
        if zrodlo.exists() and not cel.exists():
            os.rename(zrodlo, cel)
            cofnieto += 1
    przepisz_wykazy({nowa: stara for _, stara, nowa in wiersze})
    print(f"cofnięto: {cofnieto} z {len(wiersze)}")


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    g.add_argument("--cofnij", action="store_true")
    w = a.parse_args()
    if w.cofnij:
        cofnij()
        return 0
    zmiany, kolizje, poza_wzorcem, liczby = plan()
    for galaz in GALEZIE:
        print(f"{galaz:12s} plików {liczby[galaz, 'plikow']:>9}   do zmiany nazwy {liczby[galaz, 'zmian']:>9}")
    print(f"razem do zmiany: {len(zmiany)}   kolizji: {len(kolizje)}   poza wzorcem: {len(poza_wzorcem)}")
    for k in kolizje[:20]:
        print("  kolizja:", k)
    for p in poza_wzorcem[:20]:
        print("  poza wzorcem:", p)
    for katalog, stara, nowa in zmiany[:: max(1, len(zmiany) // 8)][:8]:
        print(f"  przykład: {katalog}/{stara} → {nowa}")
    if w.wykonaj:
        wykonaj(zmiany)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
