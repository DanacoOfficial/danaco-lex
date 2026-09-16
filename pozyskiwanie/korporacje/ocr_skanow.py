#!/usr/bin/env python3
"""OCR skanów samorządów zawodowych — z bramką jakości przed wejściem do składu.

Wydawcy (NIL, NIA) wystawiają skany, a warstwa tekstowa, którą sami do nich
dokładają, gubi polskie znaki: „Powotuje sie Ogrodek Bioetyki", „szezegdlnosci".
Taki tekst jest gorszy niż jego brak — nie da się po nim szukać ani cytować.
Dlatego treść powstaje z własnego OCR (tesseract, model `pol`, 300 dpi), a przed
zapisem przechodzi sprawdzian.

Sprawdzian jakości — próg dobrany pomiarem na skanie uchwały NRA IX/1/2024:
nasz OCR ma udział znaków diakrytycznych 0,028, a zepsuty OCR wydawcy 0,000.
Polski tekst prawny bez diakrytyki nie istnieje, więc to ta miara rozstrzyga.
Tekst poniżej progu NIE wchodzi ani do składu, ani do bazy — idzie na listę do
przeglądu. Lepiej zostawić akt bez tekstu niż wpisać bełkot.

Skany PDF zostają na dysku. Nie są kasowane: to jedyny egzemplarz obrazu,
a lepszy model OCR da kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa.

Użycie:
    python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nia
    python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nil --rownolegle 20
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLA = KORZEN / "zrodla" / "90-poza-baza" / "samorzady"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "SamorzadZaw"

ROZDZIELCZOSC = 300
POLSKIE = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
PROG_ZNAKOW = 200
PROG_LITER = 0.60          # udział liter wśród znaków niebiałych
PROG_DIAKRYTYKI = 0.010    # udział polskich znaków wśród liter

R_NUMER_NIL = re.compile(r"^\s*(\d+)\s*/\s*(\d{2})\s*/\s*([IVXL]+)\s*$", re.I)


def miary(tekst: str) -> dict:
    bez_bialych = re.sub(r"\s", "", tekst)
    litery = [z for z in bez_bialych if z.isalpha()]
    diakrytyka = [z for z in litery if z in POLSKIE]
    return {
        "znakow": len(tekst.strip()),
        "udzial_liter": len(litery) / max(len(bez_bialych), 1),
        "udzial_diakrytyki": len(diakrytyka) / max(len(litery), 1),
    }


def ocena(tekst: str) -> tuple[bool, str, dict]:
    m = miary(tekst)
    if m["znakow"] < PROG_ZNAKOW:
        return False, f"tekst krótszy niż {PROG_ZNAKOW} znaków", m
    if m["udzial_liter"] < PROG_LITER:
        return False, f"udział liter {m['udzial_liter']:.3f} poniżej {PROG_LITER}", m
    if m["udzial_diakrytyki"] < PROG_DIAKRYTYKI:
        return False, (f"udział znaków diakrytycznych {m['udzial_diakrytyki']:.4f} "
                       f"poniżej {PROG_DIAKRYTYKI} — OCR zgubił polskie znaki"), m
    return True, "", m


def nazwa_nia(r: dict) -> str | None:
    if not (r.get("organ") and r.get("kadencja") and r.get("rok")):
        return None
    return (f"SamorzadZaw-nia-{r['organ']}-{r['kadencja']}"
            f"_{r['rok']}_{r['numer_w_kadencji']}.txt")


def nazwa_nil(r: dict) -> str | None:
    """Wydawca numeruje „035/26/X": numer, dwie cyfry roku, kadencja."""
    m = R_NUMER_NIL.match(str(r.get("numer", "")))
    if not m:
        return None
    numer, rok2, kadencja = int(m.group(1)), int(m.group(2)), m.group(3).lower()
    rok = 2000 + rok2 if rok2 < 80 else 1900 + rok2
    if r.get("data", "")[:4].isdigit():
        rok = int(r["data"][:4])
    organ = r.get("organ") or "nrl"
    return f"SamorzadZaw-nil-{organ}-{kadencja}_{rok}_{numer}.txt"


NAZWY = {"nia": nazwa_nia, "nil": nazwa_nil}


def ocr(pdf: Path) -> str:
    """Skan → tekst. Strony renderowane osobno, żeby nie trzymać całości w pamięci."""
    with tempfile.TemporaryDirectory(prefix="ocr-") as tmp:
        wzor = Path(tmp) / "str"
        subprocess.run(["pdftoppm", "-r", str(ROZDZIELCZOSC), "-gray", "-png",
                        str(pdf), str(wzor)], capture_output=True, timeout=900, check=False)
        czesci = []
        for obraz in sorted(Path(tmp).glob("str-*.png")):
            w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "1"],
                               capture_output=True, timeout=900)
            czesci.append(w.stdout.decode("utf-8", errors="replace"))
    return "\n".join(czesci).replace("\x00", "").strip()


def przerob(zadanie: tuple[str, str]) -> dict:
    """Uruchamiane w osobnym procesie: sam OCR i pomiar, bez zapisu."""
    plik, klucz = zadanie
    try:
        tekst = ocr(KORZEN / plik)
    except Exception as e:
        return {"klucz": klucz, "blad": f"{type(e).__name__}: {e}"[:200]}
    dobry, powod, m = ocena(tekst)
    return {"klucz": klucz, "tekst": tekst if dobry else "", "dobry": dobry,
            "powod": powod, "miary": m}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samorzad", required=True, choices=sorted(NAZWY))
    ap.add_argument("--rownolegle", type=int, default=20)
    ap.add_argument("--limit", type=int, default=0, help="próbka, 0 = wszystko")
    a = ap.parse_args()

    wykaz_plik = ZRODLA / a.samorzad / "wykaz.jsonl"
    if not wykaz_plik.exists():
        print(f"brak wykazu: {wykaz_plik}", file=sys.stderr)
        return 1
    nazwij = NAZWY[a.samorzad]
    cel = SKLAD / a.samorzad
    cel.mkdir(parents=True, exist_ok=True)
    do_przegladu = ZRODLA / a.samorzad / "do-przegladu.tsv"

    zadania, pominiete, rekordy = [], 0, {}
    for linia in wykaz_plik.read_text(encoding="utf-8").splitlines():
        if not linia.strip():
            continue
        r = json.loads(linia)
        nazwa = nazwij(r)
        if nazwa is None:
            pominiete += 1
            continue
        if (cel / nazwa).exists():
            continue
        rekordy[nazwa] = r
        zadania.append((r["plik"], nazwa))
    if a.limit:
        zadania = zadania[:a.limit]

    print(f"{a.samorzad}: {len(zadania)} skanów do OCR, {pominiete} bez oznaczenia, "
          f"{a.rownolegle} procesów", flush=True)
    liczniki = {"tekst": 0, "do_przegladu": 0, "blad": 0}
    start = time.time()
    with do_przegladu.open("a", encoding="utf-8") as przeglad, \
         ProcessPoolExecutor(max_workers=a.rownolegle) as pula:
        biegi = {pula.submit(przerob, z): z[1] for z in zadania}
        for i, gotowe in enumerate(as_completed(biegi), 1):
            w = gotowe.result()
            nazwa = w["klucz"]
            if w.get("blad"):
                liczniki["blad"] += 1
                przeglad.write(f"{nazwa}\t{rekordy[nazwa]['plik']}\tbłąd\t{w['blad']}\n")
            elif not w["dobry"]:
                liczniki["do_przegladu"] += 1
                m = w["miary"]
                przeglad.write(f"{nazwa}\t{rekordy[nazwa]['plik']}\t{w['powod']}\t"
                               f"znakow={m['znakow']} liter={m['udzial_liter']:.3f} "
                               f"diakrytyki={m['udzial_diakrytyki']:.4f}\n")
            else:
                (cel / nazwa).write_text(w["tekst"], encoding="utf-8")
                liczniki["tekst"] += 1
            przeglad.flush()
            if i % 25 == 0:
                tempo = i / max(time.time() - start, 1)
                print(f"  {i}/{len(zadania)} · {liczniki} · {tempo:.1f}/s", flush=True)

    print(f"koniec · {liczniki} · skład {cel} · do przeglądu {do_przegladu}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
