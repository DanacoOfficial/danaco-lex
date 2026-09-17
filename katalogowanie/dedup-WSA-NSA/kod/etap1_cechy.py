#!/usr/bin/env python3
"""Etap 1 — odciski treści każdego rekordu WSA i NSA.

Użycie: etap1_cechy.py <katalog_wyniku> [katalog_orzeczen]

Dla każdego pliku rocznika (osobny proces, najwyżej 6 naraz, największe pierwsze)
czytamy strumieniowo rekord po rekordzie i zapisujemy:
- `cechy/<organ>-<plik>.jsonl` — metryka rekordu, format zrzutu, długość korpusu,
  skrót korpusu znormalizowanego, odczyty daty i sygnatury z własnej treści,
  liczba znaków uszkodzonego kodowania, położenie klucza w składzie;
- `sygnatury/<organ>-<plik>.npy` — MinHash (128 koszy) w tej samej kolejności;
- `klucze/<organ>-<plik>.bin` — znormalizowany korpus (zlib), potrzebny do
  dokładnego porównania par — MinHash jest tylko szacunkiem i sam niczego nie
  przesądza.

Ten sam etap uruchamiamy w kontroli końcowej na plikach po usunięciu (drugi
argument), dlatego katalog wejścia jest parametrem.
"""

import json
import multiprocessing as mp
import os
import sys
import time
import zlib
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalizacja as N  # noqa: E402
from wspolne_dup import MAX_PROCESOW, ORGANY, wiersze_zst, wspolne  # noqa: E402

import numpy as np  # noqa: E402

WYJSCIE = sys.argv[1]
KATALOG = sys.argv[2] if len(sys.argv) > 2 else "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus"


def odczyty_z_tresci(tekst):
    od = wspolne.odczytaj_odczyty_daty(tekst)
    m = N.RE_DATA_ORZECZENIA_PORTAL.search(tekst[:3000])
    if m:
        od["portal"] = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return od


def przetworz(zadanie):
    organ, sciezka = zadanie
    nazwa = os.path.basename(sciezka).replace(".jsonl.zst", "")
    rdzen = f"{organ}-{nazwa}"
    t0 = time.time()
    licz = Counter()
    przyklady = {}
    sygn = []
    with open(f"{WYJSCIE}/cechy/{rdzen}.jsonl", "w", encoding="utf-8") as wc, \
            open(f"{WYJSCIE}/klucze/{rdzen}.bin", "wb") as wk:
        offset = 0
        for nr, w in enumerate(wiersze_zst(sciezka)):
            licz["wierszy"] += 1
            if not w.strip():
                licz["pustych"] += 1
                continue
            d = json.loads(w)
            tekst = d.get("tekst") or ""
            korpus, tezy, fmt = N.wydziel_korpus(tekst)
            klucz = N.klucz_tresci(korpus)
            kb = klucz.encode("utf-8")
            kz = zlib.compress(kb, 1)
            wk.write(kz)
            sz = N.szyngle(klucz)
            sygn.append(N.minhash(sz))
            syg_nagl, sposob_syg, _ = wspolne.odczytaj_sygnature_z_naglowka(tekst)
            zrodlo = d.get("zrodlo")
            licz[f"format|{zrodlo}|{fmt}"] += 1
            if fmt in ("inny-przed-sentencja", "bez-znacznika", "naglowek-bez-sentencji", "same-tezy") \
                    and len(przyklady.setdefault(f"{zrodlo}|{fmt}", [])) < 4:
                przyklady[f"{zrodlo}|{fmt}"].append({"danaco_id": d.get("danaco_id"), "poczatek": tekst[:400]})
            rek = {
                "id": d.get("danaco_id"),
                # `id` z lex.db to inny identyfikator niż danaco_id; graf cytowań i inne
                # powiązania bazy zastanej odwołują się do niego, więc niesiemy oba.
                "lexid": d.get("id"),
                "organ": organ,
                "plik": f"{organ}/{nazwa}.jsonl.zst",
                "nr": nr,
                "zrodlo": zrodlo,
                "syg": wspolne.normalizuj_sygnature(d.get("sygnatura_norm") or d.get("sygnatura")) or None,
                "syg_nagl": wspolne.normalizuj_sygnature(syg_nagl) or None,
                "sposob_syg": sposob_syg,
                "sad_norm": d.get("sad_norm"),
                "sad_nagl": N.sad_z_naglowka(tekst),
                "sad_tresc": N.sad_z_sentencji(korpus),
                "rodzaj": d.get("rodzaj"),
                "data": d.get("data_wyroku"),
                "fmt": fmt,
                "zn": len(tekst),
                "n": len(klucz),
                "h": N.skrot(klucz),
                "tezy_n": len(tezy),
                "teza": bool((d.get("teza") or "").strip()),
                "tp": d.get("teza_pochodna"),
                "moj": len(wspolne.RE_MOJIBAKE.findall(tekst)),
                "od": odczyty_z_tresci(tekst),
                "dup_baza": d.get("duplikat_danaco_id"),
                "off": offset,
                "dl": len(kz),
            }
            offset += len(kz)
            wc.write(json.dumps(rek, ensure_ascii=False) + "\n")
            licz["rekordow"] += 1
    macierz = np.stack(sygn) if sygn else np.zeros((0, N.LICZBA_KOSZY), dtype=np.uint64)
    np.save(f"{WYJSCIE}/sygnatury/{rdzen}.npy", macierz)
    return rdzen, dict(licz), przyklady, time.time() - t0


def main():
    for p in ("cechy", "klucze", "sygnatury"):
        os.makedirs(f"{WYJSCIE}/{p}", exist_ok=True)
    zadania = []
    for organ in ORGANY:
        kat = f"{KATALOG}/{organ}"
        for n in sorted(os.listdir(kat)):
            if n.endswith(".jsonl.zst"):
                zadania.append((organ, f"{kat}/{n}"))
    zadania.sort(key=lambda z: -os.path.getsize(z[1]))
    razem = Counter()
    przyklady_wszystkie = {}
    per_plik = {}
    t0 = time.time()
    with mp.Pool(MAX_PROCESOW, maxtasksperchild=4) as pula:
        for rdzen, licz, przyklady, czas in pula.imap_unordered(przetworz, zadania):
            razem.update(licz)
            per_plik[rdzen] = licz
            for k, v in przyklady.items():
                przyklady_wszystkie.setdefault(k, []).extend(v[: max(0, 6 - len(przyklady_wszystkie.get(k, [])))])
            print(f"{rdzen}: {licz.get('rekordow', 0)} rekordów, {czas:.0f} s "
                  f"(łącznie {time.time() - t0:.0f} s)", flush=True)
    with open(f"{WYJSCIE}/etap1-podsumowanie.json", "w", encoding="utf-8") as f:
        json.dump({"razem": dict(razem), "per_plik": per_plik, "przyklady_formatow": przyklady_wszystkie},
                  f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in razem.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
