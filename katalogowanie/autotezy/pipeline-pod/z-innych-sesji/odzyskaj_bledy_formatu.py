#!/usr/bin/env python3
"""Odzyskanie tez z odpowiedzi oznaczonych `blad-formatu` (ucieta albo zepsuta obwoluta JSON).

Nie zmienia plikow wynikow z podow — zapisuje obok `wyniki-odzyskane/<plik>` z tymi samymi
wierszami, w ktorych bledy formatu zamieniono na teze odzyskana z flagami `json-odzyskany`
i ewentualnie `teza-ucieta`. Wiersz bez mozliwej do odzyskania tezy zostaje bez zmian.
Uzycie: python odzyskaj_bledy_formatu.py wyniki wyniki-odzyskane
"""
import glob, importlib.util, json, os, sys

TU = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location("g", os.path.join(TU, "generuj_autotezy.py"))
g = importlib.util.module_from_spec(sp)
sp.loader.exec_module(g)


def main():
    we, wy = sys.argv[1], sys.argv[2]
    os.makedirs(wy, exist_ok=True)
    licz = {"plikow": 0, "bledow": 0, "odzyskanych": 0, "ucietych": 0}
    for p in sorted(glob.glob(os.path.join(we, "tezy-*.jsonl"))):
        if "-test" in p:
            continue
        licz["plikow"] += 1
        wiersze = []
        for l in open(p, encoding="utf-8").read().split("\n"):
            if not l:
                continue
            r = json.loads(l)
            if r.get("status") == "blad-formatu":
                licz["bledow"] += 1
                d = g.wytnij_json(r.get("surowa_odpowiedz") or "")
                if d and d.get("teza"):
                    flagi = ["json-odzyskany"] + (["teza-ucieta"] if d.get("_teza_ucieta") else [])
                    dl = len(d["teza"])
                    if not (g.LIMIT_MIN <= dl <= g.LIMIT_MAX):
                        flagi.append("poza-limitem")
                    r.update(status="gotowa", jednostka_redakcyjna=d.get("jednostka_redakcyjna"), akt_prawny=d.get("akt_prawny"),
                             teza=d["teza"], liczba_znakow_tezy=dl, flagi=flagi)
                    licz["odzyskanych"] += 1
                    licz["ucietych"] += bool(d.get("_teza_ucieta"))
            wiersze.append(r)
        cel = os.path.join(wy, os.path.basename(p))
        with open(cel + ".part", "w", encoding="utf-8") as f:
            for r in wiersze:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(cel + ".part", cel)
    print(json.dumps(licz, ensure_ascii=False))


if __name__ == "__main__":
    main()
