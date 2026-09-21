#!/usr/bin/env python3
"""Gałęzie kanałowe orzecznictwa do układu instancja/rok: co materiał, co powtórzenie.

W `zrodla_biblioteka/orzeczenia/` obok trzynastu gałęzi instancji stoi dwadzieścia jeden gałęzi
nazwanych od miejsca pobrania (`archiwum-rtf-danaco`, `etpcz-hudoc`, `tsue-cellar`, …).
Leżą tam pliki, które strumień kanałów oznaczył „zostaje", bo automat nie potwierdził,
że ich treść jest już w składzie. Ten bieg rozstrzyga każdy plik osobno:

  powtorzenie             — treść pokryta plikiem składu (pokrycie ≥ próg); plik jest
                            kopią, nie nowym materiałem,
  material-brak-orzeczenia— w składzie nie ma orzeczenia o tej sygnaturze i dacie,
  material-tresc-bogatsza — orzeczenie jest, ale plik kanału niesie treść, której
                            plik składu nie ma,
  nierozpoznane           — z pliku nie da się odczytać sygnatury albo daty.

Pokrycie liczone gontami ośmiu słów (jak naprawa 108), po zdjęciu białych znaków.

Bieg `--na-sucho` (domyślny) wyłącznie mierzy i pisze wykaz
`ewidencja/orzeczenia/KANALY-KLASYFIKACJA.tsv`. Niczego nie przenosi.

    python-lex baza/naprawy/124_kanaly_orzeczen_do_skladu.py --na-sucho
    python-lex baza/naprawy/124_kanaly_orzeczen_do_skladu.py --na-sucho --galaz archiwum-rtf-danaco
    python-lex baza/naprawy/124_kanaly_orzeczen_do_skladu.py --na-sucho --probka 500
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla_biblioteka" / "orzeczenia"
EWIDENCJA = ROBOCZE / "orzeczenia"
WYKAZ = EWIDENCJA / "KANALY-KLASYFIKACJA.tsv"
PROG_POKRYCIA = 0.90
GONT = 8

INSTANCJE = (
    "wojewodzkie-sady-administracyjne", "naczelny-sad-administracyjny", "sady-okregowe",
    "sad-najwyzszy", "sady-rejonowe", "sady-apelacyjne", "krajowa-izba-odwolawcza",
    "trybunal-sprawiedliwosci-ue", "trybunal-konstytucyjny", "europejski-trybunal-praw-czlowieka",
    "sady-powszechne-szczebel-nieustalony", "inne-organy", "kio-uzp",
)

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "września": 9, "wrzesnia": 9, "października": 10,
    "pazdziernika": 10, "listopada": 11, "grudnia": 12,
}

W_DATA = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
W_DATA_SLOWNA = re.compile(r"(\d{1,2})\s+([a-ząćęłńóśźż]+)\s+(\d{4})\s*r", re.IGNORECASE)
W_SYG_NAGLOWEK = re.compile(r"^Sygn(?:atura)?\.?\s*(?:akt:?)?\s*(.+?)\s*$", re.IGNORECASE)
W_SYG_POLE = re.compile(r"^Sygnatura:\s*(.+?)\s*$")
W_DATA_POLE = re.compile(r"^Data:\s*(\d{4}-\d{2}-\d{2})")
W_SPRAWA = re.compile(r"^Sprawa\s+([A-Za-z]{1,4}\s*\d+/\d+.*)$")


def bez_ogonkow(t: str) -> str:
    return "".join(z for z in unicodedata.normalize("NFD", t) if unicodedata.category(z) != "Mn")


def klucz_sygnatury(syg: str) -> str:
    """Sygnatura w postaci, w jakiej stoi w nazwie pliku składu: bez ogonków, _ zamiast / i spacji."""
    s = bez_ogonkow(syg).upper().replace("–", "-")
    s = re.sub(r"[^A-Z0-9/\-\s.]", " ", s)
    s = re.sub(r"[\s/.]+", "_", s.strip())
    return re.sub(r"_+", "_", s).strip("_")


def gonty(tekst: str) -> set[str]:
    slowa = bez_ogonkow(tekst).lower().split()
    if len(slowa) < GONT:
        return {" ".join(slowa)} if slowa else set()
    return {" ".join(slowa[i:i + GONT]) for i in range(len(slowa) - GONT + 1)}


def indeks_skladu() -> tuple[dict[str, str], dict[str, list[str]]]:
    """Dwa indeksy z nazw plików składu: po (sygnatura, data) i po samej sygnaturze."""
    indeks: dict[str, str] = {}
    po_sygnaturze: dict[str, list[str]] = {}
    for instancja in INSTANCJE:
        korzen = SKLAD / instancja
        if not korzen.is_dir():
            continue
        for rok in os.scandir(korzen):
            if not rok.is_dir():
                continue
            for wpis in os.scandir(rok.path):
                czesci = wpis.name.removesuffix(".txt").rsplit("_", 2)
                if len(czesci) != 3:
                    continue
                syg, data, _nr = czesci
                klucz = klucz_sygnatury(syg)
                indeks.setdefault(f"{klucz}|{data}", wpis.path)
                po_sygnaturze.setdefault(klucz, []).append(wpis.path)
    return indeks, po_sygnaturze


# --- odczyt metryki z pliku kanału, gałąź po gałęzi ------------------------------

def _data_slowna(tekst: str) -> str:
    m = W_DATA_SLOWNA.search(tekst)
    if not m:
        return ""
    dzien, miesiac, rok = m.group(1), MIESIACE.get(bez_ogonkow(m.group(2)).lower()), m.group(3)
    if not miesiac:
        return ""
    return f"{rok}-{miesiac:02d}-{int(dzien):02d}"


def metryka_archiwum_rtf(sciezka: Path, tekst: str) -> tuple[str, str]:
    pierwsza = tekst.split("\n", 1)[0].lstrip("*")
    data = W_DATA.search(pierwsza)
    if data:
        ogon = pierwsza[data.end():].strip()
        if ogon:
            return ogon, data.group(0)
    # zapas: nazwa pliku „rodzaj-sad-RRRR-MM-DD-sygnatura-id"
    m = re.search(r"(\d{4}-\d{2}-\d{2})-(.+)-\d+$", sciezka.stem)
    return (m.group(2).replace("-", " "), m.group(1)) if m else ("", "")


def metryka_pola(_sciezka: Path, tekst: str) -> tuple[str, str]:
    syg = data = ""
    for linia in tekst.split("\n", 12)[:12]:
        if not syg:
            m = W_SYG_POLE.match(linia) or re.match(r"^Sygnatura:\s*(.+)$", linia)
            if m:
                syg = m.group(1).strip()
        if not data:
            m = W_DATA_POLE.match(linia) or re.match(r"^Data:\s*(\d{4}-\d{2}-\d{2})", linia)
            if m:
                data = m.group(1)
    return syg, data


def metryka_naglowek(_sciezka: Path, tekst: str) -> tuple[str, str]:
    """Pliki z „Sygn. akt …" w nagłówku i datą zapisaną słownie („z dnia 22 stycznia 2019 r.")."""
    syg = ""
    for linia in tekst.split("\n")[:120]:
        goła = linia.strip()
        m = W_SYG_NAGLOWEK.match(goła) or W_SPRAWA.match(goła)
        if m and any(z.isdigit() for z in m.group(1)):
            syg = m.group(1).rstrip(":;,. ")
            break
    return syg, _data_slowna(tekst[:6000])


def metryka_cbosa(_sciezka: Path, tekst: str) -> tuple[str, str]:
    pierwsza = tekst.split("\n", 1)[0]
    m = re.match(r"^(.+?)\s+-\s+.*?z\s+(\d{4}-\d{2}-\d{2})", pierwsza)
    return (m.group(1), m.group(2)) if m else metryka_naglowek(_sciezka, tekst)


def metryka_tsue(sciezka: Path, tekst: str) -> tuple[str, str]:
    """CELEX sektora 6: 6<rok><sąd><rodzaj><numer>. Sąd: C Trybunał, T Sąd, F Sąd ds. Służby Publicznej.

    62006CJ0102 → C-102/06, 61998TJ0192 → T-192/98, 62009FO0011 → F-11/09.
    """
    m = re.match(r"^6(\d{4})([CTF])([A-Z])(\d{4})", sciezka.stem)
    if not m:
        return "", ""
    rok, sad, _rodzaj, numer = m.group(1), m.group(2), m.group(3), int(m.group(4))
    return f"{sad}-{numer}/{rok[2:]}", _data_slowna(tekst[:4000]) or ""


def metryka_hudoc(sciezka: Path, _tekst: str, mapa: dict[str, tuple[str, str]]) -> tuple[str, str]:
    return mapa.get(sciezka.stem, ("", ""))


def mapa_hudoc() -> dict[str, tuple[str, str]]:
    plik = EWIDENCJA / "etpcz-hudoc" / "metadane.jsonl"
    mapa: dict[str, tuple[str, str]] = {}
    if not plik.is_file():
        return mapa
    with plik.open(encoding="utf-8", errors="replace") as f:
        for linia in f:
            try:
                d = json.loads(linia)
            except json.JSONDecodeError:
                continue
            itemid = d.get("itemid") or ""
            appno = (d.get("extractedappno") or "").split(";")[0].strip()
            surowa = (d.get("judgementdate") or d.get("decisiondate") or "").strip()
            data = ""
            if surowa:
                m = re.match(r"(\d{2})/(\d{2})/(\d{4})", surowa)
                if m:
                    data = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
            if itemid and appno:
                mapa[itemid] = (appno, data)
    return mapa


CZYTNIKI = {
    "archiwum-rtf-danaco": metryka_archiwum_rtf,
    "standardyprawa-z-bazy": metryka_pola,
    "bez-pliku-zrodlowego": metryka_pola,
    "kio-uzp": metryka_naglowek,
    "portal-ms-saos": metryka_naglowek,
    "portal-ms-dociag": metryka_naglowek,
    "dociag-bez-tresci": metryka_naglowek,
    "tk-ipo": metryka_naglowek,
    "cbosa": metryka_cbosa,
    "tsue-cellar": metryka_tsue,
    "etpcz-hudoc": metryka_hudoc,
}
# Gałęzie, które nie są pojedynczymi orzeczeniami — osobna droga, nie ten bieg.
POZA_BIEGIEM = ("sn-biuletyny", "tk-eli-t", "korpus", "standardyprawa", "portal-ms-indeks",
                "portal-ms-tresc", "portal-ms-brakujace", "sn", "sn-p2-uzupelnienia", "wykaz",
                "naprawy")

_INDEKS: dict[str, str] = {}
_PO_SYGNATURZE: dict[str, list[str]] = {}
_HUDOC: dict[str, tuple[str, str]] = {}


def _przygotuj(indeks: dict[str, str], po_sygnaturze: dict[str, list[str]],
               hudoc: dict[str, tuple[str, str]]) -> None:
    global _INDEKS, _PO_SYGNATURZE, _HUDOC
    _INDEKS, _PO_SYGNATURZE, _HUDOC = indeks, po_sygnaturze, hudoc


def oceń(zadanie: tuple[str, str]) -> tuple[str, str, str, str, str, str, str]:
    galaz, sciezka_txt = zadanie
    sciezka = Path(sciezka_txt)
    try:
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
    except OSError as blad:
        return galaz, sciezka_txt, "nierozpoznane", "", "", "", f"nie da się odczytać: {blad}"
    czytnik = CZYTNIKI[galaz]
    if galaz == "etpcz-hudoc":
        syg, data = czytnik(sciezka, tekst, _HUDOC)
    else:
        syg, data = czytnik(sciezka, tekst)
    if not syg:
        return galaz, sciezka_txt, "nierozpoznane", syg, data, "", "brak sygnatury w pliku"
    klucz_syg = klucz_sygnatury(syg)
    kandydaci: list[str] = []
    if data:
        jeden = _INDEKS.get(f"{klucz_syg}|{data}")
        if jeden:
            kandydaci = [jeden]
    if not kandydaci:
        # Bez daty (albo gdy data nie trafia): wszystkie orzeczenia składu o tej sygnaturze.
        # Rozstrzyga pokrycie treści, nie kolejność — inaczej wybór byłby losowy.
        kandydaci = _PO_SYGNATURZE.get(klucz_syg, [])[:8]
    if not kandydaci:
        return galaz, sciezka_txt, "material-brak-orzeczenia", syg, data, "", ""
    moje = gonty(tekst)
    najlepszy, pokrycie = "", 0.0
    for kandydat in kandydaci:
        try:
            wzor = Path(kandydat).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        p = len(moje & gonty(wzor)) / len(moje) if moje else 1.0
        if p > pokrycie:
            najlepszy, pokrycie = kandydat, p
        if pokrycie >= PROG_POKRYCIA:
            break
    klasa = "powtorzenie" if pokrycie >= PROG_POKRYCIA else "material-tresc-bogatsza"
    uwaga = "" if data else f"data z pliku nieodczytana, kandydatów {len(kandydaci)}"
    return galaz, sciezka_txt, klasa, syg, data, najlepszy or kandydaci[0], f"{pokrycie:.3f}\t{uwaga}"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true", default=True)
    a.add_argument("--galaz", action="append")
    a.add_argument("--probka", type=int)
    a.add_argument("--procesy", type=int, default=12)
    arg = a.parse_args()

    galezie = arg.galaz or sorted(CZYTNIKI)
    zadania: list[tuple[str, str]] = []
    for galaz in galezie:
        korzen = SKLAD / galaz
        if not korzen.is_dir():
            print(f"  ! nie ma gałęzi {galaz}")
            continue
        pliki = sorted(str(p) for p in korzen.rglob("*.txt"))
        if arg.probka:
            pliki = pliki[:arg.probka]
        zadania += [(galaz, p) for p in pliki]
    print(f"plików do oceny: {len(zadania)}")

    print("buduję indeks składu z nazw plików…")
    indeks, po_sygnaturze = indeks_skladu()
    print(f"  orzeczeń w składzie: {len(indeks)}, sygnatur: {len(po_sygnaturze)}")
    hudoc = mapa_hudoc()
    print(f"  metadanych HUDOC: {len(hudoc)}")

    liczby: Counter[str] = Counter()
    with WYKAZ.open("w", encoding="utf-8") as wykaz:
        wykaz.write("galaz\tplik\tklasa\tsygnatura\tdata\tkandydat\tpokrycie\tuwaga\n")
        with ProcessPoolExecutor(max_workers=arg.procesy, initializer=_przygotuj,
                                 initargs=(indeks, po_sygnaturze, hudoc)) as pula:
            for i, wynik in enumerate(pula.map(oceń, zadania, chunksize=200), 1):
                galaz, plik, klasa, syg, data, kandydat, ogon = wynik
                liczby[f"{galaz}\t{klasa}"] += 1
                liczby[klasa] += 1
                wykaz.write(f"{galaz}\t{plik}\t{klasa}\t{syg}\t{data}\t{kandydat}\t{ogon}\n")
                if i % 5000 == 0:
                    print(f"  {i}/{len(zadania)}")

    print("\n== wynik ==")
    for klasa in ("powtorzenie", "material-brak-orzeczenia", "material-tresc-bogatsza", "nierozpoznane"):
        print(f"{klasa:26} {liczby[klasa]}")
    print("\n== po gałęziach ==")
    for klucz in sorted(k for k in liczby if "\t" in k):
        galaz, klasa = klucz.split("\t")
        print(f"{galaz:24} {klasa:26} {liczby[klucz]}")
    print(f"\nwykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
