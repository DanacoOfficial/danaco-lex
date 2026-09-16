#!/usr/bin/env python3
"""Zawężenie powodu odrzutu dla aktów zatrzymanych na pre-filtrze N6.

22 816 aktów stoi w `wspolne.kolejka_reczna` z powodem `n6-numeracja-nieciagla`.
To powód pre-filtru, nie bramki: akty te nigdy nie doszły do cięcia, więc nikt
nie wie, na czym naprawdę odpadają. Pomiar z 16.09.2026 pokazał, że zdanie
„bramka ciągłości i tak by je odrzuciła" jest **nieprawdziwe dla 3 418 z nich** —
bramka je przepuszcza, bo sama zdejmuje żywą paginę i ogon następnej pozycji,
czego N6 nie robił. Przepuszcza je jednak błędnie (precyzja 0,75 na materiale,
który zmiana dokłada — opis w `dokumentacja/SEGMENTACJA-AKTOW-CENTRALNYCH.md`),
więc pre-filtr zostaje.

Skoro zostaje, powód w kolejce ma mówić, **co dokładnie jest z aktem nie tak**.
Ten skrypt dokłada drugi wpis w kolejce z powodem `n6-prefiltr/<powod-bramki>`,
gdzie `<powod-bramki>` to wynik puszczenia aktu przez prawdziwą bramkę z 16.
Zapis wyłącznie addytywny: wpis zastany zostaje nietknięty, nowy wchodzi tylko
wtedy, gdy pary (etap, klucz, powod) jeszcze nie ma.

    python-lex baza/naprawy/26_zawezenie_powodow_kolejki.py --na-sucho
    python-lex baza/naprawy/26_zawezenie_powodow_kolejki.py --wczytaj
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import os
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
ETAP = "segmentacja-aktow"
POWOD_ZASTANY = "n6-numeracja-nieciagla"

_spec = importlib.util.spec_from_file_location(
    "seg16", Path(__file__).with_name("16_segmentacja_aktow_w_mocy.py"))
seg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seg)


def dsn() -> str:
    jawny = os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
    if jawny:
        return jawny
    haslo = (KORZEN / "bazy-danych/sekrety/lex_budowa.haslo").read_text().strip()
    return f"postgresql://lex_budowa:{haslo}@127.0.0.1:5432/lex"


SQL_KANDYDACI = """
SELECT a.id, a.eli, a.typ, a.pozycja,
       coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
       a.data_uchylenia AS do_, t.tekst
  FROM wspolne.kolejka_reczna q
  JOIN akty.akt a ON a.id = q.klucz
  JOIN akty.akt_tekst t ON t.akt_id = a.id
 WHERE q.etap = %s AND q.powod = %s AND q.rozstrzygnieto IS NULL
   AND a.typ = ANY(%s)
"""


def powod_bramki(row: dict) -> str:
    """Powód, z którym akt odpada na prawdziwej bramce 16 (bez pre-filtru N6)."""
    try:
        seg.potnij(seg.POZIOM[row["typ"]], row["tekst"] or "", row.get("pozycja"))
    except seg.Odrzut as o:
        return o.powod
    od, do_ = row["od"], row["do_"]
    if od is not None and do_ is not None and do_ <= od:
        return "uchylenie-nie-pozniej-niz-wejscie"
    # Bramka przepuszcza, a mimo to aktu nie tniemy: przyczyną jest cudza głowa
    # na skanie, której odciąć nie umiemy (precyzja 0,4195 dla „ostatniego
    # powrotu do 1", 0,75 dla samego zdjęcia pre-filtru). Powód nazywa tę wiedzę.
    return "bramka-przepuszcza-glowa-nieodcieta"


def przejrzyj(pol) -> tuple[list[tuple[int, str, dict]], collections.Counter]:
    wynik: list[tuple[int, str, dict]] = []
    licz: collections.Counter = collections.Counter()
    with pol.cursor(name="kand") as k:
        k.itersize = 500
        k.execute(SQL_KANDYDACI, (ETAP, POWOD_ZASTANY, list(seg.POZIOM)))
        kolumny = [c.name for c in k.description]
        for r in k:
            row = dict(zip(kolumny, r))
            powod = "n6-prefiltr/" + powod_bramki(row)
            licz[powod] += 1
            wynik.append((row["id"], powod, {"eli": row["eli"], "typ": row["typ"]}))
    return wynik, licz


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    a = ap.parse_args()
    if a.na_sucho == a.wczytaj:
        ap.error("podaj dokładnie jedno: --na-sucho albo --wczytaj")

    pol = psycopg.connect(dsn())
    pol.execute("SET statement_timeout = 0")
    if a.na_sucho:
        pol.execute("SET default_transaction_read_only = on")
    t0 = time.time()
    wpisy, licz = przejrzyj(pol)
    metryka = {"etap": ETAP, "powod_zastany": POWOD_ZASTANY,
               "aktow_przejrzanych": len(wpisy),
               "powody_zawezone": dict(licz.most_common()),
               "sekund": round(time.time() - t0, 1)}

    if a.wczytaj:
        bieg = time.strftime("%Y%m%dT%H%M%S")
        with pol.cursor() as k:
            k.execute("""INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka)
                         VALUES (%s, %s, now(), %s) RETURNING id""",
                      ("segmentacja-aktow-zawezenie-powodu",
                       "baza/naprawy/26_zawezenie_powodow_kolejki.py",
                       json.dumps({"bieg": bieg, "rejestr_cofniecia":
                                   "wspolne.kolejka_reczna WHERE etap='" + ETAP
                                   + "' AND powod LIKE 'n6-prefiltr/%'"},
                                  ensure_ascii=False)))
            bieg_id = k.fetchone()[0]
        pol.commit()
        dodanych = 0
        with pol.cursor() as k:
            for akt_id, powod, dane in wpisy:
                k.execute("""INSERT INTO wspolne.kolejka_reczna
                               (etap, schemat, tabela, klucz, powod, dane)
                             SELECT %s, 'akty', 'akt', %s, %s, %s
                              WHERE NOT EXISTS (SELECT 1 FROM wspolne.kolejka_reczna q
                                                 WHERE q.etap = %s AND q.klucz = %s
                                                   AND q.powod = %s)""",
                          (ETAP, akt_id, powod, json.dumps(dane, ensure_ascii=False),
                           ETAP, akt_id, powod))
                dodanych += k.rowcount
            pol.commit()
        metryka["wpisow_dodanych"] = dodanych
        with pol.cursor() as k:
            k.execute("""UPDATE wspolne.dziennik_biegow
                            SET koniec = now(), wejscie = %s, wyjscie = %s, wynik = 'ok',
                                metryka = metryka || %s::jsonb
                          WHERE id = %s""",
                      (len(wpisy), dodanych, json.dumps(metryka, ensure_ascii=False), bieg_id))
        pol.commit()

    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
