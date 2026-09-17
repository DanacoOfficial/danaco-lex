#!/usr/bin/env python3
"""Odczyt PDF pojedynczego aktu do postaci, ktora czyta ladowacz nadzoru.

Pobieracz zapisuje akt oddany jako PDF w dwoch plikach: `NNNNN.pdf` i odczyt
`NNNNN.txt`. Ladowacz siega wylacznie po `<rok>/<pozycja>.html`, wiec odczyt
lezal nietkniety. Przepisujemy go w ten sam ksztalt, ktory daje rozcinanie
ksiag — jeden akapit na wiersz — i wtedy PDF nie jest juz do niczego potrzebny.

    python3 pozyskiwanie/nadzorcze-rio/tekst_na_html.py
"""
from __future__ import annotations

import glob
import os
import subprocess

ZRODLA = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne"
KOSZ = "/danaco/programy/bin/rm"
PROG = 200


def main() -> None:
    zapisane = puste = zdjete = 0
    for dzial in ("nadzorcze", "rio"):
        for txt in sorted(glob.glob(os.path.join(ZRODLA, dzial, "*", "*", "*.txt"))):
            if os.sep + "_ksiegi" + os.sep in txt:
                continue
            cel, pdf = txt[:-4] + ".html", txt[:-4] + ".pdf"
            if not os.path.exists(cel):
                with open(txt, encoding="utf-8", errors="replace") as f:
                    tresc = f.read().strip()
                if len(tresc) < PROG:
                    puste += 1
                    continue
                with open(cel + ".tmp", "w", encoding="utf-8") as f:
                    f.write("<html><head><meta charset='UTF-8'></head><p>"
                            + tresc.replace("\n", "</p><p>") + "</p>")
                os.replace(cel + ".tmp", cel)
                zapisane += 1
            # Tresc jest juz odczytana i zapisana — PDF nie wnosi nic wiecej.
            if os.path.exists(pdf) and os.path.exists(cel):
                subprocess.run([KOSZ, pdf], check=False)
                zdjete += 1
    print(f"przepisanych: {zapisane}   za krotkich: {puste}   PDF zdjetych: {zdjete}")


if __name__ == "__main__":
    main()
