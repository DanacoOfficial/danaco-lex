#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Naprawa plików składu, które niosą sam tytuł aktu i nic więcej.

Wada wychodzi inną drogą niż rozjazd skład–baza: potok wydobycia zapisał sam
nagłówek i urwał, więc **obie strony są krótkie naraz** i porównanie md5 ich nie
odróżnia od zgodności. Wykaz z kontroli składu:
`kontrola/sklad-centralne-ponizej-progu-20260916.txt`.

Kolejność źródeł bez zmian wobec kroku 36: postać HTML rejestru ELI, bufor PDF
wydawcy, wcześniejsze wydobycie (`eli-O-tekst`, `eli-O-ocr`). Treści z bazy nie
bierzemy — baza ma tu tę samą urwaną postać.

Kandydat wchodzi, gdy niesie co najmniej półtora raza więcej treści niż plik
zastany i przekracza próg 400 znaków niebiałych — poniżej tego progu byłby
kolejnym nagłówkiem, nie treścią aktu.

Zapis addytywny: poprzednie brzmienie pliku do `baza/robocze/<bieg>/`,
pochodzenie do `POCHODZENIE-v2.tsv`, wpis w `wspolne.dziennik_biegow`.

Tryby: probe | napraw
"""
import datetime as dt
import importlib
import os
import shutil
import sys

import psycopg
from psycopg.types.json import Jsonb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
krok36 = importlib.import_module("36_sklad_z_wydawcy")

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE-v2.tsv"
WYKAZ_WEJSCIA = f"{KORZEN}/kontrola/sklad-centralne-ponizej-progu-20260916.txt"
WYKAZ = f"{KORZEN}/kontrola/sklad-sam-tytul-20260916.tsv"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
PROG_NADWYZKI = 1.5
PROG_TRESCI = 400


def pozycje() -> list[tuple[str, str, str]]:
    """(adres ELI, ścieżka względna, ścieżka bezwzględna) z wykazu kontroli."""
    wynik = []
    with open(WYKAZ_WEJSCIA, encoding="utf-8") as f:
        for wiersz in f:
            wzgledna = wiersz.strip()
            if not wzgledna:
                continue
            galaz, rok, nazwa = wzgledna.split("/")
            pozycja = nazwa[:-4].split("_")[2]
            pub = "DU" if galaz == "DzU" else galaz
            wynik.append((f"{pub}/{rok}/{pozycja}", wzgledna,
                          f"{SKLAD}/{wzgledna}"))
    return wynik


def pliki_rozciete(con: psycopg.Connection) -> set[str]:
    """Pliki, które rozciął bieg rozcinania stron dziennika na pozycje.

    Ten bieg pracuje na tej samej gałęzi i ma mocniejsze kryterium poprawności:
    plik rozcięty niesie treść jednej pozycji, a nie odczyt całej strony.
    Jego rejestr jest kryterium pewnym — znacznik wady nie jest, bo bieg
    rozcinania zdejmuje go z aktów, które rozciął.
    """
    return {r[0] if os.path.isabs(r[0]) else os.path.join(KORZEN, r[0])
            for r in con.execute(
                "SELECT plik FROM naprawy.sklad_strony_przed_20260917")}


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    material = pozycje()
    rozciete = pliki_rozciete(con)
    licznik = {"naprawione": 0, "brak-zrodla": 0, "brak-pliku": 0}
    zrodla_uzyte: dict[str, int] = {}
    pochodzenie, wykaz = [], []
    czas = dt.datetime.now().replace(microsecond=0).isoformat()

    for eli, wzgledna, plik in material:
        if plik in rozciete:
            licznik["oddane-rozcieciu"] = licznik.get("oddane-rozcieciu", 0) + 1
            wykaz.append((eli, wzgledna, "plik-rozciety-cudzy-bieg", 0, 0))
            continue
        if not os.path.exists(plik):
            licznik["brak-pliku"] += 1
            wykaz.append((eli, wzgledna, "brak-pliku-skladu", 0, 0))
            continue
        with open(plik, encoding="utf-8", errors="replace") as f:
            obecny = f.read()
        miara = krok36.niebiale(obecny)
        pub, rok, pozycja = eli.split("/")

        najlepszy, najwieksza, opis = None, 0, None
        for nazwa, sciezka, postac in krok36.kandydaci(pub, rok, pozycja):
            try:
                tresc = krok36.tekst_kandydata(sciezka, postac)
            except Exception:
                continue
            if krok36.niebiale(tresc) > najwieksza:
                najlepszy, najwieksza = tresc, krok36.niebiale(tresc)
                opis = (nazwa, sciezka, krok36.NARZEDZIE[postac])

        if najlepszy is None or najwieksza < max(PROG_TRESCI, PROG_NADWYZKI * miara):
            licznik["brak-zrodla"] += 1
            wykaz.append((eli, wzgledna, "brak-zrodla-z-trescia", miara, najwieksza))
            continue

        licznik["naprawione"] += 1
        zrodla_uzyte[opis[0]] = zrodla_uzyte.get(opis[0], 0) + 1
        if tryb == "napraw":
            cel = os.path.join(COFNIECIE, os.path.relpath(plik, KORZEN))
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            if not os.path.exists(cel):
                shutil.copy2(plik, cel)
            with open(plik, "w", encoding="utf-8") as f:
                f.write(najlepszy if najlepszy.endswith("\n") else najlepszy + "\n")
        pochodzenie.append((os.path.basename(plik), wzgledna.split("/")[0],
                            os.path.relpath(plik, KORZEN),
                            os.path.relpath(opis[1], KORZEN), opis[2], czas,
                            "z-wydawcy-plik-sam-tytul", BIEG))
        wykaz.append((eli, wzgledna, f"naprawione-z-{opis[0]}", miara, najwieksza))

    for nazwa, ile in licznik.items():
        print(f"{nazwa:16s} {ile:>5d}")
    print("źródła użyte:", zrodla_uzyte)
    if tryb != "napraw":
        print("\ntryb próbny — nic nie zapisano")
        return

    with open(POCHODZENIE, "a", encoding="utf-8") as f:
        for w in pochodzenie:
            f.write("\t".join(w) + "\n")
    with open(WYKAZ, "w", encoding="utf-8") as f:
        f.write("eli\tplik_skladu\trozstrzygniecie\tznakow_przed\tznakow_po\n")
        for w in wykaz:
            f.write("\t".join(str(x) for x in w) + "\n")
    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/42_sklad_sam_tytul.py", czas, len(material),
         licznik["naprawione"], licznik["brak-zrodla"] + licznik["brak-pliku"],
         Jsonb({"licznik": licznik, "zrodla": zrodla_uzyte,
                "opis": "naprawa plikow skladu niosacych sam tytul aktu",
                "cofniecie": os.path.relpath(COFNIECIE, KORZEN),
                "wykaz": os.path.relpath(WYKAZ, KORZEN)})),
    )
    con.commit()
    print(f"\nnaprawionych plików: {licznik['naprawione']}")
    print(f"wykaz: {WYKAZ}")


if __name__ == "__main__":
    main()
