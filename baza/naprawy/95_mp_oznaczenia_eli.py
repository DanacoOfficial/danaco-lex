#!/usr/bin/env python3
"""Monitor Polski 1946, 1930 i 2000: nazwy plików wedle oznaczenia ELI wydawcy tam, gdzie pozycja nie jest jednoznaczna.

W M.P. 1946 numeracja pozycji zaczynała się w części numerów od nowa, więc ta sama pozycja występuje w dwóch numerach
(„nr 48 poz. 91" i „nr 52 poz. 91"). Wydawca (API ELI Sejmu) nadaje wtedy oznaczenie z numerem dziennika:
`MP/1946/0480091`, a samo `MP/1946/91` przekierowuje na jeden z wariantów. W składzie obok plików o nazwach z ELI
(`MP_1946_0480091.txt`) leżały pliki z samą pozycją (`MP_1946_91.txt`), które nie są żadnym oznaczeniem wydawcy.
Tu: plik z samą pozycją dostaje nazwę tego wariantu ELI, którego tytuł (z API) najlepiej pokrywa jego początek —
jeśli plik tego wariantu już jest (dla części wariantów wydawca oddaje cały zeszyt, 8 stron, i ten tekst leży pod
nazwą ELI), stary idzie do kwarantanny; tak samo `MP_1930_0106` (duplikat `MP_1930_106`, ELI bez zera) i `MP_2000_469`
(pod tą nazwą stał tekst poz. 470–471; ELI wydawcy to `MP/2000/0230469`). Warianty ELI bez pliku w składzie są
pobierane od wydawcy (`text.pdf` → pdftotext, skan → OCR naprawy 82).

    python-lex baza/naprawy/95_mp_oznaczenia_eli.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import tempfile
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
MP = KORZEN / "zrodla" / "akty" / "MP"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-mp-oznaczenia-eli"
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")


def eli(sciezka: str) -> dict:
    with urllib.request.urlopen(f"https://api.sejm.gov.pl/eli/acts/{sciezka}", timeout=60) as odp:
        return json.load(odp)


def pokrycie(tytul: str, tekst: str) -> float:
    wzor = set(RX_SLOWO.findall(tytul.lower()))
    return len(wzor & set(RX_SLOWO.findall(tekst[:3000].lower()))) / len(wzor) if wzor else 0.0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    ruchy: list[tuple[Path, Path | None, str]] = []  # (plik, nowa nazwa albo None = kwarantanna, powód)
    pozycje = eli("MP/1946")["items"]
    warianty: dict[int, list[dict]] = {}
    for x in pozycje:
        kod = x["ELI"].split("/")[-1]
        if kod.startswith("0"):
            warianty.setdefault(int(kod[-4:]), []).append(x)
    for poz, lista in sorted(warianty.items()):
        plik = MP / "1946" / f"MP_1946_{poz}.txt"
        if not plik.exists():
            continue
        tekst = plik.read_text(encoding="utf-8", errors="replace")
        oceny = sorted(((pokrycie(x["title"], tekst), x["ELI"].split("/")[-1]) for x in lista), reverse=True)
        (najlepsza, kod), *_ = oceny
        cel = MP / "1946" / f"MP_1946_{kod}.txt"
        if najlepsza < 0.5:
            ruchy.append((plik, None, f"żaden wariant ELI nie pasuje ({oceny})"))
        elif cel.exists():
            ruchy.append((plik, None, f"duplikat {cel.name} (pokrycie {najlepsza:.2f})"))
        else:
            ruchy.append((plik, cel, f"wariant ELI {kod} (pokrycie {najlepsza:.2f})"))
    for plik, powod in ((MP / "1930" / "MP_1930_0106.txt", "duplikat MP_1930_106 (ELI MP/1930/106)"),
                        (MP / "2000" / "MP_2000_469.txt", "pod tą nazwą tekst poz. 470–471; poz. 469 to MP_2000_0230469 (ELI)")):
        if plik.exists():
            ruchy.append((plik, None, powod))
    for plik, cel, powod in ruchy:
        print(f"{plik.name} → {cel.name if cel else 'kwarantanna'}: {powod}")
        if not w.wykonaj:
            continue
        if cel:
            os.rename(plik, cel)
        else:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            os.rename(plik, KWARANTANNA / plik.name)
    if w.wykonaj:
        spec = importlib.util.spec_from_file_location("n82", Path(__file__).with_name("82_ujednolicone_na_wydanie.py"))
        n82 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(n82)
        bufor = Path(tempfile.mkdtemp(prefix="mp1946-"))
        for x in pozycje:
            kod = x["ELI"].split("/")[-1]
            cel = MP / "1946" / f"MP_1946_{kod}.txt"
            if not kod.startswith("0") or cel.exists():
                continue
            pdf = n82.braki.pobierz_url(f"https://api.sejm.gov.pl/eli/acts/{x['ELI']}/text.pdf", 300)
            tekst = n82.braki.pdf_na_tekst(pdf, bufor)
            if len(RX_SLOWO.findall(tekst)) < 100:
                tekst = n82.ocr(pdf, bufor)
            cel.write_text(tekst, encoding="utf-8")
            with (ROBOCZE / "akty" / "POCHODZENIE-v2.tsv").open("a", encoding="utf-8") as poch:
                poch.write(f"{cel.name}\tMP\t{cel.relative_to(KORZEN)}\thttps://api.sejm.gov.pl/eli/acts/{x['ELI']}/text.pdf"
                           f"\t95_mp_oznaczenia_eli\t2026-09-19\tpobranie\twariant ELI bez pliku w składzie\n")
            print(f"pobrano {cel.name} ({len(tekst)} znaków)")
    if w.wykonaj and ruchy:
        (KWARANTANNA / "CZYTAJ-TO.txt").write_text(
            "Pliki M.P. odłożone 19.09.2026 przez naprawę 95 (oznaczenia ELI wydawcy):\n"
            + "".join(f"{p.name}: {r}\n" for p, c, r in ruchy if c is None), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
