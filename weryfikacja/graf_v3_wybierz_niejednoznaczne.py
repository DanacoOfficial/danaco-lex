#!/usr/bin/env python3
"""Krok 1 naprawy N16: wyciag krawedzi nadal niejednoznacznych z grafu zlaczonego v2.

Zostawia wylacznie krawedzie o sposob_rozwiazania == "niejednoznaczny" (te rozstrzygniete
data przy sygnaturze maja juz cel). Zapisuje postac skrocona do dalszych krokow oraz zbiory
identyfikatorow potrzebne do pobrania metadanych z wykazu i kontekstow cytowan.
"""
import json
import os
import subprocess

GRAF = "/danaco/projekty/danaco-lex/zrodla/wyciag/graf-cytowan-v2"
ROBOCZY = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/n16"

POLA = ("zrodlo_danaco_id", "zrodlo_kanoniczny_danaco_id", "zrodlo_id_lexdb", "sygnatura_cel",
        "kandydaci", "kandydat_preferowany", "flagi", "charakter", "daty_przy_sygnaturze",
        "wystapien", "waga_szablonu", "waga_wplywu", "zrodlo", "pewnosc")


def main():
    os.makedirs(ROBOCZY, exist_ok=True)
    wyj = open(os.path.join(ROBOCZY, "niejednoznaczne.jsonl"), "w", encoding="utf-8")
    zrodla_lexdb, zrodla_danaco, kandydaci_id = set(), set(), set()
    ogolem = wybranych = 0
    proc = subprocess.Popen(["zstd", "-dc", os.path.join(GRAF, "krawedzie-v2-zlaczone.jsonl.zst")], stdout=subprocess.PIPE)
    for w in proc.stdout:
        ogolem += 1
        if b'"niejednoznaczny"' not in w:
            continue
        e = json.loads(w)
        if e.get("sposob_rozwiazania") != "niejednoznaczny":
            continue
        wybranych += 1
        wyj.write(json.dumps({k: e.get(k) for k in POLA}, ensure_ascii=False) + "\n")
        if e.get("zrodlo_id_lexdb") is not None:
            zrodla_lexdb.add(e["zrodlo_id_lexdb"])
        for pole in ("zrodlo_danaco_id", "zrodlo_kanoniczny_danaco_id"):
            if e.get(pole) is not None:
                zrodla_danaco.add(e[pole])
        for k in e.get("kandydaci") or []:
            kandydaci_id.add(k["danaco_id"])
    proc.wait()
    wyj.close()
    for nazwa, zbior in (("zrodla_lexdb.txt", zrodla_lexdb), ("potrzebne_danaco_id.txt", zrodla_danaco | kandydaci_id)):
        with open(os.path.join(ROBOCZY, nazwa), "w", encoding="utf-8") as f:
            f.write("\n".join(str(x) for x in sorted(zbior)) + "\n")
    print(json.dumps({"krawedzi_wejscia": ogolem, "niejednoznacznych": wybranych,
                      "zrodel_lexdb": len(zrodla_lexdb), "kandydatow_id": len(kandydaci_id),
                      "danaco_id_do_wykazu": len(zrodla_danaco | kandydaci_id)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
