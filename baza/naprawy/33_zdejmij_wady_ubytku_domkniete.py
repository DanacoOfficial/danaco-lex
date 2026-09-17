#!/usr/bin/env python3
"""Zdjęcie znaczników ubytku objętości z aktów, którym bieg równoległy dołożył załączniki.

Znaczniki `sklad-bez-zalacznikow` i `sklad-mniejszy-od-pdf-wydawcy` postawił bieg
`zrodlo-plik-i-wady-skladu-2026-09-16` na podstawie pomiaru z 16.09. Bieg
`sklad-zrodlem-prawdy-2026-09-16` dołożył tym aktom załączniki z bufora PDF
wydawcy, więc znacznik przestał opisywać stan faktyczny.

Znacznik zostaje zdjęty wyłącznie wtedy, gdy **ponowny pomiar** pokazuje, że plik
składu ma co najmniej 90 % znaków niebiałych bufora wydawcy. Tam, gdzie ubytek
nadal stoi, znacznik zostaje.

Zdjęte znaczniki idą do `naprawy.wady_zdjete_20260917` wraz z obiema miarami,
a wiersz znika z `naprawy.wady_przed_20260916`, żeby rejestr cofnięcia opisywał
dokładnie to, co w bazie stoi zmienione.
"""
from __future__ import annotations

import glob
import json
import os
import re
import time

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
BIEG = "zdjecie-wad-ubytku-2026-09-17"
BIEG_ZRODLOWY = "zrodlo-plik-i-wady-skladu-2026-09-16"
ZNACZNIKI = ("sklad-bez-zalacznikow", "sklad-mniejszy-od-pdf-wydawcy")
PROG = 0.9
GALAZ = {"DU": "DzU", "MP": "MP"}


def znakow(sciezka: str) -> int:
    try:
        with open(sciezka, encoding="utf-8", errors="replace") as f:
            return len(re.sub(r"\s+", "", f.read()))
    except OSError:
        return -1


def main() -> int:
    start = time.time()
    pol = psycopg.connect(DSN)
    pol.execute("""
        CREATE TABLE IF NOT EXISTS naprawy.wady_zdjete_20260917 (
            akt_id bigint NOT NULL,
            wada text NOT NULL,
            znakow_zrodlo integer NOT NULL,
            znakow_sklad integer NOT NULL,
            bieg text NOT NULL,
            zapisano timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (akt_id, wada))""")
    pol.commit()

    rows = pol.execute("""select a.id, a.publikator, a.rok, a.pozycja, w.wada
                          from akty.akt a
                          join naprawy.wady_przed_20260916 w on w.akt_id = a.id
                          where w.bieg = %s and w.wada = any(%s)
                            and a.wady @> array[w.wada]""",
                       (BIEG_ZRODLOWY, list(ZNACZNIKI))).fetchall()
    pol.commit()

    zdjac, licznik = [], {"domkniete": 0, "ubytek-nadal": 0, "brak-bufora": 0, "nieczytelne": 0}
    for akt_id, pub, rok, poz, wada in rows:
        g = GALAZ[pub]
        bufor = glob.glob(f"{KORZEN}/zrodla/01-akty-prawne/eli-sejm-pdf/bufor-*/{pub}_{rok}_{poz}.tekst.txt")
        if not bufor:
            licznik["brak-bufora"] += 1
            continue
        zrodlo = znakow(bufor[0])
        sklad = znakow(f"{KORZEN}/zrodla/00-tekst-jednolity/{g}/{rok}/{g}_{rok}_{poz}.txt")
        if zrodlo <= 0 or sklad < 0:
            licznik["nieczytelne"] += 1
            continue
        if sklad / zrodlo >= PROG:
            zdjac.append((akt_id, wada, zrodlo, sklad))
            licznik["domkniete"] += 1
        else:
            licznik["ubytek-nadal"] += 1

    with pol.cursor() as cur, pol.transaction():
        cur.executemany("""insert into naprawy.wady_zdjete_20260917
                           (akt_id, wada, znakow_zrodlo, znakow_sklad, bieg)
                           values (%s,%s,%s,%s,%s) on conflict do nothing""",
                        [(a, w, z, s, BIEG) for a, w, z, s in zdjac])
        cur.execute("""update akty.akt a set wady = array_remove(a.wady, u.wada)
                       from (select * from unnest(%s::bigint[], %s::text[])
                             as u(akt_id, wada)) u
                       where u.akt_id = a.id""",
                    ([a for a, _, _, _ in zdjac], [w for _, w, _, _ in zdjac]))
        cur.execute("""delete from naprawy.wady_przed_20260916 w
                       using (select * from unnest(%s::bigint[], %s::text[])
                              as u(akt_id, wada)) u
                       where u.akt_id = w.akt_id and u.wada = w.wada and w.bieg = %s""",
                    ([a for a, _, _, _ in zdjac], [w for _, w, _, _ in zdjac], BIEG_ZRODLOWY))

    metryka = {"bieg": BIEG, "prog": PROG, "licznik": licznik,
               "cofniecie": (f"UPDATE akty.akt a SET wady = "
                             f"(select array_agg(distinct x) from unnest(coalesce(a.wady,'{{}}') || array[z.wada]) x) "
                             f"FROM naprawy.wady_zdjete_20260917 z "
                             f"WHERE z.akt_id = a.id AND z.bieg = '{BIEG}'"),
               "sekund": round(time.time() - start, 1)}
    pol.execute("""insert into wspolne.dziennik_biegow
                   (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
                   values (%s,%s,to_timestamp(%s),now(),%s,%s,%s,%s,%s)""",
                ("zdjecie-wad-ubytku", "baza/naprawy/33_zdejmij_wady_ubytku_domkniete.py",
                 start, len(rows), len(zdjac), len(rows) - len(zdjac),
                 json.dumps(metryka, ensure_ascii=False), "ok"))
    pol.commit()
    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
