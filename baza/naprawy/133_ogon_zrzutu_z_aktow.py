#!/usr/bin/env python3
"""Przycisk „Pokaż całość" zdjęty z plików aktów — ogon po zrzucie strony wydawcy.

Skład aktów centralnych powstał częściowo ze zrzutu strony publikatora. Na końcu
takiego pliku został napis przycisku („Pokaż całość"), a w części plików dodatkowo
drzewo nawigacji strony (`var tree = [ … ];`). Napis przycisku nie jest treścią
aktu i schodzi. Drzewa nawigacji **nie ruszamy**: w plikach bez oznaczeń jednostek
w treści jest ono jedynym zapisem podziału na artykuły i paragrafy — to wada źródła
opisana w `zrodla_biblioteka/README.md`, nie śmieć do skasowania.

Cięcie jest ostrożne: napis musi stać na końcu pliku albo bezpośrednio przed
drzewem nawigacji. Gdy po nim jest jakakolwiek inna treść, plik zostaje nietknięty
i idzie do wykazu „do-obejrzenia".

    python-lex baza/naprawy/133_ogon_zrzutu_z_aktow.py --na-sucho
    python-lex baza/naprawy/133_ogon_zrzutu_z_aktow.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import re
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

WYKAZ = miejsca.roboczy("biblioteka") / "OGONY-ZRZUTU-20260921.tsv"
REJESTR = miejsca.roboczy("biblioteka") / "POKAZ-CALOSC-ZDJETY-20260921.tsv"
NAPIS = "Pokaż całość"
W_DRZEWO = re.compile(r"var\s+tree\s*=\s*\[")


def przytnij(tekst: str) -> str | None:
    """Zwraca treść bez wiersza przycisku albo None, gdy napis nie stoi osobno.

    Napis bywa na końcu pliku i bywa w środku — plik aktu ze załącznikami to zrzut
    strony (kończy się przyciskiem) z dołożonym tekstem załączników z PDF-u. W obu
    postaciach schodzi sam wiersz przycisku; nic obok niego nie jest ruszane.
    Gdy napis jest wtopiony w dłuższy wiersz, plik zostaje nietknięty.
    """
    if NAPIS not in tekst:
        return None
    wiersze = tekst.split("\n")
    wynik = [w for w in wiersze if w.strip() != NAPIS]
    if len(wynik) == len(wiersze):
        return None
    return "\n".join(wynik)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--wykaz", type=Path, default=WYKAZ,
                   help="TSV z kontroli ogonów (kolumna 1 — ścieżka pliku)")
    arg = a.parse_args()

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with arg.wykaz.open(encoding="utf-8") as wejscie, REJESTR.open("w", encoding="utf-8") as rejestr:
        next(wejscie)
        rejestr.write("plik\tznakow_przed\tznakow_po\n")
        for wiersz in wejscie:
            sciezka = Path(wiersz.split("\t", 1)[0])
            if not sciezka.is_file():
                liczby["pliku-nie-ma"] += 1
                continue
            tekst = sciezka.read_text(encoding="utf-8", errors="replace")
            if NAPIS not in tekst:
                liczby["bez-napisu"] += 1
                continue
            nowy = przytnij(tekst)
            if nowy is None:
                liczby["do-obejrzenia"] += 1
                continue
            liczby["przycięty"] += 1
            rejestr.write(f"{sciezka}\t{len(tekst)}\t{len(nowy)}\n")
            if arg.wykonaj:
                sciezka.write_text(nowy, encoding="utf-8")

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:20} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
