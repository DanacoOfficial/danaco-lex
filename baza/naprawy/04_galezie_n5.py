#!/usr/bin/env python3
"""N5 — wczytanie gałęzi prawa dla orzeczeń, które jej nie miały.

Materiał: `zrodla/03-orzecznictwo/pomocnicze/orzeczenia-galezie-v3.jsonl`
(381 782 wiersze luki, z tego 321 211 z przypisaną gałęzią wiodącą; kontrola
na próbie wyłączonej z nauki: trafność 0,99998).

Wpisuje wyłącznie tam, gdzie kolumna jest pusta — gałęzi już ustalonej nie
rusza. `galaz_zrodlo` dostaje wartość z pola `zrodlo_przypisania`, żeby
w bazie było widać, skąd gałąź pochodzi i z jaką pewnością.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/04_galezie_n5.py [--na-sucho]
"""
from __future__ import annotations

import collections
import json
import os
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
PLIK = KORZEN / "zrodla/03-orzecznictwo/pomocnicze/orzeczenia-galezie-v3.jsonl"
DSN = os.environ.get("LEX_DSN") or "postgresql://lex_budowa@127.0.0.1/lex"


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    licz = collections.Counter()
    wiersze = []
    with PLIK.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            licz["wejscie"] += 1
            galaz = r.get("galaz_wiodaca")
            if not galaz:
                licz["bez-przypisania:" + (r.get("powod_braku") or "?")[:40]] += 1
                continue
            licz["z-przypisaniem"] += 1
            zrodlo = r.get("zrodlo_przypisania") or "n5-slownik-v3"
            pewnosc = r.get("pewnosc")
            wiersze.append((r["danaco_id"], galaz,
                            f"{zrodlo}" + (f"/{pewnosc}" if pewnosc else "")))
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False)[:1500], flush=True)
    if na_sucho:
        return 0

    polacz = psycopg.connect(DSN)
    with polacz.cursor() as k:
        k.execute("CREATE TEMP TABLE galaz_wsad (nr bigint PRIMARY KEY, "
                  "galaz text, zrodlo text) ON COMMIT DROP")
        with k.copy("COPY galaz_wsad (nr, galaz, zrodlo) FROM STDIN") as kopia:
            for w in wiersze:
                kopia.write_row(w)
        k.execute("ANALYZE galaz_wsad")
        k.execute("""
            UPDATE orzecznictwo.orzeczenie o
               SET galaz = w.galaz, galaz_zrodlo = w.zrodlo
              FROM galaz_wsad w
             WHERE o.nr = w.nr AND (o.galaz IS NULL OR o.galaz = '')
        """)
        zmienionych = k.rowcount
    polacz.commit()
    with polacz.cursor() as k:
        k.execute("SELECT count(*) FILTER (WHERE galaz IS NULL OR galaz = ''), "
                  "count(*) FROM orzecznictwo.orzeczenie")
        bez, razem = k.fetchone()
        k.execute("SELECT galaz, count(*) FROM orzecznictwo.orzeczenie "
                  "GROUP BY 1 ORDER BY 2 DESC LIMIT 12")
        rozklad = [{"galaz": g, "ile": n} for g, n in k]
    dane = {"wczytanych": zmienionych, "bez_galezi_po": bez, "orzeczen": razem,
            "pokrycie": round(1 - bez / razem, 5), "liczniki": dict(sorted(licz.items())),
            "rozklad": rozklad}
    print(json.dumps(dane, ensure_ascii=False, indent=1)[:2000], flush=True)
    (KORZEN / "dzienniki" / "METRYKA-galezie-n5.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
