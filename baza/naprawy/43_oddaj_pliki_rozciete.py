#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Oddanie biegowi rozcinania stron dziennika plików, które ten bieg nadpisał.

Krok 42 naprawiał pliki niosące sam tytuł aktu, biorąc najobszerniejszego
kandydata — a dla 87 pozycji najobszerniejszym kandydatem był `eli-O-tekst`,
czyli **odczyt całej strony dziennika z kilkoma pozycjami naraz**. Te same pliki
bieg `rozciecie-stron-dziennika-2026-09-17` zdążył już rozciąć na pozycje.
Rozcięcie jest właściwe: plik rozcięty niesie treść tej jednej pozycji.

Treść rozciętą odzyskujemy z dziennika odwrotu kroku 38 — to brzmienie wiersza
bazy sprzed naszego zapisu, czyli dokładnie to, co bieg rozcinania tam wstawił.
Każde brzmienie sprawdzamy odciskiem `md5_po` z rejestru tamtego biegu:
przywracamy wyłącznie to, co się z nim zgadza.

Przywracany jest plik składu **i** wiersz `akty.akt_tekst`, żeby obie strony
znów niosły to samo. Akty wchodzą do wykazu wyłączeń, żeby kroki tego biegu
nie ruszyły ich po raz drugi.

Tryby: probe | oddaj
"""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys

import psycopg
from psycopg.types.json import Jsonb

KORZEN = "/danaco/projekty/danaco-lex"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
BIEG_ROZCIECIA = "rozciecie-stron-dziennika-2026-09-17"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
ODWROT = f"{COFNIECIE}/baza-przed.jsonl.zst"
REJESTR_ROZCIECIA = "naprawy.sklad_strony_przed_20260917"
WYLACZENIA = f"{KORZEN}/kontrola/sklad-oddane-rozcieciu-20260916.tsv"


def md5(tekst: str) -> str:
    return hashlib.md5(tekst.encode("utf-8")).hexdigest()


def rozjechane(con: psycopg.Connection) -> dict[int, tuple[str, str]]:
    """akt_id -> (ścieżka pliku, odcisk treści rozciętej) dla plików, których
    dzisiejsze brzmienie nie zgadza się z rejestrem biegu rozcinania."""
    wynik = {}
    for akt_id, plik, md5_po in con.execute(
            f"SELECT akt_id, plik, md5_po FROM {REJESTR_ROZCIECIA}"):
        sciezka = plik if os.path.isabs(plik) else os.path.join(KORZEN, plik)
        if not os.path.exists(sciezka):
            continue
        with open(sciezka, "rb") as f:
            if hashlib.md5(f.read()).hexdigest() != md5_po:
                wynik[akt_id] = (sciezka, md5_po)
    return wynik


def brzmienia_rozciete(cel: set[int]) -> dict[int, tuple[str, str]]:
    """akt_id -> (eli, treść) sprzed naszego zapisu, z dziennika odwrotu."""
    wynik = {}
    with subprocess.Popen(["zstd", "-dc", ODWROT], stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as proces:
        for wiersz in proces.stdout:
            zapis = json.loads(wiersz)
            if zapis["akt_id"] in cel:
                wynik[zapis["akt_id"]] = (zapis["eli"], zapis["tekst"])
    return wynik


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    kolizje = rozjechane(con)
    nasze = {akt_id for akt_id in kolizje
             if os.path.exists(os.path.join(
                 COFNIECIE, os.path.relpath(kolizje[akt_id][0], KORZEN)))}
    print(f"plików rozciętych z rozjazdem wobec rejestru: {len(kolizje)}")
    print(f"  w tym ruszonych przez ten bieg: {len(nasze)}")
    print(f"  cudzych — nie nasza działka: {len(kolizje) - len(nasze)}")

    brzmienia = brzmienia_rozciete(nasze)
    do_oddania, bez_potwierdzenia = [], 0
    for akt_id in nasze:
        sciezka, md5_po = kolizje[akt_id]
        if akt_id not in brzmienia:
            bez_potwierdzenia += 1
            continue
        eli, tekst = brzmienia[akt_id]
        zgodne = next((k for k in (tekst, tekst + "\n") if md5(k) == md5_po), None)
        if zgodne is None:
            bez_potwierdzenia += 1
            continue
        do_oddania.append((akt_id, eli, sciezka, zgodne, tekst))

    print(f"  z treścią potwierdzoną odciskiem rozcięcia: {len(do_oddania)}")
    print(f"  bez potwierdzenia — zostawiamy i nazywamy: {bez_potwierdzenia}")
    if tryb != "oddaj":
        print("\ntryb próbny — nic nie zapisano")
        return

    czas = dt.datetime.now().replace(microsecond=0).isoformat()
    for akt_id, eli, sciezka, zawartosc, tekst in do_oddania:
        # Kopia przed zapisem: system plików nie ma transakcji.
        cel = os.path.join(COFNIECIE, "oddane-rozcieciu",
                           os.path.relpath(sciezka, KORZEN))
        os.makedirs(os.path.dirname(cel), exist_ok=True)
        if not os.path.exists(cel):
            shutil.copy2(sciezka, cel)
        with open(sciezka, "w", encoding="utf-8") as f:
            f.write(zawartosc)
        with con.transaction():
            con.execute("UPDATE akty.akt_tekst SET tekst = %s WHERE akt_id = %s",
                        (tekst, akt_id))
            con.execute("DELETE FROM naprawy.akt_tekst_przed_20260916 "
                        "WHERE akt_id = %s AND bieg = %s", (akt_id, BIEG))
        con.commit()

    with open(WYLACZENIA, "w", encoding="utf-8") as f:
        f.write("eli\tplik_skladu\tpowod\n")
        for _, eli, sciezka, _, _ in do_oddania:
            f.write(f"{eli}\t{os.path.relpath(sciezka, KORZEN)}\t"
                    f"oddane-biegowi-{BIEG_ROZCIECIA}\n")
    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/43_oddaj_pliki_rozciete.py", czas, len(nasze),
         len(do_oddania), bez_potwierdzenia,
         Jsonb({"opis": "oddanie plikow rozcietych biegowi rozcinania stron",
                "kolizji_razem": len(kolizje), "naszych": len(nasze),
                "cudzych": len(kolizje) - len(nasze),
                "wylaczenia": os.path.relpath(WYLACZENIA, KORZEN)})),
    )
    con.commit()
    print(f"\noddanych plików i wierszy: {len(do_oddania)}")
    print(f"wykaz wyłączeń: {WYLACZENIA}")


if __name__ == "__main__":
    main()
