#!/usr/bin/env python3
"""Drzewo nawigacji po orzecznictwie — indeks, nie kopia tresci.

Rozbicie 3,18 mln orzeczen na fizyczne katalogi galaz/organ/sad/rocznik daloby
miliony drobnych plikow i powtorzyloby 9,5 GB tresci drugi raz. Zamiast tego
powstaje indeks: kazdy wezel drzewa wskazuje, ile niesie orzeczen i w ktorym
pliku wyciagu one leza.

Wynik:
  repozytorium/drzewo-orzeczen.json        drzewo z licznikami
  repozytorium/wezly/<galaz>/<organ>.jsonl wykaz orzeczen wezla z lokalizacja
"""
import collections
import json
import os
import re
import subprocess
import sys

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/wyciag"
CEL = "/danaco/projekty/danaco-lex/zrodla/90-poza-baza/repozytorium"


def bezpieczna(n):
    return re.sub(r"[^\w\-.]", "_", str(n))[:100] or "brak"


def main():
    os.makedirs(CEL, exist_ok=True)

    # Galaz po identyfikatorze orzeczenia.
    galaz = {}
    organ = {}
    p = os.path.join(WYCIAG, "galezie-orzeczen.jsonl.zst")
    n = 0
    for l in subprocess.run(["zstd", "-d", "-c", p], capture_output=True,
                            text=True).stdout.split("\n"):
        if not l.strip():
            continue
        d = json.loads(l)
        galaz[d["id"]] = d.get("galaz") or "_nieprzypisane"
        organ[d["id"]] = d.get("organ") or "nieoznaczony"
        n += 1
        if n % 1_000_000 == 0:
            print(f"  galezie {n:,}".replace(",", " ")); sys.stdout.flush()
    print(f"galezi wczytanych: {n:,}".replace(",", " "))

    # Sad konkretny po identyfikatorze.
    sad = {}
    kat = os.path.join(WYCIAG, "powiazania")
    for pl in sorted(x for x in os.listdir(kat) if x.startswith("orzeczenia_sad_norm")):
        for l in subprocess.run(["zstd", "-d", "-c", os.path.join(kat, pl)],
                                capture_output=True, text=True).stdout.split("\n"):
            if l.strip():
                d = json.loads(l)
                sad[d.get("orz_id")] = d.get("sad_norm")
    print(f"nazw sadow wczytanych: {len(sad):,}".replace(",", " "))

    # Przejscie po plikach wyciagu: kazdy niesie organ i rocznik w sciezce.
    drzewo = collections.defaultdict(lambda: collections.defaultdict(
        lambda: collections.defaultdict(collections.Counter)))
    wezly = collections.defaultdict(list)
    kat_o = os.path.join(WYCIAG, "orzeczenia")
    m = 0
    for typ in sorted(os.listdir(kat_o)):
        kat_typ = os.path.join(kat_o, typ)
        if not os.path.isdir(kat_typ):
            continue
        for pl in sorted(os.listdir(kat_typ)):
            rok = pl.replace(".jsonl.zst", "")
            sciezka = os.path.join(kat_typ, pl)
            for l in subprocess.run(["zstd", "-d", "-c", sciezka], capture_output=True,
                                    text=True).stdout.split("\n"):
                if not l.strip():
                    continue
                d = json.loads(l)
                oid = d.get("id")
                g = galaz.get(oid, "_nieprzypisane")
                s = sad.get(oid) or d.get("sad") or "nieoznaczony"
                drzewo[g][typ][s][rok] += 1
                wezly[f"{g}/{typ}"].append(
                    {"id": oid, "danaco_id": d.get("danaco_id"),
                     "sygnatura": d.get("sygnatura"), "sad": s, "rok": rok,
                     "plik": os.path.relpath(sciezka, WYCIAG)})
                m += 1
        print(f"  {typ:16s} narastajaco {m:,}".replace(",", " ")); sys.stdout.flush()

    for klucz, pozycje in wezly.items():
        g, typ = klucz.split("/", 1)
        kat_w = os.path.join(CEL, "wezly", bezpieczna(g))
        os.makedirs(kat_w, exist_ok=True)
        with open(os.path.join(kat_w, f"{bezpieczna(typ)}.jsonl"), "w", encoding="utf-8") as f:
            for poz in pozycje:
                f.write(json.dumps(poz, ensure_ascii=False) + "\n")

    def zwin(d):
        if isinstance(d, collections.Counter):
            return {"roczniki": dict(sorted(d.items())), "razem": sum(d.values())}
        return {k: zwin(v) for k, v in sorted(d.items())}

    plaskie = {g: {t: {s: sum(r.values()) for s, r in sady.items()}
                   for t, sady in organy.items()} for g, organy in drzewo.items()}
    with open(os.path.join(CEL, "drzewo-orzeczen.json"), "w", encoding="utf-8") as f:
        json.dump(zwin(drzewo), f, ensure_ascii=False, indent=1)
    with open(os.path.join(CEL, "drzewo-skrocone.json"), "w", encoding="utf-8") as f:
        json.dump({g: {t: sum(s.values()) for t, s in o.items()} for g, o in plaskie.items()},
                  f, ensure_ascii=False, indent=2)

    print(f"\norzeczen w drzewie: {m:,}".replace(",", " "))
    print("galezi:", len(drzewo))
    for g, organy in sorted(drzewo.items(), key=lambda x: -sum(
            sum(r.values()) for s in x[1].values() for r in s.values())):
        razem = sum(sum(r.values()) for s in organy.values() for r in s.values())
        sadow = sum(len(s) for s in organy.values())
        print(f"  {g:30s} {razem:>9,}  organow {len(organy):>2}  sadow {sadow:>4}"
              .replace(",", " "))


if __name__ == "__main__":
    main()
