#!/usr/bin/env python3
"""Porządek w dubletach orzeczeń (`orzecznictwo.orzeczenie.duplikat_do`): cykle, łańcuchy i fałszywe dublety.

Weryfikator kanałów (19.09.2026) pokazał, że część orzeczeń nie ma pliku w składzie, bo naprawa 68 buduje plik
tylko orzeczeniu głównemu (duplikat_do IS NULL), a jego dublety dokłada do niego:
  • cykle — A wskazuje B, a B wskazuje A (10 162 wiersze) albo dłuższe koło; żadne nie jest główne, więc nikt
    nie dostaje pliku. Tu: w każdej spójnej grupie dubletów głównym zostaje orzeczenie już główne, a gdy go nie
    ma — to o najniższym numerze; pozostałe wskazują wprost na nie (łańcuchy A→B→C spłaszczone do A→C);
  • dublet samego siebie (duplikat_do = nr, 10 wierszy) — staje się główny;
  • fałszywe dublety — dublet z inną datą niż główny i z inną treścią (gonty 5-wyrazowe: wspólnych mniej niż 80 %
    mniejszego zbioru; obie treści niepuste). To inne rozstrzygnięcie w tej samej sprawie (np. postanowienie
    o kosztach po wyroku), nie kopia — staje się orzeczeniem głównym z własnym plikiem.
Stary stan do rejestru `naprawy.dublety_orzeczen_20260919` (nr, stary duplikat_do, powód). Numery orzeczeń, których
pliki trzeba zbudować lub przebudować (nowe główne i ich dotychczasowe główne), do
`ewidencja/orzeczenia/DUBLETY-PORZADEK-20260919.nr.txt` — dla naprawy 68 `--przebuduj`.

    python-lex baza/naprawy/88_dublety_orzeczen_porzadek.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
REJESTR = "naprawy.dublety_orzeczen_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "DUBLETY-PORZADEK-20260919.nr.txt"
PROG = 0.8
RX_SLOWO = re.compile(r"\w+")


def gonty(t: str) -> set[tuple[str, ...]]:
    w = RX_SLOWO.findall(t.lower())
    return {tuple(w[i:i + 5]) for i in range(len(w) - 4)}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    zmiany: dict[int, tuple[int | None, int | None, str]] = {}  # nr -> (stary, nowy, powód)
    with psycopg.connect(DSN) as c:
        dup = dict(c.execute("SELECT nr, duplikat_do FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NOT NULL").fetchall())
        # 1. Spójne grupy dubletów (graf nieskierowany na krawędziach nr—duplikat_do).
        sasiedzi = defaultdict(set)
        for n, d in dup.items():
            sasiedzi[n].add(d)
            sasiedzi[d].add(n)
        widziane: set[int] = set()
        for start in list(sasiedzi):
            if start in widziane:
                continue
            grupa, stos = set(), [start]
            while stos:
                x = stos.pop()
                if x in grupa:
                    continue
                grupa.add(x)
                stos.extend(sasiedzi[x] - grupa)
            widziane |= grupa
            glowne = sorted(x for x in grupa if x not in dup)
            korzen = glowne[0] if glowne else min(grupa)
            for x in grupa:
                if x == korzen:
                    if x in dup:
                        zmiany[x] = (dup[x], None, "cykl: nowy główny" if dup[x] != x else "dublet samego siebie")
                elif x in dup and dup[x] != korzen:
                    zmiany[x] = (dup[x], korzen, "łańcuch albo cykl: wskazanie wprost na główny")
                elif x not in dup:
                    zmiany[x] = (None, korzen, "druga głowa grupy")  # dwa główne w jednej grupie: pod niższy numer
        print("grupy dubletów: zmian wskazań", Counter(p for *_, p in zmiany.values()), flush=True)
        # 2. Fałszywe dublety: inna data i inna treść niż u głównego (po uporządkowaniu grup).
        docelowe = {n: (zmiany[n][1] if n in zmiany else d) for n, d in dup.items()}
        for n, g in list(zmiany.items()):
            if g[0] is None and g[1] is not None:
                docelowe[n] = g[1]
        pary = [(n, g) for n, g in docelowe.items() if g is not None]
        falszywe = 0
        for i in range(0, len(pary), 5000):
            kawalek = pary[i:i + 5000]
            nry = [x for p in kawalek for x in p]
            dane = {r[0]: r[1:] for r in c.execute("SELECT nr, data_orzeczenia, tresc FROM orzecznictwo.orzeczenie"
                                                   " WHERE nr = ANY(%s)", (nry,))}
            for n, g in kawalek:
                (dn, tn), (dg, tg) = dane[n], dane[g]
                if dn == dg or not (tn or "").strip() or not (tg or "").strip():
                    continue
                gn, gg = gonty(tn), gonty(tg)
                if gn and gg and len(gn & gg) / min(len(gn), len(gg)) < PROG:
                    zmiany[n] = (dup.get(n), None, "fałszywy dublet: inna data i inna treść")
                    falszywe += 1
        print(f"fałszywych dubletów: {falszywe}", flush=True)
        do_plikow = set()
        for n, (stary, nowy, _) in zmiany.items():
            do_plikow |= {x for x in (n, stary, nowy) if x is not None}
        print(f"zmian razem: {len(zmiany)}; orzeczeń do budowy lub przebudowy pliku: {len(do_plikow)}", flush=True)
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stary_duplikat_do bigint,"
                  " nowy_duplikat_do bigint, powod text, kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, stary_duplikat_do, nowy_duplikat_do, powod) VALUES (%s, %s, %s, %s)"
                          " ON CONFLICT DO NOTHING", [(n, s, nw, p) for n, (s, nw, p) in zmiany.items()])
            k.executemany("UPDATE orzecznictwo.orzeczenie SET duplikat_do = %s WHERE nr = %s",
                          [(nw, n) for n, (_, nw, _) in zmiany.items()])
    WYKAZ.write_text("".join(f"{n}\n" for n in sorted(do_plikow)), encoding="utf-8")
    print(f"zapisano; wykaz do przebudowy: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
