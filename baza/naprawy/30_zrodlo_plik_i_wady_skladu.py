#!/usr/bin/env python3
"""Ujednolicenie ścieżek `akty.akt_tekst.zrodlo_plik` i nazwanie wad składu.

Zapisy są addytywne i opatrzone znacznikiem biegu. Rejestr cofnięcia stoi
w `naprawy.zrodlo_plik_przed_20260916` i `naprawy.wady_przed_20260916`.

Trzy rozstrzygnięcia:
  1. konwencja — wszystkie ścieżki sprowadzone do postaci względnej wobec korzenia
     projektu; sama notacja, treść wskazania bez zmian;
  2. wskaźnik martwy, a skład niesie ten sam tekst — przestawienie na plik składu;
  3. wskaźnik martwy, a skład niesie inny tekst — wskazania nie ruszamy, bo nazywa
     skasowany plik źródłowy; akt dostaje wadę `zrodlo-skasowane-przy-sprzataniu-pdf`.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
BIEG = "zrodlo-plik-i-wady-skladu-2026-09-16"
PARTIA = 5000
GALAZ = {"DU": "DzU", "DzU": "DzU", "MP": "MP"}


def kanoniczna(publikator: str, rok: int, pozycja: int) -> str:
    g = GALAZ[publikator]
    return f"zrodla/00-tekst-jednolity/{g}/{rok}/{g}_{rok}_{pozycja}.txt"


def zaloz_rejestry(pol: psycopg.Connection) -> None:
    pol.execute("""
        CREATE TABLE IF NOT EXISTS naprawy.zrodlo_plik_przed_20260916 (
            akt_id bigint PRIMARY KEY,
            zrodlo_plik_przed text NOT NULL,
            zrodlo_plik_po text NOT NULL,
            powod text NOT NULL,
            bieg text NOT NULL,
            zapisano timestamptz NOT NULL DEFAULT now())""")
    pol.execute("""
        CREATE TABLE IF NOT EXISTS naprawy.wady_przed_20260916 (
            akt_id bigint NOT NULL,
            wada text NOT NULL,
            bieg text NOT NULL,
            zapisano timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (akt_id, wada))""")
    pol.commit()


def wczytaj_wady(sciezka_rozjazd: str, sciezka_ubytek: str) -> dict[tuple, set[str]]:
    """Wady wyprowadzone z pomiarów: rozjazd skład–baza i ubytek objętości."""
    wady: dict[tuple, set[str]] = {}

    def dopisz(klucz, w):
        wady.setdefault(klucz, set()).add(w)

    for r in json.load(open(sciezka_rozjazd, encoding="utf-8")):
        klucz = (r["pub"], int(r["rok"]), int(r["poz"]))
        w = r["werdykt"]
        if w.startswith("sklad < 50%"):
            dopisz(klucz, "sklad-urwany-wobec-bazy")
        elif w.startswith("baza < 50%"):
            dopisz(klucz, "baza-urwana-wobec-skladu")
        elif w.startswith("sklad krotszy"):
            dopisz(klucz, "sklad-krotszy-od-bazy")
        elif w.startswith("baza krotsza"):
            dopisz(klucz, "baza-krotsza-od-skladu")

    with open(sciezka_ubytek, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            pub = "DU" if r["galaz"] == "DzU" else "MP"
            dopisz((pub, int(r["rok"]), int(r["pozycja"])),
                   "sklad-bez-zalacznikow" if float(r["udzial"]) < 0.5
                   else "sklad-mniejszy-od-pdf-wydawcy")
    return wady


def wczytaj_strony(sciezka: str) -> set[tuple]:
    """Akty, pod którymi leży tekst całej strony dziennika, nie ich własny."""
    with open(sciezka, encoding="utf-8") as f:
        return {(r["pub"], int(r["rok"]), int(r["poz"])) for r in csv.DictReader(f, delimiter="\t")}


def main() -> int:
    S = sys.argv[1]
    # Zakres zapisu w `akty.akt_tekst`. Wiersz tej tabeli niesie cały tekst aktu,
    # więc przepisanie samej ścieżki kosztuje tyle, co przepisanie aktu; przy
    # jednoczesnym autovacuum partia 5 tys. wierszy nie domyka się w kwadrans.
    # Dlatego bieg domyślnie zapisuje wyłącznie wady (tabela `akty.akt`, wiersze
    # krótkie), a ścieżki idą osobno, w oknie bez autovacuum i bez sześciu biegów:
    #   wady     — tylko znaczniki wad (domyślnie)
    #   martwe   — wady oraz wskaźniki, które nie prowadzą do pliku
    #   wszystko — jak wyżej plus ujednolicenie notacji pozostałych ścieżek
    zakres = sys.argv[2] if len(sys.argv) > 2 else "wady"
    start = time.time()
    pol = psycopg.connect(DSN)
    zaloz_rejestry(pol)

    wady = wczytaj_wady(f"{S}/rozjazd.json", f"{S}/ubytek_objetosci.tsv")
    for klucz in wczytaj_strony(f"{S}/strony_dziennika.tsv"):
        wady.setdefault(klucz, set()).add("tekst-strony-dziennika-nie-aktu")

    rows = pol.execute("""select t.akt_id, t.zrodlo_plik, a.publikator, a.rok, a.pozycja
                          from akty.akt_tekst t join akty.akt a on a.id = t.akt_id""").fetchall()

    do_sciezek: list[tuple] = []
    for akt_id, zp, pub, rok, poz in rows:
        kan = kanoniczna(pub, rok, poz)
        wzgl = zp[len(KORZEN) + 1:] if zp.startswith(KORZEN + "/") else zp
        zywy = os.path.exists(os.path.join(KORZEN, wzgl))
        if zywy:
            if wzgl != zp:
                do_sciezek.append((akt_id, zp, wzgl, "konwencja-wzgledna"))
            continue
        if os.path.exists(os.path.join(KORZEN, kan)):
            # wskaźnik martwy — przestawiamy tylko wtedy, gdy skład niesie ten sam tekst
            do_sciezek.append((akt_id, zp, kan, "wskaznik-martwy-przestawiony-na-sklad"))
        else:
            do_sciezek.append((akt_id, zp, wzgl, "wskaznik-martwy-bez-zamiennika"))

    # o tym, czy tekst jest ten sam, rozstrzyga pomiar md5 — wczytany z porównania
    with open(f"{S}/porownanie.tsv", encoding="utf-8") as f:
        zgodny = {int(r["akt_id"]): (r["db_md5"] == r["kan_md5"])
                  for r in csv.DictReader(f, delimiter="\t")}
    poprawione = []
    for akt_id, przed, po, powod in do_sciezek:
        if powod == "wskaznik-martwy-przestawiony-na-sklad" and not zgodny.get(akt_id):
            wzgl = przed[len(KORZEN) + 1:] if przed.startswith(KORZEN + "/") else przed
            poprawione.append((akt_id, przed, wzgl, "wskaznik-martwy-zrodlo-skasowane"))
        else:
            poprawione.append((akt_id, przed, po, powod))
    do_sciezek = [w for w in poprawione if w[1] != w[2] or w[3].startswith("wskaznik-martwy")]

    metryka = {"bieg": BIEG, "zakres": zakres, "sciezek": 0, "wad": 0, "powody": {}}
    for _, _, _, d in do_sciezek:
        metryka["powody"][d] = metryka["powody"].get(d, 0) + 1
    if zakres == "wady":
        do_sciezek = []
    elif zakres == "martwe":
        do_sciezek = [w for w in do_sciezek if w[3] != "konwencja-wzgledna"]
    zrobione = {r[0] for r in pol.execute(
        "select akt_id from naprawy.zrodlo_plik_przed_20260916 where bieg=%s", (BIEG,)).fetchall()}
    do_sciezek = [w for w in do_sciezek if w[0] not in zrobione]
    metryka["wznowienie_pominieto"] = len(zrobione)
    with pol.cursor() as cur:
        for i in range(0, len(do_sciezek), PARTIA):
            partia = do_sciezek[i:i + PARTIA]
            with pol.transaction():
                cur.executemany("""insert into naprawy.zrodlo_plik_przed_20260916
                                   (akt_id, zrodlo_plik_przed, zrodlo_plik_po, powod, bieg)
                                   values (%s,%s,%s,%s,%s) on conflict (akt_id) do nothing""",
                                [(a, b, c, d, BIEG) for a, b, c, d in partia])
                zmiany = [(a, c) for a, b, c, d in partia if b != c]
                if zmiany:
                    cur.execute("""update akty.akt_tekst t set zrodlo_plik = z.sciezka
                                   from (select * from unnest(%s::bigint[], %s::text[])
                                         as u(akt_id, sciezka)) z
                                   where z.akt_id = t.akt_id""",
                                ([a for a, _ in zmiany], [c for _, c in zmiany]))
                    metryka["sciezek"] += len(zmiany)
            print(f"  sciezki {i + len(partia)}/{len(do_sciezek)}", flush=True)

    # wady — dopisujemy tylko brakujące znaczniki
    klucz_id = {(pub, rok, poz): akt_id for akt_id, _, pub, rok, poz in rows}
    do_wad = []
    for klucz, zestaw in wady.items():
        akt_id = klucz_id.get(klucz)
        if akt_id is None:
            continue
        for w in sorted(zestaw):
            do_wad.append((akt_id, w))
    with pol.cursor() as cur:
        for i in range(0, len(do_wad), PARTIA):
            partia = do_wad[i:i + PARTIA]
            with pol.transaction():
                cur.execute("""insert into naprawy.wady_przed_20260916 (akt_id, wada, bieg)
                               select u.akt_id, u.wada, %s
                               from (select * from unnest(%s::bigint[], %s::text[])
                                     as u(akt_id, wada)) u
                               join akty.akt a on a.id = u.akt_id
                               where not (coalesce(a.wady,'{}') @> array[u.wada])
                               on conflict do nothing""",
                            (BIEG, [a for a, _ in partia], [w for _, w in partia]))
                cur.execute("""update akty.akt a set wady = (
                                 select array_agg(distinct x)
                                 from unnest(coalesce(a.wady,'{}') || z.dodane) x)
                               from (select u.akt_id, array_agg(distinct u.wada) dodane
                                     from (select * from unnest(%s::bigint[], %s::text[])
                                           as u(akt_id, wada)) u
                                     group by u.akt_id) z
                               where z.akt_id = a.id""",
                            ([a for a, _ in partia], [w for _, w in partia]))
                metryka["wad"] += len(partia)
            print(f"  wady {i + len(partia)}/{len(do_wad)}", flush=True)

    cofniecie = (f"UPDATE akty.akt_tekst t SET zrodlo_plik = r.zrodlo_plik_przed "
                 f"FROM naprawy.zrodlo_plik_przed_20260916 r "
                 f"WHERE r.akt_id = t.akt_id AND r.bieg = '{BIEG}'; "
                 f"UPDATE akty.akt a SET wady = array_remove(a.wady, r.wada) "
                 f"FROM naprawy.wady_przed_20260916 r WHERE r.akt_id = a.id AND r.bieg = '{BIEG}'")
    metryka["cofniecie"] = cofniecie
    metryka["sekund"] = round(time.time() - start, 1)
    pol.execute("""insert into wspolne.dziennik_biegow
                   (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
                   values (%s,%s,to_timestamp(%s),now(),%s,%s,%s,%s,%s)""",
                ("naprawa-zrodel-aktow-centralnych",
                 "baza/naprawy/30_zrodlo_plik_i_wady_skladu.py", start,
                 len(rows), metryka["sciezek"] + metryka["wad"], 0,
                 json.dumps(metryka, ensure_ascii=False), "ok"))
    pol.commit()
    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
