#!/usr/bin/env python3
"""Zebranie wyniku dociagu: licznik pokrycia i jeden wykaz niedostepnych.

Nic nie pobiera i nic nie pisze do bazy. Liczy pliki tresci lezace pod
dociag-bez-tresci/tresc, skleja czastkowe wykazy niedostepnych w jeden
plik _niedostepne-u-wydawcy.tsv i wypisuje podsumowanie per grupa.
"""
import json
import os
import sys

BAZA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
ROBOCZE = os.path.join(BAZA, "dociag-bez-tresci")


def wiersze(nazwa):
    sciezka = os.path.join(ROBOCZE, nazwa)
    if not os.path.exists(sciezka):
        return []
    with open(sciezka, encoding="utf-8") as f:
        return [w.rstrip("\n").split("\t") for w in f if w.strip()]


def main():
    podsumowanie, niedostepne = {}, []
    for nazwa in sorted(os.listdir(ROBOCZE)):
        if not (nazwa.startswith("wykaz-") and nazwa.endswith(".tsv")):
            continue
        grupa = nazwa[len("wykaz-"):-len(".tsv")]
        wszystkie = {w[0] for w in wiersze(nazwa) if w}
        kat = os.path.join(ROBOCZE, "tresc", grupa)
        gotowe = ({n[:-4] for n in os.listdir(kat) if n.endswith(".txt")}
                  if os.path.isdir(kat) else set())
        # Pokrycie z dysku pochodzi z dwoch przebiegow: zbiorow wlasnych
        # (pokrycie-<grupa>.jsonl) i materialu Portalu Orzeczen, ktory ma
        # grupe zapisana w rekordzie.
        z_dysku = len(wiersze(f"pokrycie-{grupa}.jsonl"))
        sciezka_portal = os.path.join(ROBOCZE, "pokrycie-portal-ms.jsonl")
        if os.path.exists(sciezka_portal):
            with open(sciezka_portal, encoding="utf-8") as f:
                z_dysku += sum(1 for w in f
                               if w.strip() and json.loads(w).get("grupa") == grupa)
        z_sieci = len(gotowe) - z_dysku
        brak = sorted(wszystkie - gotowe, key=int)
        # Pozycje sprawdzane w kilku kanalach maja kilka czastkowych wykazow
        # niedostepnych. Zbieramy powody ze wszystkich i laczymy w jeden
        # wiersz, zeby bylo widac, gdzie pozycji faktycznie szukano.
        powody = {}
        for plik in sorted(os.listdir(ROBOCZE)):
            if not (plik.startswith("_niedostepne-") and grupa in plik):
                continue
            if plik == "_niedostepne-u-wydawcy.tsv":
                continue
            for w in wiersze(plik)[1:]:
                if len(w) >= 4:
                    poprzedni = powody.get(w[0])
                    if poprzedni and w[3] not in poprzedni[3]:
                        poprzedni[3] = poprzedni[3] + "; " + w[3]
                    elif not poprzedni:
                        powody[w[0]] = list(w)
        for nr in brak:
            w = powody.get(nr)
            if w:
                niedostepne.append([grupa, *w])
            else:
                zrodlo = {x[0]: x for x in wiersze(nazwa)}.get(nr, [nr, "", "", "", ""])
                niedostepne.append([grupa, nr, zrodlo[1], zrodlo[3],
                                    "bieg nie objal tej pozycji"])
        podsumowanie[grupa] = {"pozycji": len(wszystkie), "z_dysku": z_dysku,
                               "z_sieci": z_sieci, "niedostepnych": len(brak)}

    with open(os.path.join(ROBOCZE, "_niedostepne-u-wydawcy.tsv"), "w",
              encoding="utf-8") as f:
        f.write("grupa\tnr\tsygnatura\tdata\tpowod\n")
        f.writelines("\t".join(x) + "\n" for x in niedostepne)
    with open(os.path.join(ROBOCZE, "PODSUMOWANIE.json"), "w",
              encoding="utf-8") as f:
        json.dump(podsumowanie, f, ensure_ascii=False, indent=2)

    razem = {"pozycji": 0, "z_dysku": 0, "z_sieci": 0, "niedostepnych": 0}
    for grupa, d in sorted(podsumowanie.items()):
        print(f"{grupa}: pozycji {d['pozycji']}, z dysku {d['z_dysku']}, "
              f"z sieci {d['z_sieci']}, niedostepnych {d['niedostepnych']}")
        for k in razem:
            razem[k] += d[k]
    print(f"RAZEM: {razem}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
