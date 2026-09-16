#!/usr/bin/env python3
"""Probka tez do oceny przez prawnika: teza obok metryki i poczatku rozwazan orzeczenia.

Uzycie: python probka_do_oceny.py <katalog wynikow> <paczka.jsonl.zst> <liczba> <plik.md>
Losowanie z ziarnem stalym, zeby ta sama probka dala sie odtworzyc przy porownaniu modeli.
"""
import json
import random
import subprocess
import sys
import glob
import os


def main():
    katalog, paczka, n, cel = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    tresci = {}
    for w in subprocess.run(["zstd", "-dc", paczka], capture_output=True, check=True).stdout.decode("utf-8").split("\n"):
        if w:
            r = json.loads(w)
            tresci[r["danaco_id"]] = r
    tezy = []
    for p in sorted(glob.glob(os.path.join(katalog, "tezy-*.jsonl"))):
        if "-test" in p:
            continue
        tezy += [json.loads(w) for w in open(p, encoding="utf-8").read().split("\n") if w]
    tezy = [t for t in tezy if t["danaco_id"] in tresci]
    random.Random(20260914).shuffle(tezy)
    with open(cel, "w", encoding="utf-8") as f:
        f.write(f"# Próbka autotez do oceny — {len(tezy[:n])} z {len(tezy)}\n\n")
        f.write("Ocena: 0 — błędna, 1 — częściowo, 2 — poprawna, 3 — wzorcowa. Uwagi: halucynacja, zła podstawa, realia sprawy.\n\n")
        for i, t in enumerate(tezy[:n], 1):
            r = tresci[t["danaco_id"]]
            f.write(f"## {i}. {t['organ']} {t['sygnatura']} ({t['data_wyroku']}) — danaco_id {t['danaco_id']}\n\n")
            f.write(f"- status: `{t['status']}`, próby: {t['proby']}, flagi: {', '.join(t.get('flagi') or []) or '—'}\n")
            if t["status"] == "gotowa":
                f.write(f"- podstawa: **{t.get('jednostka_redakcyjna')}** — {t.get('akt_prawny')}\n")
                f.write(f"- długość: {t.get('liczba_znakow_tezy')} znaków\n\n> {t.get('teza')}\n\n")
            else:
                f.write(f"- powód: {t.get('powod')}\n\n")
            f.write("<details><summary>Początek treści orzeczenia (2 000 znaków)</summary>\n\n```\n")
            f.write(r["tekst"][:2000].replace("```", "'''") + "\n```\n</details>\n\nOcena: ___  Uwagi: ___\n\n")
    print(cel)


if __name__ == "__main__":
    main()
