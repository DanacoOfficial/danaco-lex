#!/usr/bin/env python3
"""Paczki orzeczen do generowania Auto-Tez na vGPU.

Wejscie: wykaz paczki A (orzeczenia o najwyzszej pewnosci, bez WSA/NSA).
Wyjscie: paczki po 1000 orzeczen, kazda podzielona na 10 porcji po 100, bo
model oddaje wynik porcjami po 100 tez. Paczka niesie pelna tresc, zeby pod
vGPU nie potrzebowal dostepu do tego serwera.

Kolejnosc wedlug decyzji Operatora z 14.09.2026: najpierw SN, SA i SO razem,
od najswiezszych; potem pozostale organy, tez od najswiezszych. Orzeczenie bez
daty idzie na koniec swojej grupy, zeby nie wyprzedzalo datowanych.
"""
import csv
import hashlib
import json
import os
import subprocess
import sys

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus"
ORGANY_PIERWSZE = {"SN", "SA", "SO"}
ROZMIAR_PACZKI = 1000
ROZMIAR_PORCJI = 100
MIN_ZNAKOW = 2000


def wczytaj_wykaz(sciezka):
    with open(sciezka, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def uporzadkuj(wiersze):
    # Sortowanie malejace po dacie ISO; pusty ciag przy braku daty trafia na koniec grupy.
    pierwsze = sorted((w for w in wiersze if w["organ"] in ORGANY_PIERWSZE),
                      key=lambda w: (w["data_wyroku"] or "", w["danaco_id"]), reverse=True)
    reszta = sorted((w for w in wiersze if w["organ"] not in ORGANY_PIERWSZE),
                    key=lambda w: (w["data_wyroku"] or "", w["danaco_id"]), reverse=True)
    return pierwsze + reszta


def strumien_zst(sciezka):
    proc = subprocess.Popen(["zstd", "-dc", sciezka], stdout=subprocess.PIPE)
    for bajty in proc.stdout:
        yield bajty
    proc.wait()


def main():
    wykaz, cel = sys.argv[1], sys.argv[2]
    os.makedirs(cel, exist_ok=True)
    kolejne = uporzadkuj(wczytaj_wykaz(wykaz))
    przydzial = {}
    for i, w in enumerate(kolejne):
        paczka = i // ROZMIAR_PACZKI + 1
        pozycja = i % ROZMIAR_PACZKI + 1
        przydzial[int(w["danaco_id"])] = (paczka, (pozycja - 1) // ROZMIAR_PORCJI + 1, pozycja, w)
    liczba_paczek = (len(kolejne) + ROZMIAR_PACZKI - 1) // ROZMIAR_PACZKI

    pliki = {p: open(os.path.join(cel, "paczka-%04d.jsonl" % p), "w", encoding="utf-8")
             for p in range(1, liczba_paczek + 1)}
    znalezione = set()
    organy = sorted({w["organ"] for w in kolejne})
    for organ in organy:
        katalog = os.path.join(WYCIAG, organ)
        for nazwa in sorted(os.listdir(katalog)):
            if not nazwa.endswith(".jsonl.zst"):
                continue
            for bajty in strumien_zst(os.path.join(katalog, nazwa)):
                r = json.loads(bajty)
                did = r.get("danaco_id")
                if did not in przydzial or did in znalezione:
                    continue
                tekst = r.get("tekst") or ""
                if len(tekst) < MIN_ZNAKOW:
                    continue
                paczka, porcja, pozycja, w = przydzial[did]
                znalezione.add(did)
                pliki[paczka].write(json.dumps({
                    "paczka": paczka, "porcja": porcja, "pozycja": pozycja,
                    "danaco_id": did, "id_lexdb": r.get("id"), "organ": w["organ"],
                    "sad": w["sad"], "sygnatura": w["sygnatura"], "data_wyroku": w["data_wyroku"],
                    "data_pewna": w["data_pewna"] == "True", "rodzaj": w["rodzaj"],
                    "znakow_tresci": len(tekst), "tekst": tekst,
                }, ensure_ascii=False) + "\n")
    for f in pliki.values():
        f.close()

    # Pliki pisane w kolejnosci znajdowania; porzadek pozycji przywracany osobno,
    # bo przydzial wynika z dat, a pliki zrodlowe sa ulozone po organie i roczniku.
    manifest = []
    for p in range(1, liczba_paczek + 1):
        sciezka = os.path.join(cel, "paczka-%04d.jsonl" % p)
        with open(sciezka, encoding="utf-8") as f:
            rekordy = [json.loads(x) for x in f.read().split("\n") if x]
        rekordy.sort(key=lambda r: r["pozycja"])
        with open(sciezka, "w", encoding="utf-8") as f:
            for r in rekordy:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        daty = [r["data_wyroku"] for r in rekordy if r["data_wyroku"]]
        subprocess.run(["zstd", "-q", "-f", "--rm", "-10", sciezka], check=True)
        with open(sciezka + ".zst", "rb") as f:
            skrot = hashlib.sha256(f.read()).hexdigest()
        organy_p = {}
        for r in rekordy:
            organy_p[r["organ"]] = organy_p.get(r["organ"], 0) + 1
        manifest.append({"paczka": p, "rekordow": len(rekordy),
                         "porcji": (len(rekordy) + ROZMIAR_PORCJI - 1) // ROZMIAR_PORCJI,
                         "data_od": min(daty) if daty else "", "data_do": max(daty) if daty else "",
                         "organy": organy_p, "sha256": skrot})
    with open(os.path.join(cel, "MANIFEST.jsonl"), "w", encoding="utf-8") as f:
        for m in manifest:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    brak = [d for d in przydzial if d not in znalezione]
    with open(os.path.join(cel, "BRAKI.tsv"), "w", encoding="utf-8") as f:
        f.write("danaco_id\tpowod\n")
        for d in brak:
            f.write("%d\tnie-znaleziono-tresci-co-najmniej-%d-znakow\n" % (d, MIN_ZNAKOW))
    print("paczek %d, rekordow %d, brakow %d" % (liczba_paczek, len(znalezione), len(brak)))


if __name__ == "__main__":
    main()
