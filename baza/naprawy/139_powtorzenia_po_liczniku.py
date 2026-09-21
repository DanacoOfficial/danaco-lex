#!/usr/bin/env python3
"""Pliki z licznikiem, które są kopią pliku obok — zdjęte; różne dostają dłuższy odcisk.

Po naprawie 138 zostały nazwy z licznikiem, dla których nazwa docelowa (z odciskiem
treści) była już zajęta. Sprawdzenie 21.09.2026: z 652 takich plików **614 jest kopią
co do bajtu** pliku, który tam już stoi — biblioteka trzyma jeden dokument w jednym
pliku, więc kopia schodzi. Pozostałe 38 mają ten sam początek, a inną całość: to osobne
dokumenty i dostają odcisk liczony z całej treści, nie z pierwszych dwóch tysięcy znaków.

    python-lex baza/naprawy/139_powtorzenia_po_liczniku.py --na-sucho
    python-lex baza/naprawy/139_powtorzenia_po_liczniku.py --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import re
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
REJESTR = miejsca.roboczy("biblioteka") / "POWTORZENIA-PO-LICZNIKU-20260921.tsv"
GALEZIE = ("orzeczenia", "interpretacje-podatkowe")
W_LICZNIK = re.compile(r"^(?P<trzon>.+_(?:\d{4}-\d{2}-\d{2}|bez-daty))-(?P<licznik>\d{1,3})\.txt$")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rej:
        rej.write("plik\tco_zrobiono\tplik_odniesienia\n")
        for galaz in GALEZIE:
            # Licznik bywa dwucyfrowy (`-10`, `-42`) — dwa wzorce, nie jeden.
            pliki = sorted(set((BIBLIOTEKA / galaz).rglob("*-[0-9].txt"))
                           | set((BIBLIOTEKA / galaz).rglob("*-[0-9][0-9].txt")))
            for sciezka in pliki:
                m = W_LICZNIK.match(sciezka.name)
                if not m:
                    liczby["nie-licznik"] += 1
                    continue
                tresc = sciezka.read_bytes()
                krotki = hashlib.blake2b(tresc[:2000], digest_size=4).hexdigest()
                obok = sciezka.with_name(f"{m.group('trzon')}_{krotki}.txt")
                if obok.exists() and obok.read_bytes() == tresc:
                    liczby["kopia-zdjeta"] += 1
                    rej.write(f"{sciezka.relative_to(BIBLIOTEKA)}\tkopia-zdjeta\t"
                              f"{obok.relative_to(BIBLIOTEKA)}\n")
                    if arg.wykonaj:
                        os.remove(sciezka)
                    continue
                dlugi = hashlib.blake2b(tresc, digest_size=8).hexdigest()
                cel = sciezka.with_name(f"{m.group('trzon')}_{dlugi}.txt")
                if cel.exists():
                    if cel.read_bytes() == tresc:
                        # Ten sam dokument pod trzecią nazwą — kopia, schodzi.
                        liczby["kopia-zdjeta-po-dlugim-odcisku"] += 1
                        rej.write(f"{sciezka.relative_to(BIBLIOTEKA)}\tkopia-zdjeta\t"
                                  f"{cel.relative_to(BIBLIOTEKA)}\n")
                        if arg.wykonaj:
                            os.remove(sciezka)
                        continue
                    liczby["nazwa-nadal-zajeta"] += 1
                    continue
                liczby["przemianowany-dlugim-odciskiem"] += 1
                rej.write(f"{sciezka.relative_to(BIBLIOTEKA)}\tprzemianowany\t{cel.name}\n")
                if arg.wykonaj:
                    os.replace(sciezka, cel)

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:32} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
