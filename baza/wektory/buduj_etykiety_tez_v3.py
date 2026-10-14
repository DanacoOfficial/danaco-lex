#!/usr/bin/env python3
"""Etykiety wektorów tez, wersja 3 — norma przed tezą, bez fragmentów uzasadnień.

Zmiany wobec `buduj_etykiety_tez.py` (v2):

* wchodzą wyłącznie pozycje `postac = 'teza'` — fragment uzasadnienia nie jest tezą
  i nie pokazuje się w wynikach (decyzja Operatora 43),
* etykieta zaczyna się od normy zapisanej według pól nagłówkowych promptu autotez v3:
  jednostka bez skrótu aktu, indeks górny daszkiem, potem pełny tytuł aktu
  (`art. 385^1 § 1 ustawa z dnia 23 kwietnia 1964 r. – Kodeks cywilny: …`).

Norma pochodzi z rozbioru `pismiennictwo.norma_tezy` przypiętego do jednostki aktu.
Teza bez przypięcia dostaje surowy zapis normy, a bez niego — samą treść tezy;
obie sytuacje są liczone w metryce. Całość mieści się w 600 znakach, bo okno
wektora to 128 tokenów.

    python-lex baza/wektory/buduj_etykiety_tez_v3.py --sucho
    python-lex baza/wektory/buduj_etykiety_tez_v3.py
    /danaco-server/danaco-projects/danaco-lex/lex-zapytania/srodowisko/bin/python3 baza/wektory/licz_wektory_onnx.py tezy3 8
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
WYJSCIE = W / "etykiety-tezy3-v2.jsonl"
METRYKA = W / "METRYKA-etykiety-tezy3.json"
DSN = (os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
       or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa")

LIMIT_ZNAKOW = 600
MIN_ZNAKOW = 40
PRZEDROSTEK_POZIOMU = {"art": "art. ", "par": "§ ", "paragraf": "§ "}
RODZAJE_AKTU = ("Ustawa", "Rozporządzenie", "Obwieszczenie", "Dekret", "Uchwała", "Zarządzenie")

ZAPYTANIE = """
WITH glowna AS (
    SELECT DISTINCT ON (n.teza_id) n.teza_id, n.id AS norma_id
      FROM pismiennictwo.norma_tezy n
     WHERE n.teza_id IS NOT NULL
       AND EXISTS (SELECT 1 FROM pismiennictwo.norma_tezy_jednostka j WHERE j.norma_tezy_id = n.id)
     ORDER BY n.teza_id, (n.stan = 'rozwiazana') DESC, n.id
)
SELECT t.nr, t.orzeczenie_nr, t.teza, t.norma, t.sygnatura, t.dziedzina, t.pochodzenie, t.flagi,
       (SELECT json_agg(json_build_object('numer', j.numer_kanon, 'dopisek', j.dopisek,
                                          'poziom', jj.poziom, 'tytul', a.tytul) ORDER BY j.czlon, j.id)
          FROM pismiennictwo.norma_tezy_jednostka j
          JOIN akty.jednostka jj ON jj.id = j.jednostka_id
          JOIN akty.akt a ON a.id = jj.akt_id
         WHERE j.norma_tezy_id = g.norma_id) AS jednostki
  FROM pismiennictwo.teza t
  LEFT JOIN glowna g ON g.teza_id = t.id
 WHERE t.postac = 'teza' AND t.duplikat_do IS NULL AND length(btrim(t.teza)) >= %s
 ORDER BY t.nr
"""


def tytul_aktu(tytul: str) -> str:
    """Tytuł z rejestru aktów w zapisie promptu: `ustawa z dnia … r. – Tytuł`."""
    tytul = re.sub(r"\s+", " ", tytul).strip().rstrip(".")
    tytul = re.sub(r"(\d{4} r\.)\s+-?\s*(?=(Kodeks|Prawo|Ordynacja)\b)", r"\1 – ", tytul)
    tytul = tytul.replace(" - ", " – ")
    if tytul.startswith(RODZAJE_AKTU):
        tytul = tytul[0].lower() + tytul[1:]
    return tytul


def zapis_normy(jednostki: list[dict], licz: collections.Counter) -> str:
    czlony = []
    for j in jednostki:
        licz[f"poziom:{j['poziom']}"] += 1
        oznaczenie = PRZEDROSTEK_POZIOMU.get(j["poziom"], "") + j["numer"]
        czlony.append(f"{oznaczenie} {j['dopisek']}".strip() if j["dopisek"] else oznaczenie)
    return " w zw. z ".join(czlony) + " " + tytul_aktu(jednostki[0]["tytul"])


def skroc(tekst: str, limit: int) -> str:
    """Skraca na granicy zdania, a gdy jej nie ma — na granicy wyrazu."""
    if len(tekst) <= limit:
        return tekst
    uciety = tekst[:limit]
    kropka = uciety.rfind(". ")
    if kropka > limit // 2:
        return uciety[: kropka + 1]
    spacja = uciety.rfind(" ")
    return uciety[:spacja] if spacja > 0 else uciety


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sucho", action="store_true", help="policz i pokaż próbkę, nic nie zapisuj")
    a = ap.parse_args()

    licz = collections.Counter()
    probka = []
    wy = None if a.sucho else WYJSCIE.open("w", encoding="utf-8")
    try:
        with psycopg.connect(DSN, connect_timeout=15) as pol:
            pol.execute("SET statement_timeout = '30min'")
            with pol.cursor(name="tezy3") as kur:
                kur.itersize = 20_000
                kur.execute(ZAPYTANIE, (MIN_ZNAKOW,))
                for nr, orz_nr, teza, norma, sygnatura, dziedzina, pochodzenie, flagi, jednostki in kur:
                    licz["czytanych"] += 1
                    if "do_ponownej_ekstrakcji" in (flagi or []):
                        licz["pominietych_wstrzymanych"] += 1
                        continue
                    if jednostki:
                        przod, zrodlo = zapis_normy(jednostki, licz), "rozbior"
                    elif norma and norma.strip():
                        przod, zrodlo = norma.strip(), "norma-nierozlozona"
                    else:
                        przod, zrodlo = "", "bez-normy"
                    licz[f"norma:{zrodlo}"] += 1
                    tresc = re.sub(r"\*\*\s*Teza\s*\d*\s*:?\s*\*\*\s*:?", " ", teza)
                    tresc = re.sub(r"\s+", " ", tresc.replace("**", "")).strip()
                    if przod:
                        przod = skroc(przod, LIMIT_ZNAKOW // 2)
                        etykieta = f"{przod}: {skroc(tresc, LIMIT_ZNAKOW - len(przod) - 2)}"
                    else:
                        etykieta = skroc(tresc, LIMIT_ZNAKOW)
                    licz["zapisanych"] += 1
                    wiersz = {"nr": nr, "orzeczenie_nr": orz_nr, "etykieta": etykieta,
                              "znakow": len(etykieta), "norma": przod, "norma_zrodlo": zrodlo,
                              "sygnatura": sygnatura or "", "dziedzina": dziedzina or "",
                              "pochodzenie": pochodzenie}
                    if len(probka) < 12 and licz["zapisanych"] % 9973 == 1:
                        probka.append(etykieta)
                    if wy is not None:
                        wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
    finally:
        if wy is not None:
            wy.close()

    metryka = dict(sorted(licz.items()))
    if not a.sucho:
        METRYKA.write_text(json.dumps(metryka, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"metryka": metryka, "probka": probka}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
