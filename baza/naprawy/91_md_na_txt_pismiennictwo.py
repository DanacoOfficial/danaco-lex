#!/usr/bin/env python3
"""Pliki `.md` w składzie piśmiennictwa na `.txt` w tym samym miejscu — zasada „w zrodla/ wyłącznie .txt".

Dotyczy surowca autotez (`zrodla/pismiennictwo/tezy/autotezy-gpu/`, `tezy/autotezy/`): tez z maszyn GPU i z modelu
pan-paragraf, których nie wczytano do bazy, bo kontrola z 06.09.2026 wykazała w nich halucynacje
(ewidencja/pismiennictwo/tezy/autotezy-gpu/METRYKA.md). To surowiec, nie tezy do plików orzeczeń — zostaje jako
źródło, ale w postaci tekstowej. Zamiana jest wyłącznie formalna: nagłówki `#`, pogrubienia `**`, cytaty `>`
i kreski `---` tracą znaczniki, wypunktowanie `- klucz: wartość` staje się wierszem `klucz: wartość`; treść bez zmian.
Plik `.md` po zapisaniu `.txt` idzie do kosza (`/danaco/programy/bin/rm`).

    python3 baza/naprawy/91_md_na_txt_pismiennictwo.py KATALOG [KATALOG …] [--wykonaj]
"""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

RX_NAGLOWEK = re.compile(r"^#{1,6}\s+")
RX_PUNKT = re.compile(r"^- (?=[^\s:]+(?: [^\s:]+)*:)")
RX_CYTAT = re.compile(r"^>\s?")


def na_tekst(md: str) -> str:
    wiersze = []
    for w in md.split("\n"):
        if w.strip() == "---":
            wiersze.append("")
            continue
        w = RX_CYTAT.sub("", RX_PUNKT.sub("", RX_NAGLOWEK.sub("", w)))
        wiersze.append(w.replace("**", ""))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(wiersze)).strip() + "\n"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("katalogi", type=Path, nargs="+")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    zrobione, konflikty = [], 0
    for katalog in w.katalogi:
        for md in sorted(katalog.rglob("*.md")):
            txt = md.with_suffix(".txt")
            if txt.exists():
                konflikty += 1
                continue
            if w.wykonaj:
                with txt.open("x", encoding="utf-8") as f:
                    f.write(na_tekst(md.read_text(encoding="utf-8")))
            zrobione.append(str(md))
    print(f"plików .md: {len(zrobione)}; konfliktów (jest już .txt): {konflikty}")
    if w.wykonaj:
        for i in range(0, len(zrobione), 2000):
            subprocess.run(["/danaco/programy/bin/rm", *zrobione[i:i + 2000]], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
