#!/usr/bin/env python3
"""Domkniecie PDF-ow, ktore nie maja odpowiednika tekstowego w skladzie.

Wejscie: wykaz sciezek PDF (jedna na wiersz). Dla kazdego wyliczamy nazwe pliku
w skladzie wedle oznaczenia wydawcy, wyciagamy tekst (`pdftotext -layout`,
a gdy PDF nie ma warstwy tekstowej — OCR) i zapisujemy, o ile jest dluzszy
od tego, co w skladzie juz lezy.

Szczegolny przypadek: `eli-T` to urzedowe teksty jednolite. Sklad trzyma pod ta
pozycja samo obwieszczenie (kilkaset bajtow), a tekst jednolity jest jego
zalacznikiem i stanowi te sama pozycje Dziennika — wiec wchodzi do tego samego
pliku, bo to jedno wydanie jednego aktu.

Zapis addytywny: poprzednie brzmienie idzie do `baza/robocze/<bieg>/`.

    python3 kontrola/domknij_pdf_bez_tekstu.py --wykaz /tmp/pdf_bez_tekstu.txt [--procesy 6]
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
BIEG = "domkniecie-pdf-bez-tekstu-20260916"
COFNIECIE = KORZEN / "baza" / "robocze" / BIEG
PROG = 200
SROD = {**os.environ, "OMP_THREAD_LIMIT": "1"}

R_ELI_LIT = re.compile(r"^(?P<lit>WDU|WMP|D|M)(?P<rok>\d{4})(?P<reszta>\d+)(?P<post>[A-Z]*)$")
R_PODKR = re.compile(r"^(?P<pub>DU|MP)_(?P<rok>\d{4})_(?P<poz>\d+)$")


def cel_w_skladzie(pdf: Path) -> Path | None:
    """Nazwa pliku w skladzie wedle oznaczenia wydawcy — nigdy naszego.

    `eli-U` zostaje poza skladem: to tekst ujednolicony, czyli brzmienie zlozone
    na dany dzien, a nie wydanie ogloszone przez wydawce. Wpisanie go pod pozycje
    dziennika podmienialoby tekst ogloszony tekstem, ktorego wydawca pod ta
    pozycja nie oglosil — blad popelniony juz raz w tym projekcie i wycofany.
    """
    czesci = pdf.parts
    if "eli-U" in czesci:
        return None
    m = R_PODKR.match(pdf.stem)
    if m:
        galaz = "DzU" if m.group("pub") == "DU" else "MP"
        return SKLAD / galaz / m.group("rok") / f"{galaz}_{m.group('rok')}_{int(m.group('poz'))}.txt"
    m = R_ELI_LIT.match(pdf.stem)
    if m:
        galaz = "DzU" if m.group("lit") in ("D", "WDU") else "MP"
        rok, reszta = m.group("rok"), m.group("reszta")
        kandydat = SKLAD / galaz / rok / f"{galaz}_{rok}_{int(reszta)}.txt"
        if kandydat.exists():
            return kandydat
        return SKLAD / galaz / rok / f"{galaz}_{rok}_{reszta}.txt"
    # <galaz>/<rok>/<pozycja>.pdf — pozycja gola (38.pdf) albo siedmiocyfrowa
    if len(czesci) >= 3 and czesci[-3] in ("DU", "MP") and czesci[-2].isdigit():
        galaz = "DzU" if czesci[-3] == "DU" else "MP"
        rok, trzon = czesci[-2], re.sub(r"[-_].*$", "", pdf.stem)
        if trzon.isdigit():
            kandydat = SKLAD / galaz / rok / f"{galaz}_{rok}_{int(trzon)}.txt"
            if kandydat.exists():
                return kandydat
            return SKLAD / galaz / rok / f"{galaz}_{rok}_{trzon}.txt"
    if "lokalne" in czesci or "prawo-miejscowe-skany" in czesci:
        klucz = "lokalne" if "lokalne" in czesci else "prawo-miejscowe-skany"
        i = czesci.index(klucz)
        if len(czesci) > i + 2:
            woj, rok = czesci[i + 1], czesci[i + 2]
            if pdf.stem.startswith("DzUrzWoj-"):
                return SKLAD / "DzUrzWoj" / woj / rok / f"{pdf.stem}.txt"
            return SKLAD / "DzUrzWoj" / woj / rok / f"DzUrzWoj-{woj}_{rok}_{pdf.stem}.txt"
    return None


def niebiale(t: str) -> int:
    return len(re.sub(r"\s", "", t))


def wyciagnij(pdf: Path) -> tuple[str, str]:
    """Zwraca (tekst, sposob). Najpierw warstwa tekstowa, potem OCR."""
    try:
        w = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                           capture_output=True, timeout=300)
        t = w.stdout.decode("utf-8", "replace").strip()
    except Exception:
        t = ""
    if niebiale(t) >= PROG:
        return t, "warstwa-tekstowa"
    with tempfile.TemporaryDirectory() as kat:
        k = Path(kat)
        try:
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", str(pdf), str(k / "s")],
                           timeout=2400, capture_output=True)
            czesci = []
            for obraz in sorted(k.glob("s-*.png")):
                w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                                   capture_output=True, timeout=900, env=SROD)
                czesci.append(w.stdout.decode("utf-8", "replace"))
            return "\n".join(czesci).strip(), "ocr-tesseract-pol"
        except Exception:
            return t, "ocr-nieudany"


def obroc(sciezka: str) -> dict:
    pdf = KORZEN / sciezka
    cel = cel_w_skladzie(pdf)
    if cel is None:
        return {"pdf": sciezka, "wynik": "nazwa-nierozpoznana"}
    if not pdf.exists():
        return {"pdf": sciezka, "wynik": "pdf-zniknal"}
    bylo = cel.read_text(encoding="utf-8", errors="replace") if cel.exists() else ""
    tekst, sposob = wyciagnij(pdf)
    if niebiale(tekst) < PROG:
        return {"pdf": sciezka, "wynik": "ponizej-progu", "znakow": niebiale(tekst)}
    if niebiale(tekst) <= niebiale(bylo):
        return {"pdf": sciezka, "wynik": "nie-dluzszy-niz-obecny",
                "nowy": niebiale(tekst), "obecny": niebiale(bylo)}
    if bylo:
        zapas = COFNIECIE / cel.relative_to(SKLAD)
        zapas.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cel, zapas)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return {"pdf": sciezka, "wynik": "zapisany", "cel": str(cel.relative_to(KORZEN)),
            "znakow": niebiale(tekst), "bylo": niebiale(bylo), "sposob": sposob}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wykaz", required=True)
    ap.add_argument("--procesy", type=int, default=6)
    a = ap.parse_args()
    lista = [w.strip() for w in Path(a.wykaz).read_text().splitlines() if w.strip()]
    COFNIECIE.mkdir(parents=True, exist_ok=True)
    liczniki: dict[str, int] = {}
    zrobione = 0
    with ProcessPoolExecutor(max_workers=a.procesy) as pula:
        przyszle = {pula.submit(obroc, s): s for s in lista}
        for f in as_completed(przyszle):
            r = f.result()
            liczniki[r["wynik"]] = liczniki.get(r["wynik"], 0) + 1
            zrobione += 1
            if zrobione % 25 == 0 or zrobione == len(lista):
                print(time.strftime("%Y-%m-%d %H:%M:%S"),
                      f"  {zrobione}/{len(lista)} · {liczniki}", flush=True)
    print(time.strftime("%Y-%m-%d %H:%M:%S"), f"koniec · {liczniki}"
          f" · cofniecie: {COFNIECIE}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
