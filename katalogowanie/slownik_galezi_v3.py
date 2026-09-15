#!/usr/bin/env python3
"""Słownik gałęzi v3 — dokończenie po kontroli taksonomii v2 (15.09).

Kontrola v2: dobra taksonomia, ale słownik wykonawczy miał 57 z 465 kodów repertorium i ZERO
mapy organ→gałąź (organ = 62 % sygnału). Tu wyliczamy OBIE mapy z rekordów JUŻ przypisanych
w wykazie v4 (głosowanie większością z udziałem pewności) i stosujemy je do rekordów bez gałęzi.
Wielokrotność: gałąź wiodąca + poboczne, gdy sygnały (kod vs organ) się różnią.

Wejście:  zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl (pola: danaco_id, organ,
          kod_repertorium, galaz, zrodlo_przypisania_galezi)
Wyjście (NOWE, nic nie nadpisuje):
  zrodla/03-orzecznictwo/pomocnicze/slownik-galezi-v3.json      — mapy kod→gałąź, organ→gałąź + metryki na v4
  zrodla/03-orzecznictwo/pomocnicze/orzeczenia-galezie-v3.jsonl — danaco_id → galaz_wiodaca, galezie_poboczne, pewnosc, zrodlo
Tylko czyta v4; nie dotyka budowy (baza/, bazy/, uslugi/).
"""
import json
import os
from collections import defaultdict, Counter

KORZEN = "/danaco/projekty/danaco-lex"
V4 = f"{KORZEN}/zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl"
POM = f"{KORZEN}/zrodla/03-orzecznictwo/pomocnicze"
SLOWNIK = f"{POM}/slownik-galezi-v3.json"
PRZYPISANIA = f"{POM}/orzeczenia-galezie-v3.jsonl"
PROG_PEWNA = 0.90   # udział dominującej gałęzi w kluczu → pewność wysoka
PROG_UZYWALNA = 0.60  # poniżej → nie przypisujemy z tego sygnału


def norm(x):
    return (x or "").strip()


def buduj_mape(licznik):
    """licznik[klucz][galaz]=n → {klucz: {galaz, udzial, n, pewnosc}} dla udzial>=PROG_UZYWALNA."""
    mapa = {}
    for klucz, rozkl in licznik.items():
        suma = sum(rozkl.values())
        if suma < 20:
            continue
        galaz, n = max(rozkl.items(), key=lambda kv: kv[1])
        udzial = n / suma
        if udzial < PROG_UZYWALNA:
            continue
        mapa[klucz] = {"galaz": galaz, "udzial": round(udzial, 4), "n": suma,
                       "pewnosc": "wysoka" if udzial >= PROG_PEWNA else "srednia"}
    return mapa


def main():
    os.makedirs(POM, exist_ok=True)
    kod_licz = defaultdict(Counter)
    org_licz = defaultdict(Counter)
    bez_galezi = 0
    total = 0
    # przebieg 1: naucz mapy z rekordów przypisanych
    with open(V4, encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            total += 1
            g = norm(r.get("galaz"))
            kod = norm(r.get("kod_repertorium"))
            org = norm(r.get("organ"))
            if g:
                if kod:
                    kod_licz[kod][g] += 1
                if org:
                    org_licz[org][g] += 1
            else:
                bez_galezi += 1
    mapa_kod = buduj_mape(kod_licz)
    mapa_org = buduj_mape(org_licz)
    # przebieg 2: zastosuj do rekordów bez gałęzi
    stat = Counter()
    przypisane_pewnosc = Counter()
    with open(PRZYPISANIA + ".part", "w", encoding="utf-8") as w, open(V4, encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            if norm(r.get("galaz")):
                continue
            kod = norm(r.get("kod_repertorium"))
            org = norm(r.get("organ"))
            wpis_kod = mapa_kod.get(kod)
            wpis_org = mapa_org.get(org)
            wiodaca = None
            zrodlo = None
            pewnosc = None
            poboczne = []
            if wpis_kod:
                wiodaca, zrodlo, pewnosc = wpis_kod["galaz"], "kod-repertorium", wpis_kod["pewnosc"]
                if wpis_org and wpis_org["galaz"] != wiodaca:
                    poboczne = [wpis_org["galaz"]]
            elif wpis_org:
                wiodaca, zrodlo, pewnosc = wpis_org["galaz"], "organ", wpis_org["pewnosc"]
            if wiodaca is None:
                stat["bez-przypisania"] += 1
                continue
            stat["przypisane"] += 1
            przypisane_pewnosc[pewnosc] += 1
            w.write(json.dumps({
                "danaco_id": r.get("danaco_id"),
                "galaz_wiodaca": wiodaca,
                "galezie_poboczne": poboczne,
                "pewnosc": pewnosc,
                "zrodlo_przypisania": zrodlo,
                "kod_repertorium": kod or None,
                "organ": org or None,
            }, ensure_ascii=False) + "\n")
    os.replace(PRZYPISANIA + ".part", PRZYPISANIA)
    metryka = {
        "nazwa": "slownik-galezi-v3",
        "wersja": "3.0.0",
        "podstawa": "taksonomia-galezi-v2 (metodyka) + mapy wyliczone z wykazu v4",
        "wykaz": V4,
        "rekordow_w_v4": total,
        "przypisanych_w_v4": total - bez_galezi,
        "bez_galezi_w_v4_przed": bez_galezi,
        "przypisane_teraz": stat["przypisane"],
        "nadal_bez_przypisania": stat["bez-przypisania"],
        "pokrycie_luki": round(stat["przypisane"] / bez_galezi, 4) if bez_galezi else None,
        "przypisane_wg_pewnosci": dict(przypisane_pewnosc),
        "progi": {"uzywalna": PROG_UZYWALNA, "pewna": PROG_PEWNA, "min_probek_klucza": 20},
        "mapa_kod_repertorium": mapa_kod,
        "mapa_organ": mapa_org,
        "kodow_repertorium": len(mapa_kod),
        "organow": len(mapa_org),
        "wynik_przypisan": PRZYPISANIA,
    }
    json.dump(metryka, open(SLOWNIK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in metryka.items()
                      if k not in ("mapa_kod_repertorium", "mapa_organ")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
