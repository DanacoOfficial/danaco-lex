#!/usr/bin/env python3
"""OCR aktów prawa miejscowego, z których w składzie została sama żywa pagina.

478 aktów z roczników sprzed 2012 ma w składzie plik na kilkadziesiąt znaków:
nagłówek strony i nic więcej. Sprawdzone ponownym pobraniem — treść tych aktów
jest w PDF obrazem, nie tekstem, więc pobieranie ich nie odzyska. Bez OCR zostają
w repozytorium pustymi skorupami, czyli fałszywym pokryciem.

Wejście dwojakie: wiersze `KWARANTANNA.tsv` z powodem OCR oraz wykaz plików,
które przeszły przez próg 200 bajtów kontroli składu, a mimo to niosą samą paginę.

Bramka jakości przed wpisem — bełkot nie wchodzi ani do składu, ani do bazy.
Akt, który jej nie przejdzie, zostaje w kwarantannie z powodem mówiącym, co
zawiodło. Lepiej zostawić akt bez tekstu niż wpisać bełkot.

Kodowanie: OCR bywa oddaje tekst z wadą cp1250 tych roczników („Urzêdowy").
Naprawia to `kodowanie_cp1250`, napisany wprost dla tych dzienników.

Skany PDF zostają na dysku, poza składem — to jedyny egzemplarz obrazu.

Użycie:
    OMP_THREAD_LIMIT=1 python3 kontrola/ocr_pustych_skorup.py --procesy 4
    python3 kontrola/ocr_pustych_skorup.py --sucho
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

KORZEN = Path(__file__).resolve().parents[1]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
KWARANTANNA = SKLAD / "KWARANTANNA.tsv"
LISTA_NADPROGOWA = KORZEN / "kontrola" / "sama-pagina-powyzej-progu.lst"
SKANY = KORZEN / "zrodla" / "90-poza-baza" / "prawo-miejscowe-skany"
RAPORT = KORZEN / "kontrola" / "ocr-pustych-skorup.tsv"

sys.path.insert(0, str(KORZEN / "kontrola"))
sys.path.insert(0, str(KORZEN / "pozyskiwanie" / "eli-sejm" / "narzedzia-tekstu"))
import kodowanie_cp1250 as kod                                      # noqa: E402
from odzysk_kwarantanny import (DOMENY, R_NAZWA, kod_publikatora,   # noqa: E402
                                pobierz, sama_pagina)

POWOD_OCR = "tresc-aktu-jest-obrazem-wymaga-ocr-pdf-sprawdzony-ponownym-pobraniem"
LOKALNE = KORZEN / "zrodla" / "01-akty-prawne" / "lokalne"
NARUSZENIA = KORZEN / "kontrola" / "naruszenia-skladu.txt"

# Reguly odzysku znaku paragrafu - te same, ktorych uzywa bieg samorzadow,
# czyli wzorce biegu 123 bez tego na cyfre 8.
sys.path.insert(0, str(KORZEN / "baza" / "czyszczenie"))
from paragraf_z_dolara import PODMIANY                              # noqa: E402
BIEG = os.environ.get("BIEG", "ocr-pustych-skorup-20260916")
COFNIECIE = KORZEN / "baza" / "robocze" / BIEG

ROZDZIELCZOSC = 300
POLSKIE = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
PROG_ZNAKOW = 200
PROG_LITER = 0.60
PROG_DIAKRYTYKI = 0.010


def miary(t: str) -> dict:
    bez = re.sub(r"\s", "", t)
    lit = [z for z in bez if z.isalpha()]
    dia = [z for z in lit if z in POLSKIE]
    return {"znakow": len(t.strip()),
            "udzial_liter": len(lit) / max(len(bez), 1),
            "udzial_diakrytyki": len(dia) / max(len(lit), 1)}


def ocena(t: str) -> tuple[bool, str, dict]:
    try:
        t.encode("utf-8")
    except UnicodeEncodeError:
        return False, "wynik-nie-jest-poprawnym-utf8", {}
    m = miary(t)
    if m["znakow"] < PROG_ZNAKOW:
        return False, f"ocr-ponizej-{PROG_ZNAKOW}-znakow", m
    if m["udzial_liter"] < PROG_LITER:
        return False, f"ocr-udzial-liter-{m['udzial_liter']:.3f}", m
    if m["udzial_diakrytyki"] < PROG_DIAKRYTYKI:
        return False, f"ocr-bez-polskich-znakow-{m['udzial_diakrytyki']:.4f}", m
    return True, "", m


def ocr(pdf: Path) -> str:
    """Strony renderowane osobno. OMP_THREAD_LIMIT=1, bo inaczej tesseract
    rozkłada jedną stronę na wszystkie rdzenie i pula N procesów zajmuje
    wielokrotność N. --psm 3, bo --psm 1 skleja szpalty w tych rocznikach."""
    srodowisko = {**os.environ, "OMP_THREAD_LIMIT": "1"}
    with tempfile.TemporaryDirectory(prefix="skorupa-") as tmp:
        subprocess.run(["pdftoppm", "-r", str(ROZDZIELCZOSC), "-gray", "-png",
                        str(pdf), str(Path(tmp) / "str")],
                       capture_output=True, timeout=1800, check=False)
        czesci = []
        for obraz in sorted(Path(tmp).glob("str-*.png")):
            w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                               capture_output=True, timeout=1800, env=srodowisko)
            czesci.append(w.stdout.decode("utf-8", errors="replace"))
    return "\n".join(czesci).replace("\x00", "").strip()


def przerob(sciezka_txt: str) -> dict:
    cel = Path(sciezka_txt)
    m = R_NAZWA.match(cel.name)
    if not m:
        return {"plik": sciezka_txt, "stan": "nazwa-nierozpoznana"}
    woj, rok = m["woj"], int(m["rok"])
    vol, pos = int(m["vol"] or 0), int(m["pos"])
    if woj not in DOMENY:
        return {"plik": sciezka_txt, "stan": "dziennik-nieznany"}

    kat_skanu = SKANY / woj / str(rok)
    kat_skanu.mkdir(parents=True, exist_ok=True)
    skan = kat_skanu / f"{cel.stem}.pdf"
    if not skan.exists():
        baza = f"https://{DOMENY[woj]}/"
        kodp = kod_publikatora(woj)
        dane = pobierz(f"{baza}api/eli/acts/{kodp}/{rok}/{pos}/text.pdf") if kodp else b""
        if not dane.startswith(b"%PDF"):
            dane = pobierz(f"{baza}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
        if not dane.startswith(b"%PDF"):
            return {"plik": sciezka_txt, "stan": "pdf-niedostepny"}
        skan.write_bytes(dane)

    try:
        tekst = ocr(skan)
    except Exception as e:
        return {"plik": sciezka_txt, "stan": f"blad-ocr:{type(e).__name__}"}

    for wzor, znak in PODMIANY:
        tekst = wzor.sub(znak, tekst)
    naprawione = False
    if kod.dotkniety(tekst):
        po = kod.napraw(tekst)
        if kod.naprawa_bezpieczna(tekst, po):
            tekst, naprawione = po, True

    dobry, powod, mm = ocena(tekst)
    if not dobry:
        return {"plik": sciezka_txt, "stan": powod, "miary": mm}
    stare = cel.read_text(encoding="utf-8", errors="replace") if cel.exists() else ""
    if len(tekst.strip()) <= len(stare.strip()):
        return {"plik": sciezka_txt, "stan": "ocr-nie-dluzszy-niz-obecny", "miary": mm}
    return {"plik": sciezka_txt, "stan": "odzyskany", "tekst": tekst,
            "miary": mm, "kodowanie": naprawione}


def wejscie_ponizej_progu() -> list[str]:
    """Pliki, ktore kontrola skladu zglasza jako krotsze niz 200 bajtow.

    To ten sam rodzaj wady, co puste skorupy: w pliku stoi sam naglowek albo
    oznaczenie zalacznika, a wlasciwa tresc jest w PDF obrazem. Czesc ma przy tym
    zepsute kodowanie strony 1250, ktorego dyzur kodowania nie naprawi, bo omija
    pliki ponizej progu.
    """
    if not NARUSZENIA.exists():
        return []
    pliki = []
    for linia in NARUSZENIA.read_text(encoding="utf-8").split("\n"):
        if "tresc ponizej 200 B:" in linia:
            wzgledna = linia.split("tresc ponizej 200 B:", 1)[1].strip()
            if wzgledna.startswith("DzUrzWoj/"):
                pliki.append(str(SKLAD / wzgledna))
    return pliki


def wejscie_puste() -> list[str]:
    """Pozycje z `_puste.txt`: akty, z ktorych pdftotext nie wyciagnal nic, bo PDF
    jest obrazem. Plik skladu dla nich nie powstal wcale, wiec trzeba go utworzyc.
    Sam PDF tez nie zostal - bieg pobierajacy odrzuca go, gdy nie ma z niego tekstu.
    """
    pliki: list[str] = []
    for wykaz in sorted(LOKALNE.glob("*/*/_puste.txt")):
        woj, rok = wykaz.parent.parent.name, wykaz.parent.name
        for klucz in wykaz.read_text(encoding="utf-8").split():
            if klucz.strip():
                pliki.append(str(SKLAD / "DzUrzWoj" / woj / rok /
                                 f"DzUrzWoj-{woj}_{rok}_{klucz.strip()}.txt"))
    return pliki


def wejscie() -> list[str]:
    pliki: list[str] = []
    for linia in KWARANTANNA.read_text(encoding="utf-8").splitlines()[1:]:
        c = linia.split("\t")
        if len(c) > 1 and c[1] == POWOD_OCR:
            p = Path(c[0])
            pliki.append(str(p if p.is_absolute() else SKLAD / p))
    if LISTA_NADPROGOWA.exists():
        for linia in LISTA_NADPROGOWA.read_text(encoding="utf-8").split():
            if linia.strip():
                pliki.append(str(SKLAD / linia.strip()))
    return sorted(dict.fromkeys(pliki))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sucho", action="store_true")
    ap.add_argument("--procesy", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--zrodlo", choices=["kwarantanna", "puste", "ponizej-progu"],
                    default="kwarantanna")
    a = ap.parse_args()

    if a.zrodlo == "puste":
        # Tu plik skladu jeszcze nie istnieje - bierzemy tylko te, ktorych brak.
        pliki = [x for x in wejscie_puste() if not Path(x).exists()]
    elif a.zrodlo == "ponizej-progu":
        pliki = wejscie_ponizej_progu()
    else:
        pliki = wejscie()
    if a.limit:
        pliki = pliki[:a.limit]
    print(f"{time.strftime('%F %T')} do OCR: {len(pliki)} aktów, {a.procesy} procesów",
          flush=True)
    COFNIECIE.mkdir(parents=True, exist_ok=True)

    liczniki: dict[str, int] = {}
    do_kwarantanny: list[tuple[str, str]] = []
    kodowania = 0
    start = time.time()
    with ProcessPoolExecutor(a.procesy) as pula, RAPORT.open("w", encoding="utf-8") as raport:
        raport.write("plik\tstan\tznakow\tudzial_liter\tudzial_diakrytyki\tkodowanie\n")
        # as_completed, nie map: map oddaje wyniki w kolejnosci zgloszenia, wiec
        # jeden akt olbrzymi (malopolskie 2020 poz. 3769 - 80 MB, 68 stron)
        # wstrzymywal meldunki o wszystkich gotowych po nim. Log milczal 20 minut,
        # choc bieg pracowal. Teraz kazdy gotowy akt melduje sie od razu.
        biegi = {pula.submit(przerob, x): x for x in pliki}
        for i, gotowe in enumerate(as_completed(biegi), 1):
            w = gotowe.result()
            stan = w["stan"]
            liczniki[stan] = liczniki.get(stan, 0) + 1
            if w.get("kodowanie"):
                kodowania += 1
            if stan == "odzyskany" and not a.sucho:
                cel = Path(w["plik"])
                if cel.exists():
                    shutil.copy2(cel, COFNIECIE / cel.name)
                cel.parent.mkdir(parents=True, exist_ok=True)
                cel.write_text(w["tekst"], encoding="utf-8")
            elif not a.sucho and stan.startswith(("ocr-", "pdf-", "blad-")):
                # Tekstu nie da sie odzyskac. Plik skladu, jezeli istnieje, zostaje
                # pusta skorupa - wiec wpisujemy go do kwarantanny z powodem, zeby
                # nie udawal pokrycia. Skan zostaje na dysku do kolejnego podejscia.
                do_kwarantanny.append((w["plik"], stan))
            mm = w.get("miary") or {}
            raport.write(f"{w['plik']}\t{stan}\t{mm.get('znakow', '')}\t"
                         f"{mm.get('udzial_liter', '')}\t{mm.get('udzial_diakrytyki', '')}\t"
                         f"{int(bool(w.get('kodowanie')))}\n")
            if i % 20 == 0 or (time.time() - start) > 60 * (i // 20 + 1):
                print(f"{time.strftime('%F %T')}   {i}/{len(pliki)} · {liczniki} · "
                      f"{i / max(time.time() - start, 1) * 60:.0f}/min", flush=True)

    if do_kwarantanny and not a.sucho:
        znane = set()
        if KWARANTANNA.exists():
            znane = {w.split("\t")[0] for w in KWARANTANNA.read_text(encoding="utf-8").split("\n")}
        with KWARANTANNA.open("a", encoding="utf-8") as kw:
            for sciezka, powod in do_kwarantanny:
                wzgledna = str(Path(sciezka).relative_to(SKLAD)) \
                    if str(sciezka).startswith(str(SKLAD)) else sciezka
                if wzgledna in znane:
                    continue
                bajty = Path(sciezka).stat().st_size if Path(sciezka).exists() else 0
                kw.write(f"{wzgledna}\t{powod}\t{bajty}\n")
        print(f"do kwarantanny dopisane: {len(do_kwarantanny)}", flush=True)

    print(f"{time.strftime('%F %T')} koniec · {liczniki} · naprawa kodowania: {kodowania}",
          flush=True)
    print(f"raport: {RAPORT} · skany: {SKANY} · cofnięcie: {COFNIECIE}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
