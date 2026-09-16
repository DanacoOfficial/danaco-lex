#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Sprawdzian dociągu tekstu ogłoszonego — na materiale, który bieg ruszył.

Nie liczy całej populacji `akty.akt_tekst`, tylko wiersze wpisane do rejestru
cofnięcia `naprawy.dociag_ogloszony_przed_20260917`. Cisza nie jest dowodem:
każda liczba ma tu odpowiadać liczbie z drugiej strony.
"""
import hashlib
import os

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
REJESTR = "naprawy.dociag_ogloszony_przed_20260917"
POSTAC_POCHODNA = "tekst ujednolicony (rejestr ELI)"
ZNACZNIK = "pod-pozycja-lezy-wydanie-pozniejsze"


def md5(tekst: str) -> str:
    return hashlib.md5(tekst.encode("utf-8")).hexdigest()


def main() -> None:
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    ruszone = con.execute(f"SELECT count(*) FROM {REJESTR}").fetchone()[0]
    print(f"wierszy w rejestrze cofnięcia: {ruszone}")
    for rozstrzygniecie, ile in con.execute(
            f"SELECT rozstrzygniecie, count(*) FROM {REJESTR} GROUP BY 1 ORDER BY 2 DESC"):
        print(f"  {rozstrzygniecie:44s} {ile:6d}")

    print("\npostać wiersza po biegu:")
    for postac, ile in con.execute(
            f"SELECT t.postac, count(*) FROM {REJESTR} r "
            "JOIN akty.akt_tekst t ON t.akt_id = r.akt_id GROUP BY 1 ORDER BY 2 DESC"):
        print(f"  {postac:44s} {ile:6d}")

    wczytane = con.execute(
        f"SELECT count(*) FROM {REJESTR} WHERE rozstrzygniecie = "
        "'tekst-ogloszony-wczytany'").fetchone()[0]
    pochodne = con.execute(
        f"SELECT count(*) FROM {REJESTR} r JOIN akty.akt_tekst_zlozony z "
        "ON z.akt_id = r.akt_id AND z.postac = %s "
        "WHERE r.rozstrzygniecie = 'tekst-ogloszony-wczytany'",
        (POSTAC_POCHODNA,)).fetchone()[0]
    print(f"\nwczytany tekst ogłoszony:            {wczytane}")
    print(f"brzmienie ELI w tabeli pochodnych:   {pochodne}"
          f"   {'zgadza się' if pochodne == wczytane else 'UBYTEK'}")

    zgodne_tresci = con.execute(
        f"SELECT count(*) FROM {REJESTR} r JOIN akty.akt_tekst_zlozony z "
        "ON z.akt_id = r.akt_id AND z.postac = %s "
        "WHERE r.rozstrzygniecie = 'tekst-ogloszony-wczytany' "
        "  AND md5(z.tekst) = r.md5_przed", (POSTAC_POCHODNA,)).fetchone()[0]
    print(f"— o treści tożsamej ze zdjętą:       {zgodne_tresci}"
          f"   {'zgadza się' if zgodne_tresci == wczytane else 'ROZJAZD'}")

    print("\nskład wobec bazy na ruszonym materiale:")
    klasy = {"zgodny bajtowo": 0, "różnica w białych znakach": 0,
             "rozjazd treści": 0, "brak pliku składu": 0}
    for akt_id, plik, tekst in con.execute(
            f"SELECT r.akt_id, r.plik_skladu, t.tekst FROM {REJESTR} r "
            "JOIN akty.akt_tekst t ON t.akt_id = r.akt_id "
            "WHERE r.rozstrzygniecie = 'tekst-ogloszony-wczytany'"):
        sciezka = os.path.join(KORZEN, plik)
        if not os.path.exists(sciezka):
            klasy["brak pliku składu"] += 1
            continue
        with open(sciezka, encoding="utf-8", errors="replace") as f:
            plikowy = f.read()
        if md5(plikowy) == md5(tekst):
            klasy["zgodny bajtowo"] += 1
        elif "".join(plikowy.split()) == "".join(tekst.split()):
            klasy["różnica w białych znakach"] += 1
        else:
            klasy["rozjazd treści"] += 1
    for nazwa, ile in klasy.items():
        print(f"  {nazwa:44s} {ile:6d}")

    zostawione = con.execute(
        f"SELECT count(*) FROM {REJESTR} WHERE rozstrzygniecie <> "
        "'tekst-ogloszony-wczytany'").fetchone()[0]
    ze_znacznikiem = con.execute(
        f"SELECT count(*) FROM {REJESTR} r JOIN akty.akt a ON a.id = r.akt_id "
        "WHERE r.rozstrzygniecie <> 'tekst-ogloszony-wczytany' "
        "  AND %s = ANY(coalesce(a.wady, '{}'))", (ZNACZNIK,)).fetchone()[0]
    print(f"\nzostawione z wydaniem późniejszym:   {zostawione}")
    print(f"— ze znacznikiem dla wyszukiwarki:   {ze_znacznikiem}"
          f"   {'zgadza się' if ze_znacznikiem == zostawione else 'BRAK ZNACZNIKA'}")

    reszta = con.execute(
        "SELECT count(*) FROM akty.akt_tekst t JOIN akty.akt a ON a.id = t.akt_id "
        "WHERE t.postac = 'tekst jednolity' "
        "  AND NOT ('tekst-z-eli-T-nie-tekst-jednolity' = ANY(coalesce(a.wady, '{}'))) "
        "  AND a.typ <> 'Obwieszczenie'").fetchone()[0]
    print(f"\npozostało wierszy 'tekst jednolity' pod aktem niebędącym "
          f"obwieszczeniem: {reszta}")


if __name__ == "__main__":
    main()
