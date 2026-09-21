#!/usr/bin/env python3
"""Teksty aktów nadzoru z uszkodzonych kopii kanałów zastąpione tekstem ze składu.

CO SIĘ STAŁO
`nadzor_wczytaj.py` czytał kopie z folderów kanałów `nadzorcze/` i `rio/`. Część kopii jest
uszkodzona: znaki `�`, ucięte nagłówki, sklejone słowa. Ten sam akt jest pozycją dziennika
urzędowego województwa i w pełnym tekście wydawcy leży w składzie `zrodla/akty/DzUrzWoj`.

REGUŁA
Wymieniany jest wyłącznie tekst uszkodzony (krzaki `�`, pusty, krótszy niż 300 znaków). Dostaje
tekst pliku składu tej samej pozycji (województwo, rok, pozycja), gdy plik jest czysty i jest tym
samym aktem: zawiera co najmniej PROG słów dotychczasowego tekstu albo, gdy ten jest samymi
krzakami, słów tytułu. Skład jest pierwowzorem i nie jest zmieniany. Rejestr
`naprawy.nadzor_tekst_ze_skladu_20260919` trzyma stary tekst, plik i liczbę znaków.

    python-lex baza/naprawy/63_nadzor_tekst_ze_skladu.py --na-sucho
    python-lex baza/naprawy/63_nadzor_tekst_ze_skladu.py --wykonaj
    python-lex baza/naprawy/63_nadzor_tekst_ze_skladu.py --cofnij
    python-lex baza/naprawy/63_nadzor_tekst_ze_skladu.py --zamknij-nienaprawialne

`--zamknij-nienaprawialne` (decyzja Operatora z 19.09.2026: „uszkodzone musimy usunąć, jeżeli nie mamy jak
dociągnąć"): tekst uszkodzony, dla którego skład nie ma czystego pliku tej pozycji, zostaje zdjęty z bazy
(`NULL`, liczba znaków 0), a stary tekst trafia do tego samego rejestru.
"""
from __future__ import annotations

import argparse
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
SKLAD = Path(__file__).resolve().parents[2] / "zrodla" / "akty" / "DzUrzWoj"
REJESTR = "naprawy.nadzor_tekst_ze_skladu_20260919"
PROG = 0.6
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")
RX_POZYCJA = re.compile(r"_(\d{4})_(?:(\d+)-)?(\d+)\.txt$")


def slowa(tekst: str) -> set[str]:
    return set(RX_SLOWO.findall(tekst.lower()))


def pliki_roku(woj: str, rok: int, pamiec: dict) -> dict[int, list[Path]]:
    klucz = (woj, rok)
    if klucz not in pamiec:
        pozycje: dict[int, list[Path]] = defaultdict(list)
        katalog = SKLAD / woj / str(rok)
        if katalog.is_dir():
            for nazwa in os.listdir(katalog):
                m = RX_POZYCJA.search(nazwa)
                if m:
                    pozycje[int(m.group(3))].append(katalog / nazwa)
        pamiec[klucz] = pozycje
    return pamiec[klucz]


def uszkodzony(tekst: str | None) -> bool:
    return not tekst or len(tekst) < 300 or "\ufffd" in tekst


def ten_sam_akt(tytul: str | None, w_bazie: str | None, w_skladzie: str) -> float:
    sklad = slowa(w_skladzie)
    baza, tyt = slowa(w_bazie or ""), slowa(tytul or "")
    z_bazy = len(baza & sklad) / len(baza) if len(baza) >= 20 else 0.0
    z_tytulu = len(tyt & sklad) / len(tyt) if len(tyt) >= 5 else 0.0
    return max(z_bazy, z_tytulu)


def plan(c: psycopg.Connection):
    wiersze = c.execute("""SELECT a.id, a.wojewodztwo, a.rok, a.pozycja, a.plik_zrodlowy, a.znakow_tresci,
                                  a.tytul, t.tekst
                           FROM nadzor_budowa.akt_nadzoru a LEFT JOIN nadzor_budowa.tresc t ON t.akt_id = a.id
                           ORDER BY a.id""").fetchall()
    pamiec: dict = {}
    zmiany, do_przejrzenia, liczby = [], [], Counter()
    for akt_id, woj, rok, poz, plik, znakow, tytul, tekst in wiersze:
        liczby["aktów"] += 1
        if not uszkodzony(tekst):
            liczby["tekst w bazie czysty — bez zmian"] += 1
            continue
        kandydaci = pliki_roku(woj, rok, pamiec).get(poz, []) if poz is not None else []
        if len(kandydaci) != 1:
            liczby["uszkodzony, brak pliku w składzie albo kilka"] += 1
            do_przejrzenia.append((akt_id, woj, rok, poz, "brak-pliku", len(kandydaci)))
            continue
        nowy = kandydaci[0].read_text(encoding="utf-8")
        zgodnosc = round(ten_sam_akt(tytul, tekst, nowy), 3)
        if uszkodzony(nowy) or zgodnosc < PROG:
            powod = "sklad-uszkodzony" if uszkodzony(nowy) else "tozsamosc-niepewna"
            liczby[f"uszkodzony, do przejrzenia: {powod}"] += 1
            do_przejrzenia.append((akt_id, woj, rok, poz, powod, zgodnosc))
            continue
        liczby["uszkodzony → tekst ze składu"] += 1
        zmiany.append((akt_id, tekst, plik, znakow, str(kandydaci[0]), zgodnosc, nowy))
    return zmiany, do_przejrzenia, liczby


def wykonaj(c: psycopg.Connection, zmiany: list) -> None:
    c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (
                    akt_id bigint PRIMARY KEY, stary_tekst text, stary_plik text, stary_znakow integer,
                    nowy_plik text NOT NULL, zgodnosc numeric, zapisano timestamptz NOT NULL DEFAULT now())""")
    with c.cursor().copy(f"COPY {REJESTR} (akt_id, stary_tekst, stary_plik, stary_znakow, nowy_plik, zgodnosc) FROM STDIN") as k:
        for akt_id, tekst, plik, znakow, nowy_plik, zgodnosc, _ in zmiany:
            k.write_row((akt_id, tekst, plik, znakow, nowy_plik, zgodnosc))
    c.execute("CREATE TEMP TABLE nowe (akt_id bigint PRIMARY KEY, tekst text, plik text) ON COMMIT DROP")
    with c.cursor().copy("COPY nowe (akt_id, tekst, plik) FROM STDIN") as k:
        for akt_id, _, _, _, nowy_plik, _, nowy in zmiany:
            k.write_row((akt_id, nowy, nowy_plik))
    n1 = c.execute("UPDATE nadzor_budowa.tresc t SET tekst = n.tekst FROM nowe n WHERE t.akt_id = n.akt_id").rowcount
    n2 = c.execute("""INSERT INTO nadzor_budowa.tresc (akt_id, tekst)
                      SELECT n.akt_id, n.tekst FROM nowe n
                      WHERE NOT EXISTS (SELECT 1 FROM nadzor_budowa.tresc t WHERE t.akt_id = n.akt_id)""").rowcount
    n3 = c.execute("""UPDATE nadzor_budowa.akt_nadzoru a SET plik_zrodlowy = n.plik, znakow_tresci = length(n.tekst)
                      FROM nowe n WHERE a.id = n.akt_id""").rowcount
    print(f"tekst w bazie wymieniony: {n1}, dopisany (nie było wiersza): {n2}, metryka aktu poprawiona: {n3}")


def zamknij(c: psycopg.Connection, do_przejrzenia: list) -> None:
    ids = [w[0] for w in do_przejrzenia]
    c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (
                    akt_id bigint PRIMARY KEY, stary_tekst text, stary_plik text, stary_znakow integer,
                    nowy_plik text NOT NULL, zgodnosc numeric, zapisano timestamptz NOT NULL DEFAULT now())""")
    n0 = c.execute(f"""INSERT INTO {REJESTR} (akt_id, stary_tekst, stary_plik, stary_znakow, nowy_plik, zgodnosc)
                       SELECT a.id, t.tekst, a.plik_zrodlowy, a.znakow_tresci, '(zdjęty — nienaprawialny)', NULL
                       FROM nadzor_budowa.akt_nadzoru a LEFT JOIN nadzor_budowa.tresc t ON t.akt_id = a.id
                       WHERE a.id = ANY(%s) ON CONFLICT (akt_id) DO NOTHING""", (ids,)).rowcount
    n1 = c.execute("UPDATE nadzor_budowa.tresc SET tekst = NULL WHERE akt_id = ANY(%s)", (ids,)).rowcount
    n2 = c.execute("""UPDATE nadzor_budowa.akt_nadzoru SET znakow_tresci = 0, plik_zrodlowy = NULL
                      WHERE id = ANY(%s)""", (ids,)).rowcount
    print(f"zdjęto uszkodzony tekst: {n1} (rejestr +{n0}), metryka wyzerowana: {n2}")


def cofnij(c: psycopg.Connection) -> None:
    n1 = c.execute(f"""UPDATE nadzor_budowa.tresc t SET tekst = r.stary_tekst FROM {REJESTR} r
                       WHERE t.akt_id = r.akt_id AND r.stary_tekst IS NOT NULL""").rowcount
    n2 = c.execute(f"""DELETE FROM nadzor_budowa.tresc t USING {REJESTR} r
                       WHERE t.akt_id = r.akt_id AND r.stary_tekst IS NULL""").rowcount
    n3 = c.execute(f"""UPDATE nadzor_budowa.akt_nadzoru a SET plik_zrodlowy = r.stary_plik, znakow_tresci = r.stary_znakow
                       FROM {REJESTR} r WHERE a.id = r.akt_id""").rowcount
    c.execute(f"DROP TABLE {REJESTR}")
    print(f"przywrócono tekst: {n1}, usunięto dopisane: {n2}, przywrócono metrykę: {n3}")


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    g.add_argument("--cofnij", action="store_true")
    g.add_argument("--zamknij-nienaprawialne", action="store_true")
    a.add_argument("--wykaz", type=Path, help="plik TSV z aktami do przejrzenia")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        if w.cofnij:
            cofnij(c)
            return 0
        zmiany, do_przejrzenia, liczby = plan(c)
        for nazwa, n in liczby.items():
            print(f"{nazwa:48s} {n:>7}")
        if w.wykaz:
            with w.wykaz.open("w", encoding="utf-8") as f:
                f.write("akt_id\twojewodztwo\trok\tpozycja\tpowod\tzgodnosc\n")
                for wiersz in do_przejrzenia:
                    f.write("\t".join(map(str, wiersz)) + "\n")
        if w.wykonaj:
            wykonaj(c, zmiany)
        if w.zamknij_nienaprawialne:
            wykonaj(c, zmiany)
            zamknij(c, do_przejrzenia)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
