#!/usr/bin/env python3
"""Opis drzewa składu `zrodla/` liczony z dysku — do `ewidencja/DRZEWO.md`.

Dla każdej kategorii najwyższego poziomu: liczba plików, objętość, rozszerzenia i podkatalogi drugiego poziomu.
Na końcu kontrola zasady składu: pliki inne niż `.txt` w `zrodla/` (poza kwarantanną) są wymienione z nazwy.

    python3 kontrola/drzewo_zrodel.py
"""
from __future__ import annotations

import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
ZRODLA = KORZEN / "zrodla_biblioteka"
WYNIK = KORZEN / "dokumentacja" / "DRZEWO-BIBLIOTEKI.md"
OPISY = {
    "akty": "akty prawne wedle publikatora i roku: `<publikator>_<rok>_<pozycja>.txt`",
    "orzeczenia": "orzeczenia wedle instancji i roku: `<sygnatura>_<data>_<DanacoLex>.txt` z tezami i autotezami; obok resztki kanałów (paczki z rekordami spoza bazy)",
    "komentarze": "komentarze do przepisów wedle aktu: `art-<nr>_<autor>_<DanacoLex>.txt`",
    "linie-orzecznicze": "linie orzecznicze redakcji wedle dziedziny",
    "interpretacje-podatkowe": "interpretacje podatkowe wedle roku: `<sygnatura>_<data>_<DanacoLex>.txt` (eureka 1982–2016 bez numeru)",
    "wzory-pism": "wzory pism wedle zbioru: `<nr>_<tytuł>.txt`",
    "pismiennictwo": "pozostałe piśmiennictwo: zbiory otwarte, Legalis, surowiec autotez GPU (poza bazą), tezy urzędowe Portalu MS",
    "kwarantanna": "pliki odłożone: wadliwe, zastąpione, cudze pod numerem pozycji",
    "poza-baza": "materiał kanałów pobierania spoza składu: teksty ujednolicone, półprodukty (do decyzji Operatora)",
}


def gb(n: int) -> str:
    return f"{n / 1e9:.1f} GB".replace(".", ",")


def liczba(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def main() -> int:
    wiersze = ["# Drzewo składu źródeł — Danaco LEX\n",
               (f"Stan na {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC, policzony z dysku "
                "(`kontrola/drzewo_zrodel.py`). Zasada: w `zrodla/` wyłącznie dokumenty `.txt`; wykazy w `ewidencja/`.\n"),
               "| Kategoria | Plików | Objętość | Zawartość |", "|---|---:|---:|---|"]
    obce = []
    szczegoly = {}
    for kat in sorted(p for p in ZRODLA.iterdir() if p.is_dir()):
        plikow, bajtow, rozsz, drugi = 0, 0, Counter(), defaultdict(int)
        for katalog, _, pliki in os.walk(kat):
            for n in pliki:
                s = Path(katalog) / n
                plikow += 1
                bajtow += s.stat().st_size
                rozsz[s.suffix.lower() or "(brak)"] += 1
                rel = s.relative_to(kat).parts
                drugi[rel[0] if len(rel) > 1 else "(bezpośrednio)"] += 1
                if s.suffix.lower() != ".txt" and kat.name != "kwarantanna":
                    obce.append(str(s.relative_to(KORZEN)))
        wiersze.append(f"| `{kat.name}/` | {liczba(plikow)} | {gb(bajtow)} | {OPISY.get(kat.name, '—')} |")
        szczegoly[kat.name] = (rozsz, drugi)
    for nazwa, (rozsz, drugi) in szczegoly.items():
        wiersze += ["", f"## `{nazwa}/`", "", "Rozszerzenia: " + ", ".join(f"{k} {liczba(v)}" for k, v in rozsz.most_common()), ""]
        wiersze += [f"- `{k}/` — {liczba(v)}" for k, v in sorted(drugi.items(), key=lambda x: -x[1])[:40]]
        if len(drugi) > 40:
            wiersze.append(f"- … i {len(drugi) - 40} dalszych")
    wiersze += ["", "## Kontrola zasady składu", ""]
    wiersze.append(f"Plików innych niż `.txt` poza kwarantanną: **{len(obce)}**.")
    wiersze += [f"- `{o}`" for o in obce[:50]]
    WYNIK.write_text("\n".join(wiersze) + "\n", encoding="utf-8")
    print(f"zapisano {WYNIK}; plików spoza .txt: {len(obce)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
