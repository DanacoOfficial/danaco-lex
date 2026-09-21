#!/usr/bin/env python3
"""Reszta po naprawie 119: orzeczenia, których treść wciąż niesie znak zastępczy U+FFFD, i orzeczenia bez treści bez powodu.

Naprawa 119 odczytała słownikiem wyrazy z jednym U+FFFD w miejscu jednej polskiej litery i zostawiła te, dla których
odczyt nie był pewny. Skan bazy 19.09.2026 (wieczór): 248 wierszy `orzecznictwo.orzeczenie` (216 głównych, 32 dublety)
ma w treści U+FFFD, którego 119 nie ruszyła — bo jeden znak stoi tu za dwoma znakami („oskar��onego” = „oskarżonego”),
za cyfrą albo ukośnikiem w sygnaturze cytowanej („OSK 1134�4”, „III CSK 23�8”), albo za samogłoską dwuznaczną
(„decyzj�”: „decyzję” czy „decyzją”). Odtworzyć tego pewnie się nie da (reguła Operatora: „gdzie niemożliwe —
kończymy na tym, co jest”), więc treść zostaje bez zmian, a wiersz dostaje wadę `znaki-zastepcze-w-tresci`, żeby
indeksacja wiedziała o uszkodzeniu. Plików składu to nie zmienia — naprawa 68 nie zapisuje wad w pliku, więc skład
pozostaje zgodny z bazą; przebudowa nie jest potrzebna. Pełny wykaz z liczbą znaków i kontekstem:
`ewidencja/orzeczenia/ZNAKI-ZASTEPCZE-RESZTA-20260919.tsv`. Rejestr cofnięcia (dawne `wady`):
`naprawy.orzeczenia_znaki_zastepcze_20260919`.

Przy okazji: 2 orzeczenia główne bez treści (`tresc IS NULL`) nie miały żadnego powodu braku wśród wad
(`brak-tresci`, `tresc-jeszcze-niepobrana`, `tresc-oslona-wydawcy`, `brak-tresci-u-zrodla`) — tylko flagi porządkowe
`sad-bez-dopasowania-do-rejestru,brak-galezi,brak-u-zrodla`. To sądy powszechne (SO, „powszechny”) jak reszta grupy
`brak-tresci-u-zrodla`, więc dostają tę wadę. Rejestr: `naprawy.orzeczenia_brak_tresci_flaga_20260919`.

Zapis wyłącznie addytywny (dopisanie do `wady`), idempotentny, wznawialny. `sygnatura`/`sygnatura_norm` bez zmian.

    python-lex baza/naprawy/123_orzeczenia_znaki_zastepcze_reszta.py [--wykonaj]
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
WYKAZ = ROBOCZE / "orzeczenia" / "ZNAKI-ZASTEPCZE-RESZTA-20260919.tsv"
REJESTR_FFFD = "naprawy.orzeczenia_znaki_zastepcze_20260919"
REJESTR_BRAK = "naprawy.orzeczenia_brak_tresci_flaga_20260919"
WADA_FFFD = "znaki-zastepcze-w-tresci"
WADA_BRAK = "brak-tresci-u-zrodla"
POWODY_BRAKU = ("brak-tresci", "tresc-jeszcze-niepobrana", "tresc-oslona-wydawcy", "brak-tresci-u-zrodla")
RX_KONTEKST = re.compile(r".{0,30}�.{0,30}")


def kontekst(tresc: str) -> str:
    m = RX_KONTEKST.search(tresc)
    return " ".join(m.group(0).split()) if m else ""


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        fffd = c.execute(
            "SELECT nr, duplikat_do, organ, sygnatura, wady, tresc FROM orzecznictwo.orzeczenie"
            " WHERE tresc LIKE '%' || chr(65533) || '%' ORDER BY nr"
        ).fetchall()
        do_fffd = [r for r in fffd if WADA_FFFD not in r[4]]
        licz = Counter()
        for nr, dup, *_ in fffd:
            licz["dublet" if dup is not None else "glowne"] += 1
        print(f"wierszy z U+FFFD w tresci: {len(fffd)} ({dict(licz)}); do oflagowania: {len(do_fffd)}", flush=True)

        brak = c.execute(
            "SELECT nr, organ, sygnatura, wady FROM orzecznictwo.orzeczenie"
            " WHERE tresc IS NULL AND duplikat_do IS NULL"
            "   AND NOT (wady && %s::text[])",
            (list(POWODY_BRAKU),),
        ).fetchall()
        print(f"orzeczeń głównych bez treści i bez powodu braku: {len(brak)}", flush=True)
        for nr, organ, syg, wady in brak:
            print(f"    {nr}  {organ}  {syg}  wady={wady}")
        if fffd:
            print("próbki kontekstu U+FFFD:")
            for nr, dup, organ, syg, wady, tresc in fffd[:5]:
                print(f"    {nr} ({'dublet' if dup else 'glowne'}) {kontekst(tresc)!r}")

        if not w.wykonaj:
            print("(sucha próba — bez zapisu; --wykonaj by zastosować)")
            return 0

        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR_FFFD} (nr bigint PRIMARY KEY, stare_wady text[],"
                  " ile_fffd int, kiedy timestamptz NOT NULL DEFAULT now())")
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR_BRAK} (nr bigint PRIMARY KEY, stare_wady text[],"
                  " powod text, kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(
                f"INSERT INTO {REJESTR_FFFD} (nr, stare_wady, ile_fffd) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                [(nr, wady, tresc.count("�")) for nr, dup, organ, syg, wady, tresc in do_fffd],
            )
            k.executemany(
                "UPDATE orzecznictwo.orzeczenie SET wady = array_append(wady, %s)"
                " WHERE nr = %s AND NOT (%s = ANY(wady))",
                [(WADA_FFFD, nr, WADA_FFFD) for nr, *_ in do_fffd],
            )
            k.executemany(
                f"INSERT INTO {REJESTR_BRAK} (nr, stare_wady, powod) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                [(nr, wady, "glowne bez tresci bez powodu -> " + WADA_BRAK) for nr, organ, syg, wady in brak],
            )
            k.executemany(
                "UPDATE orzecznictwo.orzeczenie SET wady = array_append(wady, %s)"
                " WHERE nr = %s AND NOT (%s = ANY(wady))",
                [(WADA_BRAK, nr, WADA_BRAK) for nr, organ, syg, wady in brak],
            )
    WYKAZ.parent.mkdir(parents=True, exist_ok=True)
    with WYKAZ.open("w", encoding="utf-8") as f:
        f.write("nr\trola\torgan\tsygnatura\tile_fffd\tkontekst\n")
        for nr, dup, organ, syg, wady, tresc in fffd:
            rola = "dublet" if dup is not None else "glowne"
            f.write(f"{nr}\t{rola}\t{organ}\t{syg or ''}\t{tresc.count(chr(65533))}\t{kontekst(tresc)}\n")
    print(f"zapisano: oflagowano U+FFFD {len(do_fffd)}, brak-tresci {len(brak)}; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
