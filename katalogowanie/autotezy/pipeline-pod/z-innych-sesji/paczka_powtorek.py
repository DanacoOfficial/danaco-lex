#!/usr/bin/env python3
"""Paczka do ponownego tezowania: orzeczenia, ktorych teza powtarza sie w innym orzeczeniu.

Powtorka = identyczny tekst tezy w co najmniej dwoch roznych orzeczeniach (skopiowany wzorzec
z dawnego promptu i kazda inna teza-szablon). Rekordy brane z paczek zrodlowych, numeracja
paczki od 9001, porcje po 100. Uzycie: python paczka_powtorek.py <katalog wynikow> <nr paczki>
"""
import collections, glob, json, os, subprocess, sys

PACZKI = "/danaco/projekty/danaco-lex/zrodla/wyciag/autotezy-paczki"


def main():
    katalog, nr = sys.argv[1], int(sys.argv[2])
    tezy = collections.defaultdict(set)
    paczka_zrodla = {}
    for p in glob.glob(os.path.join(katalog, "tezy-*.jsonl")):
        if "-test" in p or os.path.basename(p).startswith("tezy-9"):
            continue
        for l in open(p, encoding="utf-8"):
            r = json.loads(l)
            if r.get("status") == "gotowa" and r.get("teza"):
                tezy[r["teza"].strip()].add(r["danaco_id"])
                paczka_zrodla[r["danaco_id"]] = r["paczka"]
    powtorki = {d for t, ids in tezy.items() if len(ids) > 1 for d in ids}
    rekordy = []
    for pk in sorted({paczka_zrodla[d] for d in powtorki}):
        out = subprocess.run(["zstd", "-dc", f"{PACZKI}/paczka-{pk:04d}.jsonl.zst"], capture_output=True, check=True).stdout.decode("utf-8")
        rekordy += [r for r in (json.loads(x) for x in out.split("\n") if x) if r["danaco_id"] in powtorki]
    cel = f"{PACZKI}/paczka-{nr:04d}.jsonl"
    with open(cel, "w", encoding="utf-8") as f:
        for i, r in enumerate(rekordy):
            r.update(paczka=nr, pozycja=i + 1, porcja=i // 100 + 1, paczka_zrodlowa=r["paczka"] if r.get("paczka") != nr else None)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    subprocess.run(["zstd", "-q", "-f", "--rm", cel], check=True)
    grupy = sorted(((len(ids), t[:80]) for t, ids in tezy.items() if len(ids) > 1), reverse=True)
    print(json.dumps({"paczka": nr, "orzeczen": len(rekordy), "roznych_powtarzanych_tez": len(grupy), "najczestsze": grupy[:5]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
