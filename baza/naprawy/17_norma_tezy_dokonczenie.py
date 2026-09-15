#!/usr/bin/env python3
"""Domknięcie rozbioru normy tezy — dokończenie biegu, który stanął po 1. partii.

Po co
-----
Bieg `baza/ladowanie/normy_tez_wczytaj.py` wpisał 20 000 z 158 634 tez z normą i padł
nieczysto (metryka pusta, proces zniknął — najpewniej OOM: ładowacz trzyma całe
`orzecznictwo.powolanie`, 12,66 mln wierszy, w słowniku w pamięci). Ładowacz nie ma
wznowienia: ponowny bieg o tej samej nazwie zderza się z unikalnym indeksem
`norma_tezy_teza_idx`. Ten skrypt domyka rozbiór bez cofania i bez pisania od nowa —
reużywa sprawdzonego rozbioru (`normy_tez`) i pięciu źródeł (`normy_tez_wczytaj`),
a dokłada trzy brakujące własności:

* WZNAWIALNOŚĆ / IDEMPOTENCJA — przed każdym źródłem czyta zbiór już wpisanych
  `teza_id` / `autoteza_id` w danym biegu i pomija je. Bieg można ponawiać do skutku;
  wpis z pierwszej partii (20 000 ai-baza) zostaje na miejscu, dokładane są tylko braki.
* PAMIĘĆ STAŁA — `zgodna_z_powolaniem` liczona per partia: dla numerów orzeczeń partii
  jedno zapytanie `orzeczenie_nr = ANY(...)` po `powolanie_pkey` (Index Only Scan),
  a nie 12,66 mln wierszy w słowniku. RSS rzędu partii, nie całej tabeli.
* INDEKSY — wyłącznie CREATE INDEX CONCURRENTLY (`baza/indeksy/12-normy-tez.sql`),
  poza transakcją, przy pracującej usłudze 8713.

Twarde zasady biegu (jak w schemacie 22_normy_tez.sql): zero ALTER/UPDATE/DELETE na
tabelach zastanych (`akty.*`, `orzecznictwo.*`, `pismiennictwo.teza`/`autoteza`) —
tylko INSERT/COPY do dwóch nowych tabel; `lock_timeout` 5 s; usługa produkcyjna 8713
nietknięta.

Użycie
------
    P=/danaco/programy/srodowiska/lex/bin/python3
    export LEX_DSN="host=127.0.0.1 dbname=lex user=lex_budowa"
    cd /danaco/projekty/danaco-lex

    # tryb suchy (domyślny, NIC nie zapisuje) — próba na jednym źródle:
    $P baza/naprawy/17_norma_tezy_dokonczenie.py --zrodla autoteza-gpu --probka 1000
    # pełny bieg pisany, wznawialny (dokłada tylko braki do biegu 2026-09-15-a):
    $P baza/naprawy/17_norma_tezy_dokonczenie.py --wczytaj --bieg 2026-09-15-a
    # indeksy warstwy 1 (CONCURRENTLY) i sprawdzenia liczbowe:
    $P baza/naprawy/17_norma_tezy_dokonczenie.py --indeksy --bieg 2026-09-15-a
    $P baza/naprawy/17_norma_tezy_dokonczenie.py --sprawdzenia --bieg 2026-09-15-a
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

LADOWANIE = Path(__file__).resolve().parent.parent / "ladowanie"
sys.path.insert(0, str(LADOWANIE))

import normy_tez as N            # noqa: E402  rozbiór napisu normy → jednostki
import normy_tez_wczytaj as L    # noqa: E402  źródła norm, schemat, indeksy, sprawdzenia

ZRODLA = L.ZRODLA
PARTIA = L.PARTIA


# --------------------------------------------------------------------------- wznowienie


def juz_wczytane(con, bieg: str, zrodlo: str) -> set[int]:
    """Zbiór kluczy tez/autotez już wpisanych w danym biegu i źródle — do pominięcia.

    W jednym (bieg, zrodlo_normy) wypełniona jest tylko jedna kolumna klucza, więc unia
    `teza_id` i `autoteza_id` nie miesza identyfikatorów z różnych tabel."""
    with con.cursor() as cur:
        cur.execute(
            "SELECT coalesce(teza_id, autoteza_id) FROM pismiennictwo.norma_tezy"
            " WHERE bieg = %s AND zrodlo_normy = %s", (bieg, zrodlo))
        return {r[0] for r in cur.fetchall()}


def powolania_partii(con, orzeczenia: set[int]) -> dict[int, set[int]]:
    """orzeczenie_nr → jednostki z `orzecznictwo.powolanie`, tylko dla numerów tej partii.

    Zapytanie idzie po `powolanie_pkey` (orzeczenie_nr wiodący) — Index Only Scan, koszt
    rzędu partii. Zastępuje wczytanie całej tabeli do pamięci (przyczyna OOM ładowacza)."""
    if not orzeczenia:
        return {}
    wynik: dict[int, set[int]] = {}
    with con.cursor() as cur:
        cur.execute(
            "SELECT orzeczenie_nr, jednostka_id FROM orzecznictwo.powolanie"
            " WHERE orzeczenie_nr = ANY(%s)", (list(orzeczenia),))
        for nr, jid in cur:
            wynik.setdefault(nr, set()).add(jid)
    return wynik


# --------------------------------------------------------------------------- wczytanie


def _pusta_metryka() -> dict:
    return {"wierszy": 0, "pominietych": 0, "rozwiazana": 0, "czesciowo": 0,
            "nierozwiazana": 0, "przypiec": 0, "do_warstwy_1": 0, "poza_warstwa_1": 0,
            "zgodna_z_powolaniem": 0, "publikowalnych": 0}


def wczytaj(con, bieg: str, zrodla: tuple[str, ...], na_sucho: bool,
            partia: int = PARTIA, probka: int | None = None) -> dict:
    """Rozbiór i zapis warstwy 1, partiami, z pominięciem już wczytanych.

    `na_sucho` (domyślnie) liczy i nic nie zapisuje. `probka` ogranicza liczbę
    NOWYCH (nie pominiętych) rekordów na źródło — do suchej próby."""
    s = N.Slowniki.z_bazy()
    for o in s.ostrzezenia:
        print(f"  ostrzeżenie słownika: {o}", file=sys.stderr)
    metryka: dict = {"bieg": bieg, "na_sucho": na_sucho,
                     "kiedy": dt.datetime.now().isoformat(timespec="seconds"), "zrodla": {}}

    for nazwa in zrodla:
        t0 = time.monotonic()
        pomijaj = juz_wczytane(con, bieg, nazwa)
        licz = _pusta_metryka()
        licz["juz_w_biegu"] = len(pomijaj)
        metody: dict[str, int] = {}
        powody: dict[str, int] = {}
        odlozone: dict[str, int] = {}
        bufor: list[dict] = []   # rekordy partii: pola normy + jednostki + numer orzeczenia

        def zrzut() -> None:
            if not bufor:
                return
            pow = powolania_partii(con, {r["orzeczenie_nr"] for r in bufor})
            for r in bufor:
                zgodna = (bool(r["jedn"] & pow.get(r["orzeczenie_nr"], set()))
                          if r["jedn"] else None)
                r["zgodna"] = zgodna
                licz["zgodna_z_powolaniem"] += bool(zgodna)
            if na_sucho:
                bufor.clear()
                return
            with con.cursor() as cur:
                cur.execute("SET lock_timeout = '5s'")
                # INSERT ... RETURNING: id nowej normy jest od razu kluczem obcym jednostki;
                # COPY id nie zwraca, a zgadywanie po ORDER BY byłoby wyścigiem z innymi sesjami.
                ident: list[int] = []
                cur.executemany(
                    "INSERT INTO pismiennictwo.norma_tezy (bieg, teza_id, autoteza_id,"
                    " orzeczenie_nr, norma_tekst, akt_prawny, zrodlo_normy, stan, powod,"
                    " flagi, publikowalna, zgodna_z_powolaniem)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    [r["norma"] + (r["zgodna"],) for r in bufor], returning=True)
                while True:
                    ident.append(cur.fetchone()[0])
                    if not cur.nextset():
                        break
                assert len(ident) == len(bufor), (len(ident), len(bufor))
                with cur.copy(
                    "COPY pismiennictwo.norma_tezy_jednostka (norma_tezy_id, bieg,"
                    " jednostka_id, eli, numer_kanon, dopisek, metoda, droga_aktu, czlon,"
                    " czlon_wiodacy, do_warstwy_1) FROM STDIN") as kopia:
                    for i, r in enumerate(bufor):
                        for wiersz in r["jednostki"]:
                            kopia.write_row([ident[i]] + wiersz)
            con.commit()
            bufor.clear()

        for n in L.zrodlo_norm(con, nazwa, odlozone):
            klucz = n.teza_id if n.teza_id is not None else n.autoteza_id
            if klucz in pomijaj:
                licz["pominietych"] += 1
                continue
            w = L._rozwiaz(s, n)
            licz["wierszy"] += 1
            licz[w.stan] += 1
            licz["publikowalnych"] += bool(n.publikowalna)
            if w.powod:
                powody[w.powod] = powody.get(w.powod, 0) + 1
            jednostki: list[list] = []
            jedn: set[int] = set()
            for p in w.przypiecia:
                do_w1 = N.do_warstwy_1(p.metoda)
                licz["przypiec"] += 1
                licz["do_warstwy_1" if do_w1 else "poza_warstwa_1"] += 1
                metody[p.metoda] = metody.get(p.metoda, 0) + 1
                jedn.add(p.jednostka_id)
                jednostki.append([bieg, p.jednostka_id, p.eli, p.numer_kanon, p.dopisek or None,
                                  p.metoda, p.droga_aktu, p.czlon, p.wiodaca, do_w1])
            bufor.append({
                "norma": (bieg, n.teza_id, n.autoteza_id, n.orzeczenie_nr, n.norma_tekst,
                          n.akt_prawny or None, nazwa, w.stan, w.powod, list(n.flagi),
                          n.publikowalna),
                "jednostki": jednostki, "jedn": jedn, "orzeczenie_nr": n.orzeczenie_nr})
            if len(bufor) >= partia:
                zrzut()
            if probka and licz["wierszy"] >= probka:
                break
        zrzut()

        licz["sekund"] = round(time.monotonic() - t0, 1)
        licz["precyzja"] = (round(100 * licz["rozwiazana"] / licz["wierszy"], 1)
                            if licz["wierszy"] else None)
        licz["metody"] = dict(sorted(metody.items(), key=lambda t: -t[1]))
        licz["powody_nierozwiazania"] = dict(sorted(powody.items(), key=lambda t: -t[1])[:20])
        if odlozone:
            licz["odlozone"] = odlozone
        metryka["zrodla"][nazwa] = licz
        print(f"{nazwa}: {licz['wierszy']} nowych (pominięto {licz['pominietych']}), "
              f"rozwiązanych {licz['rozwiazana']} ({licz['precyzja']}%), "
              f"przypięć {licz['przypiec']} (warstwa 1: {licz['do_warstwy_1']}), "
              f"{licz['sekund']} s")
    return metryka


# --------------------------------------------------------------------------- CLI


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bieg", default="2026-09-15-a")
    ap.add_argument("--zrodla", default=",".join(ZRODLA),
                    help=f"po przecinku z: {', '.join(ZRODLA)}")
    ap.add_argument("--wczytaj", action="store_true",
                    help="ZAPIS do bazy (partiami, wznawialny). Bez tego — tryb suchy.")
    ap.add_argument("--probka", type=int, default=None,
                    help="ogranicz do N nowych rekordów na źródło (sucha próba)")
    ap.add_argument("--partia", type=int, default=PARTIA)
    ap.add_argument("--zaloz-tabele", action="store_true")
    ap.add_argument("--indeksy", action="store_true")
    ap.add_argument("--sprawdzenia", action="store_true")
    ap.add_argument("--cofnij-bieg", action="store_true")
    ap.add_argument("--metryka", default=None, help="zapis metryki do pliku (opcjonalnie)")
    a = ap.parse_args(argv)
    zrodla = tuple(z for z in a.zrodla.split(",") if z)
    na_sucho = not a.wczytaj
    # read-only tylko przy suchym wczytaniu; tryby DDL/porządkowe muszą pisać
    pisze = a.zaloz_tabele or a.indeksy or a.cofnij_bieg or a.sprawdzenia

    con = L.polacz(read_only=na_sucho and not pisze)
    try:
        if a.cofnij_bieg:
            L.cofnij_bieg(con, a.bieg)
            return 0
        if a.zaloz_tabele:
            L.zaloz_tabele(con)
            return 0
        if a.indeksy:
            L.zaloz_indeksy(con)
            return 0
        if a.sprawdzenia:
            w = L.sprawdzenia(con, a.bieg)
            print(json.dumps(w, ensure_ascii=False, indent=2))
            return 0 if all(v is True or (isinstance(v, dict) and all(v.values()))
                            for v in w["ocena"].values()) else 1

        metryka = wczytaj(con, a.bieg, zrodla, na_sucho, a.partia, a.probka)
        print(json.dumps(metryka, ensure_ascii=False, indent=2))
        if a.metryka:
            Path(a.metryka).write_text(json.dumps(metryka, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
            print(f"metryka → {a.metryka}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
