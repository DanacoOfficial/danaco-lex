#!/usr/bin/env python3
"""Porządek w wykazie kanałów (`ewidencja/PRZENIESIENIA-kanaly.tsv`) po uwagach weryfikatora kanałów (runda 2).

  • pierwowzór, którego pliku już nie ma (przebudowy 68 zmieniają nazwy przy zmianie sygnatury, naprawa 95 nadała
    plikom M.P. 1946 nazwy wedle ELI) — orzeczenie po numerze DanacoLex na końcu nazwy (dublet → plik orzeczenia
    głównego), M.P. 1946 po oznaczeniu ELI z nazwy pliku kanału (`WMP1946NNNPPPP` → `MP_1946_0NNPPPP`);
  • pierwowzór cudzy, choć orzeczenie o sygnaturze i dacie z kanału ma własny plik (`--wlasne`, wykaz weryfikatora:
    ścieżka kanału, `wlasny_plik=(pokrycie, 'ścieżka')`) — pierwowzór to plik własny;
  • `zrodla/orzeczenia/tsue-cellar/_celex.txt` — wykaz identyfikatorów CELEX, nie dokument — do
    `ewidencja/orzeczenia/tsue-cellar/`;
  • pliki z tekstem zniszczonym (`--uszkodzone`, wykaz weryfikatora: ścieżka, udział U+FFFD, opis) — do
    `zrodla/kwarantanna/2026-09-19-kanaly-uszkodzone/` z zachowaniem ścieżki.
  • z `--pociete`: pierwowzór, który naprawy 109 i 113 pocięły na pozycje (plik wspólny strony albo zeszytu) —
    dopisek, gdzie leży oryginał (kwarantanna) i że treść strony stoi w plikach jej pozycji.
Stary wykaz do `ewidencja/PRZENIESIENIA-kanaly.tsv.przed-112`. Bez `--wykonaj` tylko liczby.

    python-lex baza/naprawy/112_wykaz_kanalow_porzadek.py [--wlasne TSV] [--uszkodzone TSV] [--pociete] [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import ast
import os
import re
import shutil
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
PRZENIESIENIA = ROBOCZE / "PRZENIESIENIA-kanaly.tsv"
ORZECZENIA = KORZEN / "zrodla" / "orzeczenia"
CELEX = "zrodla/orzeczenia/tsue-cellar/_celex.txt"
CELEX_DOKAD = ROBOCZE / "orzeczenia" / "tsue-cellar" / "_celex.txt"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-kanaly-uszkodzone"
SZ = str.maketrans("şŞ", "żŻ")
RX_PIERWOWZOR = re.compile(r"pierwowzór: (\S+\.txt)")
RX_NR = re.compile(r"_(\d+)\.txt$")
RX_WMP = re.compile(r"/W?MP1946(\d{3})(\d{4})\.txt$")
INSTANCJE = ("sad-najwyzszy", "naczelny-sad-administracyjny", "wojewodzkie-sady-administracyjne", "sady-apelacyjne",
             "sady-okregowe", "sady-rejonowe", "sady-powszechne-szczebel-nieustalony", "trybunal-konstytucyjny",
             "krajowa-izba-odwolawcza", "trybunal-sprawiedliwosci-ue", "europejski-trybunal-praw-czlowieka",
             "inne-organy")


def pliki_orzeczen() -> dict[int, str]:
    wynik = {}
    for instancja in INSTANCJE:
        for rok in os.scandir(ORZECZENIA / instancja):
            for p in os.scandir(rok.path):
                m = RX_NR.search(p.name)
                if m:
                    wynik[int(m.group(1))] = os.path.relpath(p.path, KORZEN)
    return wynik


def pociete_pierwowzory() -> dict[str, str]:
    """Nazwa pliku składu pociętego naprawą 109 albo 113 → dopisek z miejscem oryginału."""
    wynik = {}
    ew = ROBOCZE / "akty"
    for nazwa in ("WSPOLNE-STRONY-20260919.tsv", "WSPOLNE-STRONY-20260919-szpalty.tsv"):
        for linia in (ew / nazwa).read_text(encoding="utf-8").splitlines()[1:]:
            pliki, powod = linia.split("\t")
            if powod == "ok":
                for p in pliki.split():
                    wynik[p] = f"naprawa 109, oryginał zrodla/kwarantanna/2026-09-19-wspolne-strony/{p}"
    for nazwa in ("WSPOLNE-PLIKI-20260919.zmienione.txt", "WSPOLNE-PLIKI-20260919-tura2.zmienione.txt"):
        for p in (ew / "DzUrzWoj" / nazwa).read_text(encoding="utf-8").split():
            woj, rok = re.match(r"DzUrzWoj-(.+)_(\d{4})_", p).groups()
            wynik[p] = f"naprawa 113, oryginał zrodla/kwarantanna/2026-09-19-wspolne-pliki-dzurzwoj/{woj}/{rok}/{p}"
    # Pliki przywrócone poprawką (--popraw w 109 i 113) znów są wspólne — bez dopisku.
    for p in list(wynik):
        oryginal = KORZEN / wynik[p].split("oryginał ")[-1]
        m = re.match(r"(?:DzUrzWoj-(.+)_|(DzU|MP)_)(\d{4})_", p)
        galaz = ("DzUrzWoj", m.group(1)) if m.group(1) else (m.group(2),)
        sciezka = KORZEN.joinpath("zrodla", "akty", *galaz, m.group(3), p)
        # porównanie bez różnicy „ş”/„ż” — naprawa 114 poprawia oba pliki niezależnie
        if oryginal.exists() and sciezka.exists() and (sciezka.read_text(encoding="utf-8").translate(SZ)
                                                         == oryginal.read_text(encoding="utf-8").translate(SZ)):
            wynik.pop(p)
    return wynik


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wlasne", type=Path)
    a.add_argument("--uszkodzone", type=Path)
    a.add_argument("--pociete", action="store_true", help="dopisek przy pierwowzorach pociętych naprawami 109 i 113")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    wlasne = {}
    if w.wlasne:
        for linia in w.wlasne.read_text(encoding="utf-8").splitlines():
            sciezka, opis = linia.split("\t")
            pokrycie, plik = ast.literal_eval(opis.removeprefix("wlasny_plik="))
            wlasne[sciezka] = (pokrycie, plik)
    uszkodzone = {}
    if w.uszkodzone:
        for linia in w.uszkodzone.read_text(encoding="utf-8").splitlines():
            if linia.startswith("#"):
                continue
            sciezka, udzial, *_ = linia.split("\t")
            uszkodzone[sciezka] = udzial
    # Tylko „\n” dzieli wiersze (splitlines dzieliłby też na U+2028 i \x1c w opisach).
    linie = PRZENIESIENIA.read_text(encoding="utf-8").split("\n")
    stare = []
    for i, linia in enumerate(linie[1:], 1):
        pola = linia.split("\t")
        if len(pola) < 3 or pola[1] != "kosz":
            continue
        m = RX_PIERWOWZOR.search(pola[2])
        if m and not (KORZEN / m.group(1)).exists():
            stare.append((i, m.group(1)))
    potrzebne_nr = any(p.startswith("zrodla/orzeczenia/") for _, p in stare)
    print(f"pierwowzorów nieistniejących: {len(stare)}", flush=True)
    liczby, do_kwarantanny = Counter(), []
    with psycopg.connect(DSN) as c:
        glowny, indeks = {}, {}
        if potrzebne_nr:
            indeks = pliki_orzeczen()
            nry = [int(RX_NR.search(p).group(1)) for _, p in stare if RX_NR.search(p)]
            glowny = dict(c.execute("SELECT nr, coalesce(duplikat_do, nr) FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)",
                                    (nry,)).fetchall())
        for i, p in stare:
            pola = linie[i].split("\t")
            nowy = None
            if p.startswith("zrodla/orzeczenia/") and RX_NR.search(p):
                nr = int(RX_NR.search(p).group(1))
                nowy = indeks.get(glowny.get(nr, nr))
            elif p.startswith("zrodla/akty/MP/1946/"):
                m = RX_WMP.search(pola[0])
                if m and (KORZEN / f"zrodla/akty/MP/1946/MP_1946_{m.group(1)}{m.group(2)}.txt").exists():
                    nowy = f"zrodla/akty/MP/1946/MP_1946_{m.group(1)}{m.group(2)}.txt"
                else:
                    poz = re.search(r"MP_1946_(\d+)\.txt$", p).group(1)
                    warianty = sorted(x.name for x in (KORZEN / "zrodla/akty/MP/1946").glob(f"MP_1946_0??{int(poz):04d}.txt"))
                    if warianty:
                        nowy = "zrodla/akty/MP/1946/" + warianty[0]
                        pola[2] = pola[2].replace(p, p + f" (dziś wedle ELI: {', '.join(warianty)})")
            if nowy:
                pola[2] = pola[2].replace(f"pierwowzór: {p}", f"pierwowzór: {nowy}")
                linie[i] = "\t".join(pola)
                liczby["pierwowzór odświeżony"] += 1
            else:
                liczby["pierwowzór nieodnaleziony"] += 1
                print(f"  nieodnaleziony: {pola[0]} → {p}")
    for i, linia in enumerate(linie[1:], 1):
        pola = linia.split("\t")
        if len(pola) < 3:
            continue
        if pola[0] in wlasne and pola[1] == "kosz":
            pokrycie, plik = wlasne[pola[0]]
            if not (KORZEN / plik).exists():
                liczby["plik własny nieistniejący"] += 1
                continue
            linie[i] = (f"{pola[0]}\tkosz\torzeczenie o sygnaturze i dacie z kanału ma własny plik w składzie"
                        f" (pokrycie gontów {pokrycie:.3f}; naprawa 112 19.09.2026); pierwowzór: {plik}")
            liczby["pierwowzór własny zamiast cudzego"] += 1
        elif pola[0] == CELEX:
            linie[i] = f"{pola[0]}\tewidencja\twykaz identyfikatorów CELEX, nie dokument; {CELEX_DOKAD.relative_to(KORZEN)}"
            liczby["wykaz CELEX do ewidencji"] += 1
        elif pola[0] in uszkodzone and pola[1] == "zostaje":
            linie[i] = (f"{pola[0]}\tkwarantanna\ttekst zniszczony (znaki U+FFFD: {uszkodzone[pola[0]]}); "
                        f"{(KWARANTANNA / pola[0].removeprefix('zrodla/')).relative_to(KORZEN)}")
            liczby["zniszczony do kwarantanny"] += 1
            do_kwarantanny.append(pola[0])
    if w.pociete:
        pociete = pociete_pierwowzory()
        for i, linia in enumerate(linie[1:], 1):
            pola = linia.split("\t")
            if len(pola) < 3 or pola[1] != "kosz" or "pocięty 19.09.2026" in pola[2]:
                continue
            m = RX_PIERWOWZOR.search(pola[2])
            if m and m.group(1).rsplit("/", 1)[-1] in pociete:
                linie[i] = f"{linia}; pierwowzór pocięty 19.09.2026 na pozycje — {pociete[m.group(1).rsplit('/', 1)[-1]]}"
                liczby["pierwowzór pocięty — dopisek"] += 1
    for k, v in liczby.items():
        print(f"  {k}: {v}")
    if not w.wykonaj:
        return 0
    for sciezka in do_kwarantanny:
        zrodlo, cel = KORZEN / sciezka, KWARANTANNA / sciezka.removeprefix("zrodla/")
        if zrodlo.exists():
            cel.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(zrodlo, cel)
    if (KORZEN / CELEX).exists():
        CELEX_DOKAD.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(KORZEN / CELEX, CELEX_DOKAD)
    kopia, n = PRZENIESIENIA.with_name(PRZENIESIENIA.name + ".przed-112"), 1
    while kopia.exists():  # kolejny bieg nie nadpisuje kopii sprzed poprzedniego
        n += 1
        kopia = PRZENIESIENIA.with_name(f"{PRZENIESIENIA.name}.przed-112-{n}")
    shutil.copy2(PRZENIESIENIA, kopia)
    PRZENIESIENIA.write_text("\n".join(linie), encoding="utf-8")
    print("zapisano")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
