#!/usr/bin/env python3
"""Naprawa 151: trzy opinie rzeczników generalnych TSUE z błędnym rodzajem i datą w metryczce.

Wskazała je weryfikacja naprawy 148. Treść każdego pliku to opinia rzecznika (CELEX z „CC”),
a metryczka mówi „wyrok” albo nic. W dwóch plikach data jest niemożliwa — opinia w sprawie
z 2012 i 2013 r. nosi datę 2007 i 2009 (to daty wspomniane w treści, nie data opinii). Daty
przedstawienia opinii treść nie podaje, więc się jej nie zgaduje: plik przechodzi do
`rok-nieustalony/` pod nazwą z „bez-daty”, a wiersza `Data:` nie ma. Trzeci plik ma datę
zgodną z treścią („przedstawiona w dniu 11 grudnia 2014 r.”) i dostaje tylko rodzaj.

Oryginał każdego pliku schodzi do katalogu zdjętych, zanim wejdzie nowa postać (zasada 7).

    python-lex baza/naprawy/n151_opinie_tsue_rodzaj.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
GALAZ = KORZEN / "zrodla_biblioteka" / "orzeczenia" / "trybunal-sprawiedliwosci-ue"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-opinie-tsue-rodzaj")
RODZAJ = "opinia rzecznika generalnego"
# (plik, nowa nazwa albo None, czy zdjąć datę)
PLIKI = [
    ("2007/C-456_13_2007-10-22.txt", "rok-nieustalony/C-456_13_bez-daty.txt", True),
    ("2009/C-350_12_2009-10-23.txt", "rok-nieustalony/C-350_12_bez-daty.txt", True),
    ("2014/C-286_13_2014-12-11.txt", None, False),
]


def nowa_metryczka(tekst: str, bez_daty: bool) -> str:
    glowa, znacznik, reszta = tekst.partition("\nTreść:")
    wiersze = []
    for w in glowa.split("\n"):
        if w.startswith("Rodzaj:"):
            w = f"Rodzaj: {RODZAJ}"
        elif bez_daty and w.startswith("Data:"):
            continue
        wiersze.append(w)
    return "\n".join(wiersze) + znacznik + reszta


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    ZDJETE.mkdir(parents=True, exist_ok=True)
    manifest = []
    for wzgl, nowa, bez_daty in PLIKI:
        stara = GALAZ / wzgl
        cel = GALAZ / (nowa or wzgl)
        tekst = stara.read_text(encoding="utf-8")
        assert "\nRodzaj:" in tekst and tekst.split("\nTreść:", 1)[1].lstrip().startswith("620"), wzgl
        if nowa and cel.exists():
            raise SystemExit(f"nazwa zajęta: {cel}")
        nowy = nowa_metryczka(tekst, bez_daty)
        print(f"{wzgl} -> {nowa or wzgl}")
        if not arg.wykonaj:
            continue
        kopia = ZDJETE / "orzeczenia" / "trybunal-sprawiedliwosci-ue" / wzgl
        kopia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(stara, kopia)
        cel.parent.mkdir(parents=True, exist_ok=True)
        tymczasowy = ZDJETE / f".{cel.name}.tmp"
        tymczasowy.write_text(nowy, encoding="utf-8")
        shutil.copymode(stara, tymczasowy)
        os.replace(tymczasowy, cel)
        if nowa:
            stara.unlink()
        rodzaj = "zmiana-nazwy" if nowa else "zmiana"
        manifest.append(f"{rodzaj}\torzeczenia/trybunal-sprawiedliwosci-ue/{wzgl}\t{kopia}\t"
                        f"orzeczenia/trybunal-sprawiedliwosci-ue/{nowa or wzgl}\topinia rzecznika: rodzaj"
                        + (", data niemożliwa zdjęta" if bez_daty else ""))
    if manifest:
        with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as f:
            f.write("\n".join(manifest) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
