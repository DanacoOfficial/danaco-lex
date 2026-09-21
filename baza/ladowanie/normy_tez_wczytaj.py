#!/usr/bin/env python3
"""Wczytanie norm tez do `pismiennictwo.norma_tezy` — etapy 2 i 3 projektu
„orzeczenia po normie i sygnaturze”.

Po co
-----
Wymaganie Operatora z 15.09.2026: na zapytanie o artykuł przychodzą orzeczenia, których
NORMA TEZY wskazuje ten artykuł. Etap 1 (`normy_tez.py`) zamienia napis normy na
jednostki aktu; ten ładowacz zapisuje wynik do bazy jako warstwę 1.

Cztery źródła normy
-------------------
====================  ===========================================================
`autoteza-ai-baza`    `pismiennictwo.teza.norma`, pochodzenie `autoteza-ai-baza`
`autoteza-gpu`        `pismiennictwo.teza.norma`, pochodzenie `autoteza-gpu`
`autoteza`            `pismiennictwo.autoteza.norma` (+ osobne `akt_prawny`)
`portal-legalbasis`   `<legalBasis>` z XML `zrodla/orzecznictwo/portal-ms-tresc`,
                      dopasowane po `teza_id = 'portal:<id>'`
`teza-yaml`           `zrodla/orzecznictwo/powiazania/orzeczenie_przepisy.*.jsonl.zst`
                      dla tez bazy zastanej
====================  ===========================================================

Portal `<references>` NIE jest normą tezy (to przepisy całego orzeczenia) — wyklucza je
CHECK na `zrodlo_normy`, nie tylko ten kod.

Twarde zasady biegu
-------------------
* zero ALTER TABLE i zero UPDATE/DELETE na tabelach zastanych — tylko CREATE TABLE
  i INSERT do dwóch nowych tabel;
* `lock_timeout` 5 s z ponowieniem przy DDL;
* każdy wiersz ma `bieg`, więc bieg cofa się jednym DELETE na nowej tabeli
  (`--cofnij-bieg`);
* indeksy wyłącznie CREATE INDEX CONCURRENTLY, poza transakcją;
* usługa produkcyjna 127.0.0.1:8713 nietknięta.

Użycie
------
    P=/danaco/programy/srodowiska/lex/bin/python3
    $P baza/ladowanie/normy_tez_wczytaj.py --na-sucho                # nic nie zapisuje
    $P baza/ladowanie/normy_tez_wczytaj.py --zaloz-tabele
    $P baza/ladowanie/normy_tez_wczytaj.py --bieg 2026-09-15-a
    $P baza/ladowanie/normy_tez_wczytaj.py --bieg 2026-09-15-a --indeksy
    $P baza/ladowanie/normy_tez_wczytaj.py --bieg 2026-09-15-a --sprawdzenia
    $P baza/ladowanie/normy_tez_wczytaj.py --bieg 2026-09-15-a --cofnij-bieg
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import normy_tez as N  # noqa: E402

KORZEN = N.KORZEN
SCHEMAT = KORZEN / "baza" / "schematy" / "22_normy_tez.sql"
INDEKSY = KORZEN / "baza" / "indeksy" / "12-normy-tez.sql"
METRYKA = KORZEN / "dzienniki" / "METRYKA-normy-tez.json"
MAPA_ID = N.MAPA_ID

ZRODLA = ("autoteza-ai-baza", "autoteza-gpu", "autoteza", "portal-legalbasis", "teza-yaml")
PARTIA = 20_000


# --------------------------------------------------------------------------- rekord


@dataclass
class Norma:
    """Jedna norma do zapisania — przed rozbiorem."""
    zrodlo_normy: str
    orzeczenie_nr: int
    norma_tekst: str
    teza_id: int | None = None
    autoteza_id: int | None = None
    akt_prawny: str = ""
    flagi: tuple[str, ...] = ()
    publikowalna: bool = True
    legal_bases: list[str] = field(default_factory=list)   # tylko Portal


# --------------------------------------------------------------------------- baza


def polacz(read_only: bool = False):
    import psycopg
    con = psycopg.connect(N.DSN)
    con.read_only = read_only
    return con


def _z_ponowieniem(con, sql: str, prob: int = 6) -> None:
    """DDL z lock_timeout 5 s i ponowieniem — inne sesje pracują równolegle."""
    import psycopg
    for n in range(prob):
        try:
            with con.cursor() as cur:
                cur.execute("SET lock_timeout = '5s'")
                cur.execute(sql)
            con.commit()
            return
        except psycopg.errors.LockNotAvailable:
            con.rollback()
            print(f"  zamek zajęty, ponowienie {n + 1}/{prob} za 10 s", file=sys.stderr)
            time.sleep(10)
    raise SystemExit("nie udało się wziąć zamka na DDL — spróbuj później")


def zaloz_tabele(con) -> None:
    tresc = SCHEMAT.read_text(encoding="utf-8")
    for blok in tresc.split(";\n"):
        # same komentarze nie są poleceniem, ale komentarz PRZED poleceniem zostaje
        polecenie = "\n".join(w for w in blok.splitlines() if not w.strip().startswith("--"))
        if polecenie.strip():
            _z_ponowieniem(con, polecenie)
    print(f"tabele z {SCHEMAT.name} założone (CREATE ... IF NOT EXISTS)")


def zaloz_indeksy(con) -> None:
    """CREATE INDEX CONCURRENTLY — poza transakcją, każde polecenie osobno."""
    con.rollback()
    poprzedni = con.autocommit
    con.autocommit = True
    try:
        for polecenie in (p.strip() for p in INDEKSY.read_text(encoding="utf-8").split(";")):
            if not polecenie or polecenie.startswith("--"):
                continue
            nazwa = polecenie.split("IF NOT EXISTS")[-1].split()[0]
            t0 = time.monotonic()
            with con.cursor() as cur:
                cur.execute(polecenie)
            print(f"  indeks {nazwa}: {time.monotonic() - t0:.1f} s")
    finally:
        con.autocommit = poprzedni


# --------------------------------------------------------------------------- źródła


def _tezy_z_norma(con, pochodzenie: str) -> Iterator[Norma]:
    # Czytamy oknami po id (keyset), a nie kursorem serwerowym: ładowacz zatwierdza
    # transakcję po każdej partii, a commit zamknąłby kursor serwerowy w pół drogi.
    ostatnie = 0
    while True:
        with con.cursor() as cur:
            cur.execute(
                "SELECT id, orzeczenie_nr, norma, postac, duplikat_do, bramka "
                "FROM pismiennictwo.teza "
                "WHERE pochodzenie = %s AND norma IS NOT NULL AND btrim(norma) <> '' "
                "AND id > %s ORDER BY id LIMIT 10000", (pochodzenie, ostatnie))
            wiersze = cur.fetchall()
        if not wiersze:
            return
        ostatnie = wiersze[-1][0]
        for (tid, nr, norma, postac, duplikat_do, bramka) in wiersze:
            yield Norma(zrodlo_normy=pochodzenie, orzeczenie_nr=nr, norma_tekst=norma,
                        teza_id=tid, flagi=N.flagi_tezy(bramka),
                        publikowalna=N.teza_publikowalna(postac, duplikat_do, bramka))


def _autotezy(con) -> Iterator[Norma]:
    ostatnie = 0
    while True:
        with con.cursor() as cur:
            cur.execute(
                "SELECT id, orzeczenie_nr, norma, akt_prawny, do_publikacji "
                "FROM pismiennictwo.autoteza "
                "WHERE norma IS NOT NULL AND btrim(norma) <> '' AND id > %s "
                "ORDER BY id LIMIT 10000", (ostatnie,))
            wiersze = cur.fetchall()
        if not wiersze:
            return
        ostatnie = wiersze[-1][0]
        for (aid, nr, norma, akt, do_pub) in wiersze:
            yield Norma(zrodlo_normy="autoteza", orzeczenie_nr=nr, norma_tekst=norma,
                        autoteza_id=aid, akt_prawny=akt or "",
                        publikowalna=N.autoteza_publikowalna(do_pub))


def _portal(con) -> Iterator[Norma]:
    """Tezy Portalu (`teza_id = 'portal:<id>'`) dopasowane do `<legalBasis>` z XML."""
    with con.cursor() as cur:
        cur.execute(
            "SELECT id, orzeczenie_nr, teza_id, postac, duplikat_do, bramka "
            "FROM pismiennictwo.teza WHERE pochodzenie = 'portal-orzeczen'")
        po_id = {t[2].removeprefix("portal:"): t for t in cur.fetchall()}
    for rekord in N.legal_basis_portalu(identyfikatory=po_id.keys()):
        wiersz = po_id.get(rekord["id"])
        if wiersz is None or not rekord["legalBases"]:
            continue
        (tid, nr, _tekst_id, postac, duplikat_do, bramka) = wiersz
        yield Norma(zrodlo_normy="portal-legalbasis", orzeczenie_nr=nr,
                    norma_tekst=" ; ".join(rekord["legalBases"]), teza_id=tid,
                    flagi=N.flagi_tezy(bramka), legal_bases=rekord["legalBases"],
                    publikowalna=N.teza_publikowalna(postac, duplikat_do, bramka))


def _mapa_id() -> dict[int, int]:
    mapa: dict[int, int] = {}
    with open(MAPA_ID, encoding="utf-8") as plik:
        next(plik)
        for w in plik:
            stare, nowe = w.rstrip("\n").split("\t")[:2]
            mapa[int(stare)] = int(nowe)
    return mapa


def _teza_yaml(con, odlozone: dict) -> Iterator[Norma]:
    """Normy z teza-yaml dla tez bazy zastanej.

    Założenie robocze (PROJEKT.md, do potwierdzenia): normę przypinamy do tezy tylko
    wtedy, gdy orzeczenie ma **dokładnie jedną** tezę bazy zastanej (`postac='teza'`,
    bez duplikatu). Orzeczenia z kilkoma tezami odkładamy i liczymy — zgadywanie, do
    której tezy należy nagłówek, byłoby przypięciem normy do cudzej tezy.
    """
    with con.cursor() as cur:
        cur.execute(
            "SELECT orzeczenie_nr, min(id), count(*), min(bramka) FROM pismiennictwo.teza "
            "WHERE pochodzenie = 'baza-zastana' AND postac = 'teza' AND duplikat_do IS NULL "
            "GROUP BY orzeczenie_nr")
        tezy = {nr: (tid, ile, bramka) for (nr, tid, ile, bramka) in cur.fetchall()}
    mapa = _mapa_id()
    razem: dict[int, list[str]] = {}
    for r in N.normy_teza_yaml():
        surowy = (r.get("surowy") or "").strip()
        if surowy:
            razem.setdefault(int(r["orzeczenie_id"]), []).append(surowy)
    for stare_id, czlony in sorted(razem.items()):
        nr = mapa.get(stare_id)
        if nr is None:
            odlozone["bez-mapy-id"] = odlozone.get("bez-mapy-id", 0) + 1
            continue
        wiersz = tezy.get(nr)
        if wiersz is None:
            odlozone["orzeczenie-bez-tezy-bazy-zastanej"] = \
                odlozone.get("orzeczenie-bez-tezy-bazy-zastanej", 0) + 1
            continue
        tid, ile, bramka = wiersz
        if ile != 1:
            odlozone["kilka-tez-w-orzeczeniu"] = odlozone.get("kilka-tez-w-orzeczeniu", 0) + 1
            continue
        yield Norma(zrodlo_normy="teza-yaml", orzeczenie_nr=nr,
                    norma_tekst=" ; ".join(czlony), teza_id=tid,
                    flagi=N.flagi_tezy(bramka), publikowalna=True)


def zrodlo_norm(con, nazwa: str, odlozone: dict) -> Iterator[Norma]:
    if nazwa in ("autoteza-ai-baza", "autoteza-gpu"):
        return _tezy_z_norma(con, nazwa)
    if nazwa == "autoteza":
        return _autotezy(con)
    if nazwa == "portal-legalbasis":
        return _portal(con)
    if nazwa == "teza-yaml":
        return _teza_yaml(con, odlozone)
    raise SystemExit(f"nieznane źródło normy: {nazwa}")


# --------------------------------------------------------------------------- wczytanie


def _rozwiaz(s: N.Slowniki, n: Norma) -> N.WynikNormy:
    if n.zrodlo_normy == "portal-legalbasis":
        return N.rozwiaz_normy_portalu(s, n.legal_bases)
    return N.rozwiaz_norme(s, n.norma_tekst, n.akt_prawny)


def _powolania(con) -> dict[int, set[int]]:
    """orzeczenie_nr → jednostki z `orzecznictwo.powolanie` (do zgodna_z_powolaniem)."""
    wynik: dict[int, set[int]] = {}
    with con.cursor(name="powolania") as cur:
        cur.itersize = 100_000
        cur.execute("SELECT orzeczenie_nr, jednostka_id FROM orzecznictwo.powolanie")
        for nr, jid in cur:
            wynik.setdefault(nr, set()).add(jid)
    return wynik


def wczytaj(con, bieg: str, zrodla: tuple[str, ...], na_sucho: bool,
            partia: int = PARTIA, limit: int | None = None) -> dict:
    s = N.Slowniki.z_bazy()
    if s.ostrzezenia:
        for o in s.ostrzezenia:
            print(f"  ostrzeżenie słownika: {o}", file=sys.stderr)
    powolania = _powolania(con)
    metryka: dict = {"bieg": bieg, "na_sucho": na_sucho, "zrodla_biblioteka": {},
                     "kiedy": dt.datetime.now().isoformat(timespec="seconds")}
    for nazwa in zrodla:
        t0 = time.monotonic()
        odlozone: dict[str, int] = {}
        licz = {"wierszy": 0, "rozwiazana": 0, "czesciowo": 0, "nierozwiazana": 0,
                "przypiec": 0, "do_warstwy_1": 0, "poza_warstwa_1": 0,
                "zgodna_z_powolaniem": 0, "publikowalnych": 0}
        metody: dict[str, int] = {}
        powody: dict[str, int] = {}
        bufor_norm: list[tuple] = []
        bufor_jedn: list[list] = []      # [indeks w buforze norm, ...pola]

        def zrzut() -> None:
            if not bufor_norm or na_sucho:
                bufor_norm.clear()
                bufor_jedn.clear()
                return
            with con.cursor() as cur:
                cur.execute("SET lock_timeout = '5s'")
                # INSERT ... RETURNING, bo identyfikatory nowych norm są potrzebne od razu
                # jako klucz obcy w drugiej tabeli; COPY id nie zwraca, a odgadywanie ich
                # po „ORDER BY id DESC” byłoby wyścigiem z innymi sesjami.
                ident: list[int] = []
                cur.executemany(
                    "INSERT INTO pismiennictwo.norma_tezy (bieg, teza_id, autoteza_id,"
                    " orzeczenie_nr, norma_tekst, akt_prawny, zrodlo_normy, stan, powod,"
                    " flagi, publikowalna, zgodna_z_powolaniem)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    bufor_norm, returning=True)
                while True:
                    ident.append(cur.fetchone()[0])
                    if not cur.nextset():
                        break
                assert len(ident) == len(bufor_norm), (len(ident), len(bufor_norm))
                with cur.copy(
                    "COPY pismiennictwo.norma_tezy_jednostka (norma_tezy_id, bieg, jednostka_id,"
                    " eli, numer_kanon, dopisek, metoda, droga_aktu, czlon, czlon_wiodacy,"
                    " do_warstwy_1) FROM STDIN"
                ) as kopia:
                    for wiersz in bufor_jedn:
                        kopia.write_row([ident[wiersz[0]]] + wiersz[1:])
            con.commit()
            bufor_norm.clear()
            bufor_jedn.clear()

        for n in zrodlo_norm(con, nazwa, odlozone):
            w = _rozwiaz(s, n)
            licz["wierszy"] += 1
            licz[w.stan] += 1
            licz["publikowalnych"] += bool(n.publikowalna)
            if w.powod:
                powody[w.powod] = powody.get(w.powod, 0) + 1
            jedn = {p.jednostka_id for p in w.przypiecia}
            zgodna = bool(jedn & powolania.get(n.orzeczenie_nr, set())) if jedn else None
            licz["zgodna_z_powolaniem"] += bool(zgodna)
            i = len(bufor_norm)
            bufor_norm.append((bieg, n.teza_id, n.autoteza_id, n.orzeczenie_nr,
                               n.norma_tekst, n.akt_prawny or None, nazwa, w.stan, w.powod,
                               list(n.flagi), n.publikowalna, zgodna))
            for p in w.przypiecia:
                do_w1 = N.do_warstwy_1(p.metoda)
                licz["przypiec"] += 1
                licz["do_warstwy_1" if do_w1 else "poza_warstwa_1"] += 1
                metody[p.metoda] = metody.get(p.metoda, 0) + 1
                bufor_jedn.append([i, bieg, p.jednostka_id, p.eli, p.numer_kanon,
                                   p.dopisek or None, p.metoda, p.droga_aktu, p.czlon,
                                   p.wiodaca, do_w1])
            if len(bufor_norm) >= partia:
                zrzut()
            if limit and licz["wierszy"] >= limit:
                break
        zrzut()
        licz["sekund"] = round(time.monotonic() - t0, 1)
        licz["metody"] = dict(sorted(metody.items(), key=lambda t: -t[1]))
        licz["powody_nierozwiazania"] = dict(sorted(powody.items(), key=lambda t: -t[1])[:20])
        if odlozone:
            licz["odlozone"] = odlozone
        metryka["zrodla_biblioteka"][nazwa] = licz
        print(f"{nazwa}: {licz['wierszy']} wierszy, rozwiązanych {licz['rozwiazana']}, "
              f"przypięć {licz['przypiec']} (warstwa 1: {licz['do_warstwy_1']}), "
              f"{licz['sekund']} s")
    return metryka


def cofnij_bieg(con, bieg: str) -> None:
    """Cofnięcie biegu: jeden DELETE na NOWEJ tabeli (jednostki lecą kaskadą)."""
    with con.cursor() as cur:
        cur.execute("SET lock_timeout = '5s'")
        cur.execute("DELETE FROM pismiennictwo.norma_tezy WHERE bieg = %s", (bieg,))
        ile = cur.rowcount
        cur.execute("DELETE FROM wspolne.pokolenie_aktywne WHERE obszar = 'norma-tezy'"
                    " AND bieg = %s", (bieg,))
    con.commit()
    print(f"cofnięto bieg {bieg}: {ile} norm")


# --------------------------------------------------------------------------- sprawdzenia


OCZEKIWANIA = {
    # PROJEKT.md, etap 2 i 3 — liczby z rozpoznania 15.09.2026
    "wierszy": {"autoteza-ai-baza": 89_349, "autoteza-gpu": 23_086, "autoteza": 46_199},
    "rozwiazanych_min": {"autoteza-ai-baza": 84_474, "autoteza-gpu": 20_821,
                         "autoteza": 45_685, "portal-legalbasis": 25_956},
    # Dolne granice z pełnego biegu 2026-09-15-b. Wcześniejsze wartości (86 270 i 25 856)
    # pochodziły z próby ograniczonej do 20 000 norm i przy pełnym materiale wypadały
    # za nisko. Kontrola pilnuje, żeby liczba orzeczeń nie SPADŁA — wzrost jest celem biegu.
    "orzeczen_z_bazy_min": 90_280,
    "orzeczen_z_portalu_min": 29_720,
}


def sprawdzenia(con, bieg: str) -> dict:
    w: dict = {}
    with con.cursor() as cur:
        cur.execute(
            "SELECT zrodlo_normy, count(*), count(*) FILTER (WHERE stan = 'rozwiazana'),"
            " count(*) FILTER (WHERE zgodna_z_powolaniem) FROM pismiennictwo.norma_tezy"
            " WHERE bieg = %s GROUP BY 1 ORDER BY 1", (bieg,))
        w["zrodla_biblioteka"] = {z: {"wierszy": a, "rozwiazanych": b, "zgodna_z_powolaniem": c}
                       for (z, a, b, c) in cur.fetchall()}

        # wiersze = niepuste normy w źródłach, w tej samej migawce
        cur.execute(
            "SELECT pochodzenie, count(*) FROM pismiennictwo.teza WHERE pochodzenie IN"
            " ('autoteza-ai-baza','autoteza-gpu') AND norma IS NOT NULL AND btrim(norma) <> ''"
            " GROUP BY 1")
        zrodlowe = dict(cur.fetchall())
        cur.execute("SELECT count(*) FROM pismiennictwo.autoteza WHERE norma IS NOT NULL"
                    " AND btrim(norma) <> ''")
        zrodlowe["autoteza"] = cur.fetchone()[0]
        w["wierszy_w_zrodlach"] = zrodlowe
        w["wierszy_zgodne_ze_zrodlem"] = all(
            w["zrodla_biblioteka"].get(z, {}).get("wierszy") == ile for z, ile in zrodlowe.items())

        cur.execute(
            "SELECT count(*) FROM pismiennictwo.norma_tezy_jednostka WHERE bieg = %s", (bieg,))
        w["przypiec"] = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM pismiennictwo.norma_tezy_jednostka"
                    " WHERE bieg = %s AND do_warstwy_1", (bieg,))
        w["przypiec_warstwa_1"] = cur.fetchone()[0]
        cur.execute("SELECT count(DISTINCT jednostka_id) FROM pismiennictwo.norma_tezy_jednostka"
                    " WHERE bieg = %s AND do_warstwy_1", (bieg,))
        w["roznych_jednostek"] = cur.fetchone()[0]

        # jednostek na normę (klasy 0 / 1 / 2+)
        cur.execute(
            "SELECT CASE WHEN n = 0 THEN '0' WHEN n = 1 THEN '1' ELSE '2+' END, count(*) FROM"
            " (SELECT t.id, count(j.id) n FROM pismiennictwo.norma_tezy t"
            "  LEFT JOIN pismiennictwo.norma_tezy_jednostka j ON j.norma_tezy_id = t.id"
            "  WHERE t.bieg = %s GROUP BY t.id) x GROUP BY 1 ORDER BY 1", (bieg,))
        w["jednostek_na_norme"] = dict(cur.fetchall())

        # orzeczenia z normą przypiętą do jednostki
        cur.execute(
            "SELECT count(DISTINCT t.orzeczenie_nr) FROM pismiennictwo.norma_tezy t"
            " JOIN pismiennictwo.norma_tezy_jednostka j ON j.norma_tezy_id = t.id"
            " WHERE t.bieg = %s AND t.zrodlo_normy <> 'portal-legalbasis'", (bieg,))
        w["orzeczen_z_bazy"] = cur.fetchone()[0]
        cur.execute(
            "SELECT count(DISTINCT t.orzeczenie_nr) FROM pismiennictwo.norma_tezy t"
            " JOIN pismiennictwo.norma_tezy_jednostka j ON j.norma_tezy_id = t.id"
            " WHERE t.bieg = %s AND t.zrodlo_normy = 'portal-legalbasis'", (bieg,))
        w["orzeczen_z_portalu"] = cur.fetchone()[0]
        cur.execute(
            "SELECT count(DISTINCT t.orzeczenie_nr) FROM pismiennictwo.norma_tezy t"
            " JOIN pismiennictwo.norma_tezy_jednostka j ON j.norma_tezy_id = t.id"
            " WHERE t.bieg = %s", (bieg,))
        w["orzeczen_razem"] = cur.fetchone()[0]

        # zero wierszy z Portal <references> — pilnuje tego CHECK, sprawdzamy też liczbą
        # psycopg 3 nie rozwija krotki w `IN %s` — lista przez `<> ALL(…)` robi to samo
        cur.execute("SELECT count(*) FROM pismiennictwo.norma_tezy WHERE bieg = %s"
                    " AND zrodlo_normy <> ALL(%s)", (bieg, list(ZRODLA)))
        w["wierszy_z_references"] = cur.fetchone()[0]

        # dwa punkty kontrolne z PROJEKT.md
        for jid, opis in ((34374, "art. 398^9 KPC"), (34106, "art. 233 KPC")):
            cur.execute(
                "SELECT count(*), count(DISTINCT t.orzeczenie_nr) FROM"
                " pismiennictwo.norma_tezy_jednostka j JOIN pismiennictwo.norma_tezy t"
                " ON t.id = j.norma_tezy_id WHERE j.bieg = %s AND j.jednostka_id = %s"
                " AND j.do_warstwy_1", (bieg, jid))
            tez, orz = cur.fetchone()
            w.setdefault("punkty_kontrolne", {})[opis] = {"tez": tez, "orzeczen": orz}

    o = OCZEKIWANIA
    w["ocena"] = {
        "wiersze_rowne_zrodlom": w["wierszy_zgodne_ze_zrodlem"],
        "rozwiazanych_nie_mniej_niz_etap1": {
            z: (w["zrodla_biblioteka"].get(z, {}).get("rozwiazanych", 0) >= m)
            for z, m in o["rozwiazanych_min"].items() if z in w["zrodla_biblioteka"]},
        "orzeczen_z_bazy_nie_mniej": w["orzeczen_z_bazy"] >= o["orzeczen_z_bazy_min"],
        "orzeczen_z_portalu_nie_mniej": w["orzeczen_z_portalu"] >= o["orzeczen_z_portalu_min"],
        "zero_wierszy_z_references": w["wierszy_z_references"] == 0,
    }
    return w


# --------------------------------------------------------------------------- CLI


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bieg", default=dt.date.today().isoformat())
    ap.add_argument("--zrodla", default=",".join(ZRODLA),
                    help=f"po przecinku z: {', '.join(ZRODLA)}")
    ap.add_argument("--na-sucho", action="store_true", help="policz, nic nie zapisuj")
    ap.add_argument("--zaloz-tabele", action="store_true")
    ap.add_argument("--indeksy", action="store_true")
    ap.add_argument("--sprawdzenia", action="store_true")
    ap.add_argument("--cofnij-bieg", action="store_true")
    ap.add_argument("--partia", type=int, default=PARTIA)
    ap.add_argument("--limit", type=int, default=None, help="tylko do prób")
    ap.add_argument("--metryka", default=str(METRYKA))
    a = ap.parse_args(argv)
    zrodla = tuple(z for z in a.zrodla.split(",") if z)

    con = polacz()
    try:
        if a.cofnij_bieg:
            cofnij_bieg(con, a.bieg)
            return 0
        if a.zaloz_tabele:
            zaloz_tabele(con)
            return 0
        if a.indeksy:
            zaloz_indeksy(con)
            return 0
        if a.sprawdzenia:
            w = sprawdzenia(con, a.bieg)
            print(json.dumps(w, ensure_ascii=False, indent=2))
            sciezka = Path(a.metryka)
            stara = json.loads(sciezka.read_text(encoding="utf-8")) if sciezka.exists() else {}
            stara.setdefault("biegi", {}).setdefault(a.bieg, {})["sprawdzenia"] = w
            sciezka.write_text(json.dumps(stara, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
            return 0 if all(
                v is True or (isinstance(v, dict) and all(v.values()))
                for v in w["ocena"].values()) else 1
        metryka = wczytaj(con, a.bieg, zrodla, a.na_sucho, a.partia, a.limit)
        sciezka = Path(a.metryka)
        stara = json.loads(sciezka.read_text(encoding="utf-8")) if sciezka.exists() else {}
        klucz = a.bieg + ("-na-sucho" if a.na_sucho else "")
        stara.setdefault("biegi", {}).setdefault(klucz, {})["wczytanie"] = metryka
        sciezka.write_text(json.dumps(stara, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
        print(f"metryka → {sciezka}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
