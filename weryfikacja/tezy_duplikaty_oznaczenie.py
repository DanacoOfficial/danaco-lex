#!/usr/bin/env python3
"""Danaco LEX — oznaczenie powtorzonych identyfikatorow tez w zbiorze zebranym.

Indeks Portalu Orzeczen wnosi ten sam `teza_id` wiecej niz raz, bo to samo
orzeczenie bywa w indeksie miesiecznym dwa razy. Do produktu duplikat wszedl
nieoznaczony. Decyzja Operatora: pozycji nie kasujemy — oznaczamy kolejnosc
wystapienia i to, czy tresc powtorzenia jest identyczna, zeby scalenie bylo
decyzja swiadoma, a nie skutkiem ubocznym zapisu.

Uzycie: tezy_duplikaty_oznaczenie.py [plik.jsonl]
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

NAPRAWA = Path("/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa")


def odcisk(d: dict) -> str:
    tresc = (d.get("teza") or "").strip()
    return hashlib.blake2b(tresc.encode("utf-8"), digest_size=8).hexdigest()


def main() -> None:
    zrodlo = Path(sys.argv[1]) if len(sys.argv) > 1 else NAPRAWA / "tezy-zebrane.jsonl"
    cel = zrodlo.with_suffix(".tmp.jsonl")
    metryka = NAPRAWA / "METRYKA-duplikaty-tez.json"

    ile_id: Counter[str] = Counter()
    with open(zrodlo, encoding="utf-8") as r:
        for linia in r:
            if linia.strip():
                ile_id[json.loads(linia)["teza_id"]] += 1
    powtorzone = {k for k, v in ile_id.items() if v > 1}

    licznik: Counter[str] = Counter()
    pierwszy_odcisk: dict[str, str] = {}
    stat = Counter()
    wg_pochodzenia = Counter()
    with open(zrodlo, encoding="utf-8") as r, open(cel, "w", encoding="utf-8") as w:
        for linia in r:
            if not linia.strip():
                continue
            d = json.loads(linia)
            stat["wierszy"] += 1
            tid = d["teza_id"]
            if tid in powtorzone:
                licznik[tid] += 1
                nr = licznik[tid]
                odc = odcisk(d)
                if nr == 1:
                    pierwszy_odcisk[tid] = odc
                d["duplikat_teza_id"] = True
                d["duplikat_kolejnosc"] = nr
                d["duplikat_wystapien"] = ile_id[tid]
                d["duplikat_tresc"] = ("identyczna" if odc == pierwszy_odcisk[tid]
                                       else "rozna")
                d["duplikat_do_scalenia"] = nr > 1
                if nr > 1:
                    stat["oznaczonych_powtorzen"] += 1
                    stat[f"tresc-{d['duplikat_tresc']}"] += 1
                    wg_pochodzenia[d.get("pochodzenie") or "brak"] += 1
                else:
                    stat["pierwszych_wystapien"] += 1
            w.write(json.dumps(d, ensure_ascii=False) + "\n")
    cel.replace(zrodlo)

    wynik = {
        "plik": str(zrodlo),
        "wierszy": stat["wierszy"],
        "roznych_teza_id": len(ile_id),
        "teza_id_powtorzonych": len(powtorzone),
        "oznaczonych_powtorzen": stat["oznaczonych_powtorzen"],
        "pierwszych_wystapien_powtorzonych": stat["pierwszych_wystapien"],
        "powtorzenia_tresc_identyczna": stat["tresc-identyczna"],
        "powtorzenia_tresc_rozna": stat["tresc-rozna"],
        "powtorzenia_wg_pochodzenia": dict(wg_pochodzenia),
        "tryb": "oznaczenie, bez kasowania (decyzja Operatora)",
    }
    metryka.write_text(json.dumps(wynik, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
