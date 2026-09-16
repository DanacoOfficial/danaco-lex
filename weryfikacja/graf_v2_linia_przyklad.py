#!/usr/bin/env python3
"""Przyklad widoku linii orzeczniczej z grafu v2 dla kilku orzeczen wiodacych.

Dla orzeczenia: kto je cytuje jako precedens (uporzadkowane wedlug wlasnego wplywu zrodla, nie
chronologii), ile razy, oraz orzeczenia najsilniej z nim powiazane — najczesciej wspolcytowane
w tych samych uzasadnieniach. Wynik: graf-cytowan-v2/PRZYKLAD-LINII.md
Uzycie: python graf_v2_linia_przyklad.py 461504 1245651 1090936
"""
import collections
import json
import os
import subprocess
import sys

GRAF = "/danaco/projekty/danaco-lex/zrodla/wyciag/graf-cytowan-v2"


def zst(nazwa):
    proc = subprocess.Popen(["zstd", "-dc", os.path.join(GRAF, nazwa)], stdout=subprocess.PIPE)
    for w in proc.stdout:
        yield json.loads(w)
    proc.wait()


def main():
    cele = {int(x) for x in sys.argv[1:]}
    wplyw = {r["danaco_id"]: r for r in zst("wplyw-v2.jsonl.zst")}
    cytujacy = collections.defaultdict(set)
    cytowane_przez = collections.defaultdict(set)
    for e in zst("krawedzie-v2-zlaczone.jsonl.zst"):
        # Cel pozniejszy od zrodla to wzmianka o sprawie zawislej (np. „uchwala wyznaczona na dzien…”),
        # nie powolanie precedensu — tak samo jak w mierze wplywu.
        flagi = e.get("flagi") or []
        if e.get("charakter") != "precedens" or e.get("cel_danaco_id") is None or "cel-pozniejszy" in flagi or any("petla" in f for f in flagi):
            continue
        zr, cel = e.get("zrodlo_kanoniczny_danaco_id"), e["cel_danaco_id"]
        cytowane_przez[zr].add(cel)
        if cel in cele:
            cytujacy[cel].add(zr)
    with open(os.path.join(GRAF, "PRZYKLAD-LINII.md"), "w", encoding="utf-8") as f:
        f.write("# Przykład widoku linii orzeczniczej — graf cytowań v2\n\n")
        for cel in sorted(cele):
            w = wplyw.get(cel, {})
            f.write(f"## {w.get('organ')} {w.get('sygnatura')} ({w.get('rodzaj')}, {w.get('data')})\n\n")
            f.write(f"- powołań jako precedens: **{w.get('powolan_precedensu')}**, wpływ ważony: {w.get('wplyw')}\n\n")
            wspol = collections.Counter()
            for zr in cytujacy[cel]:
                for inny in cytowane_przez[zr]:
                    if inny != cel:
                        wspol[inny] += 1
            f.write("**Najsilniej powiązane (współcytowane w tych samych uzasadnieniach):**\n\n| Orzeczenie | Wspólnych uzasadnień |\n|---|---:|\n")
            for inny, n in wspol.most_common(10):
                r = wplyw.get(inny, {})
                f.write(f"| {r.get('organ')} {r.get('sygnatura')} ({r.get('rodzaj')}) | {n} |\n")
            f.write("\n**Cytujące o największym własnym wpływie (hierarchia, nie chronologia):**\n\n| Orzeczenie | Własny wpływ |\n|---|---:|\n")
            for zr in sorted(cytujacy[cel], key=lambda z: -(wplyw.get(z, {}).get("wplyw") or 0))[:10]:
                r = wplyw.get(zr, {})
                f.write(f"| {r.get('organ')} {r.get('sygnatura')} ({r.get('rodzaj')}, {r.get('data')}) | {r.get('wplyw') or 0} |\n")
            f.write("\n")
    print(os.path.join(GRAF, "PRZYKLAD-LINII.md"))


if __name__ == "__main__":
    main()
