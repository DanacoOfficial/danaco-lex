"""Rozciecie stron dziennika na pozycje — skład i `akty.akt_tekst`.

Pod 25 885 aktami centralnymi lezy tekst calej strony dziennika, a nie tresc
pozycji (wada `tekst-strony-dziennika-nie-aktu`, bieg
`zrodlo-plik-i-wady-skladu-2026-09-16`). Granice pozycji bierzemy wylacznie
z dwoch elementow skladu drukowanych przez wydawce — paginy strony i
samodzielnego naglowka numeru pozycji — modul `rozbior_stron_dziennika`.

Zrodlem prawdy jest sklad: skrypt poprawia plik kanoniczny, a wiersz
`akty.akt_tekst` przepisuje z niego. Zapisy addytywne: poprzednie brzmienie
pliku idzie do `baza/robocze/<bieg>/`, rejestr cofniecia do
`naprawy.sklad_strony_przed_20260917`, wpis biegu do `wspolne.dziennik_biegow`.
Znacznik wady zdejmowany jest wylacznie z aktow, ktore bieg rozcial.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/32_rozciecie_stron_dziennika.py --na-sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/32_rozciecie_stron_dziennika.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rozbior_stron_dziennika as rozbior

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
WYKAZ = KORZEN / "kontrola/sklad-strony-dziennika-20260916.tsv"
SKLAD = KORZEN / "zrodla/00-tekst-jednolity"
BIEG = "rozciecie-stron-dziennika-2026-09-17"
KOPIE = KORZEN / "baza/robocze" / BIEG
WADA = "tekst-strony-dziennika-nie-aktu"
GALAZ = {"DU": "DzU", "MP": "MP"}
# Miedzywojenny Monitor Polski ma na pierwszej stronie winiete gazety i spis
# tresci numeru, ktore wpadaja do pozycji otwierajacej plik. Precyzja zmierzona
# na tej grupie to 0,9196 wobec 0,9954 na reszcie — grupa zostaje nietknieta.
MP_OD_ROKU = 1946


def sciezka(pub: str, rok: str, poz: str) -> Path:
    g = GALAZ[pub]
    return SKLAD / g / rok / f"{g}_{rok}_{poz}.txt"


def grupy():
    """[(md5, [wiersz wykazu])] — grupy aktow o bajtowo identycznym tekscie."""
    with WYKAZ.open(encoding="utf-8") as f:
        wiersze = list(csv.DictReader(f, delimiter="\t"))
    g = collections.defaultdict(list)
    for r in wiersze:
        g[r["md5"]].append(r)
    return sorted(g.items())


def rozetnij_grupe(tekst, czlonkowie):
    """({pozycja: tekst}, warstwa) albo (None, powod odrzutu)."""
    czesci, powod = rozbior.rozetnij(tekst, czlonkowie)
    if czesci:
        return czesci, "pagina-i-naglowek"
    czesci, _powod_luk = rozbior.rozetnij_luki(tekst, czlonkowie)
    if czesci:
        return czesci, "luka-naglowka"
    return None, powod


def przemiel():
    """[(wiersz wykazu, nowy tekst, warstwa)] oraz licznik powodow odrzutu."""
    plon, powody = [], collections.Counter()
    for _, czlonkowie in grupy():
        pub, rok = czlonkowie[0]["pub"], int(czlonkowie[0]["rok"])
        if pub == "MP" and rok < MP_OD_ROKU:
            powody["monitor-miedzywojenny"] += len(czlonkowie)
            continue
        plik = sciezka(pub, czlonkowie[0]["rok"], czlonkowie[0]["poz"])
        tekst = plik.read_text(encoding="utf-8", errors="replace")
        czesci, wynik = rozetnij_grupe(tekst, {int(r["poz"]) for r in czlonkowie})
        if not czesci:
            powody[wynik] += len(czlonkowie)
            continue
        for r in czlonkowie:
            nowy = czesci.get(int(r["poz"]))
            if nowy is None:
                powody["czesc-nie-jest-domknieta"] += 1
                continue
            plon.append((r, nowy, wynik))
    return plon, powody


def zaloz_rejestr(pol):
    pol.execute("""
        CREATE TABLE IF NOT EXISTS naprawy.sklad_strony_przed_20260917 (
            akt_id      bigint      NOT NULL,
            plik        text        NOT NULL,
            kopia       text        NOT NULL,
            md5_przed   text        NOT NULL,
            znakow_przed integer    NOT NULL,
            md5_po      text        NOT NULL,
            znakow_po   integer     NOT NULL,
            warstwa     text        NOT NULL,
            bieg        text        NOT NULL,
            zapisano    timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (akt_id, bieg)
        )""")


def wykonaj(plon, partia):
    pol = psycopg.connect(DSN, autocommit=False)
    zaloz_rejestr(pol)
    pol.commit()
    KOPIE.mkdir(parents=True, exist_ok=True)
    zrobione = {r[0] for r in pol.execute(
        "SELECT akt_id FROM naprawy.sklad_strony_przed_20260917 WHERE bieg = %s", (BIEG,)).fetchall()}
    zapisanych, start = 0, time.time()
    for i in range(0, len(plon), partia):
        # Plik skladu przepisujemy dopiero po domknieciu transakcji: przy
        # wycofaniu partii sklad zostaje nietkniety, a nie wyprzedza bazy.
        do_zapisu = []
        with pol.transaction():
            for wiersz, nowy, warstwa in plon[i:i + partia]:
                pub, rok, poz = wiersz["pub"], wiersz["rok"], wiersz["poz"]
                akt = pol.execute(
                    "SELECT id FROM akty.akt WHERE publikator = %s AND rok = %s AND pozycja = %s",
                    (pub, int(rok), int(poz))).fetchone()
                if not akt or akt[0] in zrobione:
                    continue
                akt_id = akt[0]
                plik = sciezka(pub, rok, poz)
                przed = plik.read_bytes()
                kopia = KOPIE / plik.name
                shutil.copy2(plik, kopia)
                pol.execute("""
                    INSERT INTO naprawy.sklad_strony_przed_20260917
                        (akt_id, plik, kopia, md5_przed, znakow_przed, md5_po, znakow_po, warstwa, bieg)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""", (
                    akt_id, str(plik.relative_to(KORZEN)), str(kopia.relative_to(KORZEN)),
                    hashlib.md5(przed).hexdigest(), len(przed.decode("utf-8", "replace")),
                    hashlib.md5(nowy.encode("utf-8")).hexdigest(), len(nowy), warstwa, BIEG))
                pol.execute(
                    "UPDATE akty.akt_tekst SET tekst = %s WHERE akt_id = %s", (nowy, akt_id))
                pol.execute(
                    "DELETE FROM naprawy.wady_przed_20260916 WHERE akt_id = %s AND wada = %s",
                    (akt_id, WADA))
                pol.execute(
                    "UPDATE akty.akt SET wady = array_remove(wady, %s) WHERE id = %s", (WADA, akt_id))
                do_zapisu.append((plik, nowy))
                zrobione.add(akt_id)
                zapisanych += 1
        for plik, nowy in do_zapisu:
            plik.write_text(nowy, encoding="utf-8")
        print(f"  zapisanych {zapisanych}/{len(plon)} — {time.time() - start:.0f} s", flush=True)
    return pol, zapisanych, start


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--partia", type=int, default=250)
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    plon, powody = przemiel()
    warstwy = collections.Counter(w for _, _, w in plon)
    print(f"aktow do rozciecia: {len(plon)}")
    for k, v in warstwy.most_common():
        print(f"  warstwa {k}: {v}")
    print("zostaje ze znacznikiem wady, powody:")
    for k, v in powody.most_common():
        print(f"  {k}: {v}")
    if a.na_sucho:
        return

    start_biegu = datetime.datetime.now().astimezone()
    pol, zapisanych, start = wykonaj(plon, a.partia)
    metryka = {
        "bieg": BIEG,
        "aktow_rozcietych": zapisanych,
        "warstwy": dict(warstwy),
        "powody_odrzutu": dict(powody),
        "sekund": round(time.time() - start, 1),
        "cofniecie": (
            f"cp baza/robocze/{BIEG}/*.txt do plikow z naprawy.sklad_strony_przed_20260917; "
            f"UPDATE akty.akt a SET wady = array_append(a.wady, '{WADA}') FROM "
            f"naprawy.sklad_strony_przed_20260917 r WHERE r.akt_id = a.id AND r.bieg = '{BIEG}'"),
    }
    pol.execute("""
        INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
        VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')""", (
        "rozciecie-stron-dziennika", "baza/naprawy/32_rozciecie_stron_dziennika.py",
        start_biegu, len(plon), zapisanych, sum(powody.values()), json.dumps(metryka)))
    pol.commit()
    print(f"zapisano {zapisanych} aktow w {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
