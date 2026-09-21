#!/usr/bin/env python3
"""Wymiana tekstów ujednoliconych Kancelarii Sejmu w składzie Dz.U. i M.P. na tekst wydania ogłoszonego.

Zasada repozytorium: pod metryką `DzU_<rok>_<poz>.txt` leży dokładnie to wydanie, które ogłosił wydawca.
42 pliki trafiły do składu z plików `D…Lj.pdf` (tekst ujednolicony, stopka „©Kancelaria Sejmu s. N/M"),
czyli z opracowania Kancelarii, nie z Dziennika — część dotyczy nawet innej pozycji (DzU_2007_583 niesie poz. 589).
Tu: API ELI Sejmu `text.pdf` (wydanie ogłoszone) → `pdftotext -layout`; rocznik sprzed 1998 r. (skan z warstwą
tekstową wydawcy, zwykle nieczytelną) i skan bez warstwy tekstowej → własne OCR. Nowy tekst wchodzi, gdy nie ma
w nim stopki Kancelarii („©Kancelaria Sejmu") i wskazuje własną pozycję (pdftotext: „Poz. N" albo „Poz. N-1 i N";
OCR: sam numer N, bo rozpoznanie nagłówka bywa niedokładne — „Poz. 340 i 34!"). Stary plik idzie
do `zrodla/kwarantanna/2026-09-19-tekst-ujednolicony` (zostaje na dysku), wpis do `ewidencja/akty/POCHODZENIE-v2.tsv`.

    python-lex baza/naprawy/82_ujednolicone_na_wydanie.py LISTA [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
AKTY = KORZEN / "zrodla" / "akty"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-tekst-ujednolicony"
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
_spec = importlib.util.spec_from_file_location("braki", Path(__file__).with_name("65_braki_dziennikow_wojewodzkich.py"))
braki = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(braki)
RX_NAZWA = re.compile(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$")
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")
KANCELARIA = re.compile(r"©\s*Kancelaria Sejmu")
SKANY_DO = 1998


def ocr(pdf: bytes, bufor: Path) -> str:
    """OCR jak w naprawie 65 (200 dpi, skala szarości, tesseract pol), strony równolegle."""
    with tempfile.TemporaryDirectory(dir=bufor) as katalog:
        wejscie = Path(katalog) / "a.pdf"
        wejscie.write_bytes(pdf)
        subprocess.run(["pdftoppm", "-r", "200", "-gray", "-png", str(wejscie), str(Path(katalog) / "s")],
                       capture_output=True, timeout=3600, check=False)

        def strona(obraz: Path) -> str:
            wynik = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                                   capture_output=True, timeout=600, check=False,
                                   env=os.environ | {"OMP_THREAD_LIMIT": "1"})
            return wynik.stdout.decode("utf-8", errors="replace")

        with ThreadPoolExecutor(8) as ex:
            strony = list(ex.map(strona, sorted(Path(katalog).glob("s-*.png"))))
    tekst = "\n\f".join(strony)
    for wzor in braki.PARAGRAF:
        tekst = wzor.sub("§ ", tekst)
    return tekst


def wydanie(nazwa: str, bufor: Path) -> tuple[str | None, str, str]:
    m = RX_NAZWA.match(nazwa)
    pub = "DU" if m[1] == "DzU" else "MP"
    url = f"https://api.sejm.gov.pl/eli/acts/{pub}/{m[2]}/{m[3]}/text.pdf"
    pdf = braki.pobierz_url(url, 300)
    if pdf[:4] != b"%PDF":
        return None, url, "brak PDF"
    tekst = braki.pdf_na_tekst(pdf, bufor)
    if int(m[2]) < SKANY_DO or len(RX_SLOWO.findall(tekst)) < 100:
        return ocr(pdf, bufor), url, "ocr"
    return tekst, url, "pdftotext"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--probki", type=Path, help="katalog nowych tekstów do przejrzenia; tekst już tam leżący jest użyty ponownie")
    w = a.parse_args()
    bufor = Path(tempfile.mkdtemp(prefix="ujednolicone-", dir=w.lista.parent))
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for nazwa in w.lista.read_text(encoding="utf-8").split():
        m = RX_NAZWA.match(nazwa)
        sciezka = AKTY / m[1] / m[2] / nazwa
        stary = sciezka.read_text(encoding="utf-8", errors="replace")
        if not KANCELARIA.search(stary[:2000]):
            print(f"pominięty (to nie tekst ujednolicony): {nazwa}")
            continue
        try:
            if w.probki and (w.probki / nazwa).exists() and (w.probki / f"{nazwa}.sposob").exists():
                # Tekst pobrany i rozpoznany w biegu próbnym — bez ponownego pobierania i OCR.
                nowy, sposob = (w.probki / nazwa).read_text(encoding="utf-8"), (w.probki / f"{nazwa}.sposob").read_text()
                url = f"https://api.sejm.gov.pl/eli/acts/{'DU' if m[1] == 'DzU' else 'MP'}/{m[2]}/{m[3]}/text.pdf"
            else:
                nowy, url, sposob = wydanie(nazwa, bufor)
        except braki.BLEDY as blad:
            print(f"błąd {type(blad).__name__}: {nazwa}")
            continue
        wzor = rf"\b{m[3]}\b" if sposob == "ocr" else rf"\b[Pp]oz\.\s*(?:\d+\s*(?:,|i|–|-)\s*)*{m[3]}\b"
        wlasna = bool(nowy) and re.search(wzor, nowy) is not None
        dobry = bool(nowy) and not KANCELARIA.search(nowy) and wlasna
        print(f"{'WYMIANA' if dobry else 'bez zmian'}: {nazwa} {sposob}, własna pozycja {'tak' if wlasna else 'nie'},"
              f" słów {len(RX_SLOWO.findall(stary))} → {len(RX_SLOWO.findall(nowy or ''))}")
        if w.probki and nowy and not (w.probki / nazwa).exists():
            w.probki.mkdir(parents=True, exist_ok=True)
            (w.probki / nazwa).write_text(nowy, encoding="utf-8")
            (w.probki / f"{nazwa}.sposob").write_text(sposob)
        if dobry and w.wykonaj:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            os.rename(sciezka, KWARANTANNA / nazwa)
            sciezka.write_text(nowy, encoding="utf-8")
            with POCHODZENIE.open("a", encoding="utf-8") as poch:
                poch.write(f"{nazwa}\t{m[1]}\t{sciezka.relative_to(KORZEN)}\t{url}\t82_ujednolicone_na_wydanie\t{teraz}"
                           f"\tponowne-pobranie\twydanie ogłoszone w miejsce tekstu ujednoliconego ({sposob})\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
