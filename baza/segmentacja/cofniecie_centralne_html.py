#!/usr/bin/env python3
"""Cofniecie jednego biegu `akty_centralne_jednostki.py`.

Rejestr cofniecia to `naprawy.podjednostki_wstawione`: po jednym wierszu na
kazda wstawiona jednostke, z `id` (klucz `akty.jednostka`) i `nr` (klucz
`wspolne.indeks`). Kasujemy wylacznie te wiersze, po tych kluczach — nigdy po
zakresie czasu ani po akcie.

Rozni sie od cofniecia ciecia aktu (naprawa 16, zdjeta razem z wykonanymi naprawami)
dwoma rzeczami:
  * pewnosc brzmien tego biegu to 'eli-html', nie 'ciecie-aktu';
  * ten bieg wstawia cala hierarchie naraz, wiec rodzic MA dzieci — ale wlasne,
    z tego samego biegu. Wstrzymuje dopiero dziecko SPOZA rejestru biegu: to
    znak, ze ktos dobudowal na tej jednostce wlasna warstwe.

    python3 baza/segmentacja/cofniecie_centralne_html.py --bieg centralne-html-... --na-sucho
    python3 baza/segmentacja/cofniecie_centralne_html.py --bieg centralne-html-... --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg

DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
PEWNOSC = "eli-html"


def zbadaj(k, bieg: str) -> dict:
    k.execute("""SELECT count(*), count(DISTINCT id), count(DISTINCT nr)
                   FROM naprawy.podjednostki_wstawione
                  WHERE bieg = %s AND rodzaj = 'jednostka'""", (bieg,))
    wierszy, jednostek, nr_ow = k.fetchone()

    # Dziecko spoza biegu — ktos dobudowal glebszy poziom na naszej jednostce.
    k.execute("""SELECT count(*)
                   FROM naprawy.podjednostki_wstawione r
                   JOIN akty.jednostka p ON p.id = r.id
                   JOIN akty.jednostka d ON d.akt_id = p.akt_id
                                        AND d.sciezka <@ p.sciezka AND d.id <> p.id
                  WHERE r.bieg = %s AND r.rodzaj = 'jednostka'
                    AND NOT EXISTS (SELECT 1 FROM naprawy.podjednostki_wstawione r2
                                     WHERE r2.bieg = %s AND r2.id = d.id)""", (bieg, bieg))
    obce_dziecko = k.fetchone()[0]

    k.execute("""SELECT count(*) FROM akty.brzmienie b
                  WHERE b.jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                            WHERE bieg = %s AND rodzaj = 'jednostka')
                    AND coalesce(b.pewnosc, '') <> %s""", (bieg, PEWNOSC))
    obce_brzmienie = k.fetchone()[0]

    # Byty dopiete do jednostki przez inne tory — komentarz, linia, powolanie,
    # teza, przepis glowny orzeczenia. Kasowanie zabraloby im kotwice.
    dopiete = {}
    for tabela, kolumna in (("akty.komentarz", "jednostka_id"),
                            ("akty.linia", "jednostka_id"),
                            ("akty.powolanie", "jednostka_id"),
                            ("akty.norma_tezy_jednostka", "jednostka_id"),
                            ("akty.orzeczenie", "przepis_glowny_id")):
        k.execute("SELECT to_regclass(%s)", (tabela,))
        if k.fetchone()[0] is None:
            continue
        k.execute(f"""SELECT count(*) FROM {tabela} t
                       WHERE t.{kolumna} IN (SELECT id FROM naprawy.podjednostki_wstawione
                                              WHERE bieg = %s AND rodzaj = 'jednostka')""",
                  (bieg,))
        n = k.fetchone()[0]
        if n:
            dopiete[tabela] = n
    return {"bieg": bieg, "wierszy_rejestru": wierszy, "jednostek": jednostek,
            "nr_ow": nr_ow, "obce_dziecko": obce_dziecko,
            "obce_brzmienie": obce_brzmienie, "dopiete_byty": dopiete}


def wykonaj(pol, bieg: str) -> int:
    with pol.cursor() as k:
        stan = zbadaj(k, bieg)
        przeszkody = [n for n in ("obce_dziecko", "obce_brzmienie") if stan[n]]
        if przeszkody or stan["dopiete_byty"]:
            stan["wynik"] = "wstrzymane"
            stan["przeszkody"] = przeszkody + sorted(stan["dopiete_byty"])
            print(json.dumps(stan, ensure_ascii=False, indent=1))
            return 2
        k.execute("""DELETE FROM akty.brzmienie
                      WHERE jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                              WHERE bieg = %s AND rodzaj = 'jednostka')""",
                  (bieg,))
        brzmien = k.rowcount
        k.execute("""DELETE FROM akty.jednostka
                      WHERE id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                    WHERE bieg = %s AND rodzaj = 'jednostka')""", (bieg,))
        jedn = k.rowcount
        k.execute("""DELETE FROM wspolne.indeks
                      WHERE nr IN (SELECT nr FROM naprawy.podjednostki_wstawione
                                    WHERE bieg = %s AND rodzaj = 'jednostka')""", (bieg,))
        indeks = k.rowcount
        k.execute("""DELETE FROM naprawy.podjednostki_wstawione WHERE bieg = %s""", (bieg,))
        rejestr = k.rowcount
    pol.commit()
    stan.update({"wynik": "cofniete", "usunieto_brzmien": brzmien,
                 "usunieto_jednostek": jedn, "usunieto_indeksu": indeks,
                 "usunieto_rejestru": rejestr})
    print(json.dumps(stan, ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wykonaj", action="store_true")
    a = ap.parse_args()
    if a.wykonaj == a.na_sucho:
        ap.error("podaj dokladnie jedno: --na-sucho albo --wykonaj")
    pol = psycopg.connect(DSN)
    if a.na_sucho:
        pol.execute("SET default_transaction_read_only = on")
        with pol.cursor() as k:
            print(json.dumps(zbadaj(k, a.bieg), ensure_ascii=False, indent=1))
        return 0
    return wykonaj(pol, a.bieg)


if __name__ == "__main__":
    raise SystemExit(main())
