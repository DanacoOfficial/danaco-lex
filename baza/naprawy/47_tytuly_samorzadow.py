#!/usr/bin/env python3
"""Tytul aktu odczytany ze skladu — samorzady zawodowe i dzienniki resortowe.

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
BIEG = "tytul-ze-skladu-2026-09-17"
MAKS_WIERSZY = 6
MAKS_ZNAKOW = 400


# Pierwszy wiersz tytulu aktu resortowego: nazwa rodzaju. Przed nim w pliku stoi
# koperta podpisu elektronicznego i winieta dziennika — jedno i drugie tytulem nie
# jest, a bez tego warunku wpisalibysmy do bazy „Tomasz Piotr Wyderka 2021.01.13 …".
WZ_RODZAJ = re.compile(
    r"(?i)^(zarz[ąa]dzenie|decyzja|obwieszczenie|komunikat|uchwa[łl]a|postanowienie|"
    r"porozumienie|wytyczne|regulamin|informacja|og[łl]oszenie|apel|stanowisko|"
    r"o[śs]wiadczenie|protok[óo][łl])\b")


# Sklad rozstrzela wersaliki na pojedyncze litery („M I N I S T R A"). Sklejamy je
# z powrotem, inaczej tytul w bazie jest nieczytelny i nie da sie go wyszukac.
# Granica wyrazu w rozstrzelonym skladzie to **dwie** spacje, wiec sklejanie musi
# isc na wierszu surowym, przed zwinieciem bialych znakow — inaczej „M I N I S T R A
# K U LT U R Y" zlewa sie w „MINISTRAKULTURY".
WZ_ROZSTRZELONE = re.compile(
    r"(?<![^\s])((?:[A-ZĄĆĘŁŃÓŚŹŻ] ){2,}[A-ZĄĆĘŁŃÓŚŹŻ])(?![^\s,.;:)])")


def _sklej_rozstrzelone(wiersz: str) -> str:
    return WZ_ROZSTRZELONE.sub(lambda m: m.group(1).replace(" ", ""), wiersz)


def _rozstrzelony(tytul: str) -> bool:
    """Czy sklad rozbil tytul na pojedyncze litery tak, ze granice wyrazow przepadly.

    W czesci dziennikow resortowych wiersz tytulowy stoi jako `M I N I S T R A
    K U L T U R Y` — z jedna spacja miedzy literami i jedna miedzy wyrazami.
    Sklejenie daje `MINISTRAKULTURY`, rozdzielenie jest niemozliwe bez slownika.
    Takiego tytulu nie zapisujemy: lepszy jawny brak niz zlepek w bazie.
    """
    tokeny = tytul.split()
    if len(tokeny) < 6:
        return False
    pojedyncze = sum(1 for t in tokeny if len(t) == 1)
    return pojedyncze / len(tokeny) > 0.3


def tytul_z_pliku(sciezka: Path, wymagaj_rodzaju: bool = False) -> str | None:
    try:
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    wiersze: list[str] = []
    zaczete = not wymagaj_rodzaju
    for surowy in tekst.splitlines()[:60]:
        wiersz = re.sub(r"\s+", " ", _sklej_rozstrzelone(surowy)).strip()
        if not wiersz:
            continue
        # rozstrzelenie sprawdzamy na wierszu SUROWYM: po sklejeniu pojedynczych
        # liter juz go nie widac, a granice wyrazow i tak przepadly w skladzie
        if _rozstrzelony(re.sub(r"\s+", " ", surowy).strip()):
            return None
        if not zaczete:
            if not WZ_RODZAJ.match(wiersz):
                continue
            zaczete = True
        # `Na podstawie …` to podstawa prawna, juz tresc aktu — tytul konczy sie przed nia
        if re.match(r"(?i)^(na podstawie|dzia[lł] i\b|rozdzia[lł] )", wiersz) and wiersze:
            break
        wiersze.append(wiersz)
        if re.match(r"(?i)^w\s+sprawie\b", wiersz) and len(wiersze) > 1:
            # zdanie `w sprawie …` bywa lamane; dobierz kontynuacje bez kropki na koncu
            break
        if len(wiersze) >= MAKS_WIERSZY:
            break
    if not wiersze or (wymagaj_rodzaju and not zaczete):
        return None
    tytul = " ".join(wiersze)[:MAKS_ZNAKOW].strip()
    return tytul or None


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--galaz", choices=("samorzady", "resortowe"), default="samorzady")
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    # Obie galezie maja ten sam ksztalt wady i to samo zrodlo naprawy: plik skladu.
    galaz = {
        "samorzady": ("samorzady_budowa.akt", "plik_skladu", "samorzad",
                      "naprawy.tytul_samorzady_przed_20260917"),
        "resortowe": ("dzienniki_resortowe_budowa.akt_resortowy", "plik_zrodlowy",
                      "publikator_id::text", "naprawy.tytul_resortowe_przed_20260917"),
    }[a.galaz]
    tabela, kolumna_pliku, kolumna_grupy, rejestr = galaz

    pol = psycopg.connect(DSN, autocommit=False)
    if a.wykonaj:
        pol.execute(f"""
            CREATE TABLE IF NOT EXISTS {rejestr} (
                akt_id     bigint      NOT NULL,
                tytul_przed text,
                tytul_po   text        NOT NULL,
                bieg       text        NOT NULL,
                zapisano   timestamptz NOT NULL DEFAULT now(),
                PRIMARY KEY (akt_id, bieg))""")
        pol.commit()

    wiersze = pol.execute(
        f"SELECT id, {kolumna_pliku}, {kolumna_grupy} FROM {tabela} "
        "WHERE (tytul IS NULL OR tytul = '') "
        f"AND {kolumna_pliku} IS NOT NULL ORDER BY id").fetchall()
    licznik = collections.Counter()
    wg_samorzadu = collections.Counter()
    przyklady: list[str] = []
    for akt_id, plik, samorzad in wiersze:
        licznik["zbadanych"] += 1
        sciezka = KORZEN / plik if not plik.startswith("/") else Path(plik)
        tytul = tytul_z_pliku(sciezka, wymagaj_rodzaju=(a.galaz == "resortowe"))
        if not tytul:
            licznik["bez_tytulu_albo_rozstrzelony"] += 1
            continue
        licznik["odczytanych"] += 1
        wg_samorzadu[samorzad] += 1
        if len(przyklady) < 5:
            przyklady.append(tytul[:120])
        if a.wykonaj:
            pol.execute(f"""
                INSERT INTO {rejestr} (akt_id, tytul_przed, tytul_po, bieg)
                SELECT id, tytul, %s, %s FROM {tabela} WHERE id = %s
                ON CONFLICT DO NOTHING""", (tytul, BIEG, akt_id))
            pol.execute(
                f"UPDATE {tabela} SET tytul = %s WHERE id = %s AND (tytul IS NULL OR tytul = '')",
                (tytul, akt_id))
    if a.wykonaj:
        pol.commit()
    print(json.dumps({
        "bieg": BIEG,
        "tryb": "wykonaj" if a.wykonaj else "na-sucho",
        **licznik,
        "wg_samorzadu": dict(wg_samorzadu.most_common()),
        "przyklady": przyklady,
        "galaz": a.galaz,
        "cofniecie": (f"UPDATE {tabela} a SET tytul = r.tytul_przed FROM {rejestr} r "
                      f"WHERE r.akt_id = a.id AND r.bieg = '{BIEG}'"),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
