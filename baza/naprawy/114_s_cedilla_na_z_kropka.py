#!/usr/bin/env python3
"""Dzienniki wojewódzkie z „ş” w miejscu „ż” („dzierşawa”, „takşe”, „naleşy”, „niewaşność”).

Część PDF-ów dzienników wojewódzkich (lubuskie 2009–2011, dolnośląskie 2009–2011, łódzkie 2009 i inne) ma w kroju
znak „ż” pod kodem, który pdftotext oddaje jako „ş” (U+015F, s z cedyllą), a „Ż” jako „Ş”. Przegląd składu
19.09.2026: 681 plików dzienników wojewódzkich, 262 tys. wystąpień. W polszczyźnie „ş” nie występuje; poza
dziennikami wojewódzkimi to nazwy rumuńskie w aktach UE („Maramureş”) i stopień („360ş”) — tych plików naprawa
nie rusza.

Reguła: wyraz z „ş” zmienia się na wyraz z „ż”, gdy wynik jest słowem ze słownika (wyrazy z 200 tys. poprawnych
treści orzeczeń — ten sam słownik co w naprawie 102). Gdy w pliku co najmniej trzy wyrazy przeszły próbę słownika
i stanowią co najmniej połowę wyrazów z „ş”, zmieniają się wszystkie wyrazy pisane literami (także cząstki
przeniesień „dzierşaw-”, nazwy własne). Plik z nazwami rumuńskimi albo tureckimi (litery „ţ”, „ă”, „ı” obok „ş”)
zostaje bez zmian. Stary plik do `zrodla/kwarantanna/2026-09-19-s-cedilla/<woj>/<rok>/`, wykaz
`ewidencja/akty/DzUrzWoj/S-CEDILLA-20260919.tsv`. Bazę wyrównuje potem naprawa 86 (ścieżki zmienionych plików:
`ewidencja/akty/DzUrzWoj/S-CEDILLA-20260919.zmienione.txt`).

    python-lex baza/naprawy/114_s_cedilla_na_z_kropka.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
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
SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzWoj"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-s-cedilla"
WYKAZ = ROBOCZE / "akty" / "DzUrzWoj" / "S-CEDILLA-20260919.tsv"
ZMIENIONE = ROBOCZE / "akty" / "DzUrzWoj" / "S-CEDILLA-20260919.zmienione.txt"
RX_WYRAZ = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźżşŞ]*[şŞ][A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźżşŞ]*")
OBCE = re.compile(r"[ţŢăĂıİğĞ]")
ZAMIANA = str.maketrans("şŞ", "żŻ")
ZNAKI = ("ş", "Ş")
_spec = importlib.util.spec_from_file_location("n102", Path(__file__).with_name("102_rozstrzelone_litery_krojow.py"))
n102 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n102)


def popraw(tekst: str, slowa: dict[str, int]) -> tuple[str, int, int, int]:
    """Zwraca (tekst, zamian, wyrazów z „ş”, wyrazów potwierdzonych słownikiem)."""
    wyrazy = RX_WYRAZ.findall(tekst)
    pewne = {w for w in wyrazy if w.translate(ZAMIANA).lower() in slowa}
    potwierdzone = sum(1 for w in wyrazy if w in pewne)
    wszystkie = potwierdzone >= 3 and potwierdzone >= 0.5 * len(wyrazy)
    zamian = 0

    def zamien(m: re.Match) -> str:
        nonlocal zamian
        if wszystkie or m.group(0) in pewne:
            zamian += 1
            return m.group(0).translate(ZAMIANA)
        return m.group(0)

    return RX_WYRAZ.sub(zamien, tekst), zamian, len(wyrazy), potwierdzone


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        slowa = n102.slownik(c)
    print(f"słownik: {len(slowa)} słów", flush=True)
    liczby, wykaz, zmienione = Counter(), [], []
    for woj in sorted(os.scandir(SKLAD), key=lambda e: e.name):
        if not woj.is_dir():
            continue
        for rok in sorted(os.scandir(woj.path), key=lambda e: e.name):
            if not rok.is_dir():
                continue
            for p in os.scandir(rok.path):
                if not p.name.endswith(".txt"):
                    continue
                with open(p.path, encoding="utf-8") as f:
                    tekst = f.read()
                if not any(z in tekst for z in ZNAKI):
                    continue
                if OBCE.search(tekst):
                    liczby["litery obce obok „ş” — bez zmian"] += 1
                    wykaz.append(f"{p.name}\t0\t0\tlitery obce")
                    continue
                nowy, zamian, wyrazow, potwierdzonych = popraw(tekst, slowa)
                wykaz.append(f"{p.name}\t{wyrazow}\t{zamian}\t{potwierdzonych} potwierdzonych słownikiem")
                if not zamian:
                    liczby["bez potwierdzenia — bez zmian"] += 1
                    continue
                liczby["plików"] += 1
                liczby["zamian"] += zamian
                liczby["wyrazów z „ş” zostało"] += wyrazow - zamian
                if w.wykonaj:
                    sciezka = Path(p.path)
                    cel = KWARANTANNA / sciezka.relative_to(SKLAD)
                    cel.parent.mkdir(parents=True, exist_ok=True)
                    if not cel.exists():
                        os.rename(sciezka, cel)
                    sciezka.write_text(nowy, encoding="utf-8")
                    zmienione.append(str(sciezka.relative_to(KORZEN)))
    print(dict(liczby))
    if w.wykonaj:
        WYKAZ.write_text("plik\twyrazow_z_s_cedilla\tzamian\tuwagi\n" + "".join(f"{x}\n" for x in wykaz),
                         encoding="utf-8")
        ZMIENIONE.write_text("".join(f"{x}\n" for x in zmienione), encoding="utf-8")
        print(f"zapisano: {len(zmienione)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
