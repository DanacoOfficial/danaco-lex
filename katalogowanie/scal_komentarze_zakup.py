#!/usr/bin/env python3
"""Scala wyniki segmentuj_komentarze.py, nadaje id, znakuje duplikaty starej bazy, pisze zst + METRYKĘ.

Użycie: scal_komentarze_zakup.py KATALOG_WYNIKOW
Duplikat starej bazy: ten sam kodeks + numer_artykulu + wspólne nazwisko (autor/redaktor) —
oznaczany `duplikat_starej_bazy: true` z `duplikat_starej_bazy_id`, nie usuwany.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict

PROJEKT = "/danaco/projekty/danaco-lex"
STARA = f"{PROJEKT}/zrodla/wyciag/pismiennictwo/komentarze.0001.jsonl.zst"
WYJ = f"{PROJEKT}/zrodla/wyciag/pismiennictwo/komentarze-zakup-2026.jsonl.zst"
METRYKA = f"{PROJEKT}/zrodla/wyciag/pismiennictwo/METRYKA-komentarze-zakup-2026.json"
ID_START = 20001


def nazwiska(*teksty):
    out = set()
    for t in teksty:
        if not t:
            continue
        for m in re.finditer(r"\b([A-ZŁŚŻŹĆŃÓĘĄ][a-ząćęłńóśźż]{2,}(?:-[A-ZŁŚŻŹĆŃÓĘĄ][a-ząćęłńóśźż]{2,})?)\b", t):
            out.add(m.group(1))
    return out - {"Kodeks", "Komentarz", "Tom", "Art", "Część", "Ustawa", "Prawo", "Postępowanie", "Wydawnictwo"}


def main():
    katalog = sys.argv[1]
    stare = defaultdict(list)
    n_stare = 0
    for linia in subprocess.run(["zstd", "-dc", STARA], capture_output=True, text=True, check=True).stdout.splitlines():
        r = json.loads(linia)
        n_stare += 1
        if r.get("numer_artykulu"):
            stare[(r["kodeks"], r["numer_artykulu"])].append((r["id"], nazwiska(r.get("autor"), r.get("publikacja"), r.get("sciezka"))))
    jednostki = []
    for p in sorted(glob.glob(os.path.join(katalog, "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            for linia in f:
                jednostki.append(json.loads(linia))
    dup = 0
    for i, j in enumerate(jednostki):
        j["id"] = ID_START + i
        j["sciezka"] = f"komentarze-zakup-2026/{j['kodeks']}/{os.path.basename(j['plik_zrodlowy']).rsplit('.', 1)[0]}/art_{j['numer_artykulu'] or 'preambula'}.json"
        if j["numer_artykulu"]:
            moje = nazwiska(j.get("autor"), j.get("publikacja"))
            for sid, ich in stare.get((j["kodeks"], j["numer_artykulu"]), []):
                if moje & ich:
                    j["duplikat_starej_bazy"] = True
                    j["duplikat_starej_bazy_id"] = sid
                    dup += 1
                    break
    with subprocess.Popen(["zstd", "-19", "-T4", "-q", "-f", "-o", WYJ], stdin=subprocess.PIPE, text=True) as z:
        for j in jednostki:
            z.stdin.write(json.dumps(j, ensure_ascii=False) + "\n")
        z.stdin.close()
        z.wait()
    per_pub = {}
    for m in sorted(glob.glob(os.path.join(katalog, "*.meta.json"))):
        with open(m, encoding="utf-8") as f:
            d = json.load(f)
        d.pop("artykuly", None)
        per_pub[d["slug"]] = d
    per_akt = defaultdict(lambda: {"jednostek": 0, "artykuly": set(), "publikacje": set()})
    wady = Counter()
    for j in jednostki:
        a = per_akt[j["kodeks"]]
        a["jednostek"] += 1
        a["publikacje"].add(j["plik_zrodlowy"])
        if j["numer_artykulu"]:
            a["artykuly"].add(j["numer_artykulu"])
        wady.update(j["wady"])
    metryka = {
        "wygenerowano": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "plik": os.path.relpath(WYJ, PROJEKT),
        "schemat": "komentarze.0001 + zrodlo, plik_zrodlowy, jednostka_typ, pozycja_w_ksiedze, tezy, wady, duplikat_starej_bazy",
        "jednostek": len(jednostki),
        "publikacji": len(per_pub),
        "artykulow_pokrytych": sum(len(a["artykuly"]) for a in per_akt.values()),
        "duplikatow_starej_bazy": dup,
        "starych_rekordow_porownanych": n_stare,
        "per_akt": {k: {"jednostek": v["jednostek"], "artykulow": len(v["artykuly"]), "publikacji": len(v["publikacje"])} for k, v in sorted(per_akt.items())},
        "per_publikacja": per_pub,
        "wady": dict(wady.most_common()),
    }
    with open(METRYKA, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print(f"SCALONO: {len(jednostki)} jednostek z {len(per_pub)} publikacji, {metryka['artykulow_pokrytych']} artykułów, {dup} duplikatów starej bazy -> {WYJ}")


if __name__ == "__main__":
    main()
