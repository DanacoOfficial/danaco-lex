#!/usr/bin/env python3
"""Usuniecie PDF-ow aktow prawnych, ktorych tekst stoi juz w skladzie.

Kasujemy wylacznie PDF, dla ktorego znaleziono w skladzie plik tekstowy
przechodzacy prog 200 znakow niebialych. PDF bez potwierdzonego tekstu zostaje
i trafia do wykazu `bez-tekstu` — to material do ponownego OCR-u, nie smiec.

Orzecznictwo (`zrodla/03-orzecznictwo`) jest poza zakresem i nie jest ruszane.

Kasowanie idzie przez `/danaco/programy/bin/rm`, czyli do kosza, nie w niebyt.
Kazdy plik zapisany w dzienniku przed usunieciem wraz ze sciezka jego tekstu.

    python3 kontrola/sprzatanie_pdf_aktow.py --na-sucho
    python3 kontrola/sprzatanie_pdf_aktow.py --wykonaj
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
DZIENNIK = KORZEN / "dzienniki" / "usuniete-pdf-akty-20260916.tsv"
WYKAZ_BEZ = KORZEN / "kontrola" / "pdf-bez-tekstu-w-skladzie.tsv"
RM = "/danaco/programy/bin/rm"
PROG = 200

KATALOGI = [
    "zrodla/01-akty-prawne/eli-O-skany",
    "zrodla/01-akty-prawne/eli-O-przed2002",
    "zrodla/01-akty-prawne/eli-uzupelnienia-2026-09-14",
    "zrodla/01-akty-prawne/eli-brakujace-wydania-20260916",
    "zrodla/01-akty-prawne/dzienniki-resortowe-skany",
    "zrodla/01-akty-prawne/eli-T",
    "zrodla/01-akty-prawne/eli-T-stara-konwencja",
    "zrodla/01-akty-prawne/eli-pdf-wydania",
    # eli-U (teksty ujednolicone) zostaje: nie wchodzi do skladu, wiec nie ma w skladzie
    # tekstu, ktory by go zastapil — kasowanie zabralo by jedyny egzemplarz
    "zrodla/01-akty-prawne/odzysk-20260916",
    "zrodla/01-akty-prawne/lokalne",
    # samorzady zawodowe rozstrzyga osobny bieg — nazwy opisowe, dopasowanie po tresci
    "zrodla/90-poza-baza/prawo-miejscowe-skany",
]

# Nazwy PDF-ow wydawcy: D19750228.pdf, WMP19460270045.pdf, M19460092.pdf
R_ELI = re.compile(r"^(?P<lit>D|WDU|M|WMP)(?P<rok>\d{4})(?P<reszta>\d+)\.pdf$", re.I)


def _bajtow(p: Path) -> int | None:
    """Rozmiar pliku albo None, gdy plik zniknal miedzy spisem a zapisem wykazu."""
    try:
        return p.stat().st_size
    except OSError:
        return None


def znakow(p: Path) -> int:
    try:
        return len(re.sub(r"\s", "", p.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return 0


def zbuduj_skorowidz() -> tuple[dict[str, Path], dict[tuple[str, str, str], Path]]:
    """Dwa skorowidze skladu, jeden przebieg po drzewie.

    Pierwszy: nazwa pliku bez rozszerzenia -> sciezka.
    Drugi: (katalog publikatora, rocznik, pozycja) -> sciezka. Potrzebny dla
    dziennikow resortowych, gdzie PDF lezy pod dluga nazwa publikatora
    (`generalnej-dyrekcji-drog-krajowych-i-autostrad/2020/00036.pdf`), a plik
    tekstowy nosi jego skrot (`DzUrzCentr-gddkia_2020_00036.txt`).
    """
    po_nazwie, po_adresie = {}, {}
    for t in SKLAD.rglob("*.txt"):
        po_nazwie.setdefault(t.stem, t)
        czesci = t.parts
        if len(czesci) >= 3 and "_" in t.stem:
            poz = t.stem.rsplit("_", 1)[-1]
            po_adresie.setdefault((czesci[-3], czesci[-2], poz), t)
    return po_nazwie, po_adresie


def kandydaci(pdf: Path) -> list[str]:
    """Mozliwe nazwy pliku tekstowego w skladzie dla tego PDF-a."""
    k = [pdf.stem]
    # DU_1952_106.pdf — skrot publikatora wedle rejestru ELI, nie wedle skladu
    m2 = re.match(r"^(DU|MP)_(\d{4})_(\d+)$", pdf.stem)
    if m2:
        galaz = "DzU" if m2.group(1) == "DU" else "MP"
        k.append(f"{galaz}_{m2.group(2)}_{int(m2.group(3))}")
        k.append(f"{galaz}_{m2.group(2)}_{m2.group(3)}")
    m = R_ELI.match(pdf.name)
    if m:
        galaz = "DzU" if m.group("lit").upper() in ("D", "WDU") else "MP"
        rok, reszta = m.group("rok"), m.group("reszta")
        k.append(f"{galaz}_{rok}_{int(reszta)}")   # nowa konwencja
        k.append(f"{galaz}_{rok}_{reszta}")        # archiwalna, siedmiocyfrowa
    # lokalne: zrodla/01-akty-prawne/lokalne/<woj>/<rok>/00584.pdf
    czesci = pdf.parts
    if "lokalne" in czesci:
        i = czesci.index("lokalne")
        if len(czesci) > i + 2:
            woj, rok = czesci[i + 1], czesci[i + 2]
            k.append(f"DzUrzWoj-{woj}_{rok}_{pdf.stem}")
    # katalogi ulozone <galaz>/<rok>/<pozycja>.pdf, gdzie pozycja bywa
    # goła (1658.pdf) albo z przyrostkiem postaci (249-O.pdf)
    if len(czesci) >= 3:
        pub, rok = czesci[-3], czesci[-2]
        galaz = {"DU": "DzU", "MP": "MP"}.get(pub)
        if galaz and rok.isdigit():
            trzon = re.sub(r"-[A-Z]$", "", pdf.stem)
            if trzon.isdigit():
                k.append(f"{galaz}_{rok}_{int(trzon)}")
                k.append(f"{galaz}_{rok}_{trzon}")
    # dzienniki resortowe: <publikator>/<rok>/00036.pdf — skrót publikatora
    # jest w nazwie pliku tekstowego, nie w ścieżce PDF-a, więc dopasowanie
    # idzie po końcówce nazwy; skorowidz obsługuje to osobnym wpisem.
    return k


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--na-sucho", action="store_true")
    a = p.parse_args()
    if not (a.wykonaj or a.na_sucho):
        p.error("podaj --wykonaj albo --na-sucho")

    print(time.strftime("%H:%M:%S"), "buduje skorowidz skladu...", flush=True)
    skorowidz, po_adresie = zbuduj_skorowidz()
    print(time.strftime("%H:%M:%S"),
          f"plikow tekstowych w skladzie: {len(skorowidz)}"
          f" · adresow publikatorowych: {len(po_adresie)}", flush=True)

    do_usuniecia, bez_tekstu = [], []
    for kat in KATALOGI:
        d = KORZEN / kat
        if not d.is_dir():
            continue
        for pdf in d.rglob("*.pdf"):
            trafiony = None
            for nazwa in kandydaci(pdf):
                t = skorowidz.get(nazwa)
                if t is not None and znakow(t) >= PROG:
                    trafiony = t
                    break
            if trafiony is None and len(pdf.parts) >= 3:
                t = po_adresie.get((pdf.parts[-3], pdf.parts[-2], pdf.stem))
                if t is not None and znakow(t) >= PROG:
                    trafiony = t
            if trafiony is not None:
                do_usuniecia.append((pdf, trafiony))
            else:
                bez_tekstu.append(pdf)
        print(time.strftime("%H:%M:%S"),
              f"  {kat}: do usuniecia {len(do_usuniecia)}, bez tekstu {len(bez_tekstu)}",
              flush=True)

    print(time.strftime("%H:%M:%S"),
          f"RAZEM do usuniecia {len(do_usuniecia)} · bez tekstu w skladzie {len(bez_tekstu)}",
          flush=True)

    WYKAZ_BEZ.write_text(
        "sciezka_pdf\tbajtow\n"
        # Nad zrodlami pracuja rownolegle inne biegi: plik policzony przy budowie
        # skorowidza potrafi zniknac, zanim dojdzie do zapisu wykazu. Brak pliku
        # nie jest bledem tego biegu — pomijamy go.
        + "".join(f"{p.relative_to(KORZEN)}\t{_bajtow(p)}\n"
                  for p in bez_tekstu if _bajtow(p) is not None),
        encoding="utf-8")
    print(time.strftime("%H:%M:%S"), f"wykaz PDF-ow bez tekstu: {WYKAZ_BEZ}", flush=True)

    if a.na_sucho:
        for pdf, t in do_usuniecia[:5]:
            print(f"  przyklad: {pdf.relative_to(KORZEN)} -> {t.relative_to(KORZEN)}")
        return 0

    with DZIENNIK.open("a", encoding="utf-8") as dz:
        if DZIENNIK.stat().st_size == 0:
            dz.write("pdf\tbajtow\ttekst\tznakow\n")
        usuniete = 0
        for i in range(0, len(do_usuniecia), 500):
            paczka = do_usuniecia[i:i + 500]
            for pdf, t in paczka:
                dz.write(f"{pdf.relative_to(KORZEN)}\t{pdf.stat().st_size}\t"
                         f"{t.relative_to(KORZEN)}\t{znakow(t)}\n")
            dz.flush()
            w = subprocess.run([RM, *[str(p) for p, _ in paczka]],
                               capture_output=True, timeout=600)
            if w.returncode != 0:
                print("BLAD kasowania:", w.stderr.decode()[:400], flush=True)
                return 1
            usuniete += len(paczka)
            print(time.strftime("%H:%M:%S"), f"  usuniete {usuniete}/{len(do_usuniecia)}",
                  flush=True)
    print(time.strftime("%H:%M:%S"),
          f"koniec · usuniete {usuniete} · zostawione bez tekstu {len(bez_tekstu)}"
          f" · dziennik {DZIENNIK}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
