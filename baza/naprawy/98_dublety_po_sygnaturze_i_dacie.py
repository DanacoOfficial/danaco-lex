#!/usr/bin/env python3
"""Dublety orzeczeń głównych o tej samej sygnaturze, dacie i organie — jedna treść wczytana dwa razy.

Po naprawie 96 (sygnatura z wiersza metryki wydawcy) 47 178 grup orzeczeń głównych (95 155 wierszy) dzieli
sygnaturę (`sygnatura_norm`), datę i organ; w próbie 1 500 grup 91 % par ma tę samą treść (gonty 5-wyrazowe:
co najmniej 80 % mniejszego zbioru wspólne) — to to samo orzeczenie z dwóch źródeł, raz zapisane pod cudzą
sygnaturą. Zasada Operatora: jeden plik na orzeczenie. Tu: w grupie pary o tej samej treści łączą się
(zbiory rozłączne); głównym zostaje dokument z najdłuższą treścią (plik bierze treść od głównego), przy równej —
niższy numer; pozostałe dostają `duplikat_do`. Różna treść (wyrok i osobne uzasadnienie, dwa rozstrzygnięcia
jednego dnia) — bez zmian. Rejestr `naprawy.dublety_po_sygnaturze_20260919`; numery do przebudowy plików
(główne i nowe dublety, których pliki schodzą do kwarantanny): `ewidencja/orzeczenia/DUBLETY-PO-SYGNATURZE-20260919.nr.txt`.

    python-lex baza/naprawy/98_dublety_po_sygnaturze_i_dacie.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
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
REJESTR = "naprawy.dublety_po_sygnaturze_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "DUBLETY-PO-SYGNATURZE-20260919.nr.txt"
PROG = 0.8
RX_SLOWO = re.compile(r"\w+")


def gonty(t: str | None) -> set[tuple[str, ...]]:
    w = RX_SLOWO.findall((t or "").lower())
    return {tuple(w[i:i + 5]) for i in range(len(w) - 4)}


def korzen(rodzic: dict[int, int], x: int) -> int:
    while rodzic[x] != x:
        x = rodzic[x]
    return x


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby, zmiany = Counter(), []
    with psycopg.connect(DSN) as c:
        grupy = [r[0] for r in c.execute("""SELECT array_agg(nr ORDER BY nr) FROM orzecznictwo.orzeczenie
                                             WHERE duplikat_do IS NULL AND sygnatura_norm IS NOT NULL AND data_orzeczenia IS NOT NULL
                                             GROUP BY sygnatura_norm, data_orzeczenia, organ HAVING count(*) > 1""")]
        print(f"grup: {len(grupy)}", flush=True)
        for i in range(0, len(grupy), 2000):
            kawalek = grupy[i:i + 2000]
            tresci = {nr: t for nr, t in c.execute("SELECT nr, tresc FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)",
                                                    ([n for g in kawalek for n in g],))}
            for grupa in kawalek:
                zb = {n: gonty(tresci[n]) for n in grupa}
                rodzic = {n: n for n in grupa}
                for j, x in enumerate(grupa):
                    for y in grupa[j + 1:]:
                        if zb[x] and zb[y] and len(zb[x] & zb[y]) / min(len(zb[x]), len(zb[y])) >= PROG:
                            rodzic[korzen(rodzic, y)] = korzen(rodzic, x)
                klasy: dict[int, list[int]] = {}
                for n in grupa:
                    klasy.setdefault(korzen(rodzic, n), []).append(n)
                for klasa in klasy.values():
                    if len(klasa) < 2:
                        continue
                    glowny = max(klasa, key=lambda n: (len(tresci[n] or ""), -n))
                    liczby["klas"] += 1
                    for n in klasa:
                        if n != glowny:
                            zmiany.append((n, glowny))
            print(f"  … {min(i + 2000, len(grupy))}/{len(grupy)}, dubletów: {len(zmiany)}", flush=True)
        print(dict(liczby), f"nowych dubletów: {len(zmiany)}", flush=True)
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, nowy_duplikat_do bigint,"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, nowy_duplikat_do) VALUES (%s, %s) ON CONFLICT DO NOTHING", zmiany)
            k.executemany("UPDATE orzecznictwo.orzeczenie SET duplikat_do = %s WHERE nr = %s AND duplikat_do IS NULL",
                          [(g, n) for n, g in zmiany])
    WYKAZ.write_text("".join(f"{x}\n" for x in sorted({x for p in zmiany for x in p})), encoding="utf-8")
    print(f"zapisano; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
