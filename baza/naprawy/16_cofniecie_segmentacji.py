#!/usr/bin/env python3
"""Cofnięcie jednego biegu segmentacji z 16_segmentacja_aktow_w_mocy.py.

Bieg zapisuje do `naprawy.podjednostki_wstawione` po jednym wierszu na każdą
wstawioną jednostkę: `id` (klucz `akty.jednostka`) i `nr` (klucz `wspolne.indeks`).
Cofnięcie kasuje **wyłącznie** te wiersze, po tych kluczach — nigdy po zakresie
czasu, nigdy po akcie. Wiersz spoza rejestru nie jest ruszany.

Kolejność wymuszona kluczami obcymi:
  1. `akty.brzmienie` (FK → jednostka), tylko `pewnosc = 'ciecie-aktu'`;
  2. `akty.jednostka` (FK → indeks), tylko gdy nie ma już dziecka;
  3. `wspolne.indeks` po `nr`;
  4. wpisy `wspolne.kolejka_reczna` etapu 'segmentacja-aktow' nie są ruszane —
     to adnotacja o odrzucie, nie skutek zapisu.

Bezpieczniki: bieg podaje się jawnie; `--na-sucho` liczy bez kasowania; jednostka
z cudzym brzmieniem (pewnosc inna niż 'ciecie-aktu') albo z dzieckiem wstrzymuje
całe cofnięcie, bo to znak, że ktoś dobudował na niej dalszą warstwę.

    python3 baza/naprawy/16_cofniecie_segmentacji.py --bieg 20260915T1830-p4z5 --na-sucho
    python3 baza/naprawy/16_cofniecie_segmentacji.py --bieg 20260915T1830-p4z5 --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg

DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"


def zbadaj(k, bieg: str) -> dict:
    k.execute("""SELECT count(*), count(DISTINCT id), count(DISTINCT nr)
                   FROM naprawy.podjednostki_wstawione
                  WHERE bieg = %s AND rodzaj = 'jednostka'""", (bieg,))
    wierszy, jednostek, nr_ow = k.fetchone()

    # Jednostka, na której ktoś zdążył zbudować głębszy poziom — 13/15 dokładają
    # ust./pkt na już wstawionych art./par. Kasowanie zabrałoby im rodzica.
    # Hierarchia jednostek stoi na ltree `sciezka`, nie na kolumnie rodzica:
    # dziecko to jednostka tego samego aktu o ścieżce potomnej (`<@`).
    k.execute("""SELECT count(*)
                   FROM naprawy.podjednostki_wstawione r
                   JOIN akty.jednostka p ON p.id = r.id
                   JOIN akty.jednostka d ON d.akt_id = p.akt_id
                                        AND d.sciezka <@ p.sciezka AND d.id <> p.id
                  WHERE r.bieg = %s AND r.rodzaj = 'jednostka'""", (bieg,))
    z_dzieckiem = k.fetchone()[0]

    # Brzmienie o innej pewności = nie z tego biegu.
    k.execute("""SELECT count(*) FROM akty.brzmienie b
                  WHERE b.jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                            WHERE bieg = %s AND rodzaj = 'jednostka')
                    AND coalesce(b.pewnosc, '') <> 'ciecie-aktu'""", (bieg,))
    obce_brzmienie = k.fetchone()[0]

    k.execute("""SELECT count(*) FROM akty.brzmienie b
                  WHERE b.jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                            WHERE bieg = %s AND rodzaj = 'jednostka')
                    AND b.pewnosc = 'ciecie-aktu'""", (bieg,))
    brzmien = k.fetchone()[0]
    return {"bieg": bieg, "wierszy_rejestru": wierszy, "jednostek": jednostek,
            "nr_indeksu": nr_ow, "brzmien_do_kasacji": brzmien,
            "jednostek_z_dzieckiem": z_dzieckiem, "brzmien_obcych": obce_brzmienie}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wykonaj", action="store_true")
    a = ap.parse_args()
    if a.wykonaj == a.na_sucho:
        ap.error("wybierz dokładnie jedno: --na-sucho albo --wykonaj")

    pol = psycopg.connect(DSN)
    with pol.cursor() as k:
        stan = zbadaj(k, a.bieg)
        print(json.dumps(stan, ensure_ascii=False, indent=1))
        if stan["wierszy_rejestru"] == 0:
            print("bieg pusty albo nieznany — nic do cofnięcia")
            return 1
        if stan["jednostek_z_dzieckiem"] or stan["brzmien_obcych"]:
            print("WSTRZYMANE: na jednostkach tego biegu stoi cudza warstwa")
            return 2
        if a.na_sucho:
            print("na sucho — nic nie skasowano")
            return 0

        k.execute("""DELETE FROM akty.brzmienie b
                      WHERE b.jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                                WHERE bieg = %s AND rodzaj = 'jednostka')
                        AND b.pewnosc = 'ciecie-aktu'""", (a.bieg,))
        usun_brzmien = k.rowcount
        k.execute("""DELETE FROM akty.jednostka j
                      WHERE j.id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                      WHERE bieg = %s AND rodzaj = 'jednostka')""", (a.bieg,))
        usun_jedn = k.rowcount
        k.execute("""DELETE FROM wspolne.indeks i
                      WHERE i.nr IN (SELECT nr FROM naprawy.podjednostki_wstawione
                                      WHERE bieg = %s AND rodzaj = 'jednostka')""", (a.bieg,))
        usun_indeks = k.rowcount
        k.execute("DELETE FROM naprawy.podjednostki_wstawione WHERE bieg = %s", (a.bieg,))
        usun_rej = k.rowcount
    pol.commit()
    print(json.dumps({"skasowano_brzmien": usun_brzmien, "skasowano_jednostek": usun_jedn,
                      "skasowano_indeksu": usun_indeks, "skasowano_rejestru": usun_rej},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
