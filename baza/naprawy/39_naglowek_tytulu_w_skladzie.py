#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Przywrócenie nagłówka tytułowego plikom składu wziętym z HTML-a ELI.

Parser HTML-a rejestru składa tekst z samych jednostek redakcyjnych, więc plik
odtworzony z postaci HTML zaczyna się od pierwszego przepisu i nie niesie
tytułu aktu. Plik składu ma czytać się jak tekst ogłoszony, a tytuł jest jego
częścią — bez niego wyszukiwanie pełnotekstowe nie trafia aktu po nazwie.

Bieg dokłada tytuł wydawcy z `akty.akt.tytul` jako pierwszy wiersz tam, gdzie
w treści go nie ma. Materiał: pozycje zapisane w `POCHODZENIE-v2.tsv` przez
bieg `sklad-zrodlem-prawdy-2026-09-16` z pewnością `z-wydawcy`.

Zapis addytywny: poprzednie brzmienie do `baza/robocze/<bieg>/` (jeśli kopii
jeszcze nie ma), dopisek w `POCHODZENIE-v2.tsv`, wpis w dzienniku biegów.

Tryby: probe | dopisz
"""
import csv
import datetime as dt
import os
import re
import shutil
import sys

import psycopg
from psycopg.types.json import Jsonb

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE-v2.tsv"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
BIALE = re.compile(r"\s+")
ZAGLEBIE = 2000


def zwarty(tekst: str) -> str:
    return BIALE.sub(" ", tekst).lower()


def pozycje_z_wydawcy() -> list[tuple[str, str]]:
    """(adres ELI, ścieżka pliku składu) dla plików wziętych od wydawcy."""
    wynik = []
    with open(POCHODZENIE, encoding="utf-8") as f:
        for wiersz in csv.DictReader(f, delimiter="\t"):
            if wiersz.get("uwaga") != BIEG or wiersz.get("pewnosc") != "z-wydawcy":
                continue
            galaz, rok, poz = wiersz["plik"][:-4].split("_")
            pub = "DU" if galaz == "DzU" else galaz
            wynik.append((f"{pub}/{rok}/{poz}",
                          os.path.join(KORZEN, wiersz["sciezka_skladu"])))
    return wynik


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    material = pozycje_z_wydawcy()
    tytuly = dict(con.execute(
        "SELECT eli, tytul FROM akty.akt WHERE eli = ANY(%s)",
        ([e for e, _ in material],)))

    licznik = {"dopisany": 0, "tytul-juz-w-tresci": 0,
               "brak-tytulu-w-bazie": 0, "brak-pliku": 0}
    dopisane = []
    czas = dt.datetime.now().replace(microsecond=0).isoformat()

    for eli, plik in material:
        if not os.path.exists(plik):
            licznik["brak-pliku"] += 1
            continue
        tytul = (tytuly.get(eli) or "").strip()
        if not tytul:
            licznik["brak-tytulu-w-bazie"] += 1
            continue
        with open(plik, encoding="utf-8", errors="replace") as f:
            tresc = f.read()
        porownanie = zwarty(tytul).rstrip(". ")[:60]
        if porownanie and porownanie in zwarty(tresc[:ZAGLEBIE]):
            licznik["tytul-juz-w-tresci"] += 1
            continue
        licznik["dopisany"] += 1
        if tryb == "dopisz":
            cel = os.path.join(COFNIECIE, os.path.relpath(plik, KORZEN))
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            if not os.path.exists(cel):
                shutil.copy2(plik, cel)
            with open(plik, "w", encoding="utf-8") as f:
                f.write(f"{tytul}\n\n{tresc.lstrip()}")
        dopisane.append((os.path.basename(plik), plik))

    for nazwa, ile in licznik.items():
        print(f"{nazwa:22s} {ile:>6d}")
    if tryb != "dopisz":
        print("\ntryb próbny — nic nie zapisano")
        return

    with open(POCHODZENIE, "a", encoding="utf-8") as f:
        for nazwa, plik in dopisane:
            galaz = os.path.relpath(plik, SKLAD).split(os.sep)[0]
            f.write("\t".join((nazwa, galaz, os.path.relpath(plik, KORZEN),
                               "akty.akt.tytul", "dopisanie naglowka tytulu",
                               czas, "naglowek-z-tytulu-wydawcy", BIEG)) + "\n")
    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/39_naglowek_tytulu_w_skladzie.py", czas,
         len(material), licznik["dopisany"],
         licznik["brak-tytulu-w-bazie"] + licznik["brak-pliku"],
         Jsonb({"licznik": licznik,
                "opis": "dopisanie tytulu wydawcy do plikow wzietych z HTML-a ELI",
                "cofniecie": os.path.relpath(COFNIECIE, KORZEN)})),
    )
    con.commit()
    print(f"\ndopisanych nagłówków: {licznik['dopisany']}")


if __name__ == "__main__":
    main()
