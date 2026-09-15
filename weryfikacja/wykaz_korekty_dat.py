#!/usr/bin/env python3
"""Wczytanie korekt dat (WSA/NSA i pozostale organy) do wykazu orzeczen po deduplikacji.

Wynik obok: zrodla/wyciag/orzeczenia-wykaz-v2.jsonl; wykaz biezacy zostaje nietkniety.
Korekta wchodzi tylko wtedy, gdy data w wykazie nadal rowna jest `data_stara` z korekty:
deduplikacja przejela juz daty w 260 tys. ocalalych rekordow, a korekta liczona na starym
stanie nie moze nadpisac daty ustalonej pozniej. Rozjazd jest liczony, nie ukrywany.
- popraw: nowa data, data pewna, zdjecie wady, stara data i sygnatura zachowane w polach *_przed_korekta;
- zachowaj: data bez zmian, wada zamieniona (`wada_nowa`) albo zdjeta;
- nierozstrzygniete: data bez zmian, `data_pewna` = false, powod w `powod_oceny_daty`.
"""
import collections
import json
import os

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/wyciag"
KOREKTY = [os.path.join(WYCIAG, "naprawa", "korekty-dat-WSA-NSA.jsonl"),
           os.path.join(WYCIAG, "naprawa", "korekty-dat-pozostale.jsonl")]


def main():
    korekty = {}
    for plik in KOREKTY:
        for w in open(plik, encoding="utf-8").read().split("\n"):
            if w.strip():
                k = json.loads(w)
                korekty[k["danaco_id"]] = k
    licz = collections.Counter()
    wyjscie = os.path.join(WYCIAG, "orzeczenia-wykaz-v2.jsonl")
    with open(os.path.join(WYCIAG, "orzeczenia-wykaz.jsonl"), encoding="utf-8") as we, open(wyjscie + ".part", "w", encoding="utf-8") as wy:
        for w in we:
            if not w.strip():
                continue
            r = json.loads(w)
            licz["wierszy"] += 1
            k = korekty.get(r.get("danaco_id"))
            if k:
                licz["z-korekta"] += 1
                if r.get("data_wyroku") != k.get("data_stara") and k["decyzja"] == "popraw" and r.get("data_wyroku") == k.get("data_nowa"):
                    # Deduplikacja przejela te sama date z kopii standardyprawa — dwa niezalezne
                    # rozstrzygniecia sa zgodne, zostaje tylko uporzadkowac wade i pewnosc.
                    r["wady"] = [x for x in (r.get("wady") or []) if x != k.get("wada_stara")]
                    r["data_pewna"] = True
                    r["powod_oceny_daty"] = "korekta-zgodna-z-deduplikacja:" + (k.get("powod") or "")
                    licz["data-juz-zgodna-z-korekta"] += 1
                elif r.get("data_wyroku") != k.get("data_stara"):
                    licz["pominieta-data-zmieniona-po-korekcie"] += 1
                else:
                    wady = [x for x in (r.get("wady") or []) if x != k.get("wada_stara")]
                    if k["decyzja"] == "popraw":
                        r["data_przed_korekta"] = r.get("data_wyroku")
                        r["data_wyroku"] = k["data_nowa"]
                        r["data_pewna"] = True
                        if k.get("sygnatura_nowa") and k.get("sygnatura_nowa") != r.get("sygnatura"):
                            r["sygnatura_przed_korekta"] = r.get("sygnatura")
                            r["sygnatura"] = k["sygnatura_nowa"]
                            licz["sygnatura-poprawiona"] += 1
                    elif k["decyzja"] == "nierozstrzygniete":
                        r["data_pewna"] = False
                        wady = r.get("wady") or []
                    if k["decyzja"] != "nierozstrzygniete" and k.get("wada_nowa"):
                        wady.append(k["wada_nowa"])
                    r["wady"] = wady
                    r["powod_oceny_daty"] = "korekta:" + (k.get("powod") or "")
                    licz["zastosowana:" + k["decyzja"]] += 1
            wy.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(wyjscie + ".part", wyjscie)
    licz["korekt-bez-rekordu-w-wykazie"] = len(korekty) - licz["z-korekta"]
    json.dump(dict(licz), open(os.path.join(WYCIAG, "METRYKA-orzeczenia-wykaz-v2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(dict(licz), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
