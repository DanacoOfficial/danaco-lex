#!/usr/bin/env python3
"""Wykonanie rozstrzygnięć naprawy 124: kanały orzecznictwa wchodzą do biblioteki.

Czyta wykaz `ewidencja/orzeczenia/KANALY-KLASYFIKACJA.tsv` (naprawa 124) i dla każdej klasy
robi jedno:

  material-brak-orzeczenia — zakłada plik w `zrodla_biblioteka/orzeczenia/<instancja>/<rok>/`
                             z metryczką i treścią z kanału (bez numeru DanacoLex — nadaje go
                             wczytanie, jak przy interpretacjach eureki),
  material-tresc-bogatsza  — uzupełnia sekcję `Treść:` w pliku biblioteki treścią z kanału,
                             ale wyłącznie gdy kanał niesie to, co plik już ma (pokrycie
                             starej treści w nowej ≥ PROG_ZAWARCIA) albo gdy dotychczasowa
                             treść to sama metryka portalu; inaczej odkłada do obejrzenia,
  powtorzenie              — wyprowadza plik kanału z biblioteki do `material-odniesienia/`,
  nierozpoznane            — zostawia i wypisuje w wykazie.

Nic nie jest kasowane: stare wersje plików biblioteki idą do
`kwarantanna/2026-09-21-uzupelnienie-tresci/`, pliki kanałów do `material-odniesienia/`.
Rejestr wykonania: `ewidencja/orzeczenia/KANALY-WYKONANIE-20260921.tsv`.

    python-lex baza/naprawy/125_kanaly_orzeczen_wykonanie.py --na-sucho
    python-lex baza/naprawy/125_kanaly_orzeczen_wykonanie.py --wykonaj
    python-lex baza/naprawy/125_kanaly_orzeczen_wykonanie.py --wykonaj --klasa powtorzenie
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
BIBLIOTEKA = KORZEN / "zrodla_biblioteka" / "orzeczenia"
ODNIESIENIE = KORZEN / "material-odniesienia"
KWARANTANNA = miejsca.ROBOCZE / "kopie-przed-zmiana" / "2026-09-21-uzupelnienie-tresci"
KLASYFIKACJA = ROBOCZE / "orzeczenia" / "KANALY-KLASYFIKACJA.tsv"
REJESTR = ROBOCZE / "orzeczenia" / "KANALY-WYKONANIE-20260921.tsv"
PROG_ZAWARCIA = 0.80
GONT = 8

INSTANCJA_GALEZI = {
    "kio-uzp": "krajowa-izba-odwolawcza",
    "tsue-cellar": "trybunal-sprawiedliwosci-ue",
    "etpcz-hudoc": "europejski-trybunal-praw-czlowieka",
    "tk-ipo": "trybunal-konstytucyjny",
}
SADY = (
    ("Naczelny Sąd Administracyjny", "naczelny-sad-administracyjny", "Naczelny Sąd Administracyjny"),
    ("Wojewódzki Sąd Administracyjny", "wojewodzkie-sady-administracyjne", "Wojewódzki Sąd Administracyjny"),
    ("Sąd Najwyższy", "sad-najwyzszy", "Sąd Najwyższy"),
    ("Sąd Apelacyjny", "sady-apelacyjne", "Sąd Apelacyjny"),
    ("Sąd Okręgowy", "sady-okregowe", "Sąd Okręgowy"),
    ("Sąd Rejonowy", "sady-rejonowe", "Sąd Rejonowy"),
    ("Trybunał Konstytucyjny", "trybunal-konstytucyjny", "Trybunał Konstytucyjny"),
    ("Krajowa Izba Odwoławcza", "krajowa-izba-odwolawcza", "Krajowa Izba Odwoławcza"),
)
RODZAJE = ("postanowienie", "wyrok", "uchwała", "decyzja", "opinia", "zarządzenie")
W_METRYKA_PORTALU = re.compile(r"Stan prawny aktualny na:|Artykuły przypisane do orzeczenia")


def gonty(tekst: str) -> set[str]:
    slowa = tekst.lower().split()
    if len(slowa) < GONT:
        return {" ".join(slowa)} if slowa else set()
    return {" ".join(slowa[i:i + GONT]) for i in range(len(slowa) - GONT + 1)}


def zawarcie(stare: str, nowe: str) -> float:
    """Ile ze starej treści niesie nowa (1.0 = nowa zawiera całą starą)."""
    s = gonty(stare)
    return len(s & gonty(nowe)) / len(s) if s else 1.0


def rozbior(tekst: str) -> tuple[str, str]:
    """Plik biblioteki na metryczkę z tezami i treść."""
    m = re.search(r"^Treść:\s*$", tekst, re.MULTILINE)
    if not m:
        return "", tekst
    return tekst[:m.end()], tekst[m.end():].lstrip("\n")


def instancja_i_sad(galaz: str, tekst: str) -> tuple[str, str]:
    if galaz in INSTANCJA_GALEZI:
        nazwy = {"krajowa-izba-odwolawcza": "Krajowa Izba Odwoławcza",
                 "trybunal-sprawiedliwosci-ue": "Trybunał Sprawiedliwości Unii Europejskiej",
                 "europejski-trybunal-praw-czlowieka": "Europejski Trybunał Praw Człowieka",
                 "trybunal-konstytucyjny": "Trybunał Konstytucyjny"}
        instancja = INSTANCJA_GALEZI[galaz]
        return instancja, nazwy[instancja]
    glowa = tekst[:6000]
    for wzor, instancja, nazwa in SADY:
        if wzor in glowa:
            # Sąd z nazwą miejscowości, jeśli stoi w tekście („Sąd Okręgowy w Łodzi").
            m = re.search(re.escape(wzor) + r"\s+(?:w|we)\s+([A-ZŁŚŻŹĆĘÓĄŃ][\wąćęłńóśźż-]+)", glowa)
            return instancja, f"{nazwa} {('we ' if m and m.group(1).startswith('Wr') else 'w ')}{m.group(1)}" if m else nazwa
    return "sady-powszechne-szczebel-nieustalony", ""


def rodzaj_z_tekstu(tekst: str) -> str:
    glowa = tekst[:3000].lower()
    trafienia = [(glowa.find(r), r) for r in RODZAJE if r in glowa]
    return min(trafienia)[1] if trafienia else ""


def nazwa_pliku(syg: str, data: str) -> str:
    czysta = re.sub(r"[\s/]+", "_", syg.strip())
    czysta = re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż_.-]", "", czysta)
    return f"{czysta}_{data}.txt"


def wolna_sciezka(katalog: Path, nazwa: str) -> Path:
    cel = katalog / nazwa
    if not cel.exists():
        return cel
    trzon, kropka, ogon = nazwa.rpartition(".")
    for i in range(2, 60):
        cel = katalog / f"{trzon}-{i}{kropka}{ogon}"
        if not cel.exists():
            return cel
    raise RuntimeError(f"nie ma wolnej nazwy dla {nazwa}")


def przenies(plik: Path, korzen_celu: Path, wykonaj: bool) -> Path:
    wzgledna = plik.relative_to(KORZEN)
    cel = korzen_celu / wzgledna
    if wykonaj:
        cel.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(plik), str(wolna_sciezka(cel.parent, cel.name)))
    return cel


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--klasa", action="append")
    a.add_argument("--limit", type=int)
    arg = a.parse_args()
    wykonaj = arg.wykonaj
    klasy = set(arg.klasa) if arg.klasa else {
        "powtorzenie", "material-brak-orzeczenia", "material-tresc-bogatsza"}

    liczby: Counter[str] = Counter()
    with KLASYFIKACJA.open(encoding="utf-8") as zrodlo, REJESTR.open("a", encoding="utf-8") as rejestr:
        if REJESTR.stat().st_size == 0:
            rejestr.write("klasa\tplik_kanalu\tco_zrobiono\tplik_biblioteki\tuwaga\n")
        naglowek = zrodlo.readline()
        assert naglowek.startswith("galaz\t")
        for numer, linia in enumerate(zrodlo, 1):
            if arg.limit and liczby["tknietych"] >= arg.limit:
                break
            pola = linia.rstrip("\n").split("\t")
            if len(pola) < 6:
                continue
            galaz, plik_txt, klasa, syg, data, kandydat = pola[:6]
            if klasa not in klasy:
                continue
            plik = Path(plik_txt)
            if not plik.is_file():
                liczby["pominietych-nie-ma-pliku"] += 1
                continue
            liczby["tknietych"] += 1

            if klasa == "powtorzenie":
                cel = przenies(plik, ODNIESIENIE / "kanaly-powtorzenia", wykonaj)
                liczby["powtorzenie-wyprowadzone"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\twyprowadzony\t{kandydat}\t{cel}\n")
                continue

            tekst = plik.read_text(encoding="utf-8", errors="replace")

            if klasa == "material-brak-orzeczenia":
                if not data:
                    liczby["brak-orzeczenia-bez-daty"] += 1
                    rejestr.write(f"{klasa}\t{plik_txt}\todlozony\t\tbrak daty — nie ma gdzie założyć rocznika\n")
                    continue
                instancja, sad = instancja_i_sad(galaz, tekst)
                katalog = BIBLIOTEKA / instancja / data[:4]
                cel = wolna_sciezka(katalog, nazwa_pliku(syg, data))
                metryczka = (f"Sygnatura: {syg}\nSąd: {sad}\nRodzaj: {rodzaj_z_tekstu(tekst)}\n"
                             f"Data: {data}\nGałąź: \nDanacoLex: \nŹródło: {galaz}\n\nTreść:\n")
                if wykonaj:
                    katalog.mkdir(parents=True, exist_ok=True)
                    cel.write_text(metryczka + tekst.strip() + "\n", encoding="utf-8")
                    przenies(plik, ODNIESIENIE / "kanaly-wykorzystane", wykonaj)
                liczby["nowe-orzeczenia"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\tzalozony\t{cel}\t{instancja}\n")
                continue

            # material-tresc-bogatsza
            cel = Path(kandydat)
            if not cel.is_file():
                liczby["bogatsza-bez-pliku-biblioteki"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\todlozony\t{kandydat}\tnie ma pliku biblioteki\n")
                continue
            stare = cel.read_text(encoding="utf-8", errors="replace")
            metryczka, stara_tresc = rozbior(stare)
            if not metryczka:
                liczby["bogatsza-bez-metryczki"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\todlozony\t{kandydat}\tplik biblioteki bez sekcji Treść\n")
                continue
            nowa = tekst.strip()
            zaw = zawarcie(stara_tresc, nowa)
            metryka_portalu = bool(W_METRYKA_PORTALU.search(stara_tresc)) and len(stara_tresc) < 4000
            if zaw >= PROG_ZAWARCIA or metryka_portalu:
                powod = "nowa treść niesie starą" if zaw >= PROG_ZAWARCIA else "stara treść to sama metryka portalu"
                if wykonaj:
                    KWARANTANNA.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(cel, wolna_sciezka(KWARANTANNA, cel.name))
                    cel.write_text(metryczka + nowa + "\n", encoding="utf-8")
                    przenies(plik, ODNIESIENIE / "kanaly-wykorzystane", wykonaj)
                liczby["tresc-uzupelniona"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\tuzupelniony\t{kandydat}\t{powod}; zawarcie={zaw:.3f}\n")
            elif len(nowa) < max(1000, int(0.3 * len(stara_tresc))) or (
                    W_METRYKA_PORTALU.search(nowa) and len(nowa) < len(stara_tresc)):
                # Kanał niesie samą kartę metadanych portalu, a biblioteka ma pełny tekst.
                cel_odn = przenies(plik, ODNIESIENIE / "kanaly-bez-nowej-tresci", wykonaj)
                liczby["kanal-bez-nowej-tresci"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\twyprowadzony\t{kandydat}\t"
                              f"karta metadanych krótsza od treści biblioteki; {cel_odn}\n")
            else:
                # Treści rozłączne, a kanał niesie swoje: dokładamy obok, nie zamiast.
                # Zamiana zdjęłaby tekst, którego w kanale nie ma — to byłaby utrata materiału.
                znacznik = f"\n\nTreść z kanału {galaz}:\n"
                if wykonaj and znacznik.strip() not in stare:
                    KWARANTANNA.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(cel, wolna_sciezka(KWARANTANNA, cel.name))
                    cel.write_text(stare.rstrip("\n") + znacznik + nowa + "\n", encoding="utf-8")
                    przenies(plik, ODNIESIENIE / "kanaly-wykorzystane", wykonaj)
                liczby["tresc-dolozona-obok"] += 1
                rejestr.write(f"{klasa}\t{plik_txt}\tdolozony-obok\t{kandydat}\t"
                              f"treści rozłączne, zawarcie={zaw:.3f}\n")

    print("na sucho" if not wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:32} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
