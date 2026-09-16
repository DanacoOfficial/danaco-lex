#!/usr/bin/env python3
"""Porownuje wykaz umow MSZ z zawartoscia akty.akt i wypisuje luki.

Baza MSZ podaje przy kazdej umowie adres publikacyjny w postaci rok/numer/pozycja.
Akty w bazie stoja pod metryka Dz.U. rok + pozycja, wiec numer zeszytu pomijamy.
"""
import json
import os
import re
import sys

import psycopg

RE_PUBL = re.compile(r"(\d{4})\s*/\s*(\d+)\s*/\s*(\d+)")


def main():
    wykaz = [json.loads(w) for w in open(sys.argv[1], encoding="utf-8")]
    with psycopg.connect(dbname="lex", user=os.environ.get("PGUSER", "lex_budowa")) as pol:
        with pol.cursor() as k:
            k.execute("SELECT rok, pozycja FROM akty.akt WHERE publikator='DU'")
            mamy = {(r, p) for r, p in k.fetchall()}

    L = {"razem": len(wykaz), "bez-adresu": 0, "jest-w-bazie": 0, "brak-w-bazie": 0,
         "bez-daty-wejscia": 0}
    braki = []
    for u in wykaz:
        if not u.get("wejscie"):
            L["bez-daty-wejscia"] += 1
        m = RE_PUBL.search(u.get("publikacja", ""))
        if not m:
            L["bez-adresu"] += 1
            continue
        rok, _, poz = int(m.group(1)), m.group(2), int(m.group(3))
        if (rok, poz) in mamy:
            L["jest-w-bazie"] += 1
        else:
            L["brak-w-bazie"] += 1
            braki.append(u | {"rok": rok, "pozycja": poz})

    with open(sys.argv[2], "w", encoding="utf-8") as f:
        for b in braki:
            f.write(json.dumps(b, ensure_ascii=False) + "\n")
    print(L)


if __name__ == "__main__":
    main()
