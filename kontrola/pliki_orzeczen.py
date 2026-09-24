#!/usr/bin/env python3
"""Zgodność składu orzeczeń z bazą: jeden plik na każde orzeczenie główne, żadnego pliku dubletu, nazwa wedle bazy.

Liczy z dysku (`zrodla_biblioteka/orzeczenia/<instancja>/<rok>/…_<DanacoLex>.txt`, katalogi instancji z naprawy 68) i z bazy
(`orzecznictwo.orzeczenie`). Wynik: `ewidencja/orzeczenia/PLIKI.tsv` (DanacoLex → plik) i liczby na wyjściu:
  brak-pliku        — orzeczenie główne bez pliku,
  plik-dubletu      — plik orzeczenia, które jest dubletem,
  plik-spoza-bazy   — numer z nazwy pliku nie istnieje w bazie,
  wiele-plikow      — ten sam numer w kilku plikach,
  nazwa-niezgodna   — plik jest, ale nazwa (sygnatura, data, instancja) różni się od tej, którą da baza.
Kod wyjścia 1, gdy którakolwiek liczba poza „zgodny” jest niezerowa.

    python-lex kontrola/pliki_orzeczen.py [--wykaz-bledow PLIK]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
from collections import Counter, defaultdict
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[1]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
_spec = importlib.util.spec_from_file_location(
    "orzeczenia_do_biblioteki", KORZEN / "baza" / "biblioteka" / "orzeczenia_do_biblioteki.py")
n68 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n68)
WYKAZ = miejsca.roboczy("orzeczenia", "PLIKI.tsv")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykaz-bledow", type=Path)
    w = a.parse_args()
    pliki: dict[int, list[Path]] = defaultdict(list)
    for katalog, _ in n68.INSTANCJE.values():
        korzen = n68.SKLAD / katalog
        if not korzen.is_dir():
            continue
        for rok in os.scandir(korzen):
            for wpis in os.scandir(rok.path):
                nr = wpis.name.rsplit("_", 1)[-1].removesuffix(".txt")
                if nr.isdigit():
                    pliki[int(nr)].append(Path(wpis.path))
    liczby, bledy = Counter(), []
    with psycopg.connect(n68.DSN) as c:
        c.read_only = True
        with c.cursor(name="orz") as k:
            k.itersize = 50000
            k.execute("SELECT nr, sygnatura, data_orzeczenia, organ, duplikat_do FROM orzecznictwo.orzeczenie")
            widziane = set()
            with WYKAZ.open("w", encoding="utf-8") as wykaz:
                for nr, syg, data, organ, dup in k:
                    widziane.add(nr)
                    lista = pliki.get(nr, [])
                    if dup is not None:
                        if lista:
                            liczby["plik-dubletu"] += len(lista)
                            bledy += [f"plik-dubletu\t{nr}\t{p.relative_to(KORZEN)}" for p in lista]
                        continue
                    if not lista:
                        liczby["brak-pliku"] += 1
                        bledy.append(f"brak-pliku\t{nr}\t{n68.sciezka(nr, syg, data, organ).relative_to(KORZEN)}")
                        continue
                    if len(lista) > 1:
                        liczby["wiele-plikow"] += 1
                        bledy += [f"wiele-plikow\t{nr}\t{p.relative_to(KORZEN)}" for p in lista]
                    oczekiwany = n68.sciezka(nr, syg, data, organ)
                    if oczekiwany not in lista:
                        liczby["nazwa-niezgodna"] += 1
                        bledy.append(f"nazwa-niezgodna\t{nr}\t{lista[0].relative_to(KORZEN)}\t{oczekiwany.relative_to(KORZEN)}")
                    else:
                        liczby["zgodny"] += 1
                    wykaz.write(f"{nr}\t{lista[0].relative_to(KORZEN)}\n")
    for nr in set(pliki) - widziane:
        liczby["plik-spoza-bazy"] += len(pliki[nr])
        bledy += [f"plik-spoza-bazy\t{nr}\t{p.relative_to(KORZEN)}" for p in pliki[nr]]
    for k_, v in sorted(liczby.items()):
        print(f"{k_:18s} {v:>9}")
    if w.wykaz_bledow:
        w.wykaz_bledow.write_text("".join(f"{b}\n" for b in bledy), encoding="utf-8")
    return 1 if any(v for k_, v in liczby.items() if k_ != "zgodny") else 0


if __name__ == "__main__":
    raise SystemExit(main())
