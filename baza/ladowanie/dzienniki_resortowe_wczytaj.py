#!/usr/bin/env python3
"""Wczytanie aktów z dzienników resortowych do schematu budowy.

Źródłem metryki są wykazy roczne z `zrodla_biblioteka/akty-prawne/dzienniki-resortowe-wykazy`,
źródłem treści — pliki składu `zrodla/teksty/<galaz>/<katalog>/<rok>/`.

Zapisy są addytywne: każdy wiersz niesie znacznik biegu, więc cofnięcie to
jeden DELETE po tym znaczniku. Wczytanie idzie partiami, z commitem po każdej.

Użycie:
    dzienniki_resortowe_wczytaj.py --bieg dzienniki-resortowe-2026-09-16
    dzienniki_resortowe_wczytaj.py --bieg … --publikatory mz,kgp
    dzienniki_resortowe_wczytaj.py --cofnij dzienniki-resortowe-2026-09-16
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
REJESTR = KORZEN / "pozyskiwanie" / "dzienniki-resortowe" / "publikatory.tsv"
SKLAD = KORZEN / "zrodla_biblioteka" / "teksty"
WYKAZY = KORZEN / "zrodla_biblioteka" / "akty-prawne" / "dzienniki-resortowe-wykazy"

SCHEMAT = "dzienniki_resortowe_budowa"
GALEZIE = {"min": "DzUrzMin", "centr": "DzUrzCentr"}
RODZAJE = {"min": "minister", "centr": "urzad-centralny"}
PARTIA = 500


def polaczenie() -> psycopg.Connection:
    return psycopg.connect(os.environ.get("DANACO_LEX_DSN", "dbname=lex"), autocommit=False)


def publikatory_ze_skladu() -> list[dict]:
    """Publikatory wykryte w składzie, wzbogacone o nazwę z rejestru.

    Rejestr bywa w tyle za składem — dokłada go kilka biegów naraz. Prawdą jest
    to, co leży w składzie: katalog publikatora i skrót z nazwy pliku. Rejestr
    daje tylko pełną nazwę urzędową i kod wydawcy, gdy wpis już w nim jest.
    """
    z_rejestru = {wpis["katalog"]: wpis for wpis in czytaj_rejestr()}
    wykryte: list[dict] = []
    for grupa, galaz in GALEZIE.items():
        korzen = SKLAD / galaz
        if not korzen.is_dir():
            continue
        for katalog in sorted(korzen.iterdir()):
            if not katalog.is_dir():
                continue
            pierwszy = next(katalog.rglob("*.txt"), None)
            if pierwszy is None:
                continue
            skrot = pierwszy.name.split("_")[0].split("-", 1)[-1]
            wpis = z_rejestru.get(katalog.name)
            wykryte.append(
                {
                    "grupa": grupa,
                    "kod": wpis["kod"] if wpis else f"SKLAD_{skrot.upper()}",
                    "host": wpis["host"] if wpis else "",
                    "skrot": skrot,
                    "katalog": katalog.name,
                    "nazwa": wpis["nazwa"] if wpis else katalog.name.replace("-", " "),
                }
            )
    return wykryte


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


MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "wrzesnia": 9, "września": 9, "pazdziernika": 10,
    "października": 10, "listopada": 11, "grudnia": 12,
}


def data_lub_nic(tekst: str) -> str | None:
    """Data ogłoszenia w trzech postaciach, w jakich podają ją wydawcy.

    Legislator oddaje znacznik ISO, portal gov.pl raz `8.02.2022 r.`,
    raz `15 marca 2022 r.`. Czego nie da się rozczytać, zostaje puste —
    nic nie zgadujemy.
    """
    tekst = (tekst or "").strip()
    if not tekst or tekst.startswith("0001"):
        return None
    iso = re.match(r"(\d{4})-(\d{2})-(\d{2})", tekst)
    if iso:
        return iso.group(0)
    kropki = re.match(r"(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{4})", tekst)
    if kropki:
        dzien, miesiac, rok = (int(g) for g in kropki.groups())
        return f"{rok:04d}-{miesiac:02d}-{dzien:02d}"
    slownie = re.match(r"(\d{1,2})\s+([a-zżźćńółęąś]+)\s+(\d{4})", tekst.lower())
    if slownie and slownie.group(2) in MIESIACE:
        dzien, rok = int(slownie.group(1)), int(slownie.group(3))
        return f"{rok:04d}-{MIESIACE[slownie.group(2)]:02d}-{dzien:02d}"
    return None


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
                        -- Klucz jednoznaczny bez znacznika biegu: ten sam akt
                        -- wczytany drugim biegiem wchodził dotąd po raz drugi
                        -- (17.09 zdublował tak 28 409 wierszy, cofnięte).
                        -- Adres pozycji rozstrzyga sam z siebie; pilnuje tego
                        -- `akt_resortowy_adres_jednoznaczny`.
                        ON CONFLICT (publikator_id, rok, pozycja) DO NOTHING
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
        for publikator in publikatory_ze_skladu():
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
