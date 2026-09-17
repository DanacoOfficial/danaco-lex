#!/usr/bin/env python3
"""Lancuchy wersji aktow — scalenie pozycji, ktore sa tym samym aktem.

Baza zastana trzyma kolejne brzmienia tego samego aktu jako osobne pozycje pod
roznymi kluczami: tekst jednolity, brzmienie pierwotne i reprezentant leza obok
siebie jak trzy rozne akty. To zawyza liczbe aktow i rozszczepia tozsamosc.

Skrypt sklada je z powrotem w lancuchy i wypisuje wynik do
zrodla/01-akty-prawne/wykaz/akty/lancuchy-wersji.jsonl.zst.
"""
import collections
import json
import os
import subprocess

B = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty/"
HIST = "/danaco/projekty/danaco-lex/zrodla/02-przepisy/artykuly/"


def wczytaj(sciezka):
    wynik = subprocess.run(["zstd", "-d", "-c", sciezka], capture_output=True, text=True)
    return [json.loads(l) for l in wynik.stdout.split("\n") if l.strip()]


def main():
    akty = wczytaj(B + "akty.0001.jsonl.zst")
    tj = wczytaj(B + "akty_tj_powiazania.0001.jsonl.zst")
    wersje = wczytaj(B + "akty_wersje.0001.jsonl.zst")

    wg_skrotu = {a["skrot"]: a for a in akty if a.get("skrot")}

    # Reprezentant lancucha: wskazany wprost w powiazaniach tekstow jednolitych,
    # inaczej akt macierzysty, inaczej sam akt.
    repr_z_tj = {}
    for t in tj:
        cel = t.get("reprezentant") or t.get("skrot_macierzysty")
        if t.get("skrot") and cel:
            repr_z_tj[t["skrot"]] = cel

    def korzen(skrot, glebokosc=0):
        if glebokosc > 12:
            return skrot
        nast = repr_z_tj.get(skrot) or (wg_skrotu.get(skrot, {}) or {}).get("akt_macierzysty")
        if nast and nast != skrot and nast in wg_skrotu:
            return korzen(nast, glebokosc + 1)
        return skrot

    lancuchy = collections.defaultdict(list)
    for a in akty:
        if a.get("skrot"):
            lancuchy[korzen(a["skrot"])].append(a)

    wersje_wg_skrotu = collections.defaultdict(list)
    for w in wersje:
        if w.get("skrot"):
            wersje_wg_skrotu[w["skrot"]].append(w)

    # Ile brzmien historycznych ma kazdy akt — bez wczytywania tresci.
    hist = collections.Counter()
    for p in sorted(os.listdir(HIST)):
        if not p.startswith("artykuly_historyczne"):
            continue
        for l in subprocess.run(["zstd", "-d", "-c", os.path.join(HIST, p)],
                                capture_output=True, text=True).stdout.split("\n"):
            if l.strip():
                hist[json.loads(l).get("akt_skrot")] += 1

    wyjscie = os.path.join(B, "lancuchy-wersji.jsonl")
    dlugosci = collections.Counter()
    with open(wyjscie, "w", encoding="utf-8") as f:
        for klucz, pozycje in sorted(lancuchy.items()):
            pozycje.sort(key=lambda a: (a.get("wersja_od") or "", a.get("id") or 0))
            glowa = wg_skrotu.get(klucz, pozycje[0])
            rekord = {
                "lancuch": klucz,
                "nazwa": glowa.get("nazwa"),
                "dziedzina": glowa.get("dziedzina"),
                "status_biezacy": glowa.get("status"),
                "pozycji_w_lancuchu": len(pozycje),
                "brzmien_historycznych_jednostek": hist.get(klucz, 0),
                "wpisow_w_tabeli_wersji": len(wersje_wg_skrotu.get(klucz, [])),
                "pozycje": [
                    {"skrot": a["skrot"], "publikator": a.get("publikator"),
                     "wersja_od": a.get("wersja_od"), "wersja_do": a.get("wersja_do"),
                     "status": a.get("status"), "rola_tj": a.get("rola_tj")}
                    for a in pozycje
                ],
            }
            f.write(json.dumps(rekord, ensure_ascii=False) + "\n")
            dlugosci[len(pozycje)] += 1

    subprocess.run(["zstd", "-3", "-q", "--rm", wyjscie], check=True)

    razem = sum(dlugosci.values())
    wielokrotne = sum(n for d, n in dlugosci.items() if d > 1)
    scalone = sum(d * n for d, n in dlugosci.items() if d > 1)
    print(f"pozycji w tabeli akty:              {len(akty):>7,}".replace(",", " "))
    print(f"lancuchow po scaleniu:              {razem:>7,}".replace(",", " "))
    print(f"lancuchow wielopozycyjnych:         {wielokrotne:>7,}".replace(",", " "))
    print(f"pozycji w lancuchach wielopozycyjnych: {scalone:>4,}".replace(",", " "))
    print(f"redukcja liczby aktow:              {len(akty) - razem:>7,}".replace(",", " "))
    print("\nrozklad dlugosci lancucha:")
    for d in sorted(dlugosci)[:12]:
        print(f"  {d:>3} pozycji  {dlugosci[d]:>7,}".replace(",", " "))
    naj = max(dlugosci) if dlugosci else 0
    print(f"  najdluzszy lancuch: {naj} pozycji")


if __name__ == "__main__":
    main()
