#!/usr/bin/env python3
"""Odzysk tez portalowych, które nie weszły do bazy (21 559 z 219 799 odłożonych).

Ładowacz `tezy_wczytanie.py` wiąże tezy portalu przez `portal_id` wykazu v4.
Gdy wykaz nie niesie `portal_id` dla danego orzeczenia, teza wypada — mimo że
orzeczenie w bazie jest. Tu druga droga: sygnatura znormalizowana + data.
Dopasowanie jest ostrożne — para (sygnatura, data) musi wskazywać dokładnie
jedno orzeczenie; pary niejednoznaczne zostają odłożone z powodem.

Pozostałe 198 240 odłożonych to tezy Eureki do interpretacji podatkowych —
interpretacje nie są orzeczeniami i nie wchodzą do sześciu komponentów.

    python3 baza/naprawy/03_tezy_portal_odzysk.py [--na-sucho]
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "ladowanie"))

import psycopg  # noqa: E402

TEZY = KORZEN / "zrodla/04-tezy/tezy-zebrane.jsonl"
DSN = os.environ.get("LEX_DSN") or os.environ.get("DANACO_LEX_DSN") \
    or "postgresql://lex_budowa@127.0.0.1/lex"

BIALE = re.compile(r"\s+")


def norm(sygnatura: str | None) -> str | None:
    if not sygnatura:
        return None
    return BIALE.sub(" ", sygnatura.strip()).upper()


def mapa_orzeczen(polacz):
    """(sygnatura, data) → numer; klucz wieloznaczny dostaje None."""
    mapa: dict[tuple[str, str], int | None] = {}
    with polacz.cursor(name="orz") as kursor:
        kursor.itersize = 100_000
        kursor.execute(
            "SELECT nr, coalesce(sygnatura_norm, sygnatura), data_orzeczenia "
            "FROM orzecznictwo.orzeczenie WHERE sygnatura IS NOT NULL "
            "AND data_orzeczenia IS NOT NULL"
        )
        for nr, sygn, data in kursor:
            klucz = (norm(sygn), data.isoformat())
            if klucz in mapa:
                mapa[klucz] = None  # wieloznaczne — nie zgadujemy
            else:
                mapa[klucz] = nr
    return mapa


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    polacz = psycopg.connect(DSN)
    mapa = mapa_orzeczen(polacz)
    print(f"par (sygnatura, data) w bazie: {len(mapa)}, "
          f"jednoznacznych: {sum(1 for v in mapa.values() if v)}", flush=True)

    with polacz.cursor() as k:
        k.execute("SELECT teza_id FROM pismiennictwo.teza")
        juz = {r[0] for r in k}
    print(f"tez już w bazie: {len(juz)}", flush=True)

    licz = collections.Counter()
    wiersze: list[tuple] = []
    for linia in TEZY.open(encoding="utf-8"):
        rekord = json.loads(linia)
        if rekord.get("pochodzenie") != "portal-orzeczen" or rekord.get("danaco_id"):
            continue
        licz["portal-bez-danaco-id"] += 1
        teza_id = rekord.get("teza_id")
        if teza_id in juz:
            licz["juz-w-bazie"] += 1
            continue
        klucz = (norm(rekord.get("sygnatura")), rekord.get("data") or "")
        nr = mapa.get(klucz)
        if nr is None:
            licz["brak-dopasowania" if klucz not in mapa else "wieloznaczne"] += 1
            continue
        licz["dopasowane"] += 1
        wiersze.append((
            teza_id, "portal-orzeczen", rekord.get("pewnosc"), nr, "teza",
            rekord.get("norma"), rekord.get("teza") or "", rekord.get("cytat"),
            rekord.get("pokrycie"), rekord.get("bramka"),
            rekord.get("powod_bramki"), rekord.get("sygnatura"),
            rekord.get("data") or None, rekord.get("dziedzina"),
            rekord.get("zrodlo_techniczne"),
        ))

    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False), flush=True)
    if na_sucho or not wiersze:
        return 0

    kolumny = ("teza_id", "pochodzenie", "pewnosc", "orzeczenie_nr", "postac",
               "norma", "teza", "cytat", "pokrycie", "bramka", "powod_bramki",
               "sygnatura", "data_orzeczenia", "dziedzina", "zrodlo_techniczne")
    with polacz.cursor() as k:
        # zwykła tabela przejściowa — `LIKE pismiennictwo.teza` przeniosłoby
        # NOT NULL z kolumny `id`, ale już nie jej sekwencję
        k.execute("""
            CREATE TEMP TABLE teza_odzysk (
              teza_id text, pochodzenie text, pewnosc text, orzeczenie_nr bigint,
              postac text, norma text, teza text, cytat text, pokrycie numeric,
              bramka text, powod_bramki text, sygnatura text,
              data_orzeczenia date, dziedzina text, zrodlo_techniczne text
            ) ON COMMIT DROP
        """)
        with k.copy("COPY teza_odzysk (" + ", ".join(kolumny)
                    + ") FROM STDIN") as kopia:
            for w in wiersze:
                kopia.write_row(w)
        # numer DanacoLex z tej samej sekwencji co reszta bazy; wpis do rejestru
        k.execute(f"""
            WITH nowe AS (
              INSERT INTO pismiennictwo.teza ({", ".join(kolumny)}, nr, flagi)
              SELECT {", ".join(kolumny)}, nextval('wspolne.danacolex_nr_seq'),
                     ARRAY['odzysk-po-sygnaturze']
                FROM teza_odzysk
              RETURNING id, nr
            )
            INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
            SELECT nr, 'teza', 'pismiennictwo', 'teza', id, '/tezy/' || nr FROM nowe
            RETURNING nr
        """)
        wstawione = k.rowcount
    polacz.commit()
    with polacz.cursor() as k:
        k.execute("SELECT count(*) FROM pismiennictwo.teza")
        razem = k.fetchone()[0]
    print(json.dumps({"wstawionych": wstawione, "tez_w_bazie": razem},
                     ensure_ascii=False), flush=True)
    (KORZEN / "dzienniki" / "METRYKA-tezy-odzysk.json").write_text(
        json.dumps({"liczniki": dict(sorted(licz.items())),
                    "wstawionych": wstawione, "tez_w_bazie": razem},
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
