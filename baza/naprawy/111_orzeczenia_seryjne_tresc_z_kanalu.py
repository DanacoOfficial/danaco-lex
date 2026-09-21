#!/usr/bin/env python3
"""Orzeczenia seryjne scalone z cudzym orzeczeniem — tekst własny z kanału `archiwum-rtf-danaco`.

Weryfikator kanałów (19.09.2026, runda 2; wykaz `syg301_szczegoly.tsv` jego katalogu roboczego) znalazł 301 plików
kanału `zrodla/orzeczenia/archiwum-rtf-danaco/tekst/`, które poszły do kosza z pierwowzorem w składzie o INNEJ
sygnaturze: baza ma te orzeczenia jako dublety (`duplikat_do`) cudzego orzeczenia z tej samej serii spraw, a części
z nich (tekst Portalu bez sygnatury) dała tekst orzeczenia głównego. Tu, dla każdego wiersza wykazu:
  • dublet D z sygnaturą i datą z kanału staje się orzeczeniem głównym (rejestr naprawy 110,
    `naprawy.dublety_rozne_sygnatury_20260919`, powód „kanał archiwum-rtf”); drugi wiersz D o tej samej sygnaturze
    i dacie (to samo orzeczenie wczytane dwa razy, 3 przypadki) zostaje dubletem D;
  • gdy treść D w bazie nie ma własnej sygnatury, a jest taka sama jak u orzeczenia głównego albo ma jego sygnaturę,
    treść D bierze się z pliku kanału (z kosza; bez znacznika „*” na początku), stara do rejestru
    `naprawy.orzeczenia_tresc_z_kanalu_20260919`.
Numery D i dotychczasowych głównych do przebudowy plików: `ewidencja/orzeczenia/SERYJNE-Z-KANALU-20260919.nr.txt`.
Z `--wykaz-kanalow` (po przebudowie plików naprawą 68) wiersze `ewidencja/PRZENIESIENIA-kanaly.tsv` tych 301 plików
dostają pierwowzór — nowy plik orzeczenia D (stary wykaz do `ewidencja/PRZENIESIENIA-kanaly.tsv.przed-111`).

    python-lex baza/naprawy/111_orzeczenia_seryjne_tresc_z_kanalu.py WYKAZ_WERYFIKATORA KOSZ_KANALOW [--wykonaj]
    python-lex baza/naprawy/111_orzeczenia_seryjne_tresc_z_kanalu.py WYKAZ_WERYFIKATORA KOSZ_KANALOW --wykaz-kanalow
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import os
import shutil
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
KOSZ = Path("/danaco/kosz") / str(KORZEN).lstrip("/")
_spec = importlib.util.spec_from_file_location("n110", Path(__file__).with_name("110_dublety_rozne_sygnatury.py"))
n110 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n110)
REJESTR_TRESCI = "naprawy.orzeczenia_tresc_z_kanalu_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "SERYJNE-Z-KANALU-20260919.nr.txt"
PRZENIESIENIA = ROBOCZE / "PRZENIESIENIA-kanaly.tsv"
ORZECZENIA = KORZEN / "zrodla" / "orzeczenia"


def katalogi_kosza(wykaz_kosza: Path) -> dict[str, list[Path]]:
    """Katalog nadrzędny w projekcie → katalogi kosza kanałów (człon <czas>_do-kosza-kanaly-20260919)."""
    wynik: dict[str, list[Path]] = {}
    for w in wykaz_kosza.read_text(encoding="utf-8").splitlines()[1:]:
        k = Path(w.split("\t")[0])
        wynik.setdefault(str(k.parent.relative_to(KOSZ)), []).append(k)
    return wynik


def w_koszu(sciezka: str, katalogi: dict[str, list[Path]]) -> Path | None:
    czlony = sciezka.split("/")
    for i in range(len(czlony) - 1, 0, -1):
        for k in katalogi.get("/".join(czlony[:i]), []):
            p = k.joinpath(*czlony[i:])
            if p.exists():
                return p
    return None


def wiersze_weryfikatora(wykaz: Path) -> list[tuple[str, str, str, list[tuple]]]:
    wynik = []
    for w in wykaz.read_text(encoding="utf-8").splitlines():
        p = w.split("\t")
        wynik.append((p[1], p[2], p[3], ast.literal_eval(p[7].removeprefix("baza="))))
    return wynik


def plik_orzeczenia(nr: int, sygnatura: str, data) -> Path | None:
    """Plik orzeczenia w składzie po końcówce „_<nr>.txt” (katalog roku z daty albo rok-nieustalony)."""
    rok = str(data.year) if data else "rok-nieustalony"
    for instancja in ORZECZENIA.iterdir():
        katalog = instancja / rok
        if katalog.is_dir():
            for p in katalog.glob(f"*_{nr}.txt"):
                return p
    return None


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("wykaz", type=Path, help="syg301_szczegoly.tsv weryfikatora kanałów")
    a.add_argument("kosz", type=Path, help="ewidencja/KOSZ-kanaly.tsv")
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--wykaz-kanalow", action="store_true", help="po przebudowie: pierwowzory w PRZENIESIENIA-kanaly.tsv")
    w = a.parse_args()
    wiersze = wiersze_weryfikatora(w.wykaz)
    katalogi = katalogi_kosza(w.kosz)
    with psycopg.connect(DSN) as c:
        if w.wykaz_kanalow:
            return wykaz_kanalow(c, wiersze)
        glowne, tresci, podwojne, liczby = [], [], [], Counter()
        for sygnatura, data, kanal, baza in wiersze:
            d = baza[0][0]
            for inny, *_ in baza[1:]:
                podwojne.append((inny, d))
            sd, td, dup = c.execute("SELECT sygnatura, tresc, duplikat_do FROM orzecznictwo.orzeczenie"
                                        " WHERE nr = %s", (d,)).fetchone()
            if dup is None:
                liczby["już główne"] += 1
                continue
            sg, tg = c.execute("SELECT sygnatura, tresc FROM orzecznictwo.orzeczenie WHERE nr = %s", (dup,)).fetchone()
            glowne.append((d, dup))
            ts, gs = n110.scisk(td or ""), n110.scisk(tg or "")
            wlasna = n110.jest_w(n110.czesci(sd), ts[:n110.NAGLOWEK])
            cudza = n110.jest_w(n110.czesci(sg), ts[:n110.NAGLOWEK])
            if wlasna and not cudza:
                liczby["treść własna w bazie"] += 1
                continue
            plik = w_koszu(kanal, katalogi)
            if plik is None:
                liczby["brak pliku kanału w koszu"] += 1
                continue
            nowa = plik.read_text(encoding="utf-8").removeprefix("*").strip() + "\n"
            if not n110.jest_w(n110.czesci(sd), n110.scisk(nowa)):
                liczby["plik kanału bez sygnatury orzeczenia"] += 1
                continue
            liczby["treść z kanału" + (" (była taka sama jak głównego)" if ts == gs else "")] += 1
            tresci.append((d, td, nowa, str(plik)))
        print(f"wierszy: {len(wiersze)}; dublet → główny: {len(glowne)}; drugi wiersz tego samego: {len(podwojne)}")
        for k, v in liczby.items():
            print(f"  {k}: {v}")
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {n110.REJESTR} (nr bigint PRIMARY KEY, stary_duplikat_do bigint,"
                  " powod text, kiedy timestamptz NOT NULL DEFAULT now())")
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR_TRESCI} (nr bigint PRIMARY KEY, stara_tresc text,"
                  " plik_kanalu text, kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {n110.REJESTR} (nr, stary_duplikat_do, powod) VALUES (%s, %s, %s)"
                          " ON CONFLICT DO NOTHING",
                          [(d, g, "inna sygnatura: kanał archiwum-rtf") for d, g in glowne]
                          + [(x, g, "ta sama sygnatura i data co orzeczenie seryjne z kanału") for x, _ in podwojne
                             for g in [c.execute("SELECT duplikat_do FROM orzecznictwo.orzeczenie WHERE nr = %s",
                                                 (x,)).fetchone()[0]]])
            k.executemany("UPDATE orzecznictwo.orzeczenie SET duplikat_do = NULL WHERE nr = %s AND duplikat_do = %s",
                          glowne)
            k.executemany("UPDATE orzecznictwo.orzeczenie SET duplikat_do = %s WHERE nr = %s",
                          [(d, x) for x, d in podwojne])
            k.executemany(f"INSERT INTO {REJESTR_TRESCI} (nr, stara_tresc, plik_kanalu) VALUES (%s, %s, %s)"
                          " ON CONFLICT DO NOTHING", [(d, t, p) for d, t, _, p in tresci])
            k.executemany("UPDATE orzecznictwo.orzeczenie SET tresc = %s, znakow_tresci = length(%s) WHERE nr = %s",
                          [(t, t, d) for d, _, t, _ in tresci])
    WYKAZ.write_text("".join(f"{n}\n" for n in sorted({x for p in glowne for x in p})), encoding="utf-8")
    print(f"zapisano; wykaz: {WYKAZ}")
    return 0


def wykaz_kanalow(c: psycopg.Connection, wiersze) -> int:
    """Pierwowzór w PRZENIESIENIA-kanaly.tsv: plik orzeczenia z sygnaturą kanału zamiast cudzego."""
    nowe = {}
    for sygnatura, _, kanal, baza in wiersze:
        nr, sd, data, dup = c.execute("SELECT nr, sygnatura, data_orzeczenia, duplikat_do FROM orzecznictwo.orzeczenie"
                                      " WHERE nr = %s", (baza[0][0],)).fetchone()
        plik = plik_orzeczenia(nr, sd, data) if dup is None else None
        if plik is None:
            print(f"  brak pliku orzeczenia {nr} ({sygnatura})")
            continue
        nowe[kanal] = (f"orzeczenie DanacoLex {nr} w składzie (sprawa seryjna, dotąd dublet cudzego orzeczenia;"
                       f" naprawa 111 19.09.2026); pierwowzór: {plik.relative_to(KORZEN)}")
    shutil.copy2(PRZENIESIENIA, PRZENIESIENIA.with_name(PRZENIESIENIA.name + ".przed-111"))
    # Tylko „\n” dzieli wiersze (splitlines dzieliłby też na U+2028 i \x1c w opisach).
    linie, zmienione = PRZENIESIENIA.read_text(encoding="utf-8").split("\n"), 0
    for i, linia in enumerate(linie):
        pola = linia.split("\t")
        if len(pola) >= 2 and pola[0] in nowe and pola[1] == "kosz":
            linie[i] = f"{pola[0]}\t{pola[1]}\t{nowe[pola[0]]}"
            zmienione += 1
    PRZENIESIENIA.write_text("\n".join(linie), encoding="utf-8")
    print(f"wierszy wykazu kanałów zmienionych: {zmienione} z {len(wiersze)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
