# -*- coding: utf-8 -*-
"""Kontrola tonu glosu na tekstach witryny danaco-lex.pl.

Sformulowania zabronione pochodza z pakietu identyfikacji
(marka/komunikaty.json, standard DL-TG-01). Zakaz dotyczy TWIERDZENIA, nie
samego wystapienia slow: zdanie „nie stanowi porady prawnej" i pytanie
„Czy to jest porada prawna?" sa dokladnie tym, czego standard wymaga —
serwis ma mowic wprost, czego nie robi.

Uruchomienie:  python3 kontrola-jezyka-witryny.py
"""
import glob
import io
import json
import os
import re
import sys

PAKIET = "/danaco-server/danaco-projects/danaco-lex/repositories/danaco-lex/docs/lex-pl/site-design"
ZRODLA = "/danaco-server/danaco-projects/danaco-lex/repositories/danaco-lex/apps/lex-pl/site/src"

# Zaprzeczenie albo pytanie w tej samej linii — wtedy fraza nie jest twierdzeniem.
ZAPRZECZENIE = re.compile(
    r"\bnie\b|\bbez\b|zakaz|nigdy|zabronion|niedopuszczaln", re.IGNORECASE)
PYTANIE = re.compile(r"\?")


def main() -> int:
    zabronione = json.load(
        io.open(os.path.join(PAKIET, "marka/komunikaty.json"), encoding="utf-8")
    )["zabronione"]

    trafienia = []
    for p in sorted(glob.glob(ZRODLA + "/**/*.ts*", recursive=True)):
        linie = io.open(p, encoding="utf-8").read().split("\n")
        for nr, linia in enumerate(linie, 1):
            for f in zabronione:
                if not re.search(re.escape(f), linia, re.IGNORECASE):
                    continue
                if ZAPRZECZENIE.search(linia) or PYTANIE.search(linia):
                    continue
                trafienia.append((os.path.relpath(p, ZRODLA), nr, f, linia.strip()[:100]))

    for plik, nr, f, linia in trafienia:
        print("  %s:%d  [%s]  %s" % (plik, nr, f, linia))
    print("sformulowan zabronionych jako twierdzenie: %d" % len(trafienia))
    return 1 if trafienia else 0


if __name__ == "__main__":
    sys.exit(main())
