#!/usr/bin/env python3
"""Przeniesienie tekstow z przechowalni pobierania do skladu jednolitego.

Bieg pobierania (`maz_tekst.js`) zapisuje wyciag do
`zrodla/01-akty-prawne/lokalne-tekst/<woj>/<rok>/<pozycja>.txt`, a ladowacz
prawa miejscowego czyta wylacznie ze skladu
`zrodla/00-tekst-jednolity/DzUrzWoj/<woj>/<rok>/DzUrzWoj-<woj>_<rok>_<pozycja>.txt`.
Bez tego kroku pobrany tekst nigdy nie trafia do bazy.

Przeniesienie, nie kopia: przechowalnia jest przejsciowa, a bieg pobierania
pomija pozycje lezace juz w skladzie, wiec pusty katalog nie powoduje
ponownego pobrania. Plik juz obecny w skladzie zostaje nietkniety —
skladu nie nadpisujemy.
"""
from __future__ import annotations

import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
PRZECHOWALNIA = KORZEN / "zrodla" / "01-akty-prawne" / "lokalne-tekst"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "DzUrzWoj"
PROG_ZNAKOW = 40


def main() -> int:
    woj_wybrane = set(sys.argv[1:])
    przeniesione = zastane = krotkie = 0
    for kat_woj in sorted(PRZECHOWALNIA.iterdir()):
        if not kat_woj.is_dir() or (woj_wybrane and kat_woj.name not in woj_wybrane):
            continue
        for kat_rok in sorted(kat_woj.iterdir()):
            if not kat_rok.is_dir():
                continue
            cel_rok = SKLAD / kat_woj.name / kat_rok.name
            for plik in sorted(kat_rok.glob("*.txt")):
                # `_puste.txt` to wykaz pozycji bez tresci, nie akt.
                if plik.name.startswith("_"):
                    continue
                if plik.stat().st_size < PROG_ZNAKOW:
                    krotkie += 1
                    continue
                cel = cel_rok / f"DzUrzWoj-{kat_woj.name}_{kat_rok.name}_{plik.name}"
                if cel.exists():
                    plik.unlink()
                    zastane += 1
                    continue
                cel_rok.mkdir(parents=True, exist_ok=True)
                plik.replace(cel)
                przeniesione += 1
    print(f"przeniesione {przeniesione} · zastane w skladzie {zastane} · "
          f"za krotkie {krotkie}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
