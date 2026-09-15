#!/usr/bin/env python3
"""Sprawdzian adresu po nazwie aktu bez skrótu — „art. N ustawy o X".

Skrót nosi 995 aktów ze 155 039. Pozostałe prawnik powołuje NAZWĄ. Przed
rozszerzeniem słownika (`uslugi/zapytania/skroty.py`) takie zapytanie spadało na
tor wektorowy — akt bez skrótu tor dosłowny go nie znał. Ten sprawdzian mierzy
na próbie, jaka część „art. N ustawy o X" wraca teraz torem dosłownym na właściwy
akt. Akty nowelizujące o tytule seryjnym („o zmianie ustawy…") celowo pozostają
niejednoznaczne i nie są wymuszane — to standard, nie wada.

    /danaco/programy/srodowiska/lex/bin/python3 kontrola/adres_po_nazwie.py [liczba]
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

import psycopg

DSN = (os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
       or "host=127.0.0.1 dbname=lex user=lex_budowa")
USLUGA = os.environ.get("LEX_USLUGA", "http://127.0.0.1:8713")


def proba(ile: int) -> list[tuple[str, str, str]]:
    with psycopg.connect(DSN, connect_timeout=15) as pol, pol.cursor() as k:
        k.execute(
            """select a.eli, a.nazwa_potoczna, j.numer_kanon
                 from akty.akt a
                 join akty.jednostka j on j.akt_id = a.id and j.poziom = 'art'
                where a.w_mocy and coalesce(a.skrot,'') = ''
                  and coalesce(a.nazwa_potoczna,'') <> ''
                  and a.nazwa_potoczna like 'o %%'
                  and length(a.nazwa_potoczna) between 12 and 60
                order by md5(a.eli || j.numer_kanon)
                limit %s""",
            (ile,),
        )
        return k.fetchall()


def pytaj(tekst: str) -> dict:
    body = json.dumps({"tekst": tekst, "limit": 1}).encode()
    req = urllib.request.Request(f"{USLUGA}/zapytanie", body,
                                 {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as o:
        return json.loads(o.read())


def main() -> int:
    ile = int(sys.argv[1]) if len(sys.argv) > 1 else 250
    proby = proba(ile)
    traf_d = traf_e = n = seryjne = 0
    for eli, nazwa, numer in proby:
        try:
            d = pytaj(f"art. {numer} ustawy {nazwa}")
        except Exception:
            continue
        n += 1
        w = (d.get("wyniki") or [{}])[0]
        if w.get("tor") == "dosłowny":
            traf_d += 1
        if w.get("eli") == eli:
            traf_e += 1
        elif "zmianie" in nazwa:
            seryjne += 1
    print(json.dumps({
        "prob": n,
        "tor_doslowny_1": round(traf_d / n, 3) if n else None,
        "wlasciwy_eli_1": round(traf_e / n, 3) if n else None,
        "niedopasowane_seryjne": seryjne,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
