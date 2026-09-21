#!/usr/bin/env python3
"""Pozycje Dz.U. i M.P. z rejestru ELI wydawcy, których nie ma w składzie — dołożone.

Porównanie składu `zrodla/akty/{DzU,MP}` z rejestrem ELI Sejmu (stan 15.09.2026, 164 441 pozycji) dało 140 pozycji
bez pliku: 128 M.P. z lat 1945 i 1947 (tekst jest w bazie i w kanale `lex-uzupelnienie`, ale do składu nie wszedł),
Dz.U. 1932 poz. 38–42 (4 w kanale `eli-dociag-20260917`), M.P. 1934 poz. 97, M.P. 2000 `0220469` i Dz.U. 2026
poz. 1203–1209 (ogłoszone po zamknięciu pobierania). Tekst: z kanału, gdy tam leży (dla M.P. 1945–1947 przepisanie
z LEX lepsze od skanu wydawcy), w przeciwnym razie `text.pdf` z API ELI (pdftotext, skan — OCR naprawy 82).
Plik tworzony wyłącznie (istniejący nie jest nadpisywany), wpis do `ewidencja/akty/POCHODZENIE-v2.tsv`.

    python-lex baza/naprawy/100_braki_dzu_mp_wedle_rejestru.py LISTA [--wykonaj]

LISTA: oznaczenia ELI (DU/1932/38, MP/1945/8), po jednym w wierszu.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
AKTY = KORZEN / "zrodla" / "akty"
KANALY = KORZEN / "zrodla" / "poza-baza" / "kanaly" / "akty-prawne"
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
_spec = importlib.util.spec_from_file_location("n82", Path(__file__).with_name("82_ujednolicone_na_wydanie.py"))
n82 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n82)
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")


def z_kanalu(pub: str, rok: str, poz: str) -> Path | None:
    kandydaci = [KANALY / "lex-uzupelnienie" / pub / rok / f"{int(poz):05d}.txt" if poz.isdigit() else None,
                 KANALY / "eli-dociag-20260917" / f"{pub}_{rok}_{poz}.txt"]
    return next((k for k in kandydaci if k and k.exists() and k.stat().st_size > 0), None)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    bufor = Path(tempfile.mkdtemp(prefix="braki-dzu-mp-"))
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for eli in w.lista.read_text(encoding="utf-8").split():
        pub, rok, poz = eli.split("/")
        kat = "DzU" if pub == "DU" else pub
        cel = AKTY / kat / rok / f"{kat}_{rok}_{poz}.txt"
        if cel.exists():
            print(f"jest: {cel.name}")
            continue
        kanal = z_kanalu(pub, rok, poz)
        if kanal:
            tekst, zrodlo, sposob = kanal.read_text(encoding="utf-8"), str(kanal.relative_to(KORZEN)), "kanał"
        else:
            url = f"https://api.sejm.gov.pl/eli/acts/{eli}/text.pdf"
            try:
                pdf = n82.braki.pobierz_url(url, 300)
            except n82.braki.BLEDY as blad:
                print(f"błąd {type(blad).__name__}: {eli}")
                continue
            if pdf[:4] != b"%PDF":
                print(f"wydawca nie oddaje PDF: {eli}")
                continue
            tekst, zrodlo, sposob = n82.braki.pdf_na_tekst(pdf, bufor), url, "pdftotext"
            if len(RX_SLOWO.findall(tekst)) < 50:
                tekst, sposob = n82.ocr(pdf, bufor), "ocr"
        if len(tekst.strip()) < 50:
            print(f"tekst pusty (uszkodzony PDF wydawcy): {eli}")
            continue
        print(f"{'zapis' if w.wykonaj else 'do zapisu'}: {cel.name} ({sposob}, {len(tekst)} znaków)")
        if not w.wykonaj:
            continue
        cel.parent.mkdir(parents=True, exist_ok=True)
        with cel.open("x", encoding="utf-8") as f:
            f.write(tekst)
        with POCHODZENIE.open("a", encoding="utf-8") as p:
            p.write(f"{cel.name}\t{kat}\t{cel.relative_to(KORZEN)}\t{zrodlo}\t100_braki_dzu_mp_wedle_rejestru\t{teraz}"
                    f"\t{sposob}\tpozycja z rejestru ELI bez pliku w składzie\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
