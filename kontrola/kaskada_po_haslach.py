#!/usr/bin/env python3
"""Czy hasła wydawcy udźwigną filtr działu prawa w kaskadzie.

Kaskada Operatora zawęża wynik: numer artykułu → rodzaj aktu → tytuł przepisu,
a szukający w dziale prawa karnego nie ma dostawać wyników cywilnych. Własnego
podziału na dziedziny zakładać nie wolno (dokumentacja/KLASYFIKACJA-AKTOW.md),
więc jedynym materiałem na ten filtr są urzędowe hasła przedmiotowe wydawcy.

Pomiar: dla każdego zapytania ze zbioru odniesienia bierzemy hasła aktu, z
którego pochodzi oczekiwany przepis, i sprawdzamy, ile wyników wyszukiwania
dzieli z nim choć jedno hasło. Interesuje nas jedno: czy warunek „wspólne hasło"
odcina wyniki z obcego działu, nie odcinając odpowiedzi prawidłowej.
"""
from __future__ import annotations

import csv
import json
import os
import re
import urllib.request
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[1]
ZBIOR = KORZEN / "kontrola" / "zapytania-odniesienia.tsv"
WYNIK = KORZEN / "kontrola" / "kaskada-po-haslach.json"
USLUGA = "http://127.0.0.1:8713/zapytanie"
R_NR = re.compile(r"(\d+)")


def hasla(kur, eli: str) -> set[str]:
    kur.execute("""
        SELECT h.nazwa FROM akty.akt a
          JOIN akty.akt_haslo ah ON ah.akt_id = a.id
          JOIN wspolne.haslo_przedmiotowe h ON h.id = ah.haslo_id
         WHERE a.eli = %s""", (eli,))
    return {r[0] for r in kur.fetchall()}


def main() -> int:
    wiersze = list(csv.DictReader(ZBIOR.open(encoding="utf-8"), delimiter="\t"))
    eli_dzial = {w["eli"]: w["dzial"] for w in wiersze}
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol, pol.cursor() as kur:
        pam: dict[str, set[str]] = {}

        def h(eli: str) -> set[str]:
            if eli not in pam:
                pam[eli] = hasla(kur, eli)
            return pam[eli]

        obcych = obcych_odcietych = 0
        swoich = swoich_odcietych = 0
        odpowiedz_odcieta = 0
        bez_hasel = 0
        for w in wiersze:
            zad = json.dumps({"tekst": w["pytanie"], "limit": 10,
                              "zlozenie": False}).encode()
            req = urllib.request.Request(USLUGA, data=zad,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as odp:
                wyniki = json.loads(odp.read()).get("wyniki", [])
            wzorzec = h(w["eli"])
            if not wzorzec:
                bez_hasel += 1
                continue
            for r in wyniki:
                eli = r.get("eli")
                if not eli:
                    continue
                wspolne_h = bool(h(eli) & wzorzec)
                nr = R_NR.search(r.get("nr") or "")
                czy_odpowiedz = nr and str(int(nr.group(1))) == w["jednostka_nr"]
                obcy = eli_dzial.get(eli, w["dzial"]) != w["dzial"]
                if czy_odpowiedz:
                    if not wspolne_h:
                        odpowiedz_odcieta += 1
                    continue
                if obcy:
                    obcych += 1
                    obcych_odcietych += not wspolne_h
                else:
                    swoich += 1
                    swoich_odcietych += not wspolne_h
        wynik = {
            "zapytan": len(wiersze),
            "zapytan_bez_hasel_u_wydawcy": bez_hasel,
            "wynikow_z_obcego_dzialu": obcych,
            "odcietych_z_obcego_dzialu": obcych_odcietych,
            "skutecznosc_odciecia_obcych": round(obcych_odcietych / max(1, obcych), 4),
            "wynikow_ze_swojego_dzialu": swoich,
            "odcietych_ze_swojego_dzialu": swoich_odcietych,
            "odpowiedzi_odcietych_bledem": odpowiedz_odcieta,
        }
    WYNIK.write_text(json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
