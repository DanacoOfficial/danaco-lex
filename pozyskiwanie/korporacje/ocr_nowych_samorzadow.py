#!/usr/bin/env python3
"""OCR skanów samorządów, które nie mają wykazu wydawcy.

Różnica wobec `ocr_skanow.py`: tamten bieg bierze oznaczenie aktu z wykazu
wydawcy (`wykaz.jsonl`) i reguły nazw z tablicy `NAZWY`. Samorządy pobrane
biegiem `samorzady_pobierz.py` wykazu nie mają — ich oznaczenie stoi w nagłówku
dokumentu. Tutaj czytamy je więc z **rozpoznanego tekstu**, tą samą funkcją,
której używa pobieraczka, i tą samą bramką jakości.

Wejście:  zrodla/90-poza-baza/samorzady/<samorzad>/skany/*.pdf
Wyjście:  zrodla/00-tekst-jednolity/SamorzadZaw/<samorzad>/<oznaczenie>.txt

Skan zostaje na dysku. Nie jest kasowany: to jedyny egzemplarz obrazu, a lepszy
model OCR da kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa.

Nastawy sprawdzone na tym serwerze: `pdftoppm -r 300 -gray`,
`tesseract -l pol --psm 3`, `OMP_THREAD_LIMIT=1`. Bez ograniczenia wątków
tesseract rozkłada jedną stronę na wszystkie rdzenie i pula procesów dławi
maszynę — `--psm 1` skleja szpalty, więc zostaje `--psm 3`.

Bieg jest wznawialny: skan odnotowany w `skany/_ocr-zrobione.tsv` jest pomijany,
razem z powodem, dla którego nie wszedł do składu. Tekst poniżej progu nie
wchodzi ani do składu, ani do bazy — lepiej zostawić akt bez tekstu niż wpisać
bełkot.

Użycie:
    OMP_THREAD_LIMIT=1 python3 pozyskiwanie/korporacje/ocr_nowych_samorzadow.py \\
        --samorzad kilw --rownolegle 8
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from samorzady_pobierz import POZA, SKLAD, WYDAWCY, ocena, oznaczenie  # noqa: E402

ROZDZIELCZOSC = 300


def rozpoznaj(pdf: Path) -> str:
    """Strona po stronie: rasteryzacja w szarości i rozpoznanie modelem `pol`."""
    with tempfile.TemporaryDirectory(prefix="ocr-") as tmp:
        wzor = os.path.join(tmp, "s")
        subprocess.run(["pdftoppm", "-r", str(ROZDZIELCZOSC), "-gray", "-png",
                        str(pdf), wzor], capture_output=True, timeout=900)
        czesci = []
        for obraz in sorted(Path(tmp).glob("s*.png")):
            w = subprocess.run(["tesseract", str(obraz), "stdout", "-l", "pol",
                                "--psm", "3"], capture_output=True, timeout=900)
            czesci.append(w.stdout.decode("utf-8", errors="replace"))
    return "\n".join(czesci).strip()


def jeden(zadanie: tuple[str, str]) -> tuple[str, str, str]:
    """Zwraca (nazwa skanu, wynik, oznaczenie albo powód)."""
    samorzad, sciezka = zadanie
    pdf = Path(sciezka)
    try:
        tekst = rozpoznaj(pdf)
    except Exception as e:                                          # noqa: BLE001
        return pdf.name, "blad", f"{type(e).__name__}: {e}"
    dobry, powod, _ = ocena(tekst)
    if not dobry:
        return pdf.name, "ponizej-progu", powod
    nastawy = WYDAWCY[samorzad]
    rozbior = oznaczenie(samorzad, nastawy["organy"], tekst, nastawy.get("numer"))
    if rozbior is None:
        return pdf.name, "bez-oznaczenia", tekst[:120].replace("\n", " ")
    nazwa, zalacznik = rozbior
    cel = SKLAD / samorzad / nazwa
    if cel.exists():
        # Uchwała już stoi w składzie — dopisujemy tylko to, czego w niej nie ma.
        juz = cel.read_text(encoding="utf-8")
        if tekst[:200] in juz:
            return pdf.name, "byl", nazwa
        cel.write_text(juz + "\n\n" + tekst, encoding="utf-8")
        return pdf.name, "dopisany", nazwa
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst, encoding="utf-8")
    return pdf.name, "zalacznik" if zalacznik else "tekst", nazwa


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--samorzad", required=True, choices=sorted(WYDAWCY))
    a.add_argument("--rownolegle", type=int, default=8)
    w = a.parse_args()

    skany = POZA / w.samorzad / "skany"
    if not skany.is_dir():
        sys.exit(f"brak katalogu skanów {skany}")
    dziennik = skany / "_ocr-zrobione.tsv"
    zrobione = set()
    if dziennik.exists():
        zrobione = {wiersz.split("\t")[0] for wiersz in
                    dziennik.read_text(encoding="utf-8").split("\n") if wiersz.strip()}

    pliki = [p for p in sorted(skany.iterdir())
             if p.is_file() and not p.name.startswith("_") and p.name not in zrobione]
    print(f"{w.samorzad}: skanów {len(list(skany.iterdir()))}, "
          f"do rozpoznania {len(pliki)}", flush=True)
    if not pliki:
        return 0

    liczniki: dict[str, int] = {}
    with dziennik.open("a", encoding="utf-8") as dz, \
            ProcessPoolExecutor(w.rownolegle) as pula:
        for i, (nazwa, wynik, opis) in enumerate(
                pula.map(jeden, ((w.samorzad, str(p)) for p in pliki)), 1):
            liczniki[wynik] = liczniki.get(wynik, 0) + 1
            dz.write(f"{nazwa}\t{wynik}\t{opis}\n")
            if i % 25 == 0:
                dz.flush()
                print(f"  {i}/{len(pliki)} · {liczniki}", flush=True)
    print(f"koniec · {liczniki}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
