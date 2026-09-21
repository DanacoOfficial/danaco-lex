#!/usr/bin/env python3
"""Umowa biblioteki dociągnięta w plikach, które jej nie trzymały (naprawa 135).

Kontrola `kontrola/umowa_biblioteki.py` wskazała trzy rodzaje plików, które stoją
w bibliotece, ale nie mówią o sobie tego, co umowa każe mówić:

1. **Interpretacje eureki** (16 878) — metryczka w starym układzie (`Sad:`, `Danaco ID:`,
   sekcja `TEZA` pod kreską) i bez wiersza `Treść:`. Te pliki niosą samą tezę: pełnego
   pisma nie ma u źródła. Przepisywane na układ biblioteki, z jawnym zdaniem o braku treści.
2. **Akty bez metryczki** (1 026) — goły tekst uchwały albo zarządzenia. Metryczka
   powstaje z nazwy pliku (publikator, rok, pozycja — oznaczenie nadane przez wydawcę)
   i mówi wprost, że jest niepełna, bo baza tej pozycji nie zna.
3. **Orzeczenia z pustą treścią** (990) — metryczka jest, pod `Treść:` nie ma nic.
   Wchodzi zdanie „Treści nie ma u źródła", takie samo jak w plikach tezowych.

Nic nie jest dopisywane z niczego: każde pole bierze się albo ze starej metryczki,
albo z nazwy pliku, albo jest jawnym stwierdzeniem braku.

    python-lex baza/naprawy/135_umowa_biblioteki_dociagnieta.py --na-sucho
    python-lex baza/naprawy/135_umowa_biblioteki_dociagnieta.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import re
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)
_spec_n = importlib.util.spec_from_file_location("nazwy", KORZEN / "baza" / "nazwy_galezi.py")
nazwy = importlib.util.module_from_spec(_spec_n)
_spec_n.loader.exec_module(nazwy)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
WYKAZ = miejsca.roboczy("biblioteka") / "UMOWA-BIBLIOTEKI.tsv"
REJESTR = miejsca.roboczy("biblioteka") / "UMOWA-DOCIAGNIETA-20260921.tsv"
BRAK_TRESCI = "Treści nie ma u źródła — źródłem tej pozycji jest teza."

POLA_EUREKA = {"Sygnatura": "Sygnatura", "Sad": "Sąd", "Rodzaj": "Rodzaj", "Data": "Data",
               "Danaco ID": "DanacoLex", "Zrodlo": "Źródło"}
W_POLE = re.compile(r"^([A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż ]{3,12}):\s*(.*)$")


def przepisz_eureke(tekst: str) -> str | None:
    """Stary układ eureki → układ biblioteki. None, gdy plik nie jest eureką."""
    wiersze = tekst.splitlines()
    pola: dict[str, str] = {}
    i = 0
    for i, w in enumerate(wiersze):
        if not w.strip():
            continue
        m = W_POLE.match(w)
        if not m:
            break
        klucz = m.group(1).strip()
        if klucz not in POLA_EUREKA:
            break
        pola[POLA_EUREKA[klucz]] = m.group(2).strip()
    if "Sygnatura" not in pola or "Sąd" not in pola:
        return None
    ogon = "\n".join(wiersze[i:]).strip()
    teza = re.sub(r"^TEZA\s*\n-+\s*\n?", "", ogon).strip()
    # Ostrożnie: plik eureki, w którym poza tezą stoi jeszcze inna sekcja
    # (UZASADNIENIE, POUCZENIE, DECYZJA), niesie treść — takiego nie tykamy,
    # bo zdanie „treści nie ma u źródła" byłoby nieprawdą.
    if re.search(r"^[A-ZĄĆĘŁŃÓŚŹŻ]{4,}\s*$", teza, re.MULTILINE):
        return None
    czesci = [f"Sygnatura: {pola.get('Sygnatura', '')}", f"Sąd: {pola.get('Sąd', '')}",
              f"Rodzaj: {pola.get('Rodzaj', '')}", f"Data: {pola.get('Data', '')}",
              f"DanacoLex: {pola.get('DanacoLex', '')}", f"Źródło: {pola.get('Źródło', '')}", ""]
    if teza:
        czesci += ["Teza:", teza, ""]
    czesci += ["Treść:", BRAK_TRESCI, ""]
    return "\n".join(czesci)


def metryczka_aktu(wzgledna: Path, tekst: str) -> str:
    """Metryczka z nazwy pliku: publikator, rok, pozycja — oznaczenie wydawcy."""
    trzon = wzgledna.name.removesuffix(".txt")
    czlony = trzon.split("_")
    skrot = czlony[0] if czlony else ""
    rok = czlony[1] if len(czlony) > 2 else (wzgledna.parts[-2] if len(wzgledna.parts) > 2 else "")
    pozycja = czlony[-1] if len(czlony) > 2 else ""
    naglowek = [f"Oznaczenie: {skrot} {rok} poz. {pozycja}".rstrip(),
                f"Publikator: {wzgledna.parts[1]}"]
    # Wiersz „Podział" ma sens tylko tam, gdzie publikator dzieli się jeszcze na
    # województwo albo urząd (wtedy ścieżka ma o jeden poziom więcej niż rocznik).
    if len(wzgledna.parts) > 4:
        naglowek.append(f"Podział: {wzgledna.parts[2]}")
    naglowek += [f"Rok: {rok}", f"Pozycja: {pozycja}",
                 "Metryczka: niepełna — baza nie zna tej pozycji (21.09.2026)", "",
                 "Treść:"]
    return "\n".join(naglowek) + "\n" + tekst.strip() + "\n"


def nazwa_interpretacji(pola_tekst: str, stara: str) -> str | None:
    """`<sygnatura>_<data>_<DanacoLex>.txt` z metryczki przepisanego pliku.

    Pliki eureki nosiły nazwę `<DanacoLex>_<sygnatura>.txt`, bez daty — odwrotnie niż
    umowa biblioteki. Sygnatura idzie z ukośnikami zamienionymi na podkreślenie, jak
    w pozostałych gałęziach.
    """
    pola = {m.group(1): m.group(2).strip()
            for m in re.finditer(r"^(Sygnatura|Data|DanacoLex):\s*(.*)$", pola_tekst,
                                 re.MULTILINE)}
    syg, data, nr = pola.get("Sygnatura", ""), pola.get("Data", ""), pola.get("DanacoLex", "")
    if not syg or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or ""):
        return None
    trzon = re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż_.-]", "", re.sub(r"[\s/]+", "_", syg))
    if not trzon:
        return None
    nowa = f"{trzon}_{data}_{nr}.txt" if nr else f"{trzon}_{data}.txt"
    return None if nowa == stara else nowa


def popraw_podzial(rejestr: Path, wykonaj: bool) -> Counter:
    """Zdejmuje wiersz `Podział:` równy rocznikowi — pomyłka pierwszego biegu 135.

    Publikator bez podziału (Dziennik Ustaw, Monitor Polski) dostał `Podział: <rok>`,
    bo liczony był nie ten człon ścieżki. Wiersz schodzi; reszta metryczki zostaje.
    """
    liczby: Counter[str] = Counter()
    with rejestr.open(encoding="utf-8") as wejscie:
        next(wejscie)
        for wiersz in wejscie:
            czesci = wiersz.rstrip("\n").split("\t")
            if len(czesci) < 2 or czesci[1] != "metryczka-z-nazwy-pliku":
                continue
            sciezka = BIBLIOTEKA / czesci[0]
            if not sciezka.is_file():
                liczby["pliku-nie-ma"] += 1
                continue
            tekst = sciezka.read_text(encoding="utf-8", errors="replace")
            rok = re.search(r"^Rok:\s*(\S+)$", tekst, re.MULTILINE)
            podzial = re.search(r"^Podział:\s*(\S+)$", tekst, re.MULTILINE)
            if not (rok and podzial and rok.group(1) == podzial.group(1)):
                liczby["bez-zmiany"] += 1
                continue
            nowy = re.sub(r"^Podział:\s*\S+\n", "", tekst, count=1, flags=re.MULTILINE)
            liczby["zdjety-podzial"] += 1
            if wykonaj:
                sciezka.write_text(nowy, encoding="utf-8")
    return liczby


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--popraw-podzial", action="store_true",
                   help="tylko poprawka: zdejmij wiersz Podział równy rocznikowi")
    a.add_argument("--wykaz", type=Path, default=WYKAZ)
    arg = a.parse_args()

    if arg.popraw_podzial:
        liczby = popraw_podzial(REJESTR, arg.wykonaj)
        print("na sucho" if not arg.wykonaj else "wykonane")
        for klucz in sorted(liczby):
            print(f"{klucz:34} {liczby[klucz]}")
        return 0

    zadania: dict[str, set[str]] = {}
    with arg.wykaz.open(encoding="utf-8") as wejscie:
        next(wejscie)
        for wiersz in wejscie:
            plik, _, wada = wiersz.rstrip("\n").partition("\t")
            zadania.setdefault(plik, set()).add(wada)

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rejestr:
        rejestr.write("plik\tco_zrobiono\tznakow_przed\tznakow_po\tnazwa_docelowa\n")
        for plik, wady in sorted(zadania.items()):
            sciezka = BIBLIOTEKA / plik
            if not sciezka.is_file():
                liczby["pliku-nie-ma"] += 1
                continue
            tekst = sciezka.read_text(encoding="utf-8", errors="replace")
            galaz = Path(plik).parts[0]
            nowy = None
            co = ""
            if galaz == "interpretacje-podatkowe" and "bez-znacznika-tresci" in wady:
                nowy = przepisz_eureke(tekst)
                co = "eureka-na-uklad-biblioteki"
            elif galaz == "akty" and ("bez-metryczki" in wady or "bez-znacznika-tresci" in wady):
                nowy = metryczka_aktu(Path(plik), tekst)
                co = "metryczka-z-nazwy-pliku"
            elif "za-krotki" in wady and re.search(r"^Treść:\s*$", tekst, re.MULTILINE):
                nowy = re.sub(r"^Treść:\s*$", f"Treść:\n{BRAK_TRESCI}", tekst,
                              count=1, flags=re.MULTILINE)
                co = "jawny-brak-tresci"
            if nowy is None:
                liczby[f"pominiety-{'+'.join(sorted(wady))}"] += 1
                continue
            liczby[co] += 1
            cel = sciezka
            if co == "eureka-na-uklad-biblioteki":
                nowa = nazwa_interpretacji(nowy, sciezka.name)
                if nowa:
                    kandydat = sciezka.with_name(nowa)
                    if kandydat.exists():
                        liczby["nazwa-zajeta"] += 1
                    else:
                        cel = kandydat
                        liczby["przemianowany"] += 1
            rejestr.write(f"{plik}\t{co}\t{len(tekst)}\t{len(nowy)}\t{cel.name}\n")
            if arg.wykonaj:
                cel.write_text(nowy, encoding="utf-8")
                if cel != sciezka:
                    sciezka.unlink()

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:34} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
