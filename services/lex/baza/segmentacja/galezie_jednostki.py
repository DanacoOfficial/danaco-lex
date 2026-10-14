#!/usr/bin/env python3
"""Rozbior dziennikow resortowych i samorzadow zawodowych na jednostki redakcyjne.

Obie galezie stoja w bazie z pelna trescia i zerem jednostek — tak samo, jak
stalo prawo UE przed biegiem `jednostki-ue-2026-09-17`. Roznica jest taka, ze
tu nie trzeba pisac nowej reguly: zarzadzenie ministra i uchwala krajowej rady
maja **te sama budowe co uchwala rady gminy** (`§ 1.`, ustep, punkt, litera,
zalacznik), wiec rozbior bierzemy gotowy z `lokalne_jednostki` razem z jego
bramkami i trzema przebiegami.

Zapis addytywny do nowych tabel `<schemat>.jednostka_redakcyjna`; cofniecie
przez `DELETE ... WHERE bieg = ...`.

    /danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 baza/segmentacja/galezie_jednostki.py --galaz resortowe --na-sucho
    /danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 baza/segmentacja/galezie_jednostki.py --galaz resortowe --wczytaj
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza/segmentacja"))
import lokalne_jednostki as lj

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "jednostki-galezi-2026-09-17"

GALEZIE = {
    "resortowe": ("dzienniki_resortowe_budowa", "tekst_aktu", "tekst", "akt_resortowy"),
    "samorzady": ("samorzady_budowa", "tresc", "tresc", "akt"),
}

TABELA = """
CREATE TABLE IF NOT EXISTS {schemat}.jednostka_redakcyjna (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    akt_id     bigint NOT NULL,
    rodzic_id  bigint,
    poziom     text   NOT NULL,
    oznaczenie text   NOT NULL,
    sciezka    text   NOT NULL,
    tekst      text   NOT NULL,
    kolejnosc  integer NOT NULL,
    bieg       text   NOT NULL,
    UNIQUE (akt_id, sciezka))
"""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--galaz", choices=tuple(GALEZIE), required=True)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wczytaj", action="store_true")
    p.add_argument("--probka", type=int)
    p.add_argument("--partia", type=int, default=500)
    a = p.parse_args()
    if not (a.na_sucho or a.wczytaj):
        p.error("wskaz --na-sucho albo --wczytaj")
    schemat, tabela_tresci, kolumna, tabela_aktu = GALEZIE[a.galaz]

    pol = psycopg.connect(DSN, autocommit=False)
    if a.wczytaj:
        pol.execute(TABELA.format(schemat=schemat))
        pol.execute(f"GRANT SELECT ON {schemat}.jednostka_redakcyjna TO lex_odczyt")
        pol.commit()

    warunek = (f"WHERE NOT EXISTS (SELECT 1 FROM {schemat}.jednostka_redakcyjna j "
               "WHERE j.akt_id = t.akt_id) " if a.wczytaj else "")
    identyfikatory = [w[0] for w in pol.execute(
        f"SELECT t.akt_id FROM {schemat}.{tabela_tresci} t {warunek}ORDER BY t.akt_id").fetchall()]
    if a.probka:
        identyfikatory = identyfikatory[:a.probka]

    licznik = collections.Counter()
    powody = collections.Counter()
    start = time.time()
    zapis = pol.cursor()
    for poczatek in range(0, len(identyfikatory), a.partia):
        paczka = identyfikatory[poczatek:poczatek + a.partia]
        wiersze = pol.execute(
            f"SELECT akt_id, {kolumna} FROM {schemat}.{tabela_tresci} WHERE akt_id = ANY(%s)",
            (paczka,)).fetchall()
        for akt_id, tekst in wiersze:
            licznik["zbadanych"] += 1
            wynik = lj.segmentuj(tekst or "")
            if wynik.powod_odrzucenia:
                powody[wynik.powod_odrzucenia] += 1
                continue
            licznik["aktow_pocietych"] += 1
            licznik["jednostek"] += len(wynik.jednostki)
            if not a.wczytaj:
                continue
            # rodzic zapisujemy dopiero po wstawieniu: identyfikatory nadaje baza
            id_wiersza: dict[int, int] = {}
            for i, j in enumerate(wynik.jednostki):
                nowy = zapis.execute(
                    f"INSERT INTO {schemat}.jednostka_redakcyjna "
                    "(akt_id, rodzic_id, poziom, oznaczenie, sciezka, tekst, kolejnosc, bieg) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
                    (akt_id, id_wiersza.get(j.rodzic) if j.rodzic is not None else None,
                     j.poziom, j.oznaczenie, j.sciezka, j.tekst, j.kolejnosc, BIEG)).fetchone()
                if nowy:
                    id_wiersza[i] = nowy[0]
        if a.wczytaj:
            pol.commit()
            print(f"  {poczatek + len(paczka)}/{len(identyfikatory)} "
                  f"· jednostek {licznik['jednostek']}", flush=True)
    print(json.dumps({
        "bieg": BIEG, "galaz": a.galaz, "tryb": "wczytaj" if a.wczytaj else "na-sucho",
        **licznik, "powody_odrzutu": dict(powody.most_common(8)),
        "sekund": round(time.time() - start, 1),
        "cofniecie": f"DELETE FROM {schemat}.jednostka_redakcyjna WHERE bieg = '{BIEG}'",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
