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


# Warstwy w kolejnosci malejacej pewnosci; przyrost i precyzja kazdej z nich
# stoja w dokumentacji/ROZCIECIE-STRON-DZIENNIKA.md. Drugie przejscie doklada
# strone bez paginy do sasiadki, ktora ja ma.
WARSTWY = (
    ("pagina-i-naglowek", "rozetnij", {}),
    ("luka-naglowka", "rozetnij_luki", {}),
    ("krawedz-pliku", "rozetnij_krawedz", {}),
    ("pagina-sasiedniej-strony", "rozetnij", {"scal_bez_paginy": True}),
    ("pagina-sasiedniej-strony-luka", "rozetnij_luki", {"scal_bez_paginy": True}),
    ("male-pagina", "rozetnij", {"male_litery": True}),
    ("male-pagina-luka", "rozetnij_luki", {"male_litery": True}),
    ("male-pagina-krawedz", "rozetnij_krawedz", {"male_litery": True}),
)


def niesie_wlasny_znacznik(tekst, pozycja):
    """Czy czesc otwiera sie wlasnym znacznikiem wydawcy.

    Bramka twarda, nie miara: czesc, ktora nie zaczyna sie od swojego `Poz.`
    ani nie niesie swojego samodzielnego naglowka, jest bledem ciecia i nie
    wolno jej zapisac — niezaleznie od tego, ktora warstwa ja wyliczyla.
    """
    for male in (False, True):
        if any(pozycja in numery for _, numery in rozbior.znaczniki(tekst[:400], male_litery=male)):
            return True
    return any(n == pozycja for _, n in rozbior._naglowki(tekst, 0, len(tekst)))


def rozetnij_grupe(tekst, czlonkowie):
    """({pozycja: tekst}, warstwa) albo (None, powod odrzutu)."""
    pierwszy_powod = None
    for nazwa, funkcja, nastawy in WARSTWY:
        czesci, powod = getattr(rozbior, funkcja)(tekst, czlonkowie, **nastawy)
        if czesci:
            czesci = {k: v for k, v in czesci.items() if niesie_wlasny_znacznik(v, k)}
            if czesci:
                return czesci, nazwa
            powod = "czesc-bez-wlasnego-znacznika"
        if pierwszy_powod is None:
            pierwszy_powod = powod
    return None, pierwszy_powod


def juz_rozciete():
    """{sciezka pliku skladu} — akty rozciete wczesniejszym przejsciem biegu."""
    pol = psycopg.connect(DSN)
    ist = pol.execute("SELECT to_regclass('naprawy.sklad_strony_przed_20260917')").fetchone()[0]
    if not ist:
        return set()
    return {r[0] for r in pol.execute(
        "SELECT plik FROM naprawy.sklad_strony_przed_20260917 WHERE bieg = %s", (BIEG,)).fetchall()}


def przemiel():
    """[(wiersz wykazu, nowy tekst, warstwa)] oraz licznik powodow odrzutu."""
    rozciete = juz_rozciete()
    plon, powody = [], collections.Counter()
    for _, czlonkowie in grupy():
        pub, rok = czlonkowie[0]["pub"], int(czlonkowie[0]["rok"])
        if pub == "MP" and rok < MP_OD_ROKU:
            powody["monitor-miedzywojenny"] += len(czlonkowie)
            continue
        # Plik czlonka juz rozcietego niesie sama jego pozycje, nie cala strone —
        # czytamy plik czlonka nietknietego, bo tylko on jest jeszcze strona.
        zostali = [r for r in czlonkowie
                   if str(sciezka(pub, r["rok"], r["poz"]).relative_to(KORZEN)) not in rozciete]
        if not zostali:
            continue
        tekst = sciezka(pub, zostali[0]["rok"], zostali[0]["poz"]).read_text(
            encoding="utf-8", errors="replace")
        # Warstwy dostaja pozycje, ktore ten przebieg ma jeszcze rozciac —
        # inaczej warstwa slabsza "udaje sie" samymi pozycjami juz rozcietymi
        # i zaslania warstwe, ktora dolozylaby nowe.
        czesci, wynik = rozetnij_grupe(tekst, {int(r["poz"]) for r in zostali})
        if not czesci:
            powody[wynik] += len(zostali)
            continue
        for r in zostali:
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
