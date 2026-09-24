#!/usr/bin/env python3
"""Naprawa 160: orzeczenia ETPCz w przekładach na języki trzecie, gdy obok leży to samo orzeczenie
po angielsku, francusku albo po polsku.

HUDOC podaje orzeczenia w przekładach partnerów Rady Europy (ukraiński, rosyjski, azerski,
rumuński, ormiański, gruziński, niemiecki). Gdy ta sama skarga i ta sama data ma w gałęzi plik
w języku urzędowym Trybunału albo po polsku, przekład na język trzeci jest drugim egzemplarzem
tego samego orzeczenia — schodzi z biblioteki (zasada 1). Gdy takiego pliku nie ma, przekład
zostaje: jest jedynym tekstem tego orzeczenia i idzie do przekładu na polski.

Język rozpoznaje pismo (cyrylica, ormiańskie, gruzińskie) i litery właściwe językowi
(„ə”, „ş” — azerski; „ș”, „ț” — rumuński), a dla pl/en/fr/de — wyrazy funkcyjne.

    python-lex baza/naprawy/n160_etpcz_warianty_jezykowe.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "tlumaczenie"))
import przygotuj_paczki as pp

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALAZ = BIBLIOTEKA / "orzeczenia" / "europejski-trybunal-praw-czlowieka"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-etpcz-warianty-jezykowe")
DO_PRZEKLADU = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/tlumaczenia/ETPCZ-JEZYKI-TRZECIE.tsv")
PISMA = {"uk-ru": re.compile(r"[Ѐ-ӿ]"), "ka": re.compile(r"[Ⴀ-ჿ]"),
         "hy": re.compile(r"[԰-֏]"), "el": re.compile(r"[Ͱ-Ͽ]")}
LACINSKIE = {"az": re.compile(r"[əğışƏĞİŞ]"), "ro": re.compile(r"[ășțĂȘȚ]"), "hu": re.compile(r"[őűŐŰ]"),
             "cs": re.compile(r"[řůěŘŮĚ]")}
URZEDOWE = {"en", "fr", "pl"}


def tresc(sciezka: Path) -> str:
    t = sciezka.read_text(encoding="utf-8", errors="replace")
    return t.split("\nTreść:", 1)[-1].split("\nTreść oryginalna (", 1)[0]


def jezyk(t: str) -> str:
    probka = t[:20000]
    if probka.lstrip().startswith("Treści nie ma u źródła"):
        return "brak"
    litery = sum(c.isalpha() for c in probka) or 1
    for nazwa, w in PISMA.items():
        if len(w.findall(probka)) > 0.3 * litery:
            return nazwa
    for nazwa, w in LACINSKIE.items():
        if len(w.findall(probka)) > 0.01 * litery:
            return nazwa
    licz = pp.jezyki(probka)
    if not licz:
        return "nieustalony"
    j, n = licz.most_common(1)[0]
    return j if n >= 10 else "nieustalony"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    jezyki = {p: jezyk(tresc(p)) for p in GALAZ.rglob("*.txt")}
    manifest, do_przekladu = [], []
    for p, j in sorted(jezyki.items()):
        if j in URZEDOWE or j in ("brak", "nieustalony"):
            continue
        sygn_data = re.match(r"(.+?_(?:\d{4}-\d{2}-\d{2}|bez-daty))", p.stem).group(1)
        rodzenstwo = [s for s in p.parent.glob(f"{sygn_data}*.txt") if s != p and jezyki.get(s) in URZEDOWE]
        wzgl = p.relative_to(BIBLIOTEKA)
        if not rodzenstwo:
            do_przekladu.append(f"{wzgl}\t{j}")
            print(f"zostaje\t{wzgl}\t{j}\tjedyny tekst tego orzeczenia")
            continue
        powod = f"przekład ({j}) orzeczenia, które leży obok: {rodzenstwo[0].name} ({jezyki[rodzenstwo[0]]})"
        print(f"zdjecie\t{wzgl}\t{powod}")
        if arg.wykonaj:
            kopia = ZDJETE / wzgl
            kopia.parent.mkdir(parents=True, exist_ok=True)
            os.rename(p, kopia)
            manifest.append(f"zdjecie\t{wzgl}\t{kopia}\t\t{powod}")
    DO_PRZEKLADU.write_text("\n".join(do_przekladu) + "\n", encoding="utf-8")
    if manifest:
        with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as f:
            f.write("\n".join(manifest) + "\n")
    print(f"zdjętych {len(manifest)}, do przekładu {len(do_przekladu)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
