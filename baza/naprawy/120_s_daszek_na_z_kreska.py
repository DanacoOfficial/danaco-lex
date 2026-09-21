#!/usr/bin/env python3
"""„ŝ”/„Ŝ” w miejscu „ź”/„ż” — kroje PDF dzienników wojewódzkich i resortowych („paŝdziernika”, „póŝn.”, „Ŝycie”, „inŜ.”).

Przy sprawdzaniu wycinków naprawy 113 (19.09.2026) wyszło, że w tych samych zeszytach co w naprawie 114 litera „ź”
stoi jako „ŝ” (s z daszkiem, U+015D). Skan składu: też dzienniki ministrów (kultury 2008–2012, cyfryzacji 2012),
gdzie „Ŝ” (U+015C) stoi za „ż” i „Ż” („Ŝycie”, „inŜ.”). Litera za znakiem zależy od kroju, więc o odczycie decyduje
słownik (ten sam co w naprawach 102 i 114): dla wyrazu z „ŝ”/„Ŝ” próbuje się „ź” i „ż” na każdym miejscu i bierze
jedyny układ będący słowem słownika albo wyraźnie najczęstszy (10 razy częstszy od drugiego); wielka litera tylko
w wyrazie pisanym wersalikami („Ŝe” to „że”). Wyraz spoza słownika (nazwa własna) dostaje literę, którą słownik
potwierdził w tym samym pliku (co najmniej 3 razy i w 90 % przypadków ta sama). Pliki z literami
języków obcych obok „ŝ” (esperanto „ĉ ĝ ĥ ĵ ŭ”) zostają bez zmian, a pliki z szyfrem kroju (numery glifów w miejscu
wszystkich liter, „Ɛŝħ” = „się”) — wyrazy szyfru zostają dla naprawy 121, zwykły tekst obok jest poprawiany. Stary plik do `zrodla/kwarantanna/2026-09-19-s-daszek/`
(ścieżka jak pod `zrodla/akty/`), wykaz `ewidencja/akty/S-DASZEK-20260919.tsv`, ścieżki zmienionych plików
`ewidencja/akty/S-DASZEK-20260919.zmienione.txt` (bazę wyrównują naprawy 86 i 104).

    python-lex baza/naprawy/120_s_daszek_na_z_kreska.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import itertools
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
AKTY = KORZEN / "zrodla" / "akty"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-s-daszek"
WYKAZ = ROBOCZE / "akty" / "S-DASZEK-20260919.tsv"
ZMIENIONE = ROBOCZE / "akty" / "S-DASZEK-20260919.zmienione.txt"
RG = "/danaco/programy/narzedzia/rg"
RX_WYRAZ = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźżŝŜ]*[ŝŜ][A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźżŝŜ]*")
OBCE = re.compile(r"[ĉĈĝĜĥĤĵĴŭ]")
# Szyfr kroju bez mapy znaków (numery glifów zamiast liter: „Ɛŝħ” = „się”, „ŐŵŝŶǇ” = „gminy”) — naprawa 121, nie ta.
RX_SZYFR = re.compile(r"[ǌǇƚƐƌƉŶŵŬĞĚĐďĂ]")
RX_TOKEN = re.compile(r"\S+")
_spec = importlib.util.spec_from_file_location("n102", Path(__file__).with_name("102_rozstrzelone_litery_krojow.py"))
n102 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n102)


def odczyt(wyraz: str, slowa: dict[str, int]) -> str | None:
    miejsca = [i for i, z in enumerate(wyraz) if z in "ŝŜ"]
    if len(miejsca) > 3:
        return None
    wersaliki = wyraz.replace("Ŝ", "Z").replace("ŝ", "z").isupper() and len(wyraz) > 1
    kandydaci = {}
    for uklad in itertools.product("źż", repeat=len(miejsca)):
        z = list(wyraz)
        for i, litera in zip(miejsca, uklad):
            # „Ŝ” w tych krojach to zwykle mała litera („takŜe”, „Ŝe”) — wielka tylko w wyrazie pisanym wersalikami.
            z[i] = litera.upper() if wersaliki else litera
        slowo = "".join(z)
        if slowo.lower() in slowa:
            kandydaci[slowo] = slowa[slowo.lower()]
    ranking = sorted(kandydaci.items(), key=lambda x: -x[1])
    if len(ranking) == 1 or (len(ranking) > 1 and ranking[0][1] >= 10 * ranking[1][1]):
        return ranking[0][0]
    return None


def zamien(m: re.Match, wynik: Counter, slowa: dict[str, int]) -> str:
    nowy = odczyt(m.group(0), slowa)
    wynik["odczytane" if nowy else "bez odczytu"] += 1
    return nowy or m.group(0)


def litery_pliku(tekst: str, slowa: dict[str, int]) -> dict[str, str]:
    potwierdzenia = defaultdict(Counter)
    zwykle = " ".join(tok for tok in RX_TOKEN.findall(tekst) if not RX_SZYFR.search(tok))
    for m in RX_WYRAZ.finditer(zwykle):
        nowy = odczyt(m.group(0), slowa)
        if nowy:
            for s, n in zip(m.group(0), nowy):
                if s in "ŝŜ":
                    potwierdzenia[s][n.lower()] += 1
    wynik = {}
    for s, licz in potwierdzenia.items():
        litera, ile = licz.most_common(1)[0]
        if ile >= 3 and ile >= 0.9 * sum(licz.values()):
            wynik[s] = litera
    return wynik


def domyslnie(wyraz: str, domyslne: dict[str, str]) -> str:
    wersaliki = wyraz.replace("Ŝ", "Z").replace("ŝ", "z").isupper() and len(wyraz) > 1
    return "".join((domyslne[z].upper() if wersaliki else domyslne[z]) if z in domyslne else z for z in wyraz)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--slownik", type=Path, help="plik JSON ze słownikiem (zapisany przy pierwszym biegu, wczytany przy kolejnych)")
    w = a.parse_args()
    if w.slownik and w.slownik.exists():
        slowa = json.loads(w.slownik.read_text(encoding="utf-8"))
    else:
        with psycopg.connect(DSN) as c:
            slowa = n102.slownik(c)
        if w.slownik:
            w.slownik.write_text(json.dumps(slowa, ensure_ascii=False), encoding="utf-8")
    print(f"słownik: {len(slowa)} słów", flush=True)
    # rg kończy się kodem 1, gdy nic nie znajdzie — to nie błąd
    pliki = subprocess.run([RG, "-l", "[ŝŜ]", str(AKTY)], capture_output=True, text=True, check=False).stdout.split()
    liczby, wykaz, zmienione = Counter(), [], []
    for sciezka in sorted(Path(p) for p in pliki):
        tekst = sciezka.read_text(encoding="utf-8")
        if OBCE.search(tekst):
            liczby["litery obce — bez zmian"] += 1
            wykaz.append(f"{sciezka.relative_to(KORZEN)}\t0\t0\tlitery obce")
            continue
        wynik = Counter()
        # Wyrazy szyfru kroju (naprawa 121: „ŝ” to tam „i”) zostają — zmienia się tylko zwykły tekst obok.
        nowy = RX_TOKEN.sub(lambda t, wynik=wynik: t.group(0) if RX_SZYFR.search(t.group(0)) else
                            RX_WYRAZ.sub(lambda m: zamien(m, wynik, slowa), t.group(0)), tekst)
        # Wyrazy spoza słownika (nazwy własne: „BoŜentyną”, „KilometraŜ”) — litera, którą w tym pliku potwierdził
        # słownik, o ile potwierdzeń jest co najmniej 3 i w 90 % to ta sama litera dla danego znaku.
        domyslne = litery_pliku(tekst, slowa)
        if domyslne:
            nowy = RX_TOKEN.sub(lambda t, d=domyslne: t.group(0) if RX_SZYFR.search(t.group(0)) else
                                RX_WYRAZ.sub(lambda m: domyslnie(m.group(0), d), t.group(0)), nowy)
        wykaz.append(f"{sciezka.relative_to(KORZEN)}\t{wynik['odczytane']}\t{wynik['bez odczytu']}\t")
        liczby["wyrazów odczytanych"] += wynik["odczytane"]
        liczby["wyrazów bez odczytu"] += wynik["bez odczytu"]
        if nowy == tekst:
            continue
        liczby["plików"] += 1
        if w.wykonaj:
            cel = KWARANTANNA / sciezka.relative_to(AKTY)
            cel.parent.mkdir(parents=True, exist_ok=True)
            if not cel.exists():
                os.rename(sciezka, cel)
            sciezka.write_text(nowy, encoding="utf-8")
            zmienione.append(str(sciezka.relative_to(KORZEN)))
    print(dict(liczby))
    if w.wykonaj:
        WYKAZ.write_text("plik\todczytane\tbez_odczytu\tuwagi\n" + "".join(f"{x}\n" for x in wykaz), encoding="utf-8")
        ZMIENIONE.write_text("".join(f"{x}\n" for x in zmienione), encoding="utf-8")
        print(f"zapisano: {len(zmienione)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
