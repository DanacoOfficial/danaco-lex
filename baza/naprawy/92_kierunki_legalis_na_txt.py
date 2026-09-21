#!/usr/bin/env python3
"""„Kierunki orzecznicze" Legalis z `.md` na `.txt` — zmiana samego formatu, w tym samym miejscu.

W `zrodla/` mają być wyłącznie pliki `.txt`. 1 053 pliki `.md` w `pismiennictwo/komentarze/zrodlowe/legalis/
rozpakowane/kierunki/` mają nagłówek Markdown („# tytuł", „- documentId:", „- pobrano:", „---") i tekst.
Nowy plik: metryczka „Tytuł:", „Identyfikator Legalis:", „Pobrano:", pusty wiersz, „Treść:", tekst bez zmian.
Plik `.md` idzie do kosza dopiero po zapisaniu `.txt` i sprawdzeniu, że tekst przeszedł w całości.
Pliki zostają poza kategoriami repozytorium: nie są w bazie, a prawo do ich publikacji rozstrzyga Operator.

    python-lex baza/naprawy/92_kierunki_legalis_na_txt.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
KATALOG = KORZEN / "zrodla" / "pismiennictwo" / "komentarze" / "zrodlowe" / "legalis" / "rozpakowane" / "kierunki"
RX_NAGLOWEK = re.compile(r"\A# (?P<tytul>.*)\n\n- documentId: (?P<id>.*)\n- pobrano: (?P<pobrano>.*)\n\n---\n\n", re.DOTALL)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    zrobione, pominiete = 0, []
    for md in sorted(KATALOG.glob("*.md")):
        zrodlo = md.read_text(encoding="utf-8")
        m = RX_NAGLOWEK.match(zrodlo)
        cel = md.with_suffix(".txt")
        if not m or cel.exists():
            pominiete.append(md.name)
            continue
        tresc = zrodlo[m.end():]
        nowy = f"Tytuł: {m['tytul']}\nIdentyfikator Legalis: {m['id']}\nPobrano: {m['pobrano']}\n\nTreść:\n{tresc}"
        if w.wykonaj:
            cel.write_text(nowy, encoding="utf-8")
            if cel.read_text(encoding="utf-8").endswith(tresc):
                subprocess.run(["/danaco/programy/bin/rm", str(md)], check=True)
        zrobione += 1
    print(f"przerobionych: {zrobione}, pominiętych (inny nagłówek albo .txt już jest): {len(pominiete)} {pominiete[:5]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
