#!/usr/bin/env python3
"""Etap 5a: pelny skan korpusu po repertoriach SOKiK i apelacyjnych.

Powod: 01_analiza_pokrycia.py filtrowal korpus bajtowo `if b"XVII" not in bline`,
wiec sygnatury apelacyjne (VI ACa, VII AGa, VII ACa, XV ACa) NIGDY nie byly
przeszukiwane, a warianty zapisu bez czlonu "XVII" (np. samo "AmC 123/09")
przepadaly. Ten skan nie filtruje po "XVII".

Zbiera z korpusu kazdy wiersz, ktorego ktorakolwiek z sygnatur
(sygnatura / sygnatura_norm / sygnatura_z_naglowka) niesie repertorium
AmC, AmA, AmE, AmT, AmK (SOKiK) albo ACa / AGa / ACz / AGz (apelacja).

Wyjscie: katalogowanie/pobieranie-sokik/korpus-repertoria.jsonl
         katalogowanie/pobieranie-sokik/korpus-repertoria-podsumowanie.json
Nic nie nadpisuje poza wlasnymi plikami wyjsciowymi.
"""
import json
import re
import sys
from collections import Counter

BAZA = "/danaco/projekty/danaco-lex"
KORPUS = f"{BAZA}/zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl"
WYJ = f"{BAZA}/katalogowanie/pobieranie-sokik"

# tanie sito bajtowe (C-speed) - warianty wielkosci liter
SITO = [b"AmC", b"AMC", b"amc", b"AmA", b"AMA", b"AmE", b"AME", b"AmT", b"AMT",
        b"AmK", b"AMK", b"ACa", b"ACA", b"aca", b"AGa", b"AGA", b"ACz", b"ACZ",
        b"AGz", b"AGZ"]

# repertorium jako osobny token
REP = re.compile(r"\b(AM[CAETK]|AC[AZ]|AG[AZ])\b")
POLA = ("sygnatura_norm", "sygnatura", "sygnatura_z_naglowka")


def main():
    n_linii = 0
    n_sito = 0
    n_parse = 0
    n_traf = 0
    rozklad = Counter()
    organy = Counter()
    with open(KORPUS, "rb") as f, \
         open(f"{WYJ}/korpus-repertoria.jsonl", "w", encoding="utf-8") as out:
        for bline in f:
            n_linii += 1
            for s in SITO:
                if s in bline:
                    break
            else:
                continue
            n_sito += 1
            try:
                d = json.loads(bline)
            except Exception:
                continue
            n_parse += 1
            reps = set()
            for p in POLA:
                v = d.get(p)
                if not v:
                    continue
                for m in REP.findall(re.sub(r"\s+", " ", v.upper())):
                    reps.add(m)
            if not reps:
                continue
            n_traf += 1
            for r in reps:
                rozklad[r] += 1
            if d.get("organ"):
                organy[d["organ"]] += 1
            out.write(json.dumps({
                "danaco_id": d.get("danaco_id"),
                "sygnatura": d.get("sygnatura"),
                "sygnatura_norm": d.get("sygnatura_norm"),
                "sygnatura_z_naglowka": d.get("sygnatura_z_naglowka"),
                "repertoria": sorted(reps),
                "organ": d.get("organ"),
                "sad": d.get("sad"),
                "wydzial": d.get("wydzial"),
                "data_wyroku": d.get("data_wyroku"),
                "rodzaj": d.get("rodzaj"),
                "ma_teze": d.get("ma_teze"),
                "znakow_tresci": d.get("znakow_tresci"),
                "plik": d.get("plik"),
                "duplikat_do": d.get("duplikat_do"),
                "zrodlo_pozycji": d.get("zrodlo_pozycji"),
            }, ensure_ascii=False) + "\n")
            if n_traf % 5000 == 0:
                print(f"  linii={n_linii} sito={n_sito} trafien={n_traf}", flush=True)

    pods = {
        "korpus_linii": n_linii,
        "przeszlo_sito_bajtowe": n_sito,
        "sparsowanych": n_parse,
        "wierszy_z_repertorium": n_traf,
        "rozklad_repertoriow": dict(rozklad.most_common()),
        "rozklad_organow": dict(organy.most_common(30)),
    }
    with open(f"{WYJ}/korpus-repertoria-podsumowanie.json", "w", encoding="utf-8") as f:
        json.dump(pods, f, ensure_ascii=False, indent=1)
    print(json.dumps(pods, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
