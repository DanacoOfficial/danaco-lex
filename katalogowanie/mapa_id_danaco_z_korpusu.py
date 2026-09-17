#!/usr/bin/env python3
"""Mapa stare id -> danaco_id dla S3 (powiazania i graf uzywaja starego id).
Wykaz v3/v4 nie niesie starego id; niosa je surowe rekordy korpusu
zrodla/03-orzecznictwo/korpus/*/*.jsonl.zst (pola id + danaco_id) — 409 plikow, 8,5 GB.
Etap 2: pary z mapy dedup (id_usuniety -> danaco_id_ocalaly), zeby powiazania
wskazujace usuniete bliznieta trafialy w ocalalego. Wynik: zrodla/03-orzecznictwo/mapa-id-danaco.tsv"""
import glob, json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
KORPUS = "zrodla/03-orzecznictwo/korpus"; WYJ = "zrodla/03-orzecznictwo/mapa-id-danaco.tsv"
MAPA = "zrodla/wyciag/naprawa/mapa-przepiec-duplikaty-WSA-NSA.jsonl"
def z_pliku(p):
    pary = []
    proc = subprocess.Popen(["zstd", "-dc", p], stdout=subprocess.PIPE)
    for b in proc.stdout:
        if not b.strip(): continue
        try: r = json.loads(b)
        except Exception: continue
        i, d = r.get("id"), r.get("danaco_id")
        if i is not None and d is not None: pary.append((int(i), int(d)))
    proc.wait(); return p, pary
def main():
    pliki = sorted(glob.glob(os.path.join(KORPUS, "**", "*.jsonl.zst"), recursive=True))
    print("plikow:", len(pliki), flush=True)
    mapa = {}; kol = 0
    with ProcessPoolExecutor(max_workers=6) as ex:
        for n, (p, pary) in enumerate(ex.map(z_pliku, pliki), 1):
            for i, d in pary:
                if i in mapa and mapa[i] != d: kol += 1
                mapa[i] = d
            if n % 40 == 0: print(n, "plikow, par:", len(mapa), flush=True)
    z_korpusu = len(mapa); dodane_dedup = 0
    if os.path.exists(MAPA):
        for l in open(MAPA, encoding="utf-8"):
            if not l.strip(): continue
            r = json.loads(l)
            iu, io_, do = r.get("id_usuniety"), r.get("id_ocalaly"), r.get("danaco_id_ocalaly")
            if do is None: continue
            for i in (iu, io_):
                if i is not None and int(i) not in mapa: mapa[int(i)] = int(do); dodane_dedup += 1
    with open(WYJ + ".part", "w") as w:
        w.write("id\tdanaco_id\n")
        for i in sorted(mapa): w.write(f"{i}\t{mapa[i]}\n")
    os.replace(WYJ + ".part", WYJ)
    print(json.dumps({"par_razem": len(mapa), "z_korpusu": z_korpusu, "dodane_z_mapy_dedup": dodane_dedup, "kolizje_roznych_danaco_id": kol, "wyjscie": WYJ}), flush=True)
if __name__ == "__main__": main()
