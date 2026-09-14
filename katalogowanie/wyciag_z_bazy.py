#!/usr/bin/env python3
"""Wyciag tresci zrodlowej z migawki lex.db do plikow JSONL.

Baza otwierana wylacznie do odczytu. Warstwa pochodna — fragmenty, wektory,
indeksy pelnotekstowe, dziennik napraw, konfiguracja i dane eksploatacyjne —
jest pomijana: odtwarzamy ja od nowa, wiec jej przenoszenie nie ma sensu.

Orzeczenia rozkladane sa na pliki wedlug rodzaju organu i rocznika, akty
wedlug publikatora i rocznika. Pozostale tabele ida w calosci, dzielone na
czesci po ILE_NA_CZESC wierszy.
"""
import json
import os
import sqlite3
import subprocess
import sys
import time

BAZA = "/danaco/projekty/danaco-lex/stara-baza/baza-lex-migawka-20260914/lex.db"
CEL = "/danaco/projekty/danaco-lex/zrodla/wyciag"
ILE_NA_CZESC = 200_000

# Tabela -> katalog docelowy. Kolejnosc ma znaczenie tylko dla czytelnosci logu.
CALOSCIA = [
    ("akty", "akty"),
    ("akty_zrodlo", "akty"),
    ("akty_wersje", "akty"),
    ("akty_tj_powiazania", "akty"),
    ("akty_aliasy", "akty"),
    ("akty_bez_rejestru", "akty"),
    ("akty_subskrypcje", "akty"),
    ("jednostki_struktury", "akty"),
    ("artykuly", "artykuly"),
    ("artykuly_historyczne", "artykuly"),
    ("komentarze", "pismiennictwo"),
    ("linie", "pismiennictwo"),
    ("linia_orzeczenia", "pismiennictwo"),
    ("autotezy_ai", "pismiennictwo"),
    ("klauzule_niedozwolone", "klauzule"),
    ("klauzula_orzeczenia", "klauzule"),
    ("orzeczenia_publikacje", "powiazania"),
    ("orzeczenia_ranga", "powiazania"),
    ("orzeczenia_sad_norm", "powiazania"),
    ("orzeczenie_przepisy", "powiazania"),
    ("orzeczenie_cytuje", "powiazania"),
]

log_plik = None


def log(tekst):
    stempel = time.strftime("%H:%M:%S")
    wiersz = f"[{stempel}] {tekst}"
    print(wiersz)
    sys.stdout.flush()
    if log_plik:
        log_plik.write(wiersz + "\n")
        log_plik.flush()


def polacz():
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA mmap_size=8589934592")
    c.execute("PRAGMA cache_size=-2000000")
    return c


def spakuj(sciezka):
    """Pakuje plik zstd i usuwa oryginal. Zwraca rozmiar po spakowaniu."""
    subprocess.run(["zstd", "-3", "-q", "--rm", "-T2", sciezka], check=True)
    return os.path.getsize(sciezka + ".zst")


def zrzut_calosci(c, tabela, katalog):
    kat = os.path.join(CEL, katalog)
    os.makedirs(kat, exist_ok=True)
    t0 = time.time()
    n = czesc = 0
    uchwyt = None
    pliki = []
    for wiersz in c.execute(f'SELECT * FROM "{tabela}"'):
        if n % ILE_NA_CZESC == 0:
            if uchwyt:
                uchwyt.close()
            czesc += 1
            sciezka = os.path.join(kat, f"{tabela}.{czesc:04d}.jsonl")
            uchwyt = open(sciezka, "w", encoding="utf-8")
            pliki.append(sciezka)
        uchwyt.write(json.dumps(dict(wiersz), ensure_ascii=False) + "\n")
        n += 1
    if uchwyt:
        uchwyt.close()
    bajty = sum(spakuj(p) for p in pliki)
    log(f"  {tabela:26s} {n:>10,} wierszy  {len(pliki):>3d} czesci  "
        f"{bajty/1048576:>8.1f} MB  [{time.time()-t0:.0f}s]".replace(",", " "))
    return n


def zrzut_orzeczen(c):
    """Orzeczenia wedlug rodzaju organu i rocznika daty wyroku."""
    kat = os.path.join(CEL, "orzeczenia")
    os.makedirs(kat, exist_ok=True)
    t0 = time.time()
    uchwyty = {}
    liczniki = {}
    n = 0
    for wiersz in c.execute("SELECT * FROM orzeczenia"):
        d = dict(wiersz)
        typ = (d.get("sad_typ") or "nieoznaczony").replace("/", "-")
        data = str(d.get("data_wyroku") or "")
        rok = data[:4] if len(data) >= 4 and data[:4].isdigit() else "bez-daty"
        klucz = (typ, rok)
        if klucz not in uchwyty:
            podkat = os.path.join(kat, typ)
            os.makedirs(podkat, exist_ok=True)
            uchwyty[klucz] = open(os.path.join(podkat, f"{rok}.jsonl"),
                                  "w", encoding="utf-8")
            liczniki[klucz] = 0
        uchwyty[klucz].write(json.dumps(d, ensure_ascii=False) + "\n")
        liczniki[klucz] += 1
        n += 1
        if n % 250_000 == 0:
            log(f"    ... {n:,} orzeczen, {len(uchwyty)} plikow".replace(",", " "))
    for u in uchwyty.values():
        u.close()
    log(f"  orzeczenia: {n:,} w {len(uchwyty)} plikach, pakuje".replace(",", " "))
    bajty = 0
    for (typ, rok) in uchwyty:
        bajty += spakuj(os.path.join(kat, typ, f"{rok}.jsonl"))
    log(f"  orzeczenia {n:>10,} wierszy  {len(uchwyty):>3d} plikow  "
        f"{bajty/1073741824:>6.2f} GB  [{time.time()-t0:.0f}s]".replace(",", " "))
    wg_typu = {}
    for (typ, rok), ile in liczniki.items():
        wg_typu[typ] = wg_typu.get(typ, 0) + ile
    for typ, ile in sorted(wg_typu.items(), key=lambda x: -x[1]):
        log(f"      {typ:16s} {ile:>10,}".replace(",", " "))
    return n, wg_typu


def main():
    global log_plik
    os.makedirs(CEL, exist_ok=True)
    log_plik = open(os.path.join(CEL, "wyciag.log"), "a", encoding="utf-8")
    log("=== wyciag z lex.db ===")
    c = polacz()
    metryka = {}

    log("tabele w calosci:")
    for tabela, katalog in CALOSCIA:
        try:
            metryka[tabela] = zrzut_calosci(c, tabela, katalog)
        except Exception as e:
            log(f"  {tabela:26s} BLAD: {e}")

    log("orzeczenia wedlug organu i rocznika:")
    n, wg_typu = zrzut_orzeczen(c)
    metryka["orzeczenia"] = n
    metryka["orzeczenia_wg_organu"] = wg_typu

    with open(os.path.join(CEL, "METRYKA.json"), "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=2)
    log("=== koniec ===")


if __name__ == "__main__":
    main()
