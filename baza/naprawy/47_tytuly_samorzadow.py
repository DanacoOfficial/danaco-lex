#!/usr/bin/env python3
"""Tytul aktu samorzadu zawodowego odczytany ze skladu.

3 519 z 11 420 aktow samorzadow zawodowych ma `tytul` pusty — wydawca nie daje
metryki, a ladowacz brал tytul wylacznie z niej. Bez tytulu akt jest niewidoczny
dla wyszukiwania po tytule (`TorGalezi`) i dla kazdego wykazu.

Tytul stoi w pierwszych wierszach pliku skladu, w postaci drukowanej przez organ:

    UCHWAŁA NR 2/2019
    IX KRAJOWEGO ZJAZDU BIEGŁYCH REWIDENTÓW
    z dnia 10 czerwca 2019 r.
    w sprawie rozpatrzenia i zatwierdzenia sprawozdania z dzialalnosci

Bierzemy wiersze niepuste od poczatku pliku, konczac na zdaniu `w sprawie …`
(wraz z jego kontynuacja) albo po szostym wierszu. Zapis addytywny: rejestr
cofniecia `naprawy.tytul_samorzady_przed_20260917`, ruszamy wylacznie wiersze
z pustym tytulem.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/47_tytuly_samorzadow.py --na-sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/47_tytuly_samorzadow.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "tytul-samorzady-2026-09-17"
MAKS_WIERSZY = 6
MAKS_ZNAKOW = 400


def tytul_z_pliku(sciezka: Path) -> str | None:
    try:
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    wiersze: list[str] = []
    for surowy in tekst.splitlines():
        wiersz = re.sub(r"\s+", " ", surowy).strip()
        if not wiersz:
            continue
        # `Na podstawie …` to podstawa prawna, juz tresc aktu — tytul konczy sie przed nia
        if re.match(r"(?i)^(na podstawie|dzia[lł] i\b|rozdzia[lł] )", wiersz) and wiersze:
            break
        wiersze.append(wiersz)
        if re.match(r"(?i)^w\s+sprawie\b", wiersz) and len(wiersze) > 1:
            # zdanie `w sprawie …` bywa lamane; dobierz kontynuacje bez kropki na koncu
            break
        if len(wiersze) >= MAKS_WIERSZY:
            break
    if not wiersze:
        return None
    tytul = " ".join(wiersze)[:MAKS_ZNAKOW].strip()
    return tytul or None


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    pol = psycopg.connect(DSN, autocommit=False)
    if a.wykonaj:
        pol.execute("""
            CREATE TABLE IF NOT EXISTS naprawy.tytul_samorzady_przed_20260917 (
                akt_id     bigint      NOT NULL,
                tytul_przed text,
                tytul_po   text        NOT NULL,
                bieg       text        NOT NULL,
                zapisano   timestamptz NOT NULL DEFAULT now(),
                PRIMARY KEY (akt_id, bieg))""")
        pol.commit()

    wiersze = pol.execute(
        "SELECT id, plik_skladu, samorzad FROM samorzady_budowa.akt "
        "WHERE tytul IS NULL OR tytul = '' ORDER BY id").fetchall()
    licznik = collections.Counter()
    wg_samorzadu = collections.Counter()
    przyklady: list[str] = []
    for akt_id, plik, samorzad in wiersze:
        licznik["zbadanych"] += 1
        sciezka = KORZEN / plik if not plik.startswith("/") else Path(plik)
        tytul = tytul_z_pliku(sciezka)
        if not tytul:
            licznik["bez_tytulu_w_pliku"] += 1
            continue
        licznik["odczytanych"] += 1
        wg_samorzadu[samorzad] += 1
        if len(przyklady) < 5:
            przyklady.append(tytul[:120])
        if a.wykonaj:
            pol.execute("""
                INSERT INTO naprawy.tytul_samorzady_przed_20260917 (akt_id, tytul_przed, tytul_po, bieg)
                SELECT id, tytul, %s, %s FROM samorzady_budowa.akt WHERE id = %s
                ON CONFLICT DO NOTHING""", (tytul, BIEG, akt_id))
            pol.execute(
                "UPDATE samorzady_budowa.akt SET tytul = %s WHERE id = %s AND (tytul IS NULL OR tytul = '')",
                (tytul, akt_id))
    if a.wykonaj:
        pol.commit()
    print(json.dumps({
        "bieg": BIEG,
        "tryb": "wykonaj" if a.wykonaj else "na-sucho",
        **licznik,
        "wg_samorzadu": dict(wg_samorzadu.most_common()),
        "przyklady": przyklady,
        "cofniecie": ("UPDATE samorzady_budowa.akt a SET tytul = r.tytul_przed "
                      f"FROM naprawy.tytul_samorzady_przed_20260917 r "
                      f"WHERE r.akt_id = a.id AND r.bieg = '{BIEG}'"),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
