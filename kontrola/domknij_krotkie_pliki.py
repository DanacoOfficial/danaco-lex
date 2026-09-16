#!/usr/bin/env python3
"""Pliki składu krótsze niż próg — domknięcie po źródle wydawcy.

Kontrola składu wskazuje 352 pliki poniżej 200 B. Każdy z nich jest jednym
z trzech: aktem urwanym na nagłówku, samą metryką załącznika albo aktem, który
u wydawcy naprawdę ma dwa zdania. Rozróżnia je wyłącznie porównanie z materiałem
wydawcy, więc dla każdego pliku sięgamy po PDF-a z `zrodla/01-akty-prawne` i
wyciągamy tekst warstwą tekstową, a gdy jej nie ma — OCR-em.

Podmiana wyłącznie wtedy, gdy wynik jest DŁUŻSZY od obecnego; inaczej plik
zostaje, a wpis idzie do wykazu z powodem. Nic nie znika.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
ZRODLA = KORZEN / "zrodla" / "01-akty-prawne"
WYKAZ = KORZEN / "kontrola" / "naruszenia-skladu.txt"
RAPORT = KORZEN / "kontrola" / "krotkie-pliki-domkniecie-v2.tsv"
PROG = 200


SKOROWIDZ: dict[str, Path] = {}


def zbuduj_skorowidz() -> None:
    """Jedno przejście po drzewie źródeł zamiast jednego na plik.

    Pierwsza wersja tego biegu przechodziła `ZRODLA.rglob` dla każdego z 352
    plików — 352 przejścia po drzewie liczącym miliony plików. Skorowidz
    buduje się raz.
    """
    for pdf in ZRODLA.rglob("*.pdf"):
        SKOROWIDZ.setdefault(pdf.stem, pdf)
    print(f"skorowidz PDF: {len(SKOROWIDZ)} nazw", flush=True)


def pdf_dla(wzgledna: Path) -> Path | None:
    return SKOROWIDZ.get(wzgledna.stem)


def tekst_z_pdf(pdf: Path) -> str:
    try:
        wynik = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                               capture_output=True, timeout=120)
        tresc = wynik.stdout.decode("utf-8", "replace")
    except Exception:
        tresc = ""
    if len(tresc.strip()) >= PROG:
        return tresc
    with tempfile.TemporaryDirectory() as kat:
        try:
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", str(pdf),
                            f"{kat}/s"], capture_output=True, timeout=600)
            czesci = []
            for obraz in sorted(Path(kat).glob("s-*.png")):
                w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol",
                                    "--psm", "3"], capture_output=True, timeout=600,
                                   env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/bin"})
                czesci.append(w.stdout.decode("utf-8", "replace"))
            return "\n".join(czesci)
        except Exception:
            return tresc


def main() -> int:
    zbuduj_skorowidz()
    pliki = [Path(w.split(": ", 1)[1]) for w in WYKAZ.read_text(encoding="utf-8").splitlines()
             if w.startswith("  tresc ponizej") or w.startswith("tresc ponizej")]
    licz = {"wydluzony": 0, "bez-pdf": 0, "pdf-nie-dluzszy": 0}
    with RAPORT.open("w", encoding="utf-8") as r:
        r.write("plik\tbylo_B\tjest_B\trozstrzygniecie\n")
        for i, wzgledna in enumerate(pliki, 1):
            plik = SKLAD / wzgledna
            if not plik.exists():
                continue
            bylo = plik.stat().st_size
            pdf = pdf_dla(wzgledna)
            if pdf is None:
                licz["bez-pdf"] += 1
                r.write(f"{wzgledna}\t{bylo}\t{bylo}\tbez-pdf-u-wydawcy\n")
                continue
            tresc = tekst_z_pdf(pdf).strip()
            if len(tresc.encode()) > bylo:
                plik.write_text(tresc + "\n", encoding="utf-8")
                licz["wydluzony"] += 1
                r.write(f"{wzgledna}\t{bylo}\t{plik.stat().st_size}\twydluzony-z-pdf\n")
            else:
                licz["pdf-nie-dluzszy"] += 1
                r.write(f"{wzgledna}\t{bylo}\t{bylo}\tpdf-nie-dluzszy\n")
            if i % 25 == 0:
                print(f"{i}/{len(pliki)} · {licz}", flush=True)
    print(f"koniec · {licz}")
    print(f"wykaz: {RAPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
