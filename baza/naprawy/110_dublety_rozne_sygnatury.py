#!/usr/bin/env python3
"""Fałszywe dublety spraw seryjnych: dublet z inną sygnaturą niż główny i z własną treścią.

Weryfikator kanałów (19.09.2026, runda 2) znalazł 301 plików kanału `archiwum-rtf-danaco`, których pierwowzorem
w składzie miało być orzeczenie o innej sygnaturze. Baza zna te orzeczenia, ale jako dublety (`duplikat_do`,
zwykle z flagą `oznaczony-duplikatem-w-bazie-zastanej`) cudzego orzeczenia: sprawy seryjne tego samego dnia
(postanowienia o odrzuceniu skargi, o kosztach, zwolnieniu od kosztów), w których tekst różni się sygnaturą,
stroną i kilkoma liczbami. Naprawa 68 buduje plik tylko orzeczeniu głównemu, więc tekstu tych orzeczeń nie było
w składzie. Naprawa 88 rozdzielała fałszywe dublety tylko przy innej dacie.

Dublet D orzeczenia głównego G staje się orzeczeniem głównym, gdy sygnatury różnią się numerem sprawy (nie samym
zapisem: odstępy, znaki diakrytyczne, „I SA” wobec „II SA” przy tym samym numerze zostają dubletami), a treść D:
  • ma w nagłówku (pierwsze 800 znaków po ściśnięciu) własną sygnaturę, a nie ma sygnatury G — osobno ogłoszone
    orzeczenie w sprawie seryjnej; obie sygnatury w nagłówku (sprawy połączone) — zostaje dubletem;
  • albo nie ma w nagłówku żadnej z nich, w całej treści nie ma sygnatury G i treść jest inna niż treść G (teksty
    Portalu i CBOSA zwykle nie powtarzają sygnatury w treści);
treść D z sygnaturą G (a bez własnej) należy do G — zostaje dubletem. Treść D bez sygnatury i taka sama jak treść G
(po ściśnięciu; podobieństwo co najmniej 0,995) zostaje dubletem: baza zastana wstawiła tekst orzeczenia głównego, a tekstu własnego nie ma (w 11
takich przypadkach kanał `archiwum-rtf-danaco` miał tekst własny, różny od głównego — naprawa 111). Te pary idą do
`ewidencja/orzeczenia/SERYJNE-TRESC-GLOWNEGO-20260919.tsv` — do dociągnięcia tekstu własnego u wydawcy.
Sygnatury porównywane po ściśnięciu (bez odstępów i kropek, małe litery), bez cyfry tuż za numerem.
Stary stan do rejestru `naprawy.dublety_rozne_sygnatury_20260919`. Bieg liczy też powiązania linii redakcyjnych
przepięte przez naprawę 99 z D na G (19.09.2026: zero). Numery D i G do przebudowy plików:
`ewidencja/orzeczenia/DUBLETY-ROZNE-SYGNATURY-20260919.nr.txt` (naprawa 68 `--przebuduj`).

    python-lex baza/naprawy/110_dublety_rozne_sygnatury.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import difflib
import os
import re
import unicodedata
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
REJESTR = "naprawy.dublety_rozne_sygnatury_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "DUBLETY-ROZNE-SYGNATURY-20260919.nr.txt"
KOPIE = ROBOCZE / "orzeczenia" / "SERYJNE-TRESC-GLOWNEGO-20260919.tsv"
RX_SCISK = re.compile(r"[\s.]+")
NAGLOWEK = 800
KOPIA = 0.995  # podobieństwo treści bez sygnatury, od którego to tekst orzeczenia głównego („[pic]” itp.)


def scisk(t: str) -> str:
    return RX_SCISK.sub("", t).lower()


def klucz(sygnatura: str) -> str:
    """Sygnatura bez odstępów, kropek i znaków diakrytycznych — do rozpoznania samego innego zapisu."""
    t = unicodedata.normalize("NFKD", (sygnatura or "").replace("ł", "l").replace("Ł", "L"))
    return re.sub(r"[^0-9a-z/]", "", "".join(z for z in t if not unicodedata.combining(z)).lower())


def czesci(sygnatura: str) -> list[str]:
    return [s for s in (scisk(x) for x in re.split(r"[,;]", sygnatura or "")) if len(s) >= 5]


def jest_w(sygnatury: list[str], tekst: str) -> bool:
    for s in sygnatury:
        i = tekst.find(s)
        while i >= 0:
            if not tekst[i + len(s):i + len(s) + 1].isdigit():
                return True
            i = tekst.find(s, i + 1)
    return False


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        pary = c.execute("""SELECT o.nr, o.duplikat_do FROM orzecznictwo.orzeczenie o
                            JOIN orzecznictwo.orzeczenie g ON g.nr = o.duplikat_do
                            WHERE o.sygnatura_norm <> g.sygnatura_norm AND length(o.tresc) > 200""").fetchall()
        print(f"dubletów z inną sygnaturą i treścią: {len(pary)}", flush=True)
        wynik, falszywe, kopie = Counter(), [], []
        for i in range(0, len(pary), 2000):
            kawalek = pary[i:i + 2000]
            dane = {r[0]: r[1:] for r in c.execute(
                "SELECT nr, sygnatura, tresc, data_orzeczenia FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)",
                ([x for p in kawalek for x in p],))}
            for d, g in kawalek:
                (sd, td, dd), (sg, tg, dg) = dane[d], dane[g]
                td, tg = scisk(td or ""), scisk(tg or "")
                cd, cg = czesci(sd), czesci(sg)
                if not cd or not cg:
                    wynik["sygnatura nieczytelna"] += 1
                    continue
                if klucz(sd) == klucz(sg) or klucz(sd) in klucz(sg) or klucz(sg) in klucz(sd) \
                        or re.findall(r"\d+", sd) == re.findall(r"\d+", sg):
                    wynik["ta sama sprawa, inny zapis sygnatury"] += 1
                    continue
                naglowek = td[:NAGLOWEK]
                wlasna, cudza = jest_w(cd, naglowek), jest_w(cg, naglowek)
                if wlasna and cudza:
                    wynik["obie sygnatury w nagłówku (sprawy połączone)"] += 1
                elif cudza or (not wlasna and jest_w(cg, td)):
                    wynik["treść dubletu z sygnaturą głównego"] += 1
                else:
                    if not wlasna and (td == tg or difflib.SequenceMatcher(
                            None, td[:4000], tg[:4000], autojunk=False).ratio() >= KOPIA):
                        wynik["treść bez sygnatury, taka sama jak głównego (zostaje)"] += 1
                        kopie.append((d, sd, dd, g, sg))
                        continue
                    powod = "własna sygnatura w nagłówku" if wlasna else "treść bez sygnatury, inna niż głównego"
                    wynik[powod] += 1
                    wynik["  w tym ta sama data" if dd == dg else "  w tym inna data"] += 1
                    falszywe.append((d, g, powod))
        for k, v in wynik.items():
            print(f"  {k}: {v}")
        nry = {d for d, _, _ in falszywe}
        linie = c.execute("SELECT count(*) FROM naprawy.linia_orzeczenie_dublety_20260919 WHERE orzeczenie_nr = ANY(%s)",
                          (list(nry),)).fetchone()[0]
        print(f"powiązań linii przepiętych przez 99 z tych dubletów: {linie}")
        if not w.wykonaj or not falszywe:
            return 0
        with KOPIE.open("w", encoding="utf-8") as f:
            f.write("nr\tsygnatura\tdata\tnr_glownego\tsygnatura_glownego\n")
            f.writelines(f"{d}\t{sd}\t{dd}\t{g}\t{sg}\n" for d, sd, dd, g, sg in sorted(kopie))
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stary_duplikat_do bigint,"
                  " powod text, kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, stary_duplikat_do, powod) VALUES (%s, %s, %s)"
                          " ON CONFLICT DO NOTHING",
                          [(d, g, "inna sygnatura: " + p) for d, g, p in falszywe])
            k.executemany("UPDATE orzecznictwo.orzeczenie SET duplikat_do = NULL WHERE nr = %s AND duplikat_do = %s",
                          [(d, g) for d, g, _ in falszywe])
    WYKAZ.write_text("".join(f"{n}\n" for n in sorted({x for d, g, _ in falszywe for x in (d, g)})), encoding="utf-8")
    print(f"zapisano; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
