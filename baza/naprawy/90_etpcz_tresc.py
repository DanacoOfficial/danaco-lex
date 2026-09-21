#!/usr/bin/env python3
"""Treść orzeczeń ETPCz (angielska i francuska z HUDOC) do bazy i — przez naprawę 68 — do plików składu.

Weryfikator kanałów (19.09.2026): 6 660 plików ETPCz w składzie ma pustą sekcję „Treść:", bo teksty
w językach Trybunału nie weszły do bazy (9 261 z 9 574 wierszy `orzecznictwo.orzeczenie` z organem ETPCz bez treści),
choć leżą w kanale `zrodla/orzeczenia/etpcz-hudoc`. Tekst orzeczenia w języku urzędowym Trybunału jest jego
pierwowzorem, więc wchodzi tak, jak go wydał Trybunał.
Dopasowanie: najpierw wykaz `zrodla/orzeczenia/wykaz/_staging/etpcz-TRESC.jsonl` (danaco_id → treść), potem pliki
`etpcz-hudoc/{html,tekst}/<itemid>.txt` przez metadane HUDOC (`ewidencja/orzeczenia/etpcz-hudoc/metadane.jsonl`:
itemid → numer skargi i data) do wierszy bazy o tej sygnaturze i dacie (kilka takich wierszy to kopie jednego orzeczenia).
Uzupełniana jest wyłącznie pusta treść (zapis addytywny); rejestr `naprawy.etpcz_tresc_20260919`.
Numery do przebudowy plików: `ewidencja/orzeczenia/ETPCZ-TRESC-20260919.nr.txt` (naprawa 68 `--przebuduj`).

    python-lex baza/naprawy/90_etpcz_tresc.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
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
KANAL = KORZEN / "zrodla" / "orzeczenia" / "etpcz-hudoc"
TRESC = KORZEN / "zrodla" / "orzeczenia" / "wykaz" / "_staging" / "etpcz-TRESC.jsonl"
METADANE = ROBOCZE / "orzeczenia" / "etpcz-hudoc" / "metadane.jsonl"
REJESTR = "naprawy.etpcz_tresc_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "ETPCZ-TRESC-20260919.nr.txt"


def data_hudoc(m: dict) -> str | None:
    for pole in ("judgementdate", "decisiondate", "kpdate"):
        if m.get(pole):
            d, mies, rok = m[pole].split()[0].split("/")
            return f"{rok}-{mies}-{d}"
    return None


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby = Counter()
    with psycopg.connect(DSN) as c:
        puste = {r[0]: r[1:] for r in c.execute("SELECT nr, sygnatura, data_orzeczenia FROM orzecznictwo.orzeczenie"
                                                 " WHERE organ = 'ETPCz' AND coalesce(tresc, '') = ''")}
        wg_klucza = defaultdict(list)
        for nr, (syg, data) in puste.items():
            wg_klucza[(" ".join((syg or "").split()), data.isoformat() if data else None)].append(nr)
        nowe: dict[int, tuple[str, str]] = {}
        for wiersz in TRESC.read_text(encoding="utf-8").splitlines():
            r = json.loads(wiersz)
            if r["danaco_id"] in puste and r["tresc"].strip():
                nowe[r["danaco_id"]] = (r["tresc"], f"etpcz-TRESC.jsonl {r['id_zrodla']}")
        liczby["z-wykazu"] = len(nowe)
        for wiersz in METADANE.read_text(encoding="utf-8").splitlines():
            m = json.loads(wiersz)
            plik = next((p for p in (KANAL / "html" / f"{m['itemid']}.txt", KANAL / "tekst" / f"{m['itemid']}.txt")
                         if p.exists()), None)
            if plik is None:
                continue
            # Kilka pustych wierszy o tej samej skardze i dacie to kopie jednego orzeczenia — dostają ten sam tekst.
            nry = [n for n in wg_klucza.get((m.get("appno", "").split(";")[0].strip(), data_hudoc(m)), []) if n not in nowe]
            if not nry:
                liczby["metadane-bez-wiersza"] += 1
                continue
            tekst = plik.read_text(encoding="utf-8").strip()
            if tekst:
                for nr in nry:
                    nowe[nr] = (tekst, f"etpcz-hudoc/{plik.parent.name}/{plik.name}")
                liczby["z-metadanych"] += len(nry)
        print(dict(liczby), f"uzupełnień: {len(nowe)} z {len(puste)} pustych", flush=True)
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_tresc text, stare_znakow integer,"
                  " stare_wady text[], zrodlo text, kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, stara_tresc, stare_znakow, stare_wady, zrodlo) SELECT nr, tresc,"
                          " znakow_tresci, wady, %s FROM orzecznictwo.orzeczenie WHERE nr = %s ON CONFLICT DO NOTHING",
                          [(z, n) for n, (_, z) in nowe.items()])
            # Wady „treść niepobrana” i „osłona wydawcy” (Cloudflare przed HUDOC) przestają być prawdą.
            k.executemany("""UPDATE orzecznictwo.orzeczenie SET tresc = %s, znakow_tresci = length(%s),
                                    wady = array_remove(array_remove(wady, 'tresc-jeszcze-niepobrana'), 'tresc-oslona-wydawcy')
                             WHERE nr = %s AND coalesce(tresc, '') = ''""",
                          [(t, t, n) for n, (t, _) in nowe.items()])
    WYKAZ.write_text("".join(f"{n}\n" for n in sorted(nowe)), encoding="utf-8")
    print(f"zapisano; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
