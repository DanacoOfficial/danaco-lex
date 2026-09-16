#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Dołożenie załączników do plików składu aktów centralnych.

Postać HTML rejestru ELI urywa się na zapowiedzi załącznika — plik składu
kończy się dosłownie słowami „patrz oryginał / Pokaż całość". Tymczasem
załącznik do rozporządzenia bywa całą jego treścią normatywną: tabelą stawek,
wykazem, wzorem formularza. W Dzienniku załącznik jest częścią tej samej
pozycji, więc wchodzi do tego samego pliku, pod tę samą nazwę.

Nośnikiem treści jest bufor pobierania `zrodla/01-akty-prawne/eli-sejm-pdf`
(pary `*.tekst.txt` i `*.json`). Ogon załącznikowy wycinamy z bufora od
pierwszego wiersza zaczynającego się od słowa „Załącznik", który leży za
korpusem aktu — próg liczony znakami niebiałymi obecnego pliku składu.
Korpusu z HTML-a nie ruszamy: dokładana jest sama różnica.

Część buforów to osobny dokument załącznikowy: korpusu aktu w nich nie ma,
a granicy szukać nie ma po czym. Rozpoznajemy je próbką korpusu — gdy próbka
nie występuje w buforze, a bufor niesie co najmniej dwa razy więcej treści niż
plik składu, dokładany jest cały bufor.

Materiał wejściowy: `kontrola/sklad-ubytek-objetosci-20260916.tsv`.
Bufory, w których korpus stoi, a załącznika nie ma, to inna wada — idą do
wykazu, nie w ciszę.

Zapis addytywny: poprzednie brzmienie pliku do `baza/robocze/<bieg>/`,
pochodzenie do `POCHODZENIE-v2.tsv`, wpis w `wspolne.dziennik_biegow`.

Tryby: probe | domknij
"""
import csv
import datetime as dt
import os
import re
import shutil
import sys

import psycopg
from psycopg.types.json import Jsonb

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE-v2.tsv"
UBYTEK = f"{KORZEN}/kontrola/sklad-ubytek-objetosci-20260916.tsv"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
WYKAZ = f"{KORZEN}/kontrola/zalaczniki-domkniecie-20260916.tsv"

# Wiersz otwierający załącznik. Wyłącznie od początku wiersza — w korpusie
# aktu zwrot „określa załącznik nr 1" stoi w środku zdania i nie jest granicą.
RE_ZALACZNIK = re.compile(r"^[ \t]*Za[łlŁL][aąAĄ]cznik", re.M | re.IGNORECASE)
# Ogon krótszy od tego progu nie jest załącznikiem, tylko resztką nagłówka.
PROG_OGONA = 200
# Zapowiedź załącznika, na której urywa się postać HTML rejestru. Korpusem aktu
# jest to, co stoi przed nią — próg granicy liczymy od korpusu, nie od całego
# pliku, bo sama zapowiedź potrafi być dłuższa od treści rozporządzenia.
RE_ZAPOWIEDZ = re.compile(r"^[ \t]*(patrz oryginał|Pokaż całość)", re.M)
# Rozstrzygnięcia, po których pozycja jest już domknięta i nie wchodzi ponownie.
DOMKNIETE = ("zalacznik-dolozony", "zalacznik-dolozony-wedle-wielkosci",
             "bufor-w-calosci-zalacznikiem")
# Udział korpusu, za którym dopiero szukamy granicy załącznika.
PROG_KORPUSU = 0.8
# Bufor uznajemy za osobny dokument załącznikowy dopiero przy tej nadwyżce.
PROG_OSOBNEGO_BUFORA = 2.0
BIALE = re.compile(r"\s+")


def zwarty(tekst: str) -> str:
    """Postać do porównania: ciągi białych znaków do spacji, małe litery."""
    return BIALE.sub(" ", tekst).lower()


def bufor_jest_osobnym_zalacznikiem(zrodlo: str, obecny: str) -> bool:
    """Bufor niesie sam załącznik, gdy korpusu składu w nim nie ma."""
    if niebiale(zrodlo) < PROG_OSOBNEGO_BUFORA * max(niebiale(obecny), 1):
        return False
    probka = zwarty(obecny)[60:180]
    return bool(probka) and probka not in zwarty(zrodlo)


def niebiale(tekst: str) -> int:
    return sum(1 for znak in tekst if not znak.isspace())


def znakow_korpusu(obecny: str) -> int:
    """Znaki niebiałe korpusu aktu — bez zapowiedzi załącznika na końcu."""
    zapowiedz = RE_ZAPOWIEDZ.search(obecny)
    trzon = obecny[: zapowiedz.start()] if zapowiedz else obecny
    dopasowanie = RE_ZALACZNIK.search(trzon)
    if dopasowanie:
        trzon = trzon[: dopasowanie.start()]
    return niebiale(trzon)


def ogon_zalacznika(zrodlo: str, znakow_skladu: int) -> int | None:
    """Przesunięcie, od którego w buforze zaczyna się część załącznikowa."""
    prog = PROG_KORPUSU * znakow_skladu
    for dopasowanie in RE_ZALACZNIK.finditer(zrodlo):
        if niebiale(zrodlo[: dopasowanie.start()]) >= prog:
            return dopasowanie.start()
    return None


def ogon_po_wielkosci(zrodlo: str, znakow_korpusu_: int) -> int | None:
    """Granica mierzona wielkością ogona, nie położeniem w buforze.

    Korpus wydobyty z HTML-a bywa obszerniejszy niż ten sam korpus odczytany
    z PDF-u — te same przepisy, inne łamanie i inne powtórzenia nagłówków.
    Próg liczony od początku bufora przeskakuje wtedy początek załącznika.
    Rozstrzyga wielkość: ogon ma być wielokrotnie większy od korpusu i stanowić
    co najmniej połowę bufora, bo tylko wtedy niesie treść, której w składzie nie ma.
    """
    calosc = niebiale(zrodlo)
    prog = max(2 * znakow_korpusu_, 0.5 * calosc)
    for dopasowanie in RE_ZALACZNIK.finditer(zrodlo):
        if niebiale(zrodlo[dopasowanie.start():]) >= prog:
            return dopasowanie.start()
    return None


def wykaz_domknietych() -> dict[str, str]:
    """Pozycje domknięte wcześniejszym przebiegiem — plik składu już je niesie."""
    if not os.path.exists(WYKAZ):
        return {}
    with open(WYKAZ, encoding="utf-8") as f:
        return {w["plik_skladu"]: w["rozstrzygniecie"]
                for w in csv.DictReader(f, delimiter="\t")
                if w["rozstrzygniecie"] in DOMKNIETE}


def zachowaj(plik: str) -> None:
    cel = os.path.join(COFNIECIE, os.path.relpath(plik, KORZEN))
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    if os.path.exists(plik) and not os.path.exists(cel):
        shutil.copy2(plik, cel)


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    with open(UBYTEK, encoding="utf-8") as f:
        material = list(csv.DictReader(f, delimiter="\t"))

    licznik = {"domkniete": 0, "domkniete-wczesniej": 0,
               "bufor-bez-zalacznika": 0, "ogon-za-krotki": 0,
               "brak-bufora": 0, "brak-pliku-skladu": 0}
    juz_domkniete = wykaz_domknietych()
    wedle_klasy = {"ponizej-50": 0, "50-90": 0}
    pochodzenie, wykaz = [], []
    czas = dt.datetime.now().replace(microsecond=0).isoformat()
    dolozone_znaki = 0

    for wiersz in material:
        zrodlo_plik = os.path.join(KORZEN, wiersz["zrodlo"])
        plik = os.path.join(KORZEN, wiersz["sklad"])
        klasa = "ponizej-50" if float(wiersz["udzial"]) < 0.5 else "50-90"
        if wiersz["sklad"] in juz_domkniete:
            licznik["domkniete-wczesniej"] += 1
            wykaz.append((wiersz["sklad"], klasa,
                          juz_domkniete[wiersz["sklad"]], 0))
            continue
        if not os.path.exists(zrodlo_plik):
            licznik["brak-bufora"] += 1
            wykaz.append((wiersz["sklad"], klasa, "brak-bufora-pdf", 0))
            continue
        if not os.path.exists(plik):
            licznik["brak-pliku-skladu"] += 1
            wykaz.append((wiersz["sklad"], klasa, "brak-pliku-skladu", 0))
            continue
        with open(zrodlo_plik, encoding="utf-8", errors="replace") as f:
            zrodlo = f.read()
        with open(plik, encoding="utf-8", errors="replace") as f:
            obecny = f.read()

        korpus = znakow_korpusu(obecny)
        start = ogon_zalacznika(zrodlo, korpus)
        rozstrzygniecie = "zalacznik-dolozony"
        if start is None:
            start = ogon_po_wielkosci(zrodlo, korpus)
            if start is not None:
                rozstrzygniecie = "zalacznik-dolozony-wedle-wielkosci"
        if start is None and bufor_jest_osobnym_zalacznikiem(zrodlo, obecny):
            start, rozstrzygniecie = 0, "bufor-w-calosci-zalacznikiem"
        elif start is None:
            licznik["bufor-bez-zalacznika"] += 1
            wykaz.append((wiersz["sklad"], klasa,
                          "bufor-bez-granicy-zalacznika", niebiale(zrodlo)))
            continue
        ogon = zrodlo[start:].strip()
        if niebiale(ogon) < PROG_OGONA:
            licznik["ogon-za-krotki"] += 1
            wykaz.append((wiersz["sklad"], klasa, "ogon-za-krotki", niebiale(ogon)))
            continue

        licznik["domkniete"] += 1
        licznik[rozstrzygniecie] = licznik.get(rozstrzygniecie, 0) + 1
        wedle_klasy[klasa] += 1
        dolozone_znaki += niebiale(ogon)
        if tryb == "domknij":
            zachowaj(plik)
            with open(plik, "w", encoding="utf-8") as f:
                f.write(obecny.rstrip("\n") + "\n\f" + ogon + "\n")
        galaz = "DzU" if wiersz["galaz"] in ("DzU", "DU") else wiersz["galaz"]
        pochodzenie.append((os.path.basename(plik), galaz, wiersz["sklad"],
                            wiersz["zrodlo"], "pdftotext -layout (bufor wydawcy)",
                            czas, rozstrzygniecie, BIEG))
        wykaz.append((wiersz["sklad"], klasa, rozstrzygniecie, niebiale(ogon)))

    for nazwa, ile in licznik.items():
        print(f"{nazwa:24s} {ile:>6d}")
    print("domknięte wedle klasy:", wedle_klasy)
    print(f"znaków niebiałych dołożonych: {dolozone_znaki}")

    if tryb != "domknij":
        print("\ntryb próbny — nic nie zapisano")
        return

    with open(POCHODZENIE, "a", encoding="utf-8") as f:
        for w in pochodzenie:
            f.write("\t".join(w) + "\n")
    with open(WYKAZ, "w", encoding="utf-8") as f:
        f.write("plik_skladu\tklasa\trozstrzygniecie\tznakow_ogona\n")
        for w in wykaz:
            f.write("\t".join(str(x) for x in w) + "\n")
    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/37_zalaczniki_do_skladu.py", czas, len(material),
         licznik["domkniete"], len(material) - licznik["domkniete"],
         Jsonb({"licznik": licznik, "wedle_klasy": wedle_klasy,
                "opis": "dolozenie zalacznikow z bufora PDF wydawcy",
                "znakow_dolozonych": dolozone_znaki,
                "cofniecie": os.path.relpath(COFNIECIE, KORZEN),
                "wykaz": os.path.relpath(WYKAZ, KORZEN)})),
    )
    con.commit()
    print(f"\npochodzenie dopisane: {len(pochodzenie)} wierszy")
    print(f"wykaz: {WYKAZ}")


if __name__ == "__main__":
    main()
