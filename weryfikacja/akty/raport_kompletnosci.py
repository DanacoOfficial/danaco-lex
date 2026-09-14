"""Rachunek kompletności osi czasu — odpowiedź na pytanie, dla ilu aktów oś jest pełna,
dla ilu ucięta i dlaczego. Liczymy osobno akty repozytorium (43 004 pozycje, ze skrótem)
i cały rejestr, bo Operator pyta o repozytorium, a rejestr jest tłem porównawczym.
"""

import json
import os
from collections import Counter

KATALOG = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
PLIK_WERSJE = os.path.join(KATALOG, "akty-wersje.jsonl")
PLIK_PRZEPISY = os.path.join(KATALOG, "przepisy-daty.jsonl")
PLIK_RAPORT = os.path.join(KATALOG, "METRYKA-kompletnosc-osi.json")


def main():
    lancuchy = {}
    with open(PLIK_WERSJE, "rb") as f:
        for b in f:
            if not b.strip():
                continue
            o = json.loads(b)
            w = lancuchy.setdefault(o["eli_lancucha"], {
                "skrot": o.get("skrot"), "typ": o.get("typ"), "status": o.get("status_rejestru"),
                "wersji": 0, "od": None, "do": None, "pewnosc_pierwszej": None,
                "powod_konca": None, "kopii_tj": o.get("kopii_tj")})
            w["wersji"] += 1
            if o["wersja_nr"] == 1:
                w["od"] = o["obowiazuje_od"]
                w["pewnosc_pierwszej"] = o["pewnosc"]
            if o.get("powod_konca"):
                w["powod_konca"] = o["powod_konca"]
                w["do"] = o["obowiazuje_do"]

    kategorie = Counter()
    kategorie_repo = Counter()
    powody = Counter()
    rozklad_wersji = Counter()
    for eli, w in lancuchy.items():
        if w["od"] is None:
            k = "brak osi"
            powody["brak jakiejkolwiek daty w rejestrze ELI"] += 1
        elif w["pewnosc_pierwszej"] != "wysoka":
            k = "os czesciowa"
            powody["poczatek wyprowadzony z daty ogloszenia, bo rejestr nie podaje wejscia w zycie"] += 1
        elif w["do"] is None and w["powod_konca"] and w["powod_konca"].startswith("status"):
            k = "os czesciowa"
            powody["akt wygaszony, rejestr bez daty zakonczenia"] += 1
        else:
            k = "os kompletna"
        kategorie[k] += 1
        if w["skrot"]:
            kategorie_repo[k] += 1
        rozklad_wersji[min(w["wersji"], 50)] += 1

    przepisy_akty = set()
    przepisy_pewnosc = Counter()
    przepisy_zrodlo = Counter()
    if os.path.exists(PLIK_PRZEPISY):
        with open(PLIK_PRZEPISY, "rb") as f:
            for b in f:
                if not b.strip():
                    continue
                o = json.loads(b)
                if o.get("eli_aktu"):
                    przepisy_akty.add(o["eli_aktu"])
                przepisy_pewnosc[o.get("pewnosc")] += 1
                przepisy_zrodlo[o.get("zrodlo")] += 1

    raport = {
        "lancuchow": len(lancuchy),
        "lancuchow_w_repozytorium": sum(1 for w in lancuchy.values() if w["skrot"]),
        "kategorie_rejestr": dict(kategorie),
        "kategorie_repozytorium": dict(kategorie_repo),
        "powody_niepelnej_osi": dict(powody),
        "lancuchow_o_jednej_wersji": rozklad_wersji[1],
        "lancuchow_o_2_10_wersjach": sum(v for k, v in rozklad_wersji.items() if 2 <= k <= 10),
        "lancuchow_o_11_50_wersjach": sum(v for k, v in rozklad_wersji.items() if 11 <= k <= 49),
        "lancuchow_o_50_i_wiecej_wersjach": rozklad_wersji[50],
        "aktow_z_datami_na_poziomie_przepisu": len(przepisy_akty),
        "przepisy_wg_pewnosci": dict(przepisy_pewnosc),
        "przepisy_wg_zrodla": dict(przepisy_zrodlo),
    }
    with open(PLIK_RAPORT, "w", encoding="utf-8") as f:
        json.dump(raport, f, ensure_ascii=False, indent=1)
    print(json.dumps(raport, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
