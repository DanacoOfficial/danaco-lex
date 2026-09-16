#!/usr/bin/env python3
"""Wczytanie aktów z dzienników resortowych do schematu budowy.

Źródłem metryki są wykazy roczne z `zrodla/01-akty-prawne/dzienniki-resortowe-wykazy`,
źródłem treści — pliki składu `zrodla/00-tekst-jednolity/<galaz>/<katalog>/<rok>/`.

Zapisy są addytywne: każdy wiersz niesie znacznik biegu, więc cofnięcie to
jeden DELETE po tym znaczniku. Wczytanie idzie partiami, z commitem po każdej.

Użycie:
    dzienniki_resortowe_wczytaj.py --bieg dzienniki-resortowe-2026-09-16
    dzienniki_resortowe_wczytaj.py --bieg … --publikatory mz,kgp
    dzienniki_resortowe_wczytaj.py --cofnij dzienniki-resortowe-2026-09-16
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
REJESTR = KORZEN / "pozyskiwanie" / "dzienniki-resortowe" / "publikatory.tsv"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
WYKAZY = KORZEN / "zrodla" / "01-akty-prawne" / "dzienniki-resortowe-wykazy"

SCHEMAT = "dzienniki_resortowe_budowa"
GALEZIE = {"min": "DzUrzMin", "centr": "DzUrzCentr"}
RODZAJE = {"min": "minister", "centr": "urzad-centralny"}
PARTIA = 500


def polaczenie() -> psycopg.Connection:
    return psycopg.connect("dbname=lex", autocommit=False)


def czytaj_rejestr() -> list[dict]:
    publikatory = []
    for wiersz in REJESTR.read_text(encoding="utf-8").splitlines():
        if not wiersz.strip() or wiersz.startswith("#"):
            continue
        grupa, kod, host, skrot, katalog, nazwa = wiersz.split("\t")
        publikatory.append(
            {
                "grupa": grupa,
                "kod": kod,
                "host": host,
                "skrot": skrot,
                "katalog": katalog,
                "nazwa": nazwa,
            }
        )
    return publikatory


def metryka_publikatora(katalog: str) -> dict[tuple[int, int], dict]:
    """Wiersze wykazów rocznych, po kluczu (rok, pozycja)."""
    zebrane: dict[tuple[int, int], dict] = {}
    katalog_wykazow = WYKAZY / katalog
    if not katalog_wykazow.is_dir():
        return zebrane
    for plik in sorted(katalog_wykazow.glob("*.tsv")):
        wiersze = plik.read_text(encoding="utf-8").splitlines()
        naglowek = wiersze[0].split("\t")
        for wiersz in wiersze[1:]:
            pola = wiersz.split("\t")
            if len(pola) != len(naglowek):
                continue
            wpis = dict(zip(naglowek, pola))
            if not wpis["poz"].isdigit() or int(wpis["poz"]) <= 0:
                continue
            zebrane[(int(wpis["rok"]), int(wpis["poz"]))] = wpis
    return zebrane


def data_lub_nic(tekst: str) -> str | None:
    tekst = (tekst or "").strip()
    if len(tekst) < 10 or tekst.startswith("0001"):
        return None
    return tekst[:10]


def wczytaj_publikator(kur, publikator: dict, bieg: str) -> int:
    kur.execute(
        f"""INSERT INTO {SCHEMAT}.publikator
              (kod_eli, skrot, katalog, galaz, nazwa, rodzaj, host, bieg)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (kod_eli, bieg) DO UPDATE SET nazwa = EXCLUDED.nazwa
            RETURNING id""",
        (
            publikator["kod"],
            publikator["skrot"],
            publikator["katalog"],
            GALEZIE[publikator["grupa"]],
            publikator["nazwa"],
            RODZAJE[publikator["grupa"]],
            publikator["host"],
            bieg,
        ),
    )
    return kur.fetchone()[0]


def wczytaj_akty(polaczenie_bazy, publikator: dict, bieg: str) -> tuple[int, int]:
    galaz = GALEZIE[publikator["grupa"]]
    katalog = publikator["katalog"]
    skrot = publikator["skrot"]
    baza_plikow = SKLAD / galaz / katalog
    if not baza_plikow.is_dir():
        return 0, 0

    metryka = metryka_publikatora(katalog)
    with polaczenie_bazy.cursor() as kur:
        publikator_id = wczytaj_publikator(kur, publikator, bieg)
    polaczenie_bazy.commit()

    pliki = sorted(baza_plikow.rglob("*.txt"))
    wczytane = pominiete = 0
    partia: list[tuple] = []

    def zapisz_partie() -> None:
        nonlocal partia
        if not partia:
            return
        with polaczenie_bazy.cursor() as kur:
            for dane in partia:
                (klucz, eli, rok, poz, adres, typ, tytul, data, plik, tekst) = dane
                kur.execute(
                    f"""INSERT INTO {SCHEMAT}.akt_resortowy
                          (klucz, publikator_id, eli, rok, pozycja, adres_publikacyjny,
                           typ, tytul, data_ogloszenia, plik_zrodlowy, bieg)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (klucz, bieg) DO NOTHING
                        RETURNING id""",
                    (klucz, publikator_id, eli, rok, poz, adres, typ, tytul, data, plik, bieg),
                )
                wynik = kur.fetchone()
                if wynik is None:
                    continue
                kur.execute(
                    f"""INSERT INTO {SCHEMAT}.tekst_aktu
                          (akt_id, tekst, liczba_znakow, bieg)
                        VALUES (%s,%s,%s,%s)
                        ON CONFLICT (akt_id) DO NOTHING""",
                    (wynik[0], tekst, len(tekst), bieg),
                )
        polaczenie_bazy.commit()
        partia = []

    for plik in pliki:
        czlony = plik.stem.split("_")
        if len(czlony) != 3 or not czlony[1].isdigit() or not czlony[2].isdigit():
            pominiete += 1
            continue
        rok, poz = int(czlony[1]), int(czlony[2])
        wpis = metryka.get((rok, poz), {})
        tekst = plik.read_text(encoding="utf-8").strip()
        if not tekst:
            pominiete += 1
            continue
        partia.append(
            (
                f"{skrot}-{rok}-{poz}",
                wpis.get("eli") or None,
                rok,
                poz,
                wpis.get("adres_publikacyjny") or None,
                (wpis.get("typ") or "").lower() or None,
                wpis.get("tytul") or None,
                data_lub_nic(wpis.get("ogloszenie", "")),
                str(plik.relative_to(KORZEN)),
                tekst,
            )
        )
        wczytane += 1
        if len(partia) >= PARTIA:
            zapisz_partie()
    zapisz_partie()
    return wczytane, pominiete


def cofnij(bieg: str) -> int:
    with polaczenie() as polaczenie_bazy, polaczenie_bazy.cursor() as kur:
        kur.execute(f"DELETE FROM {SCHEMAT}.tekst_aktu WHERE bieg = %s", (bieg,))
        usuniete_teksty = kur.rowcount
        kur.execute(
            "DELETE FROM wspolne.indeks WHERE schemat = %s AND tabela = 'akt_resortowy'"
            "  AND klucz IN (SELECT id FROM {}.akt_resortowy WHERE bieg = %s)".format(SCHEMAT),
            (SCHEMAT, bieg),
        )
        kur.execute(f"DELETE FROM {SCHEMAT}.akt_resortowy WHERE bieg = %s", (bieg,))
        usuniete = kur.rowcount
        kur.execute(f"DELETE FROM {SCHEMAT}.publikator WHERE bieg = %s", (bieg,))
        polaczenie_bazy.commit()
    print(f"Cofnięto bieg {bieg}: akty {usuniete}, teksty {usuniete_teksty}")
    return usuniete


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bieg", help="znacznik biegu zapisywany w każdym wierszu")
    parser.add_argument("--publikatory", help="skróty po przecinku")
    parser.add_argument("--cofnij", help="usuń wszystko, co zapisał wskazany bieg")
    args = parser.parse_args()

    if args.cofnij:
        cofnij(args.cofnij)
        return 0
    if not args.bieg:
        parser.error("podaj --bieg albo --cofnij")

    wybrane = {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else None
    razem_wczytane = razem_pominiete = 0
    with polaczenie() as polaczenie_bazy:
        for publikator in czytaj_rejestr():
            if wybrane and publikator["skrot"] not in wybrane:
                continue
            wczytane, pominiete = wczytaj_akty(polaczenie_bazy, publikator, args.bieg)
            razem_wczytane += wczytane
            razem_pominiete += pominiete
            print(f"{publikator['skrot']}: wczytane={wczytane} pominiete={pominiete}", flush=True)
    print(f"RAZEM wczytane={razem_wczytane} pominiete={razem_pominiete}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
