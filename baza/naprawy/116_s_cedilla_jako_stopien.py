#!/usr/bin/env python3
"""„ş” w miejscu znaku stopnia po liczbie („20şC”, „16ş42'”, „obrót o 360ş”) — Dz.U., dzienniki wojewódzkie, UE.

Przegląd „ş” w składzie aktów 19.09.2026 (przy naprawie 114): w Dz.U. 2015–2021 i kilku innych dziennikach krój PDF
oddaje znak stopnia „°” jako „ş” — 296 wystąpień w 74 plikach. Reszta „ş” poza dziennikami wojewódzkimi to nazwy
i wyrazy rumuńskie w umowach i aktach UE („Timişoara”, „Bucureşti”), których naprawa nie rusza.

Reguła: „ş” zaraz po cyfrze, a przed „C”, apostrofem, odstępem, znakiem przestankowym albo końcem wiersza → „°”.
Stary plik do `zrodla/kwarantanna/2026-09-19-s-cedilla-stopien/` (z zachowaniem ścieżki pod `zrodla/akty`), nazwy
zmienionych plików na wyjściu — bazę wyrównują naprawy 85 (Dz.U., M.P.), 86 (dzienniki wojewódzkie) i 103 (UE).

    python-lex baza/naprawy/116_s_cedilla_jako_stopien.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
AKTY = KORZEN / "zrodla" / "akty"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-s-cedilla-stopien"
RG = "/danaco/programy/narzedzia/rg"
RX_STOPIEN = re.compile(r"(?<=\d)ş(?=\s*C\b|['′’\"]|[\s,.;:)/-]|$)", re.MULTILINE)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    # rg kończy się kodem 1, gdy nic nie znajdzie — to nie błąd
    pliki = subprocess.run([RG, "-l", "[0-9]ş", str(AKTY)], capture_output=True, text=True, check=False).stdout.split()
    zmian = 0
    for sciezka in sorted(Path(p) for p in pliki):
        tekst = sciezka.read_text(encoding="utf-8")
        nowy, n = RX_STOPIEN.subn("°", tekst)
        if not n:
            continue
        zmian += n
        print(f"{sciezka.relative_to(KORZEN)}\t{n}")
        if w.wykonaj:
            cel = KWARANTANNA / sciezka.relative_to(AKTY)
            cel.parent.mkdir(parents=True, exist_ok=True)
            if not cel.exists():
                os.rename(sciezka, cel)
            sciezka.write_text(nowy, encoding="utf-8")
    print(f"zamian: {zmian}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
