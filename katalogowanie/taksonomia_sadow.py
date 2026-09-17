#!/usr/bin/env python3
"""Drzewo sadownictwa i slowniki wlasciwosci z bazy instytucji.

Zrodlo: zrodla/instytucje/instytucje.db — 3 293 jednostki, 2 191 wydzialow,
10 074 wpisy wlasciwosci miejscowej, 26 pozycji wlasciwosci rzeczowej.
Baza otwierana wylacznie do odczytu.

Wynik to podstawa podzialu orzecznictwa: kazde orzeczenie trafia do sadu,
sad do okregu i apelacji, wydzial niesie wlasciwosc rzeczowa, a obszar
dzialania — wlasciwosc miejscowa.
"""
import json
import os
import sqlite3
import sys

BAZA = "/danaco/projekty/danaco-lex/zrodla/instytucje/instytucje.db"
CEL = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/pomocnicze/taksonomia"

# Szczeble sadow w kolejnosci od najwyzszego. Prokuratury i komornicy
# stoja obok drzewa sadow, nie w nim.
SZCZEBLE_SADOW = ["najwyzszy", "apelacyjny", "wojewodzki", "okregowy", "rejonowy", "inny"]


def zapisz_jsonl(nazwa, wiersze):
    sciezka = os.path.join(CEL, nazwa)
    with open(sciezka, "w", encoding="utf-8") as f:
        for w in wiersze:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
    print(f"  {nazwa:34s} {len(wiersze):>6} pozycji")
    return len(wiersze)


def zapisz_json(nazwa, dane):
    sciezka = os.path.join(CEL, nazwa)
    with open(sciezka, "w", encoding="utf-8") as f:
        json.dump(dane, f, ensure_ascii=False, indent=2)
    print(f"  {nazwa:34s} zapisany")


def main():
    os.makedirs(CEL, exist_ok=True)
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row

    jednostki = {r["id"]: dict(r) for r in c.execute("SELECT * FROM jednostki")}
    wydzialy = [dict(r) for r in c.execute("SELECT * FROM wydzialy")]
    wlasciwosc = [dict(r) for r in c.execute("SELECT * FROM wlasciwosc_miejscowa")]
    rzeczowa = [dict(r) for r in c.execute("SELECT * FROM slownik_wlasciwosci_rzeczowej")]

    print("slowniki:")
    zapisz_json("wlasciwosc-rzeczowa.json", rzeczowa)

    sady = {i: j for i, j in jednostki.items() if j["rodzaj"] == "sad"}
    zapisz_jsonl("sady.jsonl", list(sady.values()))
    zapisz_jsonl("prokuratury.jsonl",
                 [j for j in jednostki.values() if j["rodzaj"] == "prokuratura"])
    zapisz_jsonl("kancelarie-komornicze.jsonl",
                 [j for j in jednostki.values() if j["rodzaj"] == "kancelaria_komornicza"])
    zapisz_jsonl("wydzialy.jsonl", wydzialy)
    zapisz_jsonl("wlasciwosc-miejscowa.jsonl", wlasciwosc)

    # Wydzialy i obszary przypiete do jednostki.
    wg_jednostki = {}
    for w in wydzialy:
        wg_jednostki.setdefault(w["jednostka_id"], []).append(w)
    obszary = {}
    for o in wlasciwosc:
        obszary.setdefault(o["jednostka_id"], []).append(o)

    def wezel(j):
        wyd = wg_jednostki.get(j["id"], [])
        obs = obszary.get(j["id"], [])
        return {
            "id": j["id"],
            "nazwa": j["nazwa"],
            "szczebel": j["szczebel"],
            "miejscowosc": j["miejscowosc"],
            "wydzialy": [
                {"numer": w["numer"], "nazwa": w["nazwa"],
                 "wlasciwosc_rzeczowa": w["rodzaj_spraw"]}
                for w in sorted(wyd, key=lambda x: x["numer_arabski"] or 999)
            ],
            "wlasciwosc_miejscowa_pozycji": len(obs),
            "podlegle": [],
        }

    wezly = {i: wezel(j) for i, j in sady.items()}
    korzenie = []
    for i, j in sady.items():
        rodzic = j["jednostka_nadrzedna_id"]
        if rodzic in wezly:
            wezly[rodzic]["podlegle"].append(wezly[i])
        else:
            korzenie.append(wezly[i])

    korzenie.sort(key=lambda w: (SZCZEBLE_SADOW.index(w["szczebel"])
                                 if w["szczebel"] in SZCZEBLE_SADOW else 99, w["nazwa"]))
    zapisz_json("drzewo-sadow.json", korzenie)

    # Zestawienie kontrolne.
    wg_szczebla = {}
    for j in sady.values():
        wg_szczebla[j["szczebel"]] = wg_szczebla.get(j["szczebel"], 0) + 1
    wg_rzeczowej = {}
    for w in wydzialy:
        k = w["rodzaj_spraw"] or "nieprzypisany"
        wg_rzeczowej[k] = wg_rzeczowej.get(k, 0) + 1
    metryka = {
        "sady_wg_szczebla": wg_szczebla,
        "sady_w_korzeniu_drzewa": len(korzenie),
        "wydzialy_wg_wlasciwosci_rzeczowej": wg_rzeczowej,
        "wlasciwosc_miejscowa_pozycji": len(wlasciwosc),
        "slownik_wlasciwosci_rzeczowej_pozycji": len(rzeczowa),
    }
    zapisz_json("METRYKA.json", metryka)
    print("\nsady wg szczebla:", json.dumps(wg_szczebla, ensure_ascii=False))
    print("korzenie drzewa:", len(korzenie))


if __name__ == "__main__":
    main()
