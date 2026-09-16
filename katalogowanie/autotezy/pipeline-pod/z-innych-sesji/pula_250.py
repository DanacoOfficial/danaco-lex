#!/usr/bin/env python3
"""Paczki po 250 orzeczen (porcje po 50) z puli: najpierw poprawki, potem niezrobione z paczki A.

Poprawki = orzeczenia z teza dosłownie powtorzona w innym orzeczeniu (kopia wzorca, szablon),
z pominieciem postanowien SN o przyjeciu skargi kasacyjnej — te tezy uznane za poprawne —
oraz bledy formatu bez odzyskanej tezy. Niezrobione = rekordy paczek 1-311 bez zadnego wyniku.
Wydane rekordy zapisywane w dzienniki/pula-wydane.txt, zeby kolejne wywolanie ich nie powtorzylo.
Uzycie: python pula_250.py <ile paczek> -> wypisuje numery utworzonych paczek (od 5001).
"""
import collections, glob, json, os, re, subprocess, sys

TU = os.path.dirname(os.path.abspath(__file__))
P = "/danaco/projekty/danaco-lex/zrodla/wyciag/autotezy-paczki"
WYDANE = os.path.join(TU, "dzienniki", "pula-wydane.txt")
NR_PLIK = os.path.join(TU, "dzienniki", "pula-nastepny-nr.txt")
SZABLON_SKARGI = re.compile(r"^(Sąd Najwyższy przyjmuje skargę kasacyjną|Skarga kasacyjna (nie )?(kwalifikuje|jest oczywiście|nie jest kolejnym|jest nadzwyczajnym))")


def zst(p):
    return [json.loads(x) for x in subprocess.run(["zstd", "-dc", p], capture_output=True, check=True).stdout.decode("utf-8").split("\n") if x]


def main():
    ile = int(sys.argv[1])
    wydane = set(int(x) for x in open(WYDANE).read().split()) if os.path.exists(WYDANE) else set()
    tezy = collections.defaultdict(set)
    zrobione, bledy, najnowsze = set(), set(), {}
    for f in sorted(glob.glob(os.path.join(TU, "wyniki-odzyskane", "tezy-*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            r = json.loads(l)
            d = r["danaco_id"]
            najnowsze[d] = r  # pliki 5xxx i 9xxx sortuja sie po paczkach 0xxx — nowsza teza wygrywa
    for d, r in najnowsze.items():
        zrobione.add(d)
        t = (r.get("teza") or "").strip()
        if r.get("status") != "gotowa" or not t:
            bledy.add(d)
        elif not SZABLON_SKARGI.match(t):
            tezy[t].add(d)
    poprawki = {d for s in tezy.values() if len(s) > 1 for d in s} | bledy
    kolejne, pula_popr = [], []
    for nr in range(1, 312):
        for r in zst(f"{P}/paczka-{nr:04d}.jsonl.zst"):
            d = r["danaco_id"]
            if d in wydane:
                continue
            if d in poprawki:
                pula_popr.append(r)
            elif d not in zrobione:
                kolejne.append(r)
        if len(pula_popr) + len(kolejne) > ile * 250 + len(poprawki):
            break
    pula = pula_popr + kolejne
    nr = int(open(NR_PLIK).read()) if os.path.exists(NR_PLIK) else 5001
    utworzone = []
    for k in range(ile):
        czesc = pula[k * 250:(k + 1) * 250]
        if not czesc:
            break
        cel = f"{P}/paczka-{nr:04d}.jsonl"
        with open(cel, "w", encoding="utf-8") as f:
            for i, r in enumerate(czesc):
                r["paczka_zrodlowa"] = r.get("paczka_zrodlowa") or r["paczka"]
                r.update(paczka=nr, pozycja=i + 1, porcja=i // 50 + 1)
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        subprocess.run(["zstd", "-q", "-f", "--rm", cel], check=True)
        wydane |= {r["danaco_id"] for r in czesc}
        utworzone.append(f"{nr:04d}")
        nr += 1
    open(NR_PLIK, "w").write(str(nr))
    open(WYDANE, "w").write("\n".join(map(str, sorted(wydane))))
    print(json.dumps({"paczki": utworzone, "poprawek_w_puli": len(pula_popr), "niezrobionych_w_puli": len(kolejne)}))


if __name__ == "__main__":
    main()
