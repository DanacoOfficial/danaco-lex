#!/usr/bin/env python3
"""Polskie litery z kodowania kroju wydawcy w tekstach Dz.U. i M.P. z lat 2000–2009.

PDF-y Dziennika Ustaw i Monitora Polskiego z tych lat mają kroje z własnym kodowaniem: `pdftotext` oddaje
„si´" zamiast „się", „Paƒstwowej" zamiast „Państwowej", „nale˝y" zamiast „należy". Tak weszło 789 plików
składu i 787 tekstów aktów w bazie. Tabela zamiany jest ustalona z samych plików (częstość znaku i słowa,
w których stoi) i stała dla wszystkich roczników.

Zamiana idzie słowo po słowie, bo umowy międzynarodowe są drukowane w kolumnach kilku języków w jednym wierszu.
Znaki jednoznaczne (´ ∏ ˝ ƒ Ê ¸ ¢ ¡ Â ˚ Ñ å) zamienia się zawsze. Litery francuskie są w tych plikach zepsute
inaczej (è → ¯, ê → ˘, ç → ˜) i wracają na swoje miejsce, więc ç i ê to zawsze ć i ź, a è na początku słowa to Ź.
Litera à zostaje w słowach francuskich (à, là, déjà, voilà, słowa z é), poza nimi jest ą. Wiersz z zapisem
matematycznym (∑, ∗) zmienia tylko słowa z polskimi literami kroju — ∏ we wzorze jest iloczynem. Samodzielne ∫ to francuskie à.

Skład: plik oryginalny do `zrodla/kwarantanna/2026-09-19-kodowanie-kroju/`, poprawiony na jego miejsce,
wykaz `ewidencja/akty/KODOWANIE-KROJU-20260919.tsv`. Baza: `akty.akt_tekst.tekst` (tekst całego aktu, próg
5 znaków kroju), rejestr cofnięcia `naprawy.kodowanie_kroju_20260919` (akt_id, stary tekst). Tryb `--baza-reszta`:
brzmienia przepisów, tytuły jednostek i aktów, teksty złożone — wiersze z ´ ˝ ƒ Ê albo ∏ wewnątrz słowa
(jednostka bywa krótka, więc bez progu), rejestr `naprawy.kodowanie_kroju_reszta_20260919`.

    python-lex baza/naprawy/83_kodowanie_kroju_dzu_mp.py --sklad LISTA [--wykonaj]
    python-lex baza/naprawy/83_kodowanie_kroju_dzu_mp.py --baza [--wykonaj]
    python-lex baza/naprawy/83_kodowanie_kroju_dzu_mp.py --baza-reszta [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-kodowanie-kroju"
WYKAZ = ROBOCZE / "akty" / "KODOWANIE-KROJU-20260919.tsv"
REJESTR = "naprawy.kodowanie_kroju_20260919"
REJESTR_RESZTA = "naprawy.kodowanie_kroju_reszta_20260919"
WZORZEC_SQL = "[´˝ƒÊ]|[[:alpha:]]∏[[:alpha:]]"
# (tabela, kolumny klucza, kolumna tekstu)
RESZTA = [("akty.brzmienie", ("id",), "tekst"), ("akty.jednostka", ("id",), "tytul"),
          ("akty.akt", ("id",), "tytul"), ("akty.akt_tekst_zlozony", ("akt_id", "postac"), "tekst")]

JEDNOZNACZNE = str.maketrans({"´": "ę", "∏": "ł", "˝": "ż", "ƒ": "ń", "Ê": "ś", "¸": "Ł", "¢": "Ę", "¡": "Ń",
                              "Â": "Ś", "˚": "Ż", "Ñ": "Ą", "å": "Ć", "ç": "ć", "ê": "ź",
                              "¯": "è", "˘": "ê", "˜": "ç"})
ZNACZNIKI = re.compile(r"[´∏˝ƒÊ¸¢¡Â˚Ñå]")
MATEMATYKA = re.compile(r"[∑∗]")
POLSKIE_ZNAKI = re.compile(r"[´˝ƒÊ¸¢¡Â˚Ñåàçê]")
FRANCUSKIE_ELIZJE = re.compile(r"^(l|d|qu|n|s|j|c|jusqu|lorsqu|puisqu)’")
TOKEN = re.compile(r"\S+")
FRANCUSKIE_Z_A = {"à", "là", "déjà", "voilà", "au-delà", "celà", "holà"}


def slowo(m: re.Match) -> str:
    s = m.group()
    if s.rstrip(".,;:") in ("∫", "qu’∫"):
        return s.replace("∫", "à")
    nowe = s.translate(JEDNOZNACZNE)
    if s.startswith("è"):
        nowe = "Ź" + nowe[1:]
    rdzen = s.strip(".,;:()«»„”\"'’-").lower()
    if "à" in nowe and rdzen not in FRANCUSKIE_Z_A and "é" not in s and not FRANCUSKIE_ELIZJE.match(rdzen):
        nowe = nowe.replace("à", "ą")
    return nowe


def napraw(tekst: str) -> tuple[str, int]:
    """Tekst po zamianie i liczba zamienionych znaków. Wiersze matematyczne zostają bez zmian."""
    wynik, zmian = [], 0
    for wiersz in tekst.split("\n"):
        if MATEMATYKA.search(wiersz):
            # Wiersz ze wzorem: tylko słowa z polskimi literami kroju, symbole wzoru (∏ jako iloczyn) zostają.
            nowy = TOKEN.sub(lambda m: slowo(m) if POLSKIE_ZNAKI.search(m.group()) else m.group(), wiersz)
        else:
            nowy = TOKEN.sub(slowo, wiersz)
        zmian += sum(x != y for x, y in zip(wiersz, nowy))
        wynik.append(nowy)
    return "\n".join(wynik), zmian


def zepsuty(tekst: str) -> bool:
    """Tekst w kodowaniu kroju: co najmniej 5 znaków jednoznacznych poza wierszami matematycznymi."""
    return sum(len(ZNACZNIKI.findall(w)) for w in tekst.split("\n") if not MATEMATYKA.search(w)) >= 5


def sklad(lista: Path, wykonaj: bool) -> None:
    wiersze = []
    for rel in lista.read_text(encoding="utf-8").split():
        sciezka = KORZEN / rel
        stary = sciezka.read_text(encoding="utf-8")
        if not zepsuty(stary):
            print(f"pominięty (mniej niż 5 znaków kroju): {rel}")
            continue
        nowy, zmian = napraw(stary)
        reszta = len(ZNACZNIKI.findall(nowy))
        wiersze.append(f"{sciezka.name}\t{rel}\t{zmian}\t{reszta}")
        if wykonaj:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            os.rename(sciezka, KWARANTANNA / sciezka.name)
            sciezka.write_text(nowy, encoding="utf-8")
    print(f"plików do poprawy: {len(wiersze)}, zamienionych znaków: {sum(int(w.split(chr(9))[2]) for w in wiersze)}, "
          f"zostało znaków kroju: {sum(int(w.split(chr(9))[3]) for w in wiersze)}")
    if wykonaj:
        with WYKAZ.open("a", encoding="utf-8") as f:
            f.writelines(f"{w}\n" for w in wiersze)


def baza(wykonaj: bool) -> None:
    with psycopg.connect(DSN) as c:
        wiersze = c.execute("SELECT akt_id, tekst FROM akty.akt_tekst WHERE tekst ~ '[´∏˝ƒ]'").fetchall()
        do_zmiany = [(i, t, *napraw(t)) for i, t in wiersze if zepsuty(t)]
        print(f"wierszy z kodowaniem kroju: {len(do_zmiany)} z {len(wiersze)} trafionych wzorcem, "
              f"zamienionych znaków: {sum(z for *_, z in do_zmiany)}")
        if not wykonaj:
            return
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (akt_id bigint PRIMARY KEY, stary_tekst text NOT NULL,"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (akt_id, stary_tekst) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                          [(i, t) for i, t, _, _ in do_zmiany])
            k.executemany("UPDATE akty.akt_tekst SET tekst = %s WHERE akt_id = %s",
                          [(n, i) for i, _, n, _ in do_zmiany])
        print(f"zapisano {len(do_zmiany)} wierszy, rejestr {REJESTR}")


def baza_reszta(wykonaj: bool) -> None:
    with psycopg.connect(DSN) as c:
        if wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR_RESZTA} (tabela text, klucz text, kolumna text,"
                      " stary text NOT NULL, kiedy timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tabela, klucz, kolumna))")
        for tabela, klucze, kolumna in RESZTA:
            wiersze = c.execute(f"SELECT {', '.join(klucze)}, {kolumna} FROM {tabela} WHERE {kolumna} ~ %s",
                                (WZORZEC_SQL,)).fetchall()
            zmiany = [(w[:-1], w[-1], n) for w in wiersze if (n := napraw(w[-1])[0]) != w[-1]]
            print(f"{tabela}.{kolumna}: trafionych {len(wiersze)}, do poprawy {len(zmiany)}", flush=True)
            if not wykonaj or not zmiany:
                continue
            warunek = " AND ".join(f"{k} = %s" for k in klucze)
            with c.cursor() as k:
                k.executemany(f"INSERT INTO {REJESTR_RESZTA} (tabela, klucz, kolumna, stary) VALUES (%s, %s, %s, %s)"
                              " ON CONFLICT DO NOTHING",
                              [(tabela, "/".join(map(str, kl)), kolumna, s) for kl, s, _ in zmiany])
                k.executemany(f"UPDATE {tabela} SET {kolumna} = %s WHERE {warunek}", [(n, *kl) for kl, _, n in zmiany])
            c.commit()


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--sklad", type=Path, help="lista ścieżek względem katalogu projektu")
    g.add_argument("--baza", action="store_true")
    g.add_argument("--baza-reszta", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    if w.sklad:
        sklad(w.sklad, w.wykonaj)
    elif w.baza_reszta:
        baza_reszta(w.wykonaj)
    else:
        baza(w.wykonaj)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
