#!/usr/bin/env python3
"""Ręczne przepisania aktów ze skanów (kanał `przepisane`, 438 aktów Dz.U. 1918–1939) w miejsce OCR-u w składzie.

Weryfikator kanałów (19.09.2026): część plików składu starych Dz.U. jest gorsza od kanału — OCR skanu z żywymi
paginami, sąsiednimi pozycjami ze wspólnej strony (DzU_1924_407 zaczyna się końcem poz. 406) i krzakami, a w kanale
`zrodla/poza-baza/kanaly/akty-prawne/przepisane` leży tekst tych samych wydań przepisany ze skanu ogłoszenia
urzędowego, z odnotowanymi poprawkami i sprawdzeniem na obrazach stron (pole `uwagi`). Zasada składu: sposób
wykonania tekstu nie ma znaczenia, liczy się wydanie — więc lepszy tekst tego samego wydania zastępuje gorszy.
Plik: preambuła, jednostki (oznaczenie tylko, gdy stoi w druku), podpisy, załączniki — bez metadanych przepisania.
Stary plik do `zrodla/kwarantanna/2026-09-19-przepisane-zamiast-ocr/`, wpis do `ewidencja/akty/POCHODZENIE-v2.tsv`,
plik json (z uwagami przepisującego) do `ewidencja/akty/przepisane/`.

    python-lex baza/naprawy/101_przepisane_do_skladu.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
KANAL = KORZEN / "zrodla" / "poza-baza" / "kanaly" / "akty-prawne" / "przepisane"
AKTY = KORZEN / "zrodla" / "akty"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-przepisane-zamiast-ocr"
EWIDENCJA = ROBOCZE / "akty" / "przepisane"
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
RX = re.compile(r"^(DU|MP)_(\d{4})_(\d+)\.json$")


# Oznaczenie jednostki trafia do pliku tylko wtedy, gdy stoi w druku (artykuł, paragraf, rozdział); opisy nadane
# przez przepisującego („Akt ratyfikacyjny — wstęp”) i tytuł redakcyjny (`nazwa`) nie są tekstem wydania.
RX_OZNACZENIE_DRUKU = re.compile(r"^(Art\.|Artykuł|§|Rozdział|Dział|Część|Article|Artikel|Punkt|Ust\.)", re.IGNORECASE)


def tekst_aktu(d: dict) -> str:
    czesci = [d.get("preambula") or ""]
    for j in d.get("jednostki") or []:
        oznaczenie, tresc = (j.get("oznaczenie") or "").strip(), (j.get("tekst") or "").strip()
        z_druku = bool(oznaczenie) and RX_OZNACZENIE_DRUKU.match(oznaczenie) and not tresc.startswith(oznaczenie)
        czesci.append(f"{oznaczenie}\n{tresc}" if z_druku else tresc)
    czesci.append(d.get("podpisy") or "")
    for z in d.get("zalaczniki") or []:
        oznaczenie, tresc = (z.get("oznaczenie") or "").strip(), (z.get("tekst") or "").strip()
        czesci.append(f"{oznaczenie}\n{tresc}" if oznaczenie else tresc)
    return "\n\n".join(c.strip() for c in czesci if c and c.strip()) + "\n"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    zapisane = pominiete = 0
    for plik in sorted(KANAL.glob("*.json")):
        m = RX.match(plik.name)
        if not m:
            pominiete += 1
            continue
        kat = "DzU" if m[1] == "DU" else m[1]
        cel = AKTY / kat / m[2] / f"{kat}_{m[2]}_{m[3]}.txt"
        d = json.loads(plik.read_text(encoding="utf-8"))
        nowy = tekst_aktu(d)
        if len(nowy) < 200:
            print(f"za krótki tekst przepisania: {plik.name}")
            pominiete += 1
            continue
        zapisane += 1
        if not w.wykonaj:
            continue
        if cel.exists():
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            if not (KWARANTANNA / cel.name).exists():
                os.rename(cel, KWARANTANNA / cel.name)
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(nowy, encoding="utf-8")
        EWIDENCJA.mkdir(parents=True, exist_ok=True)
        os.rename(plik, EWIDENCJA / plik.name)
        with POCHODZENIE.open("a", encoding="utf-8") as p:
            p.write(f"{cel.name}\t{kat}\t{cel.relative_to(KORZEN)}\t{(EWIDENCJA / plik.name).relative_to(KORZEN)}"
                    f"\t101_przepisane_do_skladu\t{teraz}\tprzepisanie-ze-skanu\t{d.get('zrodlo', '')}\n")
    print(f"do składu: {zapisane}; pominięte: {pominiete}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
