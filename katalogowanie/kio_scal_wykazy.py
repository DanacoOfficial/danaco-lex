#!/usr/bin/env python3
"""Scalenie wykazow KIO z pierwszego biegu i szesciu biegow okresowych w jeden wykaz.

Kazdy bieg pisal wlasny plik metryki, zeby szesc procesow nie dopisywalo do jednego pliku.
Tozsamosc dokumentu to identyfikator UZP; przy powtorzeniu wygrywa rekord z pelniejsza
metryka (wiecej niepustych pol), a powtorzenie jest liczone, nie gubione po cichu.
Plik PDF musi istniec — rekord bez pliku trafia do wykazu brakow z powodem.

Uzycie: python kio_scal_wykazy.py /danaco/projekty/danaco-lex/zrodla/orzeczenia/kio-uzp
"""
import glob
import json
import os
import sys


def data_iso(tekst):
    """UZP podaje date jako DD-MM-RRRR; sortowanie wymaga RRRR-MM-DD."""
    czesci = str(tekst or "").split("-")
    return "-".join(reversed(czesci)) if len(czesci) == 3 and len(czesci[2]) == 4 else str(tekst or "")


def pelnosc(r):
    return sum(1 for v in r.values() if v not in (None, "", [], {}))


def main():
    katalog = sys.argv[1]
    zrodla = sorted(glob.glob(os.path.join(katalog, "wykaz.jsonl")) + glob.glob(os.path.join(katalog, "wykaz-K*.jsonl")))
    rekordy, powtorzenia, wierszy = {}, 0, 0
    for plik in zrodla:
        for w in open(plik, encoding="utf-8").read().split("\n"):
            if not w.strip():
                continue
            r = json.loads(w)
            wierszy += 1
            klucz = r.get("id")
            r["_zrodlo_wykazu"] = os.path.basename(plik)
            if klucz in rekordy:
                powtorzenia += 1
                if pelnosc(r) <= pelnosc(rekordy[klucz]):
                    continue
            rekordy[klucz] = r
    braki = []
    with open(os.path.join(katalog, "wykaz-scalony.jsonl.part"), "w", encoding="utf-8") as f:
        for klucz, r in sorted(rekordy.items(), key=lambda x: (data_iso(x[1].get("data")), str(x[0])), reverse=True):
            sciezka = r.get("plik") or ""
            if sciezka and not os.path.isabs(sciezka):
                sciezka = os.path.join(katalog, sciezka)
            if not sciezka or not os.path.exists(sciezka):
                braki.append({"id": klucz, "sygnatura": r.get("sygnatura"), "powod": "brak-pliku-pdf"})
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(os.path.join(katalog, "wykaz-scalony.jsonl.part"), os.path.join(katalog, "wykaz-scalony.jsonl"))
    with open(os.path.join(katalog, "wykaz-scalony-braki.jsonl"), "w", encoding="utf-8") as f:
        for b in braki:
            f.write(json.dumps(b, ensure_ascii=False) + "\n")
    print(json.dumps({"plikow_wykazu": len(zrodla), "wierszy": wierszy, "unikalnych": len(rekordy),
                      "powtorzen": powtorzenia, "bez_pliku_pdf": len(braki)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
