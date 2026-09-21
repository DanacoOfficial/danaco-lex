#!/usr/bin/env python3
"""Orzeczenia z Portalu MS z zepsutym krojem: „ł” jako „ 3 ”, „ą” jako „ 1 ”, reszta w stronie kodowej 1250.

71 orzeczeń (głównie sądy rejonowe 2021) ma treść w rodzaju „domaga 3 siê od pozwanych”, „zas 1 dzenia”,
„zobowi 1 zuj 1 c siê”, „200 z 3 .”: pdftotext oddał dwie litery kroju jako cyfry otoczone spacjami, a pozostałe
polskie litery jako znaki strony 1250. Cyfra 1 i 3 bywa też prawdziwą liczbą („dnia 1 stycznia”, „pkt 3 lit”),
więc zamiana zapada tylko wtedy, gdy powstałe wyrazy są słowami polszczyzny prawniczej: słownik liczony
z 200 tys. poprawnych treści orzeczeń (słowo co najmniej 3 razy), wybór układu w komentarzu w funkcji `scal`.
Najpierw strona kodowa 1250 (naprawa 84; przy co najmniej 3 typowych słowach zepsutych), a w kilku orzeczeniach
z cytatem ustawy w kroju Dz.U. („si´”) — mapa naprawy 83; potem cyfry. Rejestr `naprawy.rozstrzelone_litery_20260919`;
numery do przebudowy plików: `ewidencja/orzeczenia/ROZSTRZELONE-LITERY-20260919.nr.txt`. Z `--od-nowa` wiersze
z rejestru są liczone od nowa z tekstu sprzed pierwszej poprawki (po zmianie zasad wyboru).

    python-lex baza/naprawy/102_rozstrzelone_litery_krojow.py [--od-nowa] [--wykonaj]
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
_spec = importlib.util.spec_from_file_location("n84", Path(__file__).with_name("84_kodowanie_cp1250_dzienniki.py"))
n84 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n84)
_spec = importlib.util.spec_from_file_location("n83", Path(__file__).with_name("83_kodowanie_kroju_dzu_mp.py"))
n83 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n83)
REJESTR = "naprawy.rozstrzelone_litery_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "ROZSTRZELONE-LITERY-20260919.nr.txt"
RX_SLOWO = re.compile(r"[a-ząćęłńóśźż]+")
RX_ROZSTRZELONE = re.compile(r"([A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+) ([13]) ([a-ząćęłńóśźż]*)")
WYBOR_SQL = "tresc ~ ' si[ê´] '"


def slownik(c: psycopg.Connection) -> dict[str, int]:
    licznik = Counter()
    with c.cursor(name="slownik") as k:
        k.itersize = 5000
        k.execute("""SELECT tresc FROM orzecznictwo.orzeczenie TABLESAMPLE SYSTEM (8) REPEATABLE (19)
                     WHERE tresc IS NOT NULL AND tresc !~ ' si[ê´] ' LIMIT 200000""")
        for (t,) in k:
            licznik.update(RX_SLOWO.findall(t.lower()))
    return {s: n for s, n in licznik.items() if n >= 3}


RX_CIAG = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+(?: [13] [a-ząćęłńóśźż]*)+")
RX_CZLON = re.compile(r" ([13]) ")
# Bajty 0x80–0x9F strony 1250 odczytane jako znaki sterujące (dekodowanie latin-1): \x9c = ś, \x9f = ź, \x96 = –.
STERUJACE = {chr(b): bytes([b]).decode("cp1250", errors="ignore") for b in range(0x80, 0xA0)
             if bytes([b]).decode("cp1250", errors="ignore")}


def scal(t: str, slowa: dict[str, int]) -> tuple[str, int]:
    """Ciąg „wyraz 1 wyraz 3 wyraz”: każda cyfra to ą/ł wewnątrz wyrazu, na końcu lewego albo na początku prawego.
    Wybór spośród układów, w których każdy powstały wyraz jest w słowniku — w komentarzu przy wyborze niżej."""
    zmian = 0

    def zamien(m: re.Match) -> str:
        nonlocal zmian
        czesci = RX_CZLON.split(m.group(0))  # [wyraz, cyfra, wyraz, cyfra, wyraz …]
        wyrazy, cyfry = czesci[0::2], czesci[1::2]
        oceny = []
        for uklad in itertools.product(("", " L", "P "), repeat=len(cyfry)):
            tekst = wyrazy[0]
            for i, cyfra in enumerate(cyfry):
                litera = "ą" if cyfra == "1" else "ł"
                sklejenie = {"": litera, " L": litera + " ", "P ": " " + litera}[uklad[i]]
                tekst += sklejenie + wyrazy[i + 1]
            czlony = [w for w in tekst.split(" ") if w]
            if all(w.lower() in slowa for w in czlony):
                oceny.append((min(slowa[w.lower()] for w in czlony), -len(czlony), tekst))
        if oceny:
            # Najmniej wyrazów, o ile najrzadszy z nich występuje w słowniku co najmniej 10 razy („domagała”, nie
            # „domagał a”); inaczej układ, którego najrzadszy wyraz jest najczęstszy („zł tytułem”, nie „złtytułem”).
            pewne = [o for o in oceny if o[0] >= 10]
            if pewne:
                najmniej = max(o[1] for o in pewne)
                pewne = sorted((o for o in pewne if o[1] == najmniej), reverse=True)
                if len(pewne) == 1 or pewne[0][0] != pewne[1][0]:
                    zmian += len(cyfry)
                    return pewne[0][2]
                return m.group(0)
            oceny.sort(reverse=True)
            if len(oceny) == 1 or oceny[0][:2] != oceny[1][:2]:
                zmian += len(cyfry)
                return oceny[0][2]
        return m.group(0)

    return RX_CIAG.sub(zamien, t.translate(str.maketrans(STERUJACE))), zmian


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--od-nowa", action="store_true", help="wiersze z rejestru liczone od nowa z tekstu sprzed poprawki")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        slowa = slownik(c)
        print(f"słownik: {len(slowa)} słów", flush=True)
        wiersze = c.execute(f"SELECT nr, tresc FROM orzecznictwo.orzeczenie WHERE {WYBOR_SQL}").fetchall()
        if w.od_nowa and c.execute("SELECT to_regclass(%s)", (REJESTR,)).fetchone()[0]:
            # Wiersze już poprawione liczone od nowa z tekstu sprzed pierwszej poprawki (rejestr), bo zasady wyboru
            # układu zmieniły się po pierwszym biegu („domagał a” → „domagała”).
            stare = dict(c.execute(f"SELECT nr, stara_tresc FROM {REJESTR}").fetchall())
            wiersze = [(n, t) for n, t in wiersze if n not in stare] + list(stare.items())
        zmiany, liczby = [], Counter()
        biezace = dict(c.execute("SELECT nr, tresc FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s)",
                                 ([n for n, _ in wiersze],)).fetchall())
        for nr, stary in wiersze:
            if " siê " in stary and (n84.z_pomylka(stary) or len(n84.RX_TYPOWE.findall(stary)) >= 3):
                t = n84.popraw(stary)
            elif " si´ " in stary and " siê " not in stary:
                t = n83.napraw(stary)[0]  # krój Dz.U. („si´”) w cytacie z ustawy — mapa naprawy 83
            else:
                t = stary
            t, n = scal(t, slowa)
            liczby["scalen"] += n
            if t != biezace.get(nr):
                zmiany.append((nr, biezace.get(nr), t))
        print(f"orzeczeń: {len(wiersze)}, do zmiany: {len(zmiany)}, scaleń cyfr: {liczby['scalen']}", flush=True)
        if zmiany:
            _, _, t = zmiany[0]
            i = t.find("się")
            print("próbka:", repr(t[max(0, i - 200):i + 200]))
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_tresc text,"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        with c.cursor() as k:
            k.executemany(f"INSERT INTO {REJESTR} (nr, stara_tresc) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                          [(n, s) for n, s, _ in zmiany])
            k.executemany("UPDATE orzecznictwo.orzeczenie SET tresc = %s, znakow_tresci = length(%s) WHERE nr = %s",
                          [(t, t, n) for n, _, t in zmiany])
    WYKAZ.write_text("".join(f"{n}\n" for n, _, _ in zmiany), encoding="utf-8")
    print(f"zapisano; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
