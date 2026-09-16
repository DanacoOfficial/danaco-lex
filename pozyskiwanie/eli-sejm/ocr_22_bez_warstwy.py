#!/usr/bin/env python3
"""OCR aktow centralnych, ktorych PDF u wydawcy nie ma warstwy tekstowej.

Wejscie: plik z identyfikatorami ELI (`DU/2004/702`), po jednym na wiersz.
PDF pobierany jest z rejestru ELI, rasteryzowany `pdftoppm -r 300 -gray`
i czytany `tesseract -l pol --psm 3`. Bramka jak w skladzie: ponizej 200
znakow niebialych tekst nie wchodzi.

    python3 pozyskiwanie/eli-sejm/ocr_22_bez_warstwy.py /tmp/eli22.txt
"""
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
BAZA = "https://api.sejm.gov.pl/eli/acts"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
PROG = 200
SROD = {**os.environ, "OMP_THREAD_LIMIT": "1"}


def pobierz(url: str) -> bytes | None:
    z = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(z, timeout=120) as o:
            return o.read()
    except Exception:
        return None


def ocr(pdf: bytes) -> str:
    with tempfile.TemporaryDirectory() as kat:
        k = Path(kat)
        (k / "a.pdf").write_bytes(pdf)
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png",
                        str(k / "a.pdf"), str(k / "s")], timeout=1800)
        czesci = []
        for obraz in sorted(k.glob("s-*.png")):
            w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                               capture_output=True, timeout=600, env=SROD)
            czesci.append(w.stdout.decode("utf-8", "replace"))
    return "\n".join(czesci).strip()


def main() -> int:
    elis = [w.strip() for w in Path(sys.argv[1]).read_text().splitlines() if w.strip()]
    liczniki = {"odzyskany": 0, "brak-pdf": 0, "ponizej-progu": 0}
    for eli in elis:
        pub, rok, poz = eli.split("/")
        galaz = "DzU" if pub == "DU" else "MP"
        cel = SKLAD / galaz / rok / f"{galaz}_{rok}_{poz}.txt"
        pdf = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.pdf")
        if not pdf or pdf[:4] != b"%PDF":
            liczniki["brak-pdf"] += 1
            print(f"BRAK-PDF {eli}", flush=True)
            continue
        tekst = ocr(pdf)
        if len(re.sub(r"\s", "", tekst)) < PROG:
            liczniki["ponizej-progu"] += 1
            print(f"PONIZEJ-PROGU {eli} {len(tekst)}", flush=True)
            continue
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(tekst + "\n", encoding="utf-8")
        liczniki["odzyskany"] += 1
        print(f"ODZYSKANY {eli} -> {cel.name} {len(tekst)} B", flush=True)
    print("koniec ·", liczniki, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
