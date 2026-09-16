#!/usr/bin/env python3
"""Odzysk znaku paragrafu, który OCR odczytał jako znak dolara.

Tesseract nie czyta „§" — oddaje go jako „$" albo jako cyfrę 8. W aktach
samorządów zawodowych dotyczy to 161 ze 177 plików NIA, a „§ 5" zapisane jako
„$ 5" jest nie do wyszukania.

To wada INNA niż pomyłka stron kodowych, którą naprawia `kodowanie_cp1250`.
Tam bajt odczytano wedle złej strony i podmiana jest odwracalna co do znaku.
Tu glif odczytano błędnie i pewności co do znaku nie ma — stąd reguła wyłącznie
kontekstowa i rejestr cofnięcia.

REGUŁA (wedle rozstrzygnięcia Koordynatora; kodu biegu 123 Dziennika Ustaw nie
było w drzewie w chwili pisania, więc jest napisana z jego opisu, nie skopiowana):

  * „$" zamienia się na „§" WYŁĄCZNIE w pozycji oznaczenia jednostki: na początku
    wiersza albo po kropce kończącej zdanie;
  * po znaku musi stać spacja i liczba, ewentualnie z literą („§ 12", „§ 3a");
  * nigdy w środku zdania i nigdy bez następującej liczby.

W polskim akcie prawnym kwotę zapisuje się „USD" albo słownie, więc znak dolara
w tej pozycji jest praktycznie niemożliwy. Wszystko poza tą pozycją zostaje
nietknięte — także „$" w środku zdania, który bywa prawdziwym odwołaniem do kwoty.

Cyfry 8 czytanej zamiast „§" ten bieg NIE rusza. „81." na początku wiersza bywa
i paragrafem pierwszym, i punktem osiemdziesiątym pierwszym, a rozstrzygnąć tego
bez treści sąsiedztwa nie sposób. Takie wiersze idą na listę do przeglądu.

Użycie:
    python3 baza/czyszczenie/paragraf_z_dolara.py --galaz SamorzadZaw/nia --sucho
    python3 baza/czyszczenie/paragraf_z_dolara.py --galaz SamorzadZaw/nil
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
BIEG = os.environ.get("BIEG", "paragraf-z-dolara-20260916")
COFNIECIE = KORZEN / "baza" / "robocze" / BIEG
RAPORT = KORZEN / "kontrola" / "paragraf-z-dolara.tsv"

# Pozycja oznaczenia jednostki: początek wiersza albo koniec zdania, potem „$",
# spacja (co najmniej jedna) i liczba, ewentualnie z literą.
R_PODMIANA = re.compile(r"(?m)(?P<przed>^[ \t]*|(?<=[.!?])[ \t]+)\$(?P<po>[ \t]+\d+[a-zA-Z]?\b)")
# Wiersz, w którym cyfra 8 stoi w pozycji oznaczenia jednostki — do przeglądu,
# nie do podmiany.
R_OSIEM = re.compile(r"(?m)^[ \t]*8[ \t]*\d{0,2}[a-zA-Z]?[.)][ \t]")


def podmien(tekst: str) -> tuple[str, int]:
    ile = 0

    def zamien(m):
        nonlocal ile
        ile += 1
        return f"{m['przed']}§{m['po']}"

    return R_PODMIANA.sub(zamien, tekst), ile


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--galaz", required=True, help="np. SamorzadZaw/nia")
    ap.add_argument("--sucho", action="store_true")
    ap.add_argument("--probka", type=int, default=0,
                    help="wypisz tyle podmian z kontekstem do obejrzenia")
    a = ap.parse_args()

    kat = SKLAD / a.galaz
    if not kat.is_dir():
        print(f"brak gałęzi: {kat}", file=sys.stderr)
        return 1
    pliki = sorted(kat.rglob("*.txt"))
    COFNIECIE.mkdir(parents=True, exist_ok=True)

    liczniki = {"plikow": len(pliki), "zmienione": 0, "podmian": 0,
                "dolar_poza_pozycja": 0, "osiem_do_przegladu": 0}
    pokazane = 0
    with RAPORT.open("a", encoding="utf-8") as raport:
        for p in pliki:
            tekst = p.read_text(encoding="utf-8", errors="replace")
            nowy, ile = podmien(tekst)
            liczniki["dolar_poza_pozycja"] += nowy.count("$")
            liczniki["osiem_do_przegladu"] += len(R_OSIEM.findall(nowy))
            if not ile:
                continue
            liczniki["zmienione"] += 1
            liczniki["podmian"] += ile
            if pokazane < a.probka:
                for m in R_PODMIANA.finditer(tekst):
                    if pokazane >= a.probka:
                        break
                    od = max(0, m.start() - 45)
                    print(f"  {p.name}\n    przed: …{tekst[od:m.end() + 45]!r}"
                          f"\n    po   : …{nowy[od:m.end() + 46]!r}")
                    pokazane += 1
            raport.write(f"{p.relative_to(SKLAD)}\t{ile}\t{nowy.count('$')}\n")
            if not a.sucho:
                shutil.copy2(p, COFNIECIE / p.name)
                p.write_text(nowy, encoding="utf-8")

    print(f"{time.strftime('%F %T')} {a.galaz} · {liczniki}", flush=True)
    print(f"rejestr cofnięcia: {COFNIECIE} · raport: {RAPORT}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
