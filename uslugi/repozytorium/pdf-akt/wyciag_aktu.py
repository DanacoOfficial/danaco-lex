#!/usr/bin/env python3
"""Wyciąg aktu prawnego z bazy lex do JSON — wejście dla generatora PDF.

Generator PDF (`renderuj_akt.py`) chodzi pod /usr/bin/python3 (WeasyPrint), który
nie ma sterownika bazy; ten skrypt chodzi pod interpreterem lex (psycopg) i tylko
CZYTA bazę. Rozdzielenie odpowiada podziałowi środowisk na serwerze.

Zwraca akt (metryka) i jego jednostki w kolejności redakcyjnej, każda z bieżącym
brzmieniem. Uchylone są oznaczone. Odczyt, nic nie zapisuje.

    /danaco/programy/srodowiska/lex/bin/python3 repozytorium/pdf-akt/wyciag_aktu.py --eli DU/1964/93 --wyjscie akt.json
    …/wyciag_aktu.py --skrot KC --wyjscie akt.json
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg
from psycopg.rows import dict_row

DSN = os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN") \
    or "host=127.0.0.1 dbname=lex user=lex_budowa"

SQL_AKT = """
SELECT id, eli, tytul, nazwa_potoczna, skrot, typ, status, w_mocy,
       adres_publikacyjny, data_aktu::text, wejscie_w_zycie::text, data_uchylenia::text
  FROM akty.akt
 WHERE {war}
"""

SQL_JEDN = """
SELECT j.numer_kanon, j.oznaczenie, j.tytul, j.poziom, j.pozycja, j.uchylony, j.nr,
       (SELECT b.tekst FROM akty.brzmienie b
         WHERE b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
         ORDER BY lower(b.obowiazuje) DESC NULLS LAST LIMIT 1) AS tekst
  FROM akty.jednostka j
 WHERE j.akt_id = %s
 ORDER BY j.pozycja, j.id
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eli")
    ap.add_argument("--skrot")
    ap.add_argument("--wyjscie", required=True)
    a = ap.parse_args()
    if not (a.eli or a.skrot):
        raise SystemExit("podaj --eli albo --skrot")

    with psycopg.connect(DSN, connect_timeout=15) as con, con.cursor(row_factory=dict_row) as cur:
        if a.eli:
            cur.execute(SQL_AKT.format(war="eli = %s"), (a.eli,))
        else:
            cur.execute(SQL_AKT.format(war="skrot = %s"), (a.skrot,))
        akt = cur.fetchone()
        if not akt:
            raise SystemExit("brak aktu w składzie")
        cur.execute(SQL_JEDN, (akt["id"],))
        jednostki = cur.fetchall()

    dane = {"akt": akt, "jednostki": jednostki, "jednostek": len(jednostki)}
    with open(a.wyjscie, "w", encoding="utf-8") as f:
        json.dump(dane, f, ensure_ascii=False)
    print(json.dumps({"eli": akt["eli"], "tytul": (akt["tytul"] or "")[:60],
                      "jednostek": len(jednostki),
                      "z_tekstem": sum(1 for j in jednostki if j["tekst"])},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
