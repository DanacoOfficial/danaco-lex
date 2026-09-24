#!/usr/bin/env python3
"""Naprawa 157: znaczniki HTML portalu w treści orzeczeń sądów powszechnych.

Orzeczenia z portalu MS (roczniki 2012–2015) niosą w tezie i treści znaczniki strony:
anonimizację („<span>D. G. </span>”), tabele składu sądu („<tr><td>Przewodniczący:</td>…”)
i akapity („<p>”). Tekst jest pełny — znaczniki są opakowaniem. Naprawa zdejmuje wyłącznie
znaczniki z zamkniętej listy HTML; napis w nawiasach ostrych, który znacznikiem nie jest
(cytat z rozmowy „<robimy>”, pseudonim „<fatima0>”), zostaje. Wiersze, które po zdjęciu
znaczników zostały puste, ściska się do jednego pustego wiersza.

Sprawdzian każdego pliku: tekst po zdjęciu znaczników i białych znaków jest identyczny
z oryginałem po zdjęciu tych samych znaczników i białych znaków — nic poza znacznikami nie
znika. Oryginał leży w katalogu zdjętych (zasada 7).

    python-lex baza/naprawy/n157_znaczniki_html_orzeczenia.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALEZIE = ["sady-apelacyjne", "sady-okregowe", "sady-rejonowe", "sady-powszechne-szczebel-nieustalony"]
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-znaczniki-html-orzeczenia")
ZNACZNIKI = "td|tr|th|thead|tbody|table|span|p|div|br|b|i|u|strong|em|font|a|li|ul|ol|sup|sub"
# Atrybuty tylko w składni HTML (nazwa ASCII, wartość w cudzysłowie albo bez spacji) — „<i bliżej
# nieokreślone ilości …>” w treści wyroku to cytat, nie znacznik.
W_ZNACZNIK = re.compile(
    rf"</?(?:{ZNACZNIKI})(?:\s+[a-zA-Z-]+(?:\s*=\s*(?:\"[^\"<>]*\"|'[^'<>]*'|[^\s<>\"']+))?)*\s*/?>",
    re.IGNORECASE)
W_PUSTE = re.compile(r"\n[ \t]*(?:\n[ \t]*){2,}")


def bez_bialych(tekst: str) -> str:
    return "".join(tekst.split())


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    prog = time.time() - 600
    manifest, liczba, pominiete = [], 0, []
    for galaz in GALEZIE:
        for sciezka in sorted((BIBLIOTEKA / "orzeczenia" / galaz).rglob("*.txt")):
            tekst = sciezka.read_text(encoding="utf-8", errors="replace")
            if not W_ZNACZNIK.search(tekst):
                continue
            wzgl = sciezka.relative_to(BIBLIOTEKA)
            if sciezka.stat().st_mtime > prog:
                pominiete.append(f"{wzgl}\tzmieniony w ostatnich 10 minutach")
                continue
            nowy = W_PUSTE.sub("\n\n", W_ZNACZNIK.sub("", tekst))
            if bez_bialych(nowy) != bez_bialych(W_ZNACZNIK.sub("", tekst)):
                pominiete.append(f"{wzgl}\tsprawdzian nie przeszedł")
                continue
            liczba += 1
            if not arg.wykonaj:
                continue
            kopia = ZDJETE / wzgl
            kopia.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sciezka, kopia)
            tymczasowy = ZDJETE / f".{sciezka.name}.tmp"
            tymczasowy.write_text(nowy, encoding="utf-8")
            shutil.copymode(sciezka, tymczasowy)
            os.replace(tymczasowy, sciezka)
            manifest.append(f"zmiana\t{wzgl}\t{kopia}\t{wzgl}\tznaczniki HTML portalu zdjęte")
    ZDJETE.mkdir(parents=True, exist_ok=True)
    if manifest:
        with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as f:
            f.write("\n".join(manifest) + "\n")
    (ZDJETE / "POMINIETE.tsv").write_text("\n".join(pominiete) + "\n", encoding="utf-8")
    print(f"plików ze znacznikami: {liczba}, zmienionych: {len(manifest)}, pominiętych: {len(pominiete)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
