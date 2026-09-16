#!/usr/bin/env python3
"""Segregacja aktow i ich jednostek redakcyjnych.

Trzy przekroje, kazdy deterministyczny — bez zgadywania:
  wg-publikatora/<DU|MP|inny>/<rok>.jsonl   metryka aktow
  wg-statusu/<status>.jsonl                 stan obowiazywania
  wg-dziedziny/<dziedzina>.jsonl            tam, gdzie dziedzina jest nadana
  jednostki/<skrot>.jsonl                   tresc aktu, jeden plik na akt

Przekroju po galezi prawa tu nie ma: 86 procent aktow jej nie ma, a wyprowadzenie
wymaga slownika, ktory nie jest jeszcze rozstrzygniety.
"""
import collections
import json
import os
import re
import subprocess
import sys

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/wyciag"
CEL = os.path.join(WYCIAG, "akty-segregacja")
RE_PUBL = re.compile(r"^(Dz\.?\s*U\.?|M\.?\s*P\.?)\s*(\d{4})", re.I)


def wczytaj(sciezka):
    w = subprocess.run(["zstd", "-d", "-c", sciezka], capture_output=True, text=True)
    return [json.loads(l) for l in w.stdout.split("\n") if l.strip()]


def bezpieczna(nazwa):
    return re.sub(r"[^\w\-.]", "_", str(nazwa))[:120] or "brak"


def zapisz_grupy(podkatalog, grupy):
    kat = os.path.join(CEL, podkatalog)
    os.makedirs(kat, exist_ok=True)
    for klucz, wiersze in grupy.items():
        sciezka = os.path.join(kat, f"{bezpieczna(klucz)}.jsonl")
        os.makedirs(os.path.dirname(sciezka), exist_ok=True)
        with open(sciezka, "w", encoding="utf-8") as f:
            for w in wiersze:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
    print(f"  {podkatalog:22s} {len(grupy):>6} plikow, "
          f"{sum(len(v) for v in grupy.values()):>8,} pozycji".replace(",", " "))
    sys.stdout.flush()


def main():
    os.makedirs(CEL, exist_ok=True)
    akty = wczytaj(os.path.join(WYCIAG, "akty", "akty.0001.jsonl.zst"))
    print(f"aktow: {len(akty):,}".replace(",", " "))

    wg_publ = collections.defaultdict(list)
    wg_statusu = collections.defaultdict(list)
    wg_dziedziny = collections.defaultdict(list)
    for a in akty:
        m = RE_PUBL.match(str(a.get("publikator") or ""))
        if m:
            wyd = "DU" if m.group(1).upper().startswith("D") else "MP"
            wg_publ[f"{wyd}/{m.group(2)}"].append(a)
        else:
            wg_publ["bez-publikatora/bez-publikatora"].append(a)
        wg_statusu[a.get("status") or "bez-statusu"].append(a)
        wg_dziedziny[a.get("dziedzina") or "_nieprzypisane"].append(a)

    print("segregacja metryki:")
    zapisz_grupy("wg-publikatora", wg_publ)
    zapisz_grupy("wg-statusu", wg_statusu)
    zapisz_grupy("wg-dziedziny", wg_dziedziny)

    # Tresc: jeden plik na akt, jednostki redakcyjne w kolejnosci pozycji.
    print("segregacja tresci (jeden plik na akt):")
    kat_j = os.path.join(CEL, "jednostki")
    os.makedirs(kat_j, exist_ok=True)
    biezacy, uchwyt, n, plikow = None, None, 0, 0
    kat_art = os.path.join(WYCIAG, "artykuly")
    pliki = sorted(p for p in os.listdir(kat_art) if p.startswith("artykuly.") and p.endswith(".zst"))
    bufor = collections.defaultdict(list)
    for p in pliki:
        for l in subprocess.run(["zstd", "-d", "-c", os.path.join(kat_art, p)],
                                capture_output=True, text=True).stdout.split("\n"):
            if not l.strip():
                continue
            d = json.loads(l)
            bufor[d.get("akt_skrot") or "bez-aktu"].append(d)
            n += 1
    for skrot, jednostki in bufor.items():
        jednostki.sort(key=lambda x: (x.get("pozycja") or 0, x.get("id") or 0))
        with open(os.path.join(kat_j, f"{bezpieczna(skrot)}.jsonl"), "w", encoding="utf-8") as f:
            for j in jednostki:
                f.write(json.dumps(j, ensure_ascii=False) + "\n")
        plikow += 1
    print(f"  jednostki              {plikow:>6} plikow, {n:>8,} pozycji".replace(",", " "))

    metryka = {
        "aktow": len(akty),
        "rocznikow_publikatora": len(wg_publ),
        "statusow": {k: len(v) for k, v in sorted(wg_statusu.items(), key=lambda x: -len(x[1]))},
        "dziedzin": {k: len(v) for k, v in sorted(wg_dziedziny.items(), key=lambda x: -len(x[1]))},
        "aktow_z_trescia": plikow,
        "jednostek_redakcyjnych": n,
    }
    with open(os.path.join(CEL, "METRYKA.json"), "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=2)
    print("\nstatusy:", json.dumps(metryka["statusow"], ensure_ascii=False))


if __name__ == "__main__":
    main()
