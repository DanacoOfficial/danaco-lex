#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Wczytanie tekstu ogłoszonego pod pozycję, pod którą leżało wydanie późniejsze.

Materiał zebrał krok 44. Ten krok zapisuje — do składu i do bazy — i robi to
addytywnie: przed każdym zapisem powstaje kopia.

Ustalenie kroku 44, które rozstrzyga los tekstu zdejmowanego: treść wierszy
o postaci `tekst jednolity` pochodzi z pliku `...L.pdf` rejestru ELI (postać
`T`), przypisanego do tej samej pozycji. **Nie jest to urzędowy tekst jednolity
ogłoszony obwieszczeniem** — nie ma własnej pozycji dziennika, bo jest
złożeniem rejestru. Rejestr ELI wykazuje obwieszczenie o tekście jednolitym
tylko dla nielicznych aktów tego materiału.

Wedle `dokumentacja/POSTACIE-TEKSTU.md` miejscem takiego brzmienia jest
`akty.akt_tekst_zlozony` z postacią `tekst ujednolicony (rejestr ELI)`.
Dlatego tekst nie ginie: przenosimy go tam, zanim wiersz w `akty.akt_tekst`
dostanie tekst ogłoszony.

Akty, którym wydawca postaci ogłoszonej nie oddaje, zostają z zawężonym
powodem i znacznikiem `pod-pozycja-lezy-wydanie-pozniejsze`.

Tryby: probka <ile> | pelny
"""
import csv
import datetime as dt
import hashlib
import os
import shutil
import sys

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE-v2.tsv"
BIEG = "tekst-ogloszony-pod-wydaniem-scalonym-2026-09-17"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
WYKAZ = f"{KORZEN}/kontrola/dociag-tekstu-ogloszonego-20260917.tsv"
SPRAWOZDANIE = f"{KORZEN}/kontrola/dociag-tekstu-ogloszonego-zapis-20260917.tsv"
REJESTR = "naprawy.dociag_ogloszony_przed_20260917"
POSTAC_POCHODNA = "tekst ujednolicony (rejestr ELI)"
ZNACZNIK = "pod-pozycja-lezy-wydanie-pozniejsze"
POWOD_OGLOSZONY = ("tekst wydania ogloszonego — stan biezacy rozstrzyga "
                   "lancuch nowelizacji")
PARTIA = 100

SCHEMAT_REJESTRU = f"""
CREATE TABLE IF NOT EXISTS {REJESTR} (
    akt_id          bigint PRIMARY KEY,
    eli             text NOT NULL,
    postac_przed    text NOT NULL,
    tekst_przed     text NOT NULL,
    znakow_przed    integer,
    md5_przed       text NOT NULL,
    stan_na_przed   date,
    powod_przed     text,
    zrodlo_przed    text,
    sposob_przed    text,
    biezacy_przed   boolean,
    plik_skladu     text,
    kopia_skladu    text,
    md5_skladu_przed text,
    md5_skladu_po   text,
    md5_po          text,
    znakow_po       integer,
    rozstrzygniecie text NOT NULL,
    bieg            text NOT NULL,
    zapisano        timestamptz NOT NULL DEFAULT now()
)
"""


def md5(tekst: str) -> str:
    return hashlib.md5(tekst.encode("utf-8")).hexdigest()


def niebiale(tekst: str) -> int:
    return sum(1 for znak in tekst if not znak.isspace())


def sciezka_skladu(pub: str, rok: str, poz: str) -> str:
    kat = "DzU" if pub == "DU" else pub
    return f"{SKLAD}/{kat}/{rok}/{kat}_{rok}_{poz}.txt"


def zachowaj(plik: str) -> str | None:
    """Kopia pliku składu przed zapisem — z zachowaniem układu ścieżek."""
    if not os.path.exists(plik):
        return None
    cel = os.path.join(COFNIECIE, os.path.relpath(plik, KORZEN))
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    if not os.path.exists(cel):
        shutil.copy2(plik, cel)
    return os.path.relpath(cel, KORZEN)


def wykaz() -> list[dict]:
    with open(WYKAZ, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probka"
    ile = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    con.execute(SCHEMAT_REJESTRU)
    con.commit()

    zrobione = {r[0] for r in con.execute(f"SELECT akt_id FROM {REJESTR}")}
    pomijane = {r[0] for r in con.execute(
        "SELECT akt_id FROM naprawy.sklad_strony_przed_20260917")}

    material = [w for w in wykaz()
                if int(w["akt_id"]) not in zrobione
                and int(w["akt_id"]) not in pomijane]
    if tryb == "probka":
        material = material[:ile]
    print(f"do zapisu: {len(material)} (zrobione wcześniej: {len(zrobione)})")

    czas = dt.datetime.now().replace(microsecond=0).isoformat()
    bieg_id = con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka, wynik) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (BIEG, "baza/naprawy/45_wczytaj_tekst_ogloszony.py", czas,
         psycopg.types.json.Jsonb({"opis": "wczytanie tekstu ogloszonego",
                                   "tryb": tryb}), "w toku")).fetchone()[0]
    con.commit()

    licznik = {"wczytany-tekst-ogloszony": 0, "brzmienie-przeniesione": 0,
               "brzmienie-juz-bylo": 0, "zawezony-powod": 0,
               "brak-wiersza-w-bazie": 0, "postac-juz-zmieniona": 0,
               "brak-pliku-tekstu": 0}
    sprawozdanie = []

    for numer, wiersz in enumerate(material, 1):
        akt_id = int(wiersz["akt_id"])
        eli = wiersz["eli"]
        pub, rok, poz = eli.split("/")
        plik_skladu = sciezka_skladu(pub, rok, poz)

        stary = con.execute(
            "SELECT postac, tekst, znakow, stan_na, powod_oceny, zrodlo_plik, "
            "       sposob_wydobycia, odpowiada_stanowi_biezacemu "
            "FROM akty.akt_tekst WHERE akt_id = %s FOR UPDATE", (akt_id,)).fetchone()
        if stary is None:
            licznik["brak-wiersza-w-bazie"] += 1
            continue
        if stary[0] != "tekst jednolity":
            licznik["postac-juz-zmieniona"] += 1
            continue

        dostepny = wiersz["stan"] == "tekst-ogloszony-dostepny"
        nowy_tekst = None
        if dostepny:
            plik_tekstu = os.path.join(KORZEN, wiersz["plik_tekstu"])
            if not os.path.exists(plik_tekstu):
                licznik["brak-pliku-tekstu"] += 1
                continue
            with open(plik_tekstu, encoding="utf-8") as f:
                nowy_tekst = f.read()

        obecny_sklad = ""
        if os.path.exists(plik_skladu):
            with open(plik_skladu, encoding="utf-8", errors="replace") as f:
                obecny_sklad = f.read()

        # 1. kopia pliku składu przed zapisem
        kopia = zachowaj(plik_skladu) if dostepny else None

        # 2. rejestr cofnięcia dla wiersza bazy
        rozstrzygniecie = ("tekst-ogloszony-wczytany" if dostepny
                           else "zawezony-powod-bez-postaci-ogloszonej")
        con.execute(
            f"INSERT INTO {REJESTR} (akt_id, eli, postac_przed, tekst_przed, "
            "znakow_przed, md5_przed, stan_na_przed, powod_przed, zrodlo_przed, "
            "sposob_przed, biezacy_przed, plik_skladu, kopia_skladu, "
            "md5_skladu_przed, md5_skladu_po, md5_po, znakow_po, "
            "rozstrzygniecie, bieg) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
            "%s,%s,%s,%s,%s,%s,%s,%s)",
            (akt_id, eli, stary[0], stary[1], stary[2], md5(stary[1]), stary[3],
             stary[4], stary[5], stary[6], stary[7],
             os.path.relpath(plik_skladu, KORZEN), kopia,
             md5(obecny_sklad) if obecny_sklad else None,
             md5(nowy_tekst) if dostepny else None,
             md5(nowy_tekst) if dostepny else None,
             niebiale(nowy_tekst) if dostepny else None,
             rozstrzygniecie, BIEG))

        if not dostepny:
            # akt zostaje z wydaniem późniejszym — powiedziane wprost
            con.execute(
                "UPDATE akty.akt_tekst SET powod_oceny = %s WHERE akt_id = %s",
                ("pod ta pozycja lezy wydanie pozniejsze zlozone przez rejestr "
                 "ELI; wydawca nie oddaje tekstu ogloszonego", akt_id))
            con.execute(
                "UPDATE akty.akt SET wady = "
                "(SELECT array_agg(DISTINCT w) FROM unnest("
                "  coalesce(wady, '{}') || ARRAY[%s]::text[]) w) WHERE id = %s",
                (ZNACZNIK, akt_id))
            licznik["zawezony-powod"] += 1
            sprawozdanie.append((eli, "zawezony-powod", wiersz.get("powod", ""),
                                 stary[2], ""))
            if numer % PARTIA == 0:
                con.commit()
            continue

        # 3. brzmienie nieurzędowe do tabeli pochodnych — zanim zniknie z akt_tekst
        wstawione = con.execute(
            "INSERT INTO akty.akt_tekst_zlozony (akt_id, postac, stan_na, tekst, "
            "znakow, zrodlo_plik, odpowiada_stanowi_biezacemu, powod_oceny, "
            "bieg_id, sposob_wydobycia, zlozyl) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (akt_id, postac) DO NOTHING RETURNING akt_id",
            (akt_id, POSTAC_POCHODNA, stary[3], stary[1], stary[2],
             stary[5], stary[7],
             "brzmienie zlozone przez rejestr ELI (postac T), zdjete z pozycji "
             "wydania pierwotnego przy dociagu tekstu ogloszonego",
             bieg_id, stary[6] or "pdftotext z postaci PDF API ELI",
             "rejestr ELI")).fetchone()
        licznik["brzmienie-przeniesione" if wstawione else "brzmienie-juz-bylo"] += 1

        # 4. plik składu — nazwa zostaje oznaczeniem wydawcy, zmienia się treść
        os.makedirs(os.path.dirname(plik_skladu), exist_ok=True)
        with open(plik_skladu, "w", encoding="utf-8") as f:
            f.write(nowy_tekst if nowy_tekst.endswith("\n") else nowy_tekst + "\n")

        # 5. wiersz bazy bierze to, co stoi w składzie
        con.execute(
            "UPDATE akty.akt_tekst SET postac = 'tekst ogloszony', tekst = %s, "
            "znakow = %s, zrodlo_plik = %s, powod_oceny = %s, "
            "odpowiada_stanowi_biezacemu = false, sposob_wydobycia = %s, "
            "stan_na = coalesce((SELECT data_aktu FROM akty.akt WHERE id = %s), stan_na) "
            "WHERE akt_id = %s",
            (nowy_tekst, niebiale(nowy_tekst),
             os.path.relpath(plik_skladu, KORZEN), POWOD_OGLOSZONY,
             "parsuj_eli_html" if wiersz["wybrana_postac"] == "H"
             else "pdftotext z postaci PDF API ELI",
             akt_id, akt_id))
        licznik["wczytany-tekst-ogloszony"] += 1
        galaz = "DzU" if pub == "DU" else pub
        sprawozdanie.append((eli, "tekst-ogloszony-wczytany",
                             wiersz["wybrana_postac"], stary[2],
                             niebiale(nowy_tekst)))
        with open(POCHODZENIE, "a", encoding="utf-8") as f:
            f.write("\t".join((os.path.basename(plik_skladu), galaz,
                               os.path.relpath(plik_skladu, KORZEN),
                               wiersz["zrodlo"],
                               "parsuj_eli_html" if wiersz["wybrana_postac"] == "H"
                               else "pdftotext -layout",
                               czas, "tekst-ogloszony-wydawcy", BIEG)) + "\n")

        if numer % PARTIA == 0:
            con.commit()
            print(f"  {numer}/{len(material)}", flush=True)
    con.commit()

    for nazwa, liczba in licznik.items():
        print(f"  {nazwa:28s} {liczba:6d}")

    with open(SPRAWOZDANIE, "a", encoding="utf-8") as f:
        if f.tell() == 0:
            f.write("eli\trozstrzygniecie\tszczegol\tznakow_przed\tznakow_po\n")
        for w in sprawozdanie:
            f.write("\t".join(str(x) for x in w) + "\n")

    con.execute(
        "UPDATE wspolne.dziennik_biegow SET koniec = now(), wejscie = %s, "
        "wyjscie = %s, odrzucone = %s, metryka = %s, wynik = %s WHERE id = %s",
        (len(material), licznik["wczytany-tekst-ogloszony"],
         licznik["zawezony-powod"],
         psycopg.types.json.Jsonb(
             {"licznik": licznik, "opis": "wczytanie tekstu ogloszonego",
              "cofniecie_pliki": os.path.relpath(COFNIECIE, KORZEN),
              "cofniecie_wiersze": REJESTR,
              "sprawozdanie": os.path.relpath(SPRAWOZDANIE, KORZEN)}),
         "ok", bieg_id))
    con.commit()
    print(f"cofnięcie plików: {COFNIECIE}")
    print(f"cofnięcie wierszy: {REJESTR}")


if __name__ == "__main__":
    main()
