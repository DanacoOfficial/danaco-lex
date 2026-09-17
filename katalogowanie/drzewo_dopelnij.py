#!/usr/bin/env python3
"""Dopełnienie drzewa katalogów źródeł (decyzja 36) — uruchamiane PO agencie przenosin.

1. Poprawka położenia: `powiazania/` (17,4 mln powołań, 6,4 mln cytowań — kanoniczne wg planu budowy)
   i `taksonomia/` (sądy, wydziały) należą do 03-orzecznictwo, nie do 90-poza-baza.
2. Komentarze i linie (odłożone na koniec, bo pracowała w nich segmentacja):
   zrodla/06-komentarze/zrodlowe → 06-komentarze/ksiegi, pismiennictwo/komentarze* → 06-komentarze/jednostki,
   pismiennictwo/linie*, linia_orzeczenia* → 05-linie-orzecznicze/jednostki.
Każde przeniesienie: mv w obrębie jednego FS + dowiązanie w starej ścieżce. Nic nie kasuje.
Użycie: drzewo_dopelnij.py [--na-sucho]
"""
import os
import sys
from pathlib import Path

K = Path("/danaco/projekty/danaco-lex/zrodla")
LOG = Path("/danaco/projekty/danaco-lex/katalogowanie/czyszczenie/drzewo-przeniesienia.log")
SUCHO = "--na-sucho" in sys.argv


def przenies(stare: Path, nowe: Path) -> None:
    if not stare.exists() or stare.is_symlink():
        print(f"POMIJAM (brak albo już dowiązanie): {stare}")
        return
    if nowe.exists():
        print(f"POMIJAM (cel istnieje): {nowe}")
        return
    print(f"MV {stare} -> {nowe}  + dowiązanie")
    if SUCHO:
        return
    nowe.parent.mkdir(parents=True, exist_ok=True)
    os.rename(stare, nowe)
    os.symlink(os.path.relpath(nowe, stare.parent), stare)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"dopelnij\t{stare}\t{nowe}\n")


def main() -> None:
    # 1. poprawka położenia (jeśli agent wrzucił je do 90-poza-baza)
    for nazwa in ("powiazania", "taksonomia"):
        zle = K / "90-poza-baza" / nazwa
        dobrze = K / "03-orzecznictwo" / nazwa
        if zle.exists() and not zle.is_symlink() and not dobrze.exists():
            print(f"POPRAWKA POŁOŻENIA: {zle} -> {dobrze}")
            if not SUCHO:
                dobrze.parent.mkdir(parents=True, exist_ok=True)
                os.rename(zle, dobrze)
                stara = K / "wyciag" / nazwa
                if stara.is_symlink():
                    stara.unlink()
                    os.symlink(os.path.relpath(dobrze, stara.parent), stara)
                os.symlink(os.path.relpath(dobrze, zle.parent), zle)
                with LOG.open("a", encoding="utf-8") as f:
                    f.write(f"poprawka\t{zle}\t{dobrze}\n")
        elif not (K / "wyciag" / nazwa).is_symlink() and (K / "wyciag" / nazwa).exists():
            przenies(K / "wyciag" / nazwa, dobrze)
    # 2. komentarze i linie (układ wg 06-komentarze/README.md agenta drzewa)
    przenies(K / "komentarze", K / "06-komentarze" / "zrodlowe")
    pis = K / "wyciag" / "pismiennictwo"
    if pis.exists():
        for p in sorted(pis.iterdir()):
            n = p.name
            if n.startswith("komentarze") or n.startswith("METRYKA-komentarze"):
                przenies(p, K / "06-komentarze" / "jednostki" / n)
            elif n.startswith("linie") or n.startswith("linia_orzeczenia"):
                przenies(p, K / "05-linie-orzecznicze" / "jednostki" / n)
            elif n.startswith("autotezy_ai"):
                przenies(p, K / "04-tezy" / n)
    napr = K / "wyciag" / "naprawa"
    for n in ("pismiennictwo.jsonl", "METRYKA-pismiennictwo.json"):
        if (napr / n).exists():
            przenies(napr / n, K / "06-komentarze" / n)
    for d in ("05-linie-orzecznicze", "06-komentarze"):
        (K / d).mkdir(exist_ok=True)
    print("KONIEC", "(na sucho)" if SUCHO else "")


if __name__ == "__main__":
    main()
