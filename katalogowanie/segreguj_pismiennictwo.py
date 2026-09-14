#!/usr/bin/env python3
"""Segregacja pismiennictwa: komentarze, linie orzecznicze, tezy urzedowe.

Komentarze dziela sie po kodeksie, do ktorego sie odnosza, i po publikacji.
Linie orzecznicze — po dziedzinie i po autorze. Autotezy zostaja osobno,
bo maja potwierdzone halucynacje i wchodza dopiero po bramce pokrycia cytatem.
"""
import collections
import json
import os
import re
import subprocess

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/wyciag"
CEL = os.path.join(WYCIAG, "pismiennictwo-segregacja")


def wczytaj(sciezka):
    w = subprocess.run(["zstd", "-d", "-c", sciezka], capture_output=True, text=True)
    return [json.loads(l) for l in w.stdout.split("\n") if l.strip()]


def bezpieczna(nazwa):
    return re.sub(r"[^\w\-.]", "_", str(nazwa))[:100] or "brak"


def zapisz(podkatalog, grupy):
    kat = os.path.join(CEL, podkatalog)
    os.makedirs(kat, exist_ok=True)
    for klucz, wiersze in grupy.items():
        with open(os.path.join(kat, f"{bezpieczna(klucz)}.jsonl"), "w", encoding="utf-8") as f:
            for w in wiersze:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
    print(f"  {podkatalog:30s} {len(grupy):>5} plikow  "
          f"{sum(len(v) for v in grupy.values()):>7} pozycji")


def grupuj(wiersze, pole, zapasowe="_nieprzypisane"):
    g = collections.defaultdict(list)
    for w in wiersze:
        g[w.get(pole) or zapasowe].append(w)
    return g


def main():
    os.makedirs(CEL, exist_ok=True)
    B = os.path.join(WYCIAG, "pismiennictwo")

    komentarze = wczytaj(os.path.join(B, "komentarze.0001.jsonl.zst"))
    linie = wczytaj(os.path.join(B, "linie.0001.jsonl.zst"))
    powiazania = wczytaj(os.path.join(B, "linia_orzeczenia.0001.jsonl.zst"))

    print(f"komentarze {len(komentarze)}  linie {len(linie)}  powiazania linii {len(powiazania)}")
    print("segregacja:")
    zapisz("komentarze/wg-kodeksu", grupuj(komentarze, "kodeks"))
    zapisz("komentarze/wg-publikacji", grupuj(komentarze, "publikacja"))
    zapisz("linie/wg-dziedziny", grupuj(linie, "dziedzina"))
    zapisz("linie/wg-autora", grupuj(linie, "autor"))

    # Ile orzeczen przypada na linie i ile linii nie ma zadnego.
    wg_linii = collections.Counter(p.get("linia_id") for p in powiazania)
    puste = sum(1 for l in linie if wg_linii.get(l.get("id"), 0) == 0)

    metryka = {
        "komentarzy": len(komentarze),
        "komentarze_wg_kodeksu": {k: len(v) for k, v in
                                  sorted(grupuj(komentarze, "kodeks").items(),
                                         key=lambda x: -len(x[1]))},
        "linii": len(linie),
        "linie_wg_dziedziny": {k: len(v) for k, v in
                               sorted(grupuj(linie, "dziedzina").items(),
                                      key=lambda x: -len(x[1]))},
        "powiazan_linia_orzeczenie": len(powiazania),
        "linii_bez_powiazanych_orzeczen": puste,
        "srednio_orzeczen_na_linie": round(len(powiazania) / max(len(linie), 1), 1),
    }
    with open(os.path.join(CEL, "METRYKA.json"), "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=2)

    print(f"\nlinii bez powiazanych orzeczen: {puste} z {len(linie)}")
    print("komentarze wedlug kodeksu:")
    for k, v in list(metryka["komentarze_wg_kodeksu"].items())[:12]:
        print(f"  {str(k):28s} {v:>5}")
    print("linie wedlug dziedziny:")
    for k, v in list(metryka["linie_wg_dziedziny"].items())[:12]:
        print(f"  {str(k):28s} {v:>5}")


if __name__ == "__main__":
    main()
