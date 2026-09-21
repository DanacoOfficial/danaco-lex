#!/usr/bin/env python3
"""Pomyłka strony kodowej 1250/1252 w dziennikach wojewódzkich — skład i baza razem, ponowny przebieg.

Objaw: „Dziennik Urzêdowy", „siê", „zarz¹dza", „w³aœciwy". Tekst zapisano bajtami strony 1250, a odczytano
wedle 1252; pomyłka jest odwracalna co do znaku (mapa z obu stron kodowych: baza/narzedzia-tekstu/kodowanie_cp1250.py,
ta sama co w naprawie 24). Naprawa 24 szła po `zrodla/teksty` przed przebudową składu; 19.09.2026 w składzie stało
znów 9 759 plików z tą wadą (Małopolska 7 002, Opole 1 641, Pomorze 1 085) — materiał dociągnięty i wycięty później.

Skład: `zrodla/akty/DzUrzWoj` (albo `--katalog`, np. piśmiennictwo otwarte z PDF-ów o tej samej wadzie), plik oryginalny do `zrodla/kwarantanna/2026-09-19-kodowanie-cp1250/`, poprawiony
na jego miejsce, wykaz `ewidencja/akty/KODOWANIE-CP1250-20260919.tsv`. Baza: teksty aktów prawa miejscowego,
ich jednostki redakcyjne i teksty aktów nadzoru; rejestr cofnięcia `naprawy.kodowanie_cp1250_20260919`.
Zmiana wchodzi tylko wtedy, gdy długość się nie zmienia i nie zostaje żadne znamię (naprawa_bezpieczna).

Naprawa 24 zmieniała tylko wiersze ze znamieniem pewnym (ê œ æ ¿ …); wiersze, w których stały same ¹ ³ ñ
(„Za³¹cznik", „s¹", „zadañ", „Rozdzia³", „z³"), zostały zepsute. Tu druga warstwa, słowo po słowie — reguły
w opisie funkcji `popraw`.

    python-lex baza/naprawy/84_kodowanie_cp1250_dzienniki.py --sklad [--wykonaj]
    python-lex baza/naprawy/84_kodowanie_cp1250_dzienniki.py --baza [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
import sys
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
sys.path.insert(0, str(KORZEN / "baza" / "narzedzia-tekstu"))
import kodowanie_cp1250 as kod

SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzWoj"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-kodowanie-cp1250"
WYKAZ = ROBOCZE / "akty" / "KODOWANIE-CP1250-20260919.tsv"
REJESTR = "naprawy.kodowanie_cp1250_20260919"
PROG_TEKSTU = 40_000_000  # jak w naprawie 24: dłuższy tekst wywraca dopasowanie wzorca w PostgreSQL
TABELE = [("prawo_miejscowe_budowa.tekst_aktu", "akt_id", "tekst"), ("nadzor_budowa.tresc", "akt_id", "tekst"),
          ("prawo_miejscowe_budowa.jednostka_redakcyjna", "id", "tekst"),
          ("pismiennictwo_otwarte_budowa.tresc", "artykul_id", "tekst")]


WEWN = re.compile(r"[^\W\d_]{2}[¹³ñ][^\W\d_]|[^\W\d_][¹³ñ][^\W\d_]{2}")
TOKEN = re.compile(r"\S+")
JEDNOSTKA = re.compile(r"^[(„\"]?(?:mm|cm|dm|km|hm|m)[²³]")
POLSKIE = re.compile(f"[{kod.POLSKIE}]")
ZAMIANA = str.maketrans({"¹": "ą", "³": "ł", "ñ": "ń"})
ZNAKI = f"[{kod.ZNAMIONA_PEWNE}¹³ñ]"


RX_TYPOWE = re.compile(r"\bsiê\b|\b¿e\b|\bw³a|\bmo¿|\bnale¿|\bzosta³|¹c[aey]\b")


def z_pomylka(t: str) -> bool:
    """Tekst niewątpliwie z pomyłką strony kodowej: słowa z ¹/³/ñ w środku i typowe słowa polskie w wersji zepsutej.
    Dla piśmiennictwa, gdzie obok polszczyzny stoją francuskie i skandynawskie litery (ê, æ) — tam poprawiamy
    wyłącznie teksty, które pomyłkę mają na pewno."""
    return len(WEWN.findall(t)) >= 3 and len(RX_TYPOWE.findall(t)) >= 2


def popraw(t: str) -> str:
    """Najpierw wiersze ze znamieniem pewnym (kodowanie_cp1250.napraw), potem słowa z ¹ ³ ñ.

    Plik z pomyłką (co najmniej trzy słowa z ¹/³/ñ w środku) dostaje ą ł ń w każdym słowie, w którym ten znak
    stoi przy literze; w pozostałych plikach tylko w środku słowa, przy co najmniej dwóch literach z jednej strony
    („Przewodnicz¹cy”), bo na końcu słowa ¹ bywa znakiem przypisu („lokalnych¹”). Słowo z prawdziwą polską literą
    i jednostka miary (m³, dm³, także sklejona: „m³wody”) zostają bez zmian.
    """
    z_pomylka = len(WEWN.findall(t)) >= 3

    def slowo(m: re.Match) -> str:
        s = m.group()
        if POLSKIE.search(s) or JEDNOSTKA.match(s):
            return s
        wzor = r"[^\W\d_][¹³ñ]|[¹³ñ][^\W\d_]" if z_pomylka else WEWN.pattern
        return s.translate(ZAMIANA) if re.search(wzor, s) else s

    return TOKEN.sub(slowo, kod.napraw(t))


def sklad(wykonaj: bool, katalog: Path = SKLAD, tylko_pewne: bool = False) -> None:
    katalog = katalog.resolve()
    wynik = subprocess.run(["/danaco/programy/narzedzia/rg", "-l", "--no-messages", ZNAKI, str(katalog)],
                           capture_output=True, text=True, check=False)
    pliki = sorted(p for p in wynik.stdout.splitlines() if p.endswith(".txt"))
    liczby, wiersze = Counter(), []
    for p in map(Path, pliki):
        stary = p.read_text(encoding="utf-8", errors="replace")
        if tylko_pewne and not z_pomylka(stary):
            liczby["bez-pewnej-pomylki"] += 1
            continue
        nowy = popraw(stary)
        if nowy == stary:
            liczby["bez-zmian"] += 1
            continue
        if not kod.naprawa_bezpieczna(stary, nowy):
            liczby["odrzucony"] += 1
            wiersze.append(f"{p.name}\t{p.relative_to(KORZEN)}\todrzucony: po naprawie zostaje znamię albo zmienia się długość")
            continue
        liczby["naprawiony"] += 1
        wiersze.append(f"{p.name}\t{p.relative_to(KORZEN)}\tnaprawiony\t{sum(a != b for a, b in zip(stary, nowy))}")
        if wykonaj:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            if not (KWARANTANNA / p.name).exists():
                os.rename(p, KWARANTANNA / p.name)
            p.write_text(nowy, encoding="utf-8")
    print(f"plików ze znamionami: {len(pliki)}", dict(liczby), flush=True)
    if wykonaj:
        with WYKAZ.open("a", encoding="utf-8") as f:
            f.writelines(f"{w}\n" for w in wiersze)


def zapisz(c: psycopg.Connection, tabela: str, klucz: str, kolumna: str, partia: list) -> None:
    with c.cursor() as k:
        k.executemany(f"INSERT INTO {REJESTR} (tabela, klucz, stary) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                      [(tabela, kl, s) for kl, s, _ in partia])
        k.executemany(f"UPDATE {tabela} SET {kolumna} = %s WHERE {klucz} = %s", [(n, kl) for kl, _, n in partia])
    c.commit()


def baza(wykonaj: bool, tylko: str | None = None, tylko_pewne: bool = False) -> None:
    # Dwa połączenia: czytanie kursorem po stronie serwera w jednej transakcji, zapis partiami w drugim — teksty aktów
    # bywają duże, a cała lista zmian nie mieści się w pamięci (bieg z listą urósł do 6 GB i został przerwany).
    with psycopg.connect(DSN) as czyt, psycopg.connect(DSN) as pis:
        if wykonaj:
            pis.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (tabela text, klucz bigint, stary text NOT NULL,"
                        " kiedy timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (tabela, klucz))")
            pis.commit()
        for tabela, klucz, kolumna in TABELE:
            if tylko and tabela != tylko:
                continue
            liczby, partia = Counter(), []
            with czyt.cursor(name=f"cp1250_{tabela.replace('.', '_')}") as k:
                k.itersize = 500
                # OFFSET 0 jest zaporą planisty: wzorzec widzi tylko wiersze poniżej progu długości (naprawa 24).
                k.execute(f"""SELECT {klucz}, {kolumna} FROM (SELECT {klucz}, {kolumna} FROM {tabela}
                                  WHERE length({kolumna}) <= %s OFFSET 0) z WHERE z.{kolumna} ~ %s""",
                          (PROG_TEKSTU, ZNAKI))
                for kl, stary in k:
                    if tylko_pewne and not z_pomylka(stary):
                        liczby["bez-pewnej-pomylki"] += 1
                        continue
                    nowy = popraw(stary)
                    if nowy == stary:
                        liczby["bez-zmian"] += 1
                    elif not kod.naprawa_bezpieczna(stary, nowy):
                        liczby["odrzucony"] += 1
                    else:
                        liczby["do-naprawy"] += 1
                        if wykonaj:
                            partia.append((kl, stary, nowy))
                            if len(partia) >= 500:
                                zapisz(pis, tabela, klucz, kolumna, partia)
                                partia = []
                if partia:
                    zapisz(pis, tabela, klucz, kolumna, partia)
            czyt.commit()
            print(f"{tabela}.{kolumna}:", dict(liczby), flush=True)


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--sklad", action="store_true")
    g.add_argument("--baza", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--katalog", type=Path, default=SKLAD, help="z --sklad: inny katalog składu (np. piśmiennictwo otwarte)")
    a.add_argument("--tabela", help="z --baza: tylko ta tabela")
    a.add_argument("--tylko-pewne", action="store_true", help="tylko teksty z pewną pomyłką (piśmiennictwo wielojęzyczne)")
    w = a.parse_args()
    if w.sklad:
        sklad(w.wykonaj, w.katalog, w.tylko_pewne)
    else:
        baza(w.wykonaj, w.tabela, w.tylko_pewne)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
