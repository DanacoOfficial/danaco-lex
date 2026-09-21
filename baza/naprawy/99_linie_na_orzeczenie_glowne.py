#!/usr/bin/env python3
"""Powiązania linii redakcyjnych przepięte z dubletu na orzeczenie główne — po naprawach 88 i 98.

Naprawa 77 przypięła pozycje linii do orzeczeń bez dubletu, a naprawa 78 dopisała ich numery DanacoLex w plikach
linii. Naprawy 88 i 98 zmieniły część orzeczeń w dublety (to samo orzeczenie wczytane dwa razy) — dublet nie ma
pliku w składzie, więc numer przy pozycji linii prowadził donikąd. Tu: `linia_orzeczenie.orzeczenie_nr` → orzeczenie
główne dubletu (gdy linia ma już to orzeczenie przy innej pozycji, wiersz dubletu schodzi — klucz tabeli to para
linia–orzeczenie); w pliku linii dopisek „— DanacoLex <dublet>” zamieniony na numer główny (stary plik do
kwarantanny). Rejestr `naprawy.linia_orzeczenie_dublety_20260919` (pełne stare wiersze).

    python-lex baza/naprawy/99_linie_na_orzeczenie_glowne.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "linie-orzecznicze"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-linie-dublety"
REJESTR = "naprawy.linia_orzeczenie_dublety_20260919"
RX_NR_LINII = re.compile(r"_(\d+)\.txt$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute("""SELECT lo.linia_id, l.nr, lo.orzeczenie_nr, o.duplikat_do
                               FROM pismiennictwo.linia_orzeczenie lo JOIN pismiennictwo.linia l ON l.id = lo.linia_id
                               JOIN orzecznictwo.orzeczenie o ON o.nr = lo.orzeczenie_nr
                               WHERE l.rodzaj = 'zrodlowa' AND o.duplikat_do IS NOT NULL""").fetchall()
        print(f"powiązań z dubletem: {len(wiersze)}; linii: {len({r[0] for r in wiersze})}")
        if not w.wykonaj or not wiersze:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} AS SELECT lo.* FROM pismiennictwo.linia_orzeczenie lo WHERE false")
        zamiany: dict[int, dict[int, int]] = {}
        for linia_id, linia_nr, dublet, glowny in wiersze:
            c.execute(f"INSERT INTO {REJESTR} SELECT * FROM pismiennictwo.linia_orzeczenie WHERE linia_id = %s"
                      " AND orzeczenie_nr = %s", (linia_id, dublet))
            jest = c.execute("SELECT 1 FROM pismiennictwo.linia_orzeczenie WHERE linia_id = %s AND orzeczenie_nr = %s",
                             (linia_id, glowny)).fetchone()
            if jest:
                c.execute("DELETE FROM pismiennictwo.linia_orzeczenie WHERE linia_id = %s AND orzeczenie_nr = %s",
                          (linia_id, dublet))
            else:
                c.execute("UPDATE pismiennictwo.linia_orzeczenie SET orzeczenie_nr = %s WHERE linia_id = %s"
                          " AND orzeczenie_nr = %s", (glowny, linia_id, dublet))
            zamiany.setdefault(linia_nr, {})[dublet] = glowny
    pliki = {int(m.group(1)): p for p in SKLAD.rglob("*.txt") if (m := RX_NR_LINII.search(p.name))}
    zmienione = 0
    for linia_nr, mapa in zamiany.items():
        plik = pliki.get(linia_nr)
        if plik is None:
            continue
        stary = plik.read_text(encoding="utf-8")
        nowy = re.sub(r" — DanacoLex (\d+)$", lambda m, mapa=mapa: f" — DanacoLex {mapa.get(int(m[1]), int(m[1]))}",
                      stary, flags=re.MULTILINE)
        if nowy != stary:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            os.rename(plik, KWARANTANNA / plik.name)
            plik.write_text(nowy, encoding="utf-8")
            zmienione += 1
    print(f"plików linii zmienionych: {zmienione}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
