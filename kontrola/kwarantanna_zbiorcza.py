#!/usr/bin/env python3
"""Zbiorczy wykaz materialu odlozonego poza sklad — ze wszystkich galezi naraz.

Prog 200 znakow niebialych obowiazuje w calym projekcie, ale kazda galaz
egzekwowala go osobno i odkladala odrzuty do wlasnego rejestru: prawo miejscowe
do `KWARANTANNA.tsv`, samorzady zawodowe do `do-przegladu.tsv` przy kazdym
samorzadzie, kolejne biegi do wlasnych katalogow `zrodla/kwarantanna/<bieg>/`.
Skutkiem bylo to, ze **nikt nie widzial calosci** — a pozycja odlozona i
niewidoczna niczym sie nie rozni od pozycji zgubionej.

Ten skrypt zbiera wszystkie rejestry w jeden wykaz i liczy je wedle powodu
i galezi. Niczego nie przenosi i nie kasuje — wylacznie pokazuje.

    python3 kontrola/kwarantanna_zbiorcza.py
"""
from __future__ import annotations

import collections
import csv
import sys
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna"
SAMORZADY = KORZEN / "zrodla" / "90-poza-baza" / "samorzady"
WYNIK = KORZEN / "kontrola" / "kwarantanna-zbiorcza.tsv"


def galaz_z_sciezki(s: str) -> str:
    for g in ("DzUrzWoj", "DzUrzUE", "DzUrzMin", "DzUrzCentr", "SamorzadZaw", "DzU", "MP"):
        if f"/{g}/" in s or s.startswith(f"{g}/"):
            return g
    return "nierozpoznana"


def main() -> int:
    wiersze: list[tuple[str, str, str, str]] = []

    plik = SKLAD / "KWARANTANNA.tsv"
    if plik.exists():
        with plik.open(encoding="utf-8") as f:
            for w in csv.reader(f, delimiter="\t"):
                if len(w) >= 2 and w[0] != "sciezka_zrodlowa":
                    wiersze.append(("skład: KWARANTANNA.tsv", galaz_z_sciezki(w[0]),
                                    w[1].split(":")[0], w[0]))

    for prz in sorted(SAMORZADY.glob("*/do-przegladu.tsv")):
        samorzad = prz.parent.name
        with prz.open(encoding="utf-8") as f:
            for i, w in enumerate(csv.reader(f, delimiter="\t")):
                if i == 0 or not w:
                    continue
                powod = next((p for p in w[1:] if p and not p.isdigit()), "bez-powodu")
                wiersze.append((f"samorządy: {samorzad}", "SamorzadZaw",
                                powod.split(":")[0], w[0]))

    for kat in sorted(p for p in KWARANTANNA.iterdir() if p.is_dir()):
        for f in kat.rglob("*"):
            if f.is_file() and f.suffix in (".txt", ".pdf"):
                wiersze.append((f"katalog: {kat.name}", galaz_z_sciezki(str(f)),
                                kat.name, str(f.relative_to(KORZEN))))

    WYNIK.write_text("rejestr\tgalaz\tpowod\tpozycja\n"
                     + "".join("\t".join(w) + "\n" for w in wiersze), encoding="utf-8")

    print(f"pozycji odlozonych poza sklad: {len(wiersze)}\n")
    print("wedle rejestru:")
    for k, n in collections.Counter(w[0] for w in wiersze).most_common():
        print(f"  {n:>6}  {k}")
    print("\nwedle galezi:")
    for k, n in collections.Counter(w[1] for w in wiersze).most_common():
        print(f"  {n:>6}  {k}")
    print("\nwedle powodu:")
    for k, n in collections.Counter(w[2] for w in wiersze).most_common(12):
        print(f"  {n:>6}  {k}")
    print(f"\nwykaz: {WYNIK}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
