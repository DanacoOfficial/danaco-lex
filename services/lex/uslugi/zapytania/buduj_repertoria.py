#!/usr/bin/env python3
"""Wykaz repertoriów sygnatur orzeczeń dla rozbioru zapytania — `repertoria.py`.

Rozbiór nie pyta bazy (budżet poniżej 1 ms), więc wykaz powstaje z góry, z tej
samej kolumny, z którą tor dosłowny porównuje klucz:
`orzecznictwo.orzeczenie.sygnatura_norm`. Skrypt tylko czyta bazę.

Człon repertorium to wszystko między wydziałem rzymskim (z numerem sekcji)
a numerem sprawy: „CZP", „SA/WA", „A CA", „KIO/UZP". Liczone osobno dla
sygnatur z wydziałem i bez niego — „K 43/05" (TK) jest poprawne, a „CSK 12/20"
bez wydziału w bazie nie występuje i jako zapytanie nie adresuje niczego.

Progi: człon z wydziałem co najmniej 3 orzeczenia, bez wydziału co najmniej 10.
Człony sklejone z wydziałem („IC" = „I C") wchodzą dopiero od 20 orzeczeń —
to śmieci ekstrakcji, a krótkie sklejki („XP", „VU") zbyt łatwo spotkać poza
sygnaturą.

    /danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 uslugi/zapytania/buduj_repertoria.py
"""
from __future__ import annotations

import collections
import re
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
CEL = Path(__file__).resolve().parent / "repertoria.py"
DSN = "host=127.0.0.1 dbname=lex user=lex_budowa"

PROG_Z_WYDZIALEM = 3
PROG_BEZ_WYDZIALU = 10
PROG_SKLEJKI = 20
# Repertoria spoza sądów albo zbyt pospolite skróty o znikomej liczbie orzeczeń:
# „Km" (komornik), „Kw" (TK, 3 orzeczenia — a „KW" to też księga wieczysta),
# samo „III" (wydział bez repertorium).
WYKLUCZONE = {"KM", "KW", "III"}
# Bez wydziału „Ca" (12 orzeczeń SO z urwanym wydziałem) myli się z „ca." (circa).
WYKLUCZONE_BEZ_WYDZIALU = {"CA"}
# Repertoria TK poniżej progu, ale urzędowe.
DOPISANE_BEZ_WYDZIALU = {"PP", "KPT"}

RX_KONCOWKA = re.compile(r"\s*\d{1,6}(?:-\d{1,6})?/\d{2,4}(?:/[A-Z0-9]{1,3})?$")
RX_WYDZIAL = re.compile(r"^[IVXL]{1,6}(?:\s*\d{1,2}\s*|\s+)")
RX_UPR = re.compile(r"[\s-]*UPR$")


def main() -> int:
    z_wydzialem: collections.Counter = collections.Counter()
    bez_wydzialu: collections.Counter = collections.Counter()
    start = time.time()
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute("SET statement_timeout = '600s'")
        k.execute("""SELECT sygnatura_norm, count(*) FROM orzecznictwo.orzeczenie
                      WHERE sygnatura_norm IS NOT NULL GROUP BY 1""")
        for norm, ile in k:
            if "|" in norm or re.search(r"\sI\s[CTF]-|, ", norm):
                continue  # sprawy łączone — człony liczą się w swoich pojedynczych zapisach
            koncowka = RX_KONCOWKA.search(norm)
            if not koncowka:
                continue
            przed = norm[:koncowka.start()]
            wydzial = RX_WYDZIAL.match(przed)
            czlon = przed[wydzial.end():] if wydzial else przed
            czlon = RX_UPR.sub("", re.sub(r"\s*/\s*", "/", czlon)).strip()
            if not czlon or re.search(r"[^A-Z/ -]", czlon) or czlon in ("C-", "T-", "F-"):
                continue
            (z_wydzialem if wydzial else bez_wydzialu)[czlon] += ile

    wydzialowe = {c for c, n in z_wydzialem.items() if n >= PROG_Z_WYDZIALEM} - WYKLUCZONE
    samodzielne = set()
    for czlon, n in bez_wydzialu.items():
        sklejka = re.match(r"^[IVXL]+(.+)$", czlon)
        if sklejka and sklejka.group(1) in wydzialowe:
            if n >= PROG_SKLEJKI:
                samodzielne.add(czlon)
        elif n >= PROG_BEZ_WYDZIALU:
            samodzielne.add(czlon)
    samodzielne = (samodzielne | DOPISANE_BEZ_WYDZIALU) - WYKLUCZONE - WYKLUCZONE_BEZ_WYDZIALU

    def lista(zbior: set[str], liczniki: collections.Counter) -> str:
        wiersze, wiersz = [], "    "
        for czlon in sorted(zbior, key=lambda c: (-liczniki[c], c)):
            wpis = f'"{czlon}", '
            if len(wiersz) + len(wpis) > 88:
                wiersze.append(wiersz.rstrip())
                wiersz = "    "
            wiersz += wpis
        wiersze.append(wiersz.rstrip())
        return "\n".join(wiersze)

    tresc = f'''"""Repertoria sygnatur orzeczeń — wykaz dla `rozbior.py`. PLIK GENEROWANY.

Źródło: `orzecznictwo.orzeczenie.sygnatura_norm`, {time.strftime("%d.%m.%Y")}; skrypt
`uslugi/zapytania/buduj_repertoria.py` (tam progi i wyjątki). Kolejność: od
najczęstszego. Człon pisany jak w `sygnatura_norm` — wersaliki bez polskich
znaków, ukośnik bez spacji, drugi człon po spacji („A CA", „SO LD").
"""

# Z wydziałem rzymskim: „III CZP 34/20", „II SA/WA 291/10", „XI 1CA 527/13".
Z_WYDZIALEM = frozenset({{
{lista(wydzialowe, z_wydzialem)}
}})

# Bez wydziału: „K 43/05", „FSK 1952/04", „KIO 12/20", „SA/RZ 12/04".
BEZ_WYDZIALU = frozenset({{
{lista(samodzielne, bez_wydzialu)}
}})
'''
    CEL.write_text(tresc, encoding="utf-8")
    print(f"z wydziałem {len(wydzialowe)}, bez wydziału {len(samodzielne)} → {CEL} "
          f"({time.time() - start:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
