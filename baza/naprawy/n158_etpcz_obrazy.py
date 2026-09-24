#!/usr/bin/env python3
"""Naprawa 158: orzeczenia ETPCz, w których treść niesie obrazy stron zapisane w base64.

HUDOC podał jedenaście pozycji jako obrazy stron (`<img src="data:image/png;base64,…">`) —
to skany przekładu ukraińskiego, nie tekst. Biblioteka niesie tekst, więc:

- plik z tekstem obok obrazów — znaczniki obrazów znikają, tekst zostaje bez zmian;
- plik z samymi obrazami, gdy ta sama sprawa i data ma w gałęzi plik z tekstem — to wariant
  językowy tego samego orzeczenia: schodzi z biblioteki (zasada 1: jeden dokument, jeden plik);
- plik z samymi obrazami bez takiego rodzeństwa — treść dostaje zdanie o braku tekstu u źródła;
  metryczka (sygnatura, data, numer DanacoLex) zostaje.

Każdy oryginał — z obrazami — leży w katalogu zdjętych (zasada 7).

    python-lex baza/naprawy/n158_etpcz_obrazy.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALAZ = BIBLIOTEKA / "orzeczenia" / "europejski-trybunal-praw-czlowieka"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-etpcz-obrazy")
W_OBRAZ = re.compile(r'<img\b[^>]*src="data:image/[a-z]+;base64,[^"]*"[^>]*>\s*', re.IGNORECASE)
BRAK_TEKSTU = ("Treści nie ma u źródła — źródło podało tę pozycję wyłącznie jako obrazy stron "
               "przekładu ukraińskiego, bez tekstu.")


def rodzenstwo_z_tekstem(sciezka: Path) -> list[Path]:
    sygn_data = re.match(r"(.+?_(?:\d{4}-\d{2}-\d{2}|bez-daty))", sciezka.stem).group(1)
    wynik = []
    for kandydat in sciezka.parent.glob(f"{sygn_data}*.txt"):
        if kandydat == sciezka:
            continue
        tekst = kandydat.read_text(encoding="utf-8", errors="replace")
        tresc = W_OBRAZ.sub("", tekst.split("\nTreść:", 1)[-1]).strip()
        if len(tresc) >= 2000:
            wynik.append(kandydat)
    return wynik


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    manifest = []
    for sciezka in sorted(GALAZ.rglob("*.txt")):
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
        if "data:image/" not in tekst:
            continue
        glowa, znacznik, tresc = tekst.partition("\nTreść:")
        bez_obrazow = W_OBRAZ.sub("", tresc)
        wzgl = sciezka.relative_to(BIBLIOTEKA)
        kopia = ZDJETE / wzgl
        if len(bez_obrazow.strip()) >= 200:
            rodzaj, nowy = "zmiana", glowa + znacznik + bez_obrazow
            powod = "znaczniki obrazów base64 zdjęte, tekst bez zmian"
        else:
            rodzenstwo = rodzenstwo_z_tekstem(sciezka)
            if rodzenstwo:
                rodzaj, nowy = "zdjecie", None
                powod = f"same obrazy przekładu ukraińskiego; tekst tego orzeczenia: {rodzenstwo[0].name}"
            else:
                rodzaj, nowy = "zmiana", glowa + znacznik + "\n" + BRAK_TEKSTU + "\n"
                powod = "same obrazy przekładu ukraińskiego, tekstu tego orzeczenia w bibliotece nie ma"
        print(f"{rodzaj}\t{wzgl}\t{powod}")
        if not arg.wykonaj:
            continue
        kopia.parent.mkdir(parents=True, exist_ok=True)
        if rodzaj == "zdjecie":
            os.rename(sciezka, kopia)
        else:
            shutil.copy2(sciezka, kopia)
            tymczasowy = ZDJETE / f".{sciezka.name}.tmp"
            tymczasowy.write_text(nowy, encoding="utf-8")
            shutil.copymode(sciezka, tymczasowy)
            os.replace(tymczasowy, sciezka)
        manifest.append(f"{rodzaj}\t{wzgl}\t{kopia}\t{wzgl if nowy else ''}\t{powod}")
    if manifest:
        ZDJETE.mkdir(parents=True, exist_ok=True)
        with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as f:
            f.write("\n".join(manifest) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
