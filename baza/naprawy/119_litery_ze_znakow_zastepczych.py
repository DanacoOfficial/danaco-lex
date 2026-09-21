#!/usr/bin/env python3
"""Orzeczenia, w których polskie litery zamieniły się w znak zastępczy U+FFFD („Samorz�dowe Kolegium Odwo�awcze”).

Skan składu 19.09.2026 wieczorem: 87 orzeczeń ma w treści polskie litery jako U+FFFD (dekodowanie źródła bez strony
kodowej); w bazie nie ma dla nich dubletu z czystą treścią. Każdy znak zastępczy stoi za jedną literą, więc wyraz
da się odtworzyć słownikiem: dla wyrazu z „�” próbuje się wszystkich polskich liter (ą ć ę ł ń ó ś ź ż, także
wielkich) na każdym miejscu i bierze układ, który jest słowem słownika (słownik z 200 tys. poprawnych treści
orzeczeń — jak w naprawie 102) — tylko gdy taki układ jest jeden albo jeden jest wyraźnie najczęstszy (co najmniej
10 razy częstszy od drugiego). Wyrazy bez pewnego odczytu zostają z „�”. Rejestr
`naprawy.litery_ze_znakow_zastepczych_20260919`; numery do przebudowy plików:
`ewidencja/orzeczenia/LITERY-ZE-ZNAKOW-ZASTEPCZYCH-20260919.nr.txt`.
Poza tym 5 interpretacji z eureki (nie ma ich w bazie) z „�” w miejscu półpauzy („pkt 3�5”, „C�392/11”,
„ustawa � przychodami”) — znak na „–”; stary plik do `zrodla/kwarantanna/2026-09-19-interpretacje-polpauza/`.

    python-lex baza/naprawy/119_litery_ze_znakow_zastepczych.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import itertools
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
REJESTR = "naprawy.litery_ze_znakow_zastepczych_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "LITERY-ZE-ZNAKOW-ZASTEPCZYCH-20260919.nr.txt"
LITERY = "ąćęłńóśźż"
RX_WYRAZ = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]*�[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż�]*")
_spec = importlib.util.spec_from_file_location("n102", Path(__file__).with_name("102_rozstrzelone_litery_krojow.py"))
n102 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n102)


def odczyt(wyraz: str, slowa: dict[str, int]) -> str | None:
    miejsca = [i for i, z in enumerate(wyraz) if z == "�"]
    if not miejsca or len(miejsca) > 3 or len(wyraz) - len(miejsca) < 2:
        return None
    kandydaci = []
    for uklad in itertools.product(LITERY, repeat=len(miejsca)):
        z = list(wyraz)
        for i, litera in zip(miejsca, uklad):
            z[i] = litera.upper() if (i > 0 and wyraz[i - 1].isupper() and (i + 1 >= len(wyraz) or wyraz[i + 1].isupper())) \
                or (i == 0 and len(wyraz) > 1 and wyraz[1].isupper()) else litera
        slowo = "".join(z)
        if slowo.lower() in slowa:
            kandydaci.append((slowa[slowo.lower()], slowo))
    kandydaci.sort(reverse=True)
    if len(kandydaci) == 1 or (len(kandydaci) > 1 and kandydaci[0][0] >= 10 * kandydaci[1][0]):
        return kandydaci[0][1]
    return None


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        slowa = n102.slownik(c)
        print(f"słownik: {len(slowa)} słów", flush=True)
        wiersze = c.execute("""SELECT nr, tresc FROM orzecznictwo.orzeczenie
                               WHERE duplikat_do IS NULL AND tresc LIKE '%' || chr(65533) || '%'""").fetchall()
        zmiany, liczby = [], Counter()

        def zamien(m: re.Match) -> str:
            nowy = odczyt(m.group(0), slowa)
            liczby["odczytane" if nowy else "bez odczytu"] += 1
            return nowy or m.group(0)

        for nr, tresc in wiersze:
            nowa = RX_WYRAZ.sub(zamien, tresc)
            if nowa != tresc:
                zmiany.append((nr, tresc, nowa))
        print(f"orzeczeń z U+FFFD: {len(wiersze)}; do zmiany: {len(zmiany)}; wyrazy: {dict(liczby)}")
        if zmiany:
            nr, s, n = zmiany[0]
            i = s.find("�")
            print("próbka:", repr(s[max(0, i - 80):i + 80]), "\n    →", repr(n[max(0, i - 80):i + 80]))
        if not w.wykonaj or not zmiany:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_tresc text,"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, stara_tresc) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                          [(nr, s) for nr, s, _ in zmiany])
            k.executemany("UPDATE orzecznictwo.orzeczenie SET tresc = %s, znakow_tresci = length(%s) WHERE nr = %s",
                          [(n, n, nr) for nr, _, n in zmiany])
    WYKAZ.write_text("".join(f"{nr}\n" for nr, _, _ in zmiany), encoding="utf-8")
    print(f"zapisano: {len(zmiany)}")
    interpretacje()
    return 0


def interpretacje() -> None:
    """Półpauza jako U+FFFD w interpretacjach z eureki (tylko pojedynczy znak między odstępami albo cyframi i literami)."""
    kwarantanna = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-interpretacje-polpauza"
    for sciezka in sorted((KORZEN / "zrodla" / "interpretacje-podatkowe").glob("*/*.txt")):
        if sciezka.stat().st_size > 2_000_000:
            continue
        tekst = sciezka.read_text(encoding="utf-8")
        if "\ufffd" not in tekst:
            continue
        nowy = re.sub(r"(?<=[\s\dA-Z])\ufffd(?=[\s\d])", "–", tekst)
        if nowy == tekst or "\ufffd" in nowy:
            print(f"  interpretacja bez zmiany: {sciezka.name}")
            continue
        cel = kwarantanna / sciezka.relative_to(KORZEN / "zrodla" / "interpretacje-podatkowe")
        cel.parent.mkdir(parents=True, exist_ok=True)
        if not cel.exists():
            os.rename(sciezka, cel)
        sciezka.write_text(nowy, encoding="utf-8")
        print(f"  interpretacja: {sciezka.name}")


if __name__ == "__main__":
    raise SystemExit(main())
