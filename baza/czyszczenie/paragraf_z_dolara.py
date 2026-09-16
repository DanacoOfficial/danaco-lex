#!/usr/bin/env python3
"""Odzysk znaku paragrafu, który OCR odczytał jako znak dolara.

Tesseract nie czyta „§" — oddaje go jako „$" albo jako cyfrę 8. W aktach
samorządów zawodowych dotyczy to 161 ze 177 plików NIA, a „§ 5" zapisane jako
„$ 5" jest nie do wyszukania.

To wada INNA niż pomyłka stron kodowych, którą naprawia `kodowanie_cp1250`.
Tam bajt odczytano wedle złej strony i podmiana jest odwracalna co do znaku.
Tu glif odczytano błędnie i pewności co do znaku nie ma — stąd reguła wyłącznie
kontekstowa i rejestr cofnięcia.

REGUŁA — wzięta z biegu 123 Dziennika Ustaw (`.narzedzia/ocr/bin/ocr_akt.py`,
commit b507c72), nie pisana od nowa. Trzy jego wzorce dotyczące znaku dolara:

  * „$" na początku wiersza przed cyfrą albo liczbą rzymską;
  * „$" przed liczbą w dowolnym miejscu, ale NIE po liczbie — dzięki temu „45$"
    i „100 $" zostają nietknięte, a „w trybie $ 36 ust. 1" naprawia się;
  * „ę" na początku wiersza przed numerem jednostki — ten sam błąd odczytu glifu.

Z jego zestawu NIE bierzemy wzorca na cyfrę 8 i literę S w tej pozycji. „81."
bywa i paragrafem pierwszym, i punktem osiemdziesiątym pierwszym, a rozstrzygnąć
tego bez treści sąsiedztwa nie sposób — rozstrzygnięcie Koordynatora.

Podstawą rozszerzenia poza samą pozycję początku wiersza jest pomiar na NIA:
wśród 392 znaków dolara, których nie ruszała reguła wąska, nie było ANI JEDNEJ
prawdziwej kwoty — 180 stało przed „ust./pkt/lit.", 129 to „$1." bez spacji,
77 to odwołania w środku zdania, 6 to śmieci OCR.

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

# Wzorce biegu 123, bez tego na cyfrę 8 i literę S.
sys.path.insert(0, str(KORZEN / ".narzedzia" / "ocr" / "bin"))
import ocr_akt                                                      # noqa: E402

NA_OSMIU = re.compile(r"\[§8S\]")
PODMIANY = [(w, z) for w, z in ocr_akt.NAPRAWY
            if z == "§ " and not NA_OSMIU.search(w.pattern)]
# Wiersz, w którym cyfra 8 stoi w pozycji oznaczenia jednostki — do przeglądu,
# nie do podmiany.
R_OSIEM = re.compile(r"(?m)^[ \t]*8[ \t]*\d{0,2}[a-zA-Z]?[.)][ \t]")


def podmien(tekst: str) -> tuple[str, int]:
    ile = 0
    for wzor, znak in PODMIANY:
        tekst, n = wzor.subn(znak, tekst)
        ile += n
    return tekst, ile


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
                for wzor, _ in PODMIANY:
                    for m in wzor.finditer(tekst):
                        if pokazane >= a.probka:
                            break
                        od = max(0, m.start() - 55)
                        print(f"  {p.name}\n    przed: …{tekst[od:m.end() + 30]!r}")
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
