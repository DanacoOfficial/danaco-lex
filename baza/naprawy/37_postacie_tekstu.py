#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Zejscie tekstu ujednoliconego z `akty.akt_tekst` do tabeli tekstow pochodnych.

Rozstrzygniecie Operatora: tekst ujednolicony nie stoi pod metryka aktu obok
tekstu ogloszonego. Ma byc dostepny, ale wylacznie jako brzmienie nieurzedowe —
nigdy jako tekst, ktory wydawca oglosil pod ta pozycja dziennika.

Stan przed biegiem: `akty.akt_tekst` trzymala 1 862 wiersze postaci
`tekst ujednolicony`. Zaden z nich nie zostal ogloszony pod pozycja, pod ktora
lezal; zlozyl je rejestr ELI. Z tego 1 730 aktow mialo juz wiersz w
`akty.akt_tekst_zlozony` — ale porownanie tresci pokazalo, ze **zaden z 1 730 nie
jest duplikatem**: w `akt_tekst` lezy tekst ujednolicony rejestru ELI, a w
`akt_tekst_zlozony` nasze wlasne zlozenie z brzmien w bazie. To dwa rozne
brzmienia o roznym pochodzeniu, wiec zostaja oba, rozroznione nazwa postaci.

Co bieg robi:

1. Rozroznia pochodzenie w nazwie postaci — `tekst ujednolicony (rejestr ELI)`
   i `tekst ujednolicony (sklad Danaco LEX)` — oraz w osobnej kolumnie `zlozyl`.
   Nazwa mowi sama, czym tekst jest i kto go zlozyl; warstwa wyszukiwania nie
   poda go jako tekstu ogloszonego nawet przez pomylke.
2. Przestawia klucz glowny `akt_tekst_zlozony` na (akt_id, postac), zeby oba
   pochodzenia stanely obok siebie. Indeks zakladany CONCURRENTLY.
3. Przenosi 1 862 wiersze do `akt_tekst_zlozony` i zdejmuje je z `akt_tekst`
   w jednej transakcji.
4. Zamyka brame: `akt_tekst` dostaje CHECK dopuszczajacy wylacznie
   `tekst ogloszony` i `tekst jednolity`, zalozony NOT VALID i osobno VALIDATE.

Cofniecie: pelna kopia wszystkich 1 862 wierszy wraz z trescia idzie do
`naprawy.cofniecie_postac_ujednolicony_20260916` przed zdjeciem czegokolwiek.
Zadnego wiersza nie kasuje sie bez tej kopii.

Tryby: probe | zapisz | sprawdzian
"""
import os
import sys

import psycopg
from psycopg.types.json import Jsonb

BIEG = "postacie-tekstu-2026-09-16"
SKRYPT = "baza/naprawy/37_postacie_tekstu.py"

POSTAC_STARA = "tekst ujednolicony"
POSTAC_ELI = "tekst ujednolicony (rejestr ELI)"
POSTAC_SKLAD = "tekst ujednolicony (sklad Danaco LEX)"
POSTACI_URZEDOWE = ("tekst ogloszony", "tekst jednolity")

REJESTR = """
CREATE TABLE IF NOT EXISTS naprawy.cofniecie_postac_ujednolicony_20260916 (
    akt_id       bigint PRIMARY KEY,
    bieg         text NOT NULL,
    postac       text NOT NULL,
    stan_na      date,
    tekst        text NOT NULL,
    zrodlo_plik  text NOT NULL,
    odpowiada_stanowi_biezacemu boolean NOT NULL,
    powod_oceny  text NOT NULL,
    sposob_wydobycia text,
    mial_pochodna boolean NOT NULL,
    zapisano     timestamptz NOT NULL DEFAULT now()
)
"""


def wykaz(*nazwy: str) -> str:
    """Wykaz nazw postaci wpisany w tresc DDL — DDL nie przyjmuje parametrow."""
    for nazwa in nazwy:
        if not all(z.isalnum() or z in " ()" for z in nazwa):
            raise ValueError(f"nazwa postaci poza dozwolonym zestawem znakow: {nazwa}")
    return ", ".join(f"'{n}'" for n in nazwy)


def polacz() -> psycopg.Connection:
    return psycopg.connect(os.environ["DANACO_LEX_DSN"])


def pomiar(con: psycopg.Connection) -> dict:
    """Zestawienie liczb — cisza nie jest dowodem powodzenia."""
    licz = {}
    licz["akt_tekst_wg_postaci"] = dict(con.execute(
        "SELECT postac, count(*) FROM akty.akt_tekst GROUP BY 1").fetchall())
    licz["zlozony_wg_postaci"] = dict(con.execute(
        "SELECT postac, count(*) FROM akty.akt_tekst_zlozony GROUP BY 1").fetchall())
    licz["rejestr_cofniecia"] = con.execute(
        "SELECT count(*) FROM naprawy.cofniecie_postac_ujednolicony_20260916"
    ).fetchone()[0] if con.execute(
        "SELECT to_regclass('naprawy.cofniecie_postac_ujednolicony_20260916')"
    ).fetchone()[0] else 0
    licz["akty_bez_wiersza_w_akt_tekst"] = con.execute(
        "SELECT count(*) FROM akty.akt_tekst_zlozony z "
        " WHERE z.postac = %s"
        "   AND NOT EXISTS (SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = z.akt_id)",
        (POSTAC_ELI,)).fetchone()[0]
    return licz


def probe(con: psycopg.Connection) -> None:
    do_przeniesienia = con.execute(
        "SELECT count(*) FROM akty.akt_tekst WHERE postac = %s",
        (POSTAC_STARA,)).fetchone()[0]
    juz_pochodna = con.execute(
        "SELECT count(*) FROM akty.akt_tekst t JOIN akty.akt_tekst_zlozony z "
        " USING (akt_id) WHERE t.postac = %s", (POSTAC_STARA,)).fetchone()[0]
    tozsame = con.execute(
        "SELECT count(*) FROM akty.akt_tekst t JOIN akty.akt_tekst_zlozony z "
        " USING (akt_id) WHERE t.postac = %s AND t.tekst = z.tekst",
        (POSTAC_STARA,)).fetchone()[0]
    print(f"do przeniesienia          {do_przeniesienia}")
    print(f"  ma juz wiersz pochodny  {juz_pochodna}")
    print(f"    o tozsamej tresci     {tozsame}  (duplikat — jeden do zdjecia)")
    rozne = juz_pochodna - tozsame
    print(f"    o roznej tresci       {rozne}  (dwa brzmienia — oba zostaja)")
    print(f"  bez wiersza pochodnego  {do_przeniesienia - juz_pochodna}")
    for nazwa, wartosc in pomiar(con).items():
        print(f"{nazwa}: {wartosc}")


def przygotuj_tabele_pochodna(con: psycopg.Connection) -> None:
    """Rozroznienie pochodzenia i klucz glowny na (akt_id, postac).

    Kolumna `zlozyl` dostaje stala domyslna, wiec dolozenie jej jest operacja
    katalogowa — bez przepisania tabeli.
    """
    con.execute("ALTER TABLE akty.akt_tekst_zlozony ALTER COLUMN stan_na DROP NOT NULL")
    con.execute(
        "ALTER TABLE akty.akt_tekst_zlozony "
        " ADD COLUMN IF NOT EXISTS zlozyl text NOT NULL DEFAULT 'Danaco LEX'")
    con.execute("ALTER TABLE akty.akt_tekst_zlozony "
                " DROP CONSTRAINT IF EXISTS akt_tekst_zlozony_postac_check")
    con.commit()

    # Nazwa postaci ma mowic, kto tekst zlozyl. Dotychczasowe wiersze to nasze
    # wlasne zlozenie z brzmien w bazie.
    zmienione = con.execute(
        "UPDATE akty.akt_tekst_zlozony SET postac = %s, zlozyl = 'Danaco LEX' "
        " WHERE postac = %s", (POSTAC_SKLAD, POSTAC_STARA)).rowcount
    con.commit()
    print(f"przemianowanych wierszy pochodnych: {zmienione}")

    # DDL nie przyjmuje parametrow — nazwy postaci sa stalymi modulu.
    con.execute(
        "ALTER TABLE akty.akt_tekst_zlozony"
        " ADD CONSTRAINT akt_tekst_zlozony_postac_check"
        f" CHECK (postac IN ({wykaz(POSTAC_ELI, POSTAC_SKLAD)})) NOT VALID")
    con.commit()
    con.execute("ALTER TABLE akty.akt_tekst_zlozony "
                " VALIDATE CONSTRAINT akt_tekst_zlozony_postac_check")
    con.commit()

    klucz = con.execute(
        "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
        " WHERE conrelid = 'akty.akt_tekst_zlozony'::regclass AND contype = 'p'"
    ).fetchone()
    if klucz and "postac" not in klucz[0]:
        con.commit()  # CONCURRENTLY nie dziala wewnatrz transakcji
        con.autocommit = True
        con.execute("CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS"
                    " akt_tekst_zlozony_akt_postac"
                    " ON akty.akt_tekst_zlozony (akt_id, postac)")
        con.autocommit = False
        con.execute("ALTER TABLE akty.akt_tekst_zlozony"
                    " DROP CONSTRAINT akt_tekst_zlozony_pkey")
        con.execute("ALTER TABLE akty.akt_tekst_zlozony"
                    " ADD CONSTRAINT akt_tekst_zlozony_pkey"
                    " PRIMARY KEY USING INDEX akt_tekst_zlozony_akt_postac")
        con.commit()
        print("klucz glowny pochodnych: (akt_id, postac)")


def przenies(con: psycopg.Connection, bieg_id: int) -> dict:
    """Kopia cofniecia, przeniesienie i zdjecie — w jednej transakcji."""
    con.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
    con.execute(REJESTR)
    con.commit()

    zapisanych = con.execute(
        "INSERT INTO naprawy.cofniecie_postac_ujednolicony_20260916 "
        " (akt_id, bieg, postac, stan_na, tekst, zrodlo_plik,"
        "  odpowiada_stanowi_biezacemu, powod_oceny, sposob_wydobycia, mial_pochodna) "
        "SELECT t.akt_id, %s, t.postac, t.stan_na, t.tekst, t.zrodlo_plik,"
        "       t.odpowiada_stanowi_biezacemu, t.powod_oceny, t.sposob_wydobycia,"
        "       EXISTS (SELECT 1 FROM akty.akt_tekst_zlozony z"
        "               WHERE z.akt_id = t.akt_id) "
        "  FROM akty.akt_tekst t WHERE t.postac = %s "
        "ON CONFLICT (akt_id) DO NOTHING", (BIEG, POSTAC_STARA)).rowcount

    przeniesionych = con.execute(
        "INSERT INTO akty.akt_tekst_zlozony "
        " (akt_id, postac, zlozyl, sposob_wydobycia, stan_na, tekst, zrodlo_plik,"
        "  odpowiada_stanowi_biezacemu, powod_oceny, bieg_id) "
        "SELECT t.akt_id, %s, 'rejestr ELI', t.sposob_wydobycia, t.stan_na, t.tekst,"
        "       t.zrodlo_plik, t.odpowiada_stanowi_biezacemu, t.powod_oceny, %s "
        "  FROM akty.akt_tekst t WHERE t.postac = %s "
        "ON CONFLICT (akt_id, postac) DO NOTHING",
        (POSTAC_ELI, bieg_id, POSTAC_STARA)).rowcount

    zdjetych = con.execute(
        "DELETE FROM akty.akt_tekst t WHERE t.postac = %s "
        " AND EXISTS (SELECT 1 FROM akty.akt_tekst_zlozony z "
        "             WHERE z.akt_id = t.akt_id AND z.postac = %s)",
        (POSTAC_STARA, POSTAC_ELI)).rowcount
    con.commit()
    return {"do_rejestru": zapisanych, "przeniesionych": przeniesionych,
            "zdjetych": zdjetych}


def zamknij_brame(con: psycopg.Connection) -> None:
    """CHECK na zywej tabeli: NOT VALID, potem osobno VALIDATE."""
    con.execute("ALTER TABLE akty.akt_tekst"
                " DROP CONSTRAINT IF EXISTS akt_tekst_postac_check")
    con.execute(
        "ALTER TABLE akty.akt_tekst ADD CONSTRAINT akt_tekst_postac_check "
        f" CHECK (postac IN ({wykaz(*POSTACI_URZEDOWE)})) NOT VALID")
    con.commit()
    con.execute("ALTER TABLE akty.akt_tekst VALIDATE CONSTRAINT akt_tekst_postac_check")
    con.commit()
    print("brama zamknieta: akt_tekst przyjmuje wylacznie postaci urzedowe")


def sprawdzian(con: psycopg.Connection) -> int:
    """Sprawdzianem jest zestawienie liczb, nie brak komunikatu o bledzie."""
    usterki = []
    obce = con.execute(
        "SELECT postac, count(*) FROM akty.akt_tekst "
        " WHERE postac <> ALL(%s) GROUP BY 1", (list(POSTACI_URZEDOWE),)).fetchall()
    if obce:
        usterki.append(f"akt_tekst trzyma obce postaci: {obce}")

    w_rejestrze = con.execute(
        "SELECT count(*) FROM naprawy.cofniecie_postac_ujednolicony_20260916 "
        " WHERE bieg = %s", (BIEG,)).fetchone()[0]
    w_pochodnych = con.execute(
        "SELECT count(*) FROM akty.akt_tekst_zlozony WHERE postac = %s",
        (POSTAC_ELI,)).fetchone()[0]
    if w_rejestrze != w_pochodnych:
        usterki.append(f"rejestr {w_rejestrze} != pochodne ELI {w_pochodnych}")

    bez_tresci = con.execute(
        "SELECT count(*) FROM naprawy.cofniecie_postac_ujednolicony_20260916 r "
        " WHERE r.bieg = %s"
        "   AND NOT EXISTS (SELECT 1 FROM akty.akt_tekst_zlozony z"
        "                   WHERE z.akt_id = r.akt_id)"
        "   AND NOT EXISTS (SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = r.akt_id)",
        (BIEG,)).fetchone()[0]
    if bez_tresci:
        usterki.append(f"{bez_tresci} aktow stracilo tekst bez reszty")

    rozne_od_kopii = con.execute(
        "SELECT count(*) FROM naprawy.cofniecie_postac_ujednolicony_20260916 r "
        "  JOIN akty.akt_tekst_zlozony z ON z.akt_id = r.akt_id AND z.postac = %s "
        " WHERE r.bieg = %s AND md5(r.tekst) <> md5(z.tekst)",
        (POSTAC_ELI, BIEG)).fetchone()[0]
    if rozne_od_kopii:
        usterki.append(f"{rozne_od_kopii} wierszy rozni sie od kopii cofniecia")

    osierocone = con.execute(
        "SELECT count(*) FROM akty.akt_tekst_zlozony z WHERE z.postac = %s"
        "  AND NOT EXISTS (SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = z.akt_id)",
        (POSTAC_ELI,)).fetchone()[0]

    print(f"rejestr cofniecia              {w_rejestrze}")
    print(f"pochodne (rejestr ELI)         {w_pochodnych}")
    print(f"aktow bez wiersza w akt_tekst  {osierocone}"
          "  — tresc wylacznie w pochodnych")
    for nazwa, wartosc in pomiar(con).items():
        print(f"{nazwa}: {wartosc}")
    if usterki:
        for u in usterki:
            print(f"USTERKA: {u}")
        return 1
    print("sprawdzian: bez usterek")
    return 0


def main() -> int:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = polacz()
    if tryb == "probe":
        probe(con)
        return 0
    if tryb == "sprawdzian":
        return sprawdzian(con)
    if tryb != "zapisz":
        print(f"nieznany tryb: {tryb}")
        return 2

    przed = pomiar(con)
    bieg_id = con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka) "
        " VALUES (%s, %s, now(), %s) RETURNING id",
        (BIEG, SKRYPT, Jsonb({"przed": przed}))).fetchone()[0]
    con.commit()
    print(f"bieg {bieg_id}")

    przygotuj_tabele_pochodna(con)
    licz = przenies(con, bieg_id)
    print(licz)
    zamknij_brame(con)

    po = pomiar(con)
    kod = sprawdzian(con)
    con.execute(
        "UPDATE wspolne.dziennik_biegow SET koniec = now(), wejscie = %s, wyjscie = %s,"
        "       wynik = %s, metryka = %s WHERE id = %s",
        (licz["do_rejestru"], licz["przeniesionych"], "ok" if kod == 0 else "usterki",
         Jsonb({"przed": przed, "po": po, "licz": licz}), bieg_id))
    con.commit()
    return kod


if __name__ == "__main__":
    sys.exit(main())
