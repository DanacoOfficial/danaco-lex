#!/usr/bin/env python3
"""Linie orzecznicze redakcyjne do składu: jeden plik `.txt` na linię, ułożony wedle dziedziny.

Ustalenia Operatora z 19.09.2026:
  zrodla/linie-orzecznicze/<dziedzina>/<tytuł do 80 znaków>_<DanacoLex>.txt
  w pliku: metryczka (Tytuł, Autor, Rok, Status, Dziedzina, Zagadnienie, DanacoLex), pusty wiersz,
  sekcja `Orzeczenia w linii:` (gdy linia je ma), na końcu `Treść:` i pełny tekst omówienia bez zmian.
Źródło: zrodla/pismiennictwo/linie/teksty-md/<id>_<tytuł>.md; wiersz bazy: pismiennictwo.linia
z rodzaj='zrodlowa' i id_zrodlowe = id z pliku. Bazę tylko się czyta. Pliki `.md` zostają na miejscu.
Istniejący plik nie jest nadpisywany (bieg wznawialny); inna treść pod tą samą nazwą to konflikt w raporcie.

    python-lex baza/naprawy/69_linie_do_skladu.py --polowa 1/2 --cel /tmp/probka
    python-lex baza/naprawy/69_linie_do_skladu.py --polowa 1/2 --wykonaj [--wykaz wykaz.tsv]
"""
from __future__ import annotations

import argparse
import ast
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla" / "pismiennictwo" / "linie" / "teksty-md"
SKLAD = KORZEN / "zrodla" / "linie-orzecznicze"
RX_PLIK = re.compile(r"^(\d+)_.*\.md$")
RX_POLE = re.compile(r"^- (id|tytul|autor|rok|status|dziedzina|zagadnienie|liczba_pogladow|liczba_cytowanych"
                     r"|tresc|sciezka|licencja): ?", re.MULTILINE)
RX_ORZECZENIA = re.compile(r"^## Orzeczenia w linii \((\d+)\)\n", re.MULTILINE)
RX_TYTUL = re.compile(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż.-]+")
DLUGOSC_TYTULU = 80


def pliki_polowy(polowa: str) -> list[Path]:
    k, n = map(int, polowa.split("/"))
    if not 1 <= k <= n:
        raise SystemExit(f"--polowa {polowa}: oczekiwano K/N, 1 ≤ K ≤ N")
    wszystkie = sorted((p for p in ZRODLO.iterdir() if RX_PLIK.match(p.name)), key=lambda p: p.name)
    rozmiar = math.ceil(len(wszystkie) / n)
    return wszystkie[(k - 1) * rozmiar:k * rozmiar]


def rozbierz(plik: Path) -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Pola metryki `- klucz: wartość` (tresc wielowierszowa do pola `sciezka`) i krotki orzeczeń linii."""
    tekst = plik.read_text(encoding="utf-8")
    m = RX_ORZECZENIA.search(tekst)
    glowa, ogon = (tekst[:m.start()], tekst[m.end():]) if m else (tekst, "")
    trafienia = list(RX_POLE.finditer(glowa))
    pola = {}
    for i, t in enumerate(trafienia):
        koniec = trafienia[i + 1].start() if i + 1 < len(trafienia) else len(glowa)
        pola[t.group(1)] = glowa[t.end():koniec]
    pola["tresc"] = pola.get("tresc", "").removesuffix("\n")
    orzeczenia = []
    for wiersz in filter(str.strip, ogon.split("\n")):
        if not wiersz.startswith("- ("):
            raise ValueError(f"{plik.name}: nieoczekiwany wiersz w sekcji orzeczeń: {wiersz[:80]!r}")
        _, sygnatura, numer = ast.literal_eval(wiersz[2:])
        orzeczenia.append((sygnatura, numer))
    if m and len(orzeczenia) != int(m.group(1)):
        raise ValueError(f"{plik.name}: sekcja zapowiada {m.group(1)} orzeczeń, jest {len(orzeczenia)}")
    return pola, orzeczenia


def katalog_dziedziny(dziedzina: str) -> str:
    bez_ogonkow = unicodedata.normalize("NFKD", dziedzina.replace("ł", "l").replace("Ł", "L"))
    ascii_ = "".join(z for z in bez_ogonkow if not unicodedata.combining(z)).lower()
    return "-".join(ascii_.split()) or "bez-dziedziny"


def nazwa_pliku(tytul: str, nr: int) -> str:
    rdzen = RX_TYTUL.sub("_", tytul[:DLUGOSC_TYTULU]).strip("_") or "bez-tytulu"
    return f"{rdzen}_{nr}.txt"


def bez_odstepow(sygnatura: str | None) -> str:
    return "".join((sygnatura or "").split()).upper()


def zloz(b: dict, orzeczenia: list[tuple[str, str]],
         danacolex: dict[int, tuple[int, str | None]]) -> tuple[str, int]:
    """Tekst pliku i liczba odrzuconych dopisków. DanacoLex orzeczenia tylko przy niepustej, zgodnej sygnaturze.

    Powiązania naprawiono 19.09.2026 po sygnaturze (naprawa 77): 6 725 z 8 878 wskazuje orzeczenie o zgodnej sygnaturze,
    reszty nie ma w bazie albo jest niejednoznaczna. Istniejące pliki dostały dopiski naprawą 78.
    """
    metryka = [f"Tytuł: {b['tytul']}", f"Autor: {b['autor']}", f"Rok: {b['rok']}", f"Status: {b['status']}",
               f"Dziedzina: {b['dziedzina']}", f"Zagadnienie: {b['zagadnienie']}", f"DanacoLex: {b['nr']}"]
    wiersze = [w.rstrip() for w in metryka] + [""]
    odrzucone = 0
    if orzeczenia:
        wiersze.append("Orzeczenia w linii:")
        for poz, (sygnatura, numer) in enumerate(orzeczenia, 1):
            nr, syg_orz = danacolex.get(poz, (None, None))
            klucz = bez_odstepow(sygnatura)
            zgodne = nr is not None and klucz != "" and bez_odstepow(syg_orz) == klucz
            odrzucone += nr is not None and not zgodne
            dopisek = f" — DanacoLex {nr}" if zgodne else ""
            wiersze.append(f"{poz}. {sygnatura} (numer {numer}){dopisek}")
        wiersze.append("")
    tresc = b["tresc"]
    return "\n".join([*wiersze, "Treść:", tresc]) + ("" if tresc.endswith("\n") else "\n"), odrzucone


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--polowa", required=True, help="K/N — K-ta z N kolejnych części posortowanej listy plików")
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--wykonaj", action="store_true", help="zapis do zrodla/linie-orzecznicze")
    g.add_argument("--cel", type=Path, help="katalog próbny poza składem")
    a.add_argument("--wykaz", type=Path, help="TSV: plik .md → plik .txt → stan")
    w = a.parse_args()
    cel = SKLAD if w.wykonaj else w.cel
    pliki = pliki_polowy(w.polowa)
    with psycopg.connect(DSN) as c:
        c.read_only = True
        baza = {r[0]: dict(zip(("id_zr", "id", "nr", "tytul", "autor", "rok", "status", "dziedzina", "zagadnienie",
                                "tresc"), r))
                for r in c.execute("""SELECT id_zrodlowe, id, nr, tytul, autor, rok, status, dziedzina, zagadnienie,
                                             tresc FROM pismiennictwo.linia WHERE rodzaj = 'zrodlowa'""")}
        powiazania: dict[int, dict[int, tuple[int, str | None]]] = {}
        for linia_id, pozycja, nr, syg_orz in c.execute("""SELECT lo.linia_id, lo.pozycja, lo.orzeczenie_nr, o.sygnatura
                                                           FROM pismiennictwo.linia_orzeczenie lo
                                                           JOIN pismiennictwo.linia l ON l.id = lo.linia_id
                                                           LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = lo.orzeczenie_nr
                                                           WHERE l.rodzaj = 'zrodlowa'"""):
            powiazania.setdefault(linia_id, {})[pozycja] = (nr, syg_orz)
    stan = {"zapisano": 0, "juz_byl": 0, "konflikt": 0, "bez_dopasowania": 0}
    odrzuconych_dopiskow = 0
    bez_dopasowania, konflikty, wykaz = [], [], []
    for plik in pliki:
        pola, orzeczenia = rozbierz(plik)
        fid = int(pola.get("id", "0").strip() or 0)
        b = baza.get(fid)
        powod = None
        if b is None:
            powod = f"brak wiersza bazy z id_zrodlowe={fid}"
        elif int(RX_PLIK.match(plik.name).group(1)) != fid:
            powod = f"prefiks nazwy ≠ id z pliku ({fid})"
        elif pola.get("tytul", "").strip() != b["tytul"]:
            powod = "tytuł w pliku ≠ tytuł w bazie"
        elif pola["tresc"] != b["tresc"]:
            powod = "treść w pliku ≠ treść w bazie"
        if powod:
            stan["bez_dopasowania"] += 1
            bez_dopasowania.append(f"{plik.name}\t{powod}")
            wykaz.append(f"{plik.name}\t\tbez_dopasowania: {powod}")
            continue
        docelowy = cel / katalog_dziedziny(b["dziedzina"]) / nazwa_pliku(b["tytul"], b["nr"])
        tekst, odrzucone = zloz(b | {"tresc": pola["tresc"]}, orzeczenia, powiazania.get(b["id"], {}))
        odrzuconych_dopiskow += odrzucone
        docelowy.parent.mkdir(parents=True, exist_ok=True)
        try:
            with docelowy.open("x", encoding="utf-8") as f:
                f.write(tekst)
            wynik = "zapisano"
        except FileExistsError:
            wynik = "juz_byl" if docelowy.read_text(encoding="utf-8") == tekst else "konflikt"
            if wynik == "konflikt":
                konflikty.append(str(docelowy))
        stan[wynik] += 1
        wykaz.append(f"{plik.name}\t{docelowy.relative_to(cel)}\t{wynik}")
    if w.wykaz:
        w.wykaz.write_text("".join(f"{x}\n" for x in wykaz), encoding="utf-8")
    print(f"połowa {w.polowa}: plików .md {len(pliki)} ({pliki[0].name if pliki else '-'} … "
          f"{pliki[-1].name if pliki else '-'})")
    print(" ".join(f"{k}={v}" for k, v in stan.items()))
    print(f"dopiskow DanacoLex odrzuconych (sygnatura orzeczenia z bazy ≠ sygnatura z linii): {odrzuconych_dopiskow}")
    for x in bez_dopasowania:
        print(f"BEZ DOPASOWANIA\t{x}")
    for x in konflikty:
        print(f"KONFLIKT (nie nadpisano)\t{x}")
    return 1 if stan["konflikt"] else 0


if __name__ == "__main__":
    sys.exit(main())
