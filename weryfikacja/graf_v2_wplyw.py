#!/usr/bin/env python3
"""Miara wplywu orzeczen z grafu zlaczonego: liczy tylko powolania precedensu.

Historia sprawy nie swiadczy o wplywie orzeczenia na inne rozstrzygniecia, a cytowania
szablonowe maja juz obnizona wage — dlatego wplyw to suma `waga_wplywu` po unikalnych parach
(zrodlo kanoniczne, cel). Wynik: graf-cytowan-v2/wplyw-v2.jsonl.zst i lista czolowki w metryce.
"""
import collections
import json
import os
import subprocess

GRAF = "/danaco/projekty/danaco-lex/zrodla/wyciag/graf-cytowan-v2"


def main():
    pary = {}
    proc = subprocess.Popen(["zstd", "-dc", os.path.join(GRAF, "krawedzie-v2-zlaczone.jsonl.zst")], stdout=subprocess.PIPE)
    for w in proc.stdout:
        e = json.loads(w)
        cel = e.get("cel_danaco_id")
        if cel is None or "petla" in " ".join(e.get("flagi") or []) or "cel-pozniejszy" in (e.get("flagi") or []):
            continue
        klucz = (e.get("zrodlo_kanoniczny_danaco_id"), cel)
        pary[klucz] = max(pary.get(klucz, 0.0), e.get("waga_wplywu") or 0.0)
    proc.wait()
    wplyw, precedensow, zrodel = collections.Counter(), collections.Counter(), collections.Counter()
    for (zr, cel), waga in pary.items():
        zrodel[cel] += 1
        if waga > 0:
            wplyw[cel] += waga
            precedensow[cel] += 1
    wezly = {}
    for w in subprocess.run(["zstd", "-dc", os.path.join(GRAF, "wezly-v2.jsonl.zst")], capture_output=True, check=True).stdout.decode("utf-8").split("\n"):
        if w:
            r = json.loads(w)
            wezly[r["danaco_id"]] = (r.get("sygnatura"), r.get("organ"), r.get("rodzaj"), r.get("data"))
    zapis = subprocess.Popen(["zstd", "-q", "-f", "-o", os.path.join(GRAF, "wplyw-v2.jsonl.zst")], stdin=subprocess.PIPE)
    for cel, zr in zrodel.items():
        syg, organ, rodzaj, data = wezly.get(cel, (None, None, None, None))
        zapis.stdin.write((json.dumps({"danaco_id": cel, "sygnatura": syg, "organ": organ, "rodzaj": rodzaj, "data": data,
                                       "zrodel_cytujacych": zr, "powolan_precedensu": precedensow[cel],
                                       "wplyw": round(wplyw[cel], 3)}, ensure_ascii=False) + "\n").encode("utf-8"))
    zapis.stdin.close()
    zapis.wait()
    czolowka = [{"danaco_id": c, "sygnatura": wezly.get(c, ("?",))[0], "organ": wezly.get(c, (None, "?"))[1],
                 "rodzaj": wezly.get(c, (None, None, "?"))[2], "wplyw": round(v, 1), "powolan_precedensu": precedensow[c]}
                for c, v in wplyw.most_common(50)]
    json.dump({"par_zrodlo_cel": len(pary), "celow": len(zrodel), "celow_z_precedensem": len(precedensow), "czolowka_50": czolowka},
              open(os.path.join(GRAF, "METRYKA-wplyw-v2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c in czolowka[:20]:
        print(c)


if __name__ == "__main__":
    main()
