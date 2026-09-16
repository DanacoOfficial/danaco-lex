#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Poprawka doboru źródła w krokach 36 i 39 — zapowiedź nie wygrywa z treścią.

Krok 36 brał postać wydawcy, ilekroć niosła więcej niż obecny plik składu.
Reguła jest za słaba: dla pozycji, którym rejestr ELI oddaje samą zapowiedź
(„Treść wyroku", „patrz oryginał"), zapowiedź bywa o kilkaset znaków dłuższa
od jeszcze uboższego pliku zastanego — i wygrywała z pełnym tekstem stojącym
w bazie. Przykład: **DU/2017/2001** — wyrok Trybunału Konstytucyjnego,
119 773 znaki w bazie wobec 3 072 w składzie; krok 36 wstawił postać HTML
o 3 452 znakach.

Reguła poprawiona: **postać wydawcy wchodzi tylko wtedy, gdy nie jest istotnie
uboższa od treści, którą pod tą samą pozycją niesie baza** (próg 95 % znaków).
Poniżej progu rozstrzyga to, czym jest wiersz bazy:

- treść tej pozycji (postać `tekst ogloszony` albo znacznik
  `tekst-z-eli-T-nie-tekst-jednolity`) → plik odtwarzamy z bazy;
- późniejsze wydanie scalone → postać wydawcy zostaje, bo wydania mieszać nie
  wolno; pozycja idzie do wykazu jako niedomknięta.

Objętość bazy sprzed biegu bierzemy z pomiaru `rozjazd-sklad-baza-20260916.tsv`,
bo sam wiersz mógł już zostać przepisany krokiem 38. Treść bierzemy z dziennika
odwrotu kroku 38 wszędzie tam, gdzie ten krok wiersz już ruszył — inaczej
przepisalibyśmy do pliku tę samą zapowiedź, którą krok 38 z pliku wczytał.
Z bazy czytamy tylko wiersze nietknięte.

Tryby: probe | popraw
"""
import csv
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

import psycopg
from psycopg.types.json import Jsonb

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE-v2.tsv"
ROZJAZD = f"{KORZEN}/kontrola/rozjazd-sklad-baza-20260916.tsv"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
ODWROT = f"{COFNIECIE}/baza-przed.jsonl.zst"
WYKAZ = f"{KORZEN}/kontrola/sklad-wybor-zrodla-poprawka-20260916.tsv"
PROG = 0.95
WADA_ETYKIETY_ELI_T = "tekst-z-eli-T-nie-tekst-jednolity"
POSTACI_SCALONE = ("tekst jednolity", "tekst ujednolicony")


def sciezka_skladu(eli: str) -> str:
    pub, rok, poz = eli.split("/")
    kat = "DzU" if pub == "DU" else pub
    return f"{SKLAD}/{kat}/{rok}/{kat}_{rok}_{poz}.txt"


def pozycje_z_wydawcy() -> list[str]:
    """Adresy ELI, którym krok 36 dał treść z postaci wydawcy."""
    wynik = []
    with open(POCHODZENIE, encoding="utf-8") as f:
        for wiersz in csv.DictReader(f, delimiter="\t"):
            if wiersz.get("uwaga") != BIEG or wiersz.get("pewnosc") != "z-wydawcy":
                continue
            galaz, rok, poz = wiersz["plik"][:-4].split("_")
            wynik.append(f"{'DU' if galaz == 'DzU' else galaz}/{rok}/{poz}")
    return wynik


def objetosc_bazy_przed() -> dict[str, int]:
    """Znaki tekstu w bazie z pomiaru rozjazdu — stan sprzed tego biegu."""
    with open(ROZJAZD, encoding="utf-8") as f:
        return {f"{w['pub']}/{w['rok']}/{w['poz']}": int(w["znakow_baza"])
                for w in csv.DictReader(f, delimiter="\t")
                if w["znakow_baza"].isdigit()}


def teksty_z_odwrotu(potrzebne: set[str]) -> dict[str, str]:
    """Treść sprzed przepisania, z dziennika odwrotu kroku 38."""
    if not potrzebne or not os.path.exists(ODWROT):
        return {}
    wynik = {}
    with subprocess.Popen(["zstd", "-dc", ODWROT], stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as proces:
        for wiersz in proces.stdout:
            zapis = json.loads(wiersz)
            if zapis["eli"] in potrzebne:
                wynik[zapis["eli"]] = zapis["tekst"]
    return wynik


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    material = pozycje_z_wydawcy()
    objetosc = objetosc_bazy_przed()

    # Wiersze już przepisane krokiem 38 niosą treść z wadliwego pliku składu;
    # ich brzmienie sprzed zapisu stoi wyłącznie w dzienniku odwrotu.
    przepisane = {r[0] for r in con.execute(
        "SELECT a.eli FROM naprawy.akt_tekst_przed_20260916 r "
        "JOIN akty.akt a ON a.id = r.akt_id WHERE r.bieg = %s", (BIEG,))}

    stan = {}
    for eli, tekst, postac, wady in con.execute(
        "SELECT a.eli, t.tekst, t.postac, a.wady FROM akty.akt a "
        "LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id WHERE a.eli = ANY(%s)",
        (material,),
    ):
        stan[eli] = (tekst, postac, set(wady or ()))

    licznik = {"zostaje-postac-wydawcy": 0, "odtworzone-z-bazy": 0,
               "baza-niesie-inne-wydanie": 0, "brak-tresci-bazy": 0,
               "brak-pliku": 0}
    do_poprawy, wykaz = [], []

    for eli in material:
        plik = sciezka_skladu(eli)
        if not os.path.exists(plik):
            licznik["brak-pliku"] += 1
            continue
        with open(plik, encoding="utf-8", errors="replace") as f:
            obecny = f.read()
        if len(obecny) >= PROG * objetosc.get(eli, 0):
            licznik["zostaje-postac-wydawcy"] += 1
            continue
        tekst, postac, wady = stan.get(eli, (None, None, set()))
        if eli in przepisane:
            tekst = None
        if postac in POSTACI_SCALONE and WADA_ETYKIETY_ELI_T not in wady:
            licznik["baza-niesie-inne-wydanie"] += 1
            wykaz.append((eli, "baza-niesie-inne-wydanie", len(obecny),
                          objetosc.get(eli, 0)))
            continue
        do_poprawy.append((eli, plik, tekst))

    brakujace = {eli for eli, _, tekst in do_poprawy if not tekst}
    z_odwrotu = teksty_z_odwrotu(brakujace)

    gotowe = []
    for eli, plik, tekst in do_poprawy:
        tresc = tekst or z_odwrotu.get(eli)
        if not tresc:
            licznik["brak-tresci-bazy"] += 1
            wykaz.append((eli, "wiersz-bazy-usuniety-tresci-brak", 0,
                          objetosc.get(eli, 0)))
            continue
        licznik["odtworzone-z-bazy"] += 1
        gotowe.append((eli, plik, tresc))

    for nazwa, ile in licznik.items():
        print(f"{nazwa:26s} {ile:>6d}")
    if tryb != "popraw":
        print("\ntryb próbny — nic nie zapisano")
        return

    czas = dt.datetime.now().replace(microsecond=0).isoformat()
    for eli, plik, tresc in gotowe:
        cel = os.path.join(COFNIECIE, os.path.relpath(plik, KORZEN))
        os.makedirs(os.path.dirname(cel), exist_ok=True)
        if not os.path.exists(cel):
            shutil.copy2(plik, cel)
        with open(plik, "w", encoding="utf-8") as f:
            f.write(tresc if tresc.endswith("\n") else tresc + "\n")
        wykaz.append((eli, "odtworzone-z-bazy", len(tresc), objetosc.get(eli, 0)))

    with open(POCHODZENIE, "a", encoding="utf-8") as f:
        for eli, plik, _ in gotowe:
            galaz = os.path.relpath(plik, SKLAD).split(os.sep)[0]
            f.write("\t".join((os.path.basename(plik), galaz,
                               os.path.relpath(plik, KORZEN), "akty.akt_tekst",
                               "odczyt z bazy", czas, "odtworzone-z-bazy",
                               BIEG)) + "\n")
    with open(WYKAZ, "w", encoding="utf-8") as f:
        f.write("eli\trozstrzygniecie\tznakow_po\tznakow_bazy_przed\n")
        for w in wykaz:
            f.write("\t".join(str(x) for x in w) + "\n")
    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/40_popraw_wybor_zrodla.py", czas, len(material),
         licznik["odtworzone-z-bazy"],
         licznik["baza-niesie-inne-wydanie"] + licznik["brak-tresci-bazy"],
         Jsonb({"licznik": licznik,
                "opis": "poprawka doboru zrodla — zapowiedz nie wygrywa z trescia",
                "wykaz": os.path.relpath(WYKAZ, KORZEN)})),
    )
    con.commit()
    print(f"\npoprawionych plików: {licznik['odtworzone-z-bazy']}")
    print(f"wykaz: {WYKAZ}")


if __name__ == "__main__":
    main()
