"""Bieg masowy: rozbiór prawa miejscowego na jednostki redakcyjne.

Czyta `prawo_miejscowe_budowa.tekst_aktu`, przepuszcza treść przez
`lokalne_jednostki.segmentuj` i dokłada wiersze do
`prawo_miejscowe_budowa.jednostka_redakcyjna`. Akt, którego rozbiór nie
rozstrzyga jednoznacznie, nie zostawia tam ani jednego wiersza — idzie do
`prawo_miejscowe_budowa.kolejka_reczna` z powodem.

Zapisy są addytywne. Nic nie jest nadpisywane, nic nie jest kasowane.
Każdy wiersz niesie oznaczenie biegu, więc cofnięcie całości to:

    DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna WHERE bieg = '<bieg>';
    DELETE FROM prawo_miejscowe_budowa.kolejka_reczna       WHERE bieg = '<bieg>';

Kolejka ręczna ma więz `kolejka_obszar_chk` z zamkniętą listą obszarów, a
`segmentacja` na niej nie stoi. Więzu nie ruszamy (to zmiana schematu, nie zapis),
więc odkładamy pod obszarem `tekst`, a rozróżnienie niesie `powod` z przedrostkiem
`segmentacja:` oraz `szczegoly->>'obszar'`.

Identyfikatory rezerwujemy z sekwencji hurtem (`nextval` po `generate_series`),
żeby drzewo rodzic–dziecko dało się wsadzić jednym COPY zamiast wiersz po wierszu.
Rezerwacja jest bezpieczna przy ośmiu procesach i przy cudzych biegach obok.
"""

from __future__ import annotations

import argparse
import datetime
import json
import multiprocessing
import os
import sys
import time

import psycopg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lokalne_jednostki as lj

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
SEKWENCJA = "prawo_miejscowe_budowa.jednostka_redakcyjna_id_seq"
OKNO_POBRANIA = 250  # ile pełnych tekstów trzymamy naraz w pamięci procesu


def _zakresy(od: int, do: int, krok: int) -> list[tuple[int, int]]:
    return [(i, min(i + krok, do)) for i in range(od, do, krok)]


def przerob_partie(zadanie: tuple[int, int, str]) -> dict:
    """Rozbiera jedną partię aktów i zapisuje ją w jednej transakcji."""
    od, do, bieg = zadanie
    licznik = {
        "aktow_wejscie": 0,
        "aktow_pocietych": 0,
        "aktow_do_kolejki": 0,
        "jednostek": 0,
        "paragraf": 0,
        "ustep": 0,
        "punkt": 0,
        "litera": 0,
        "zalacznik": 0,
        "powody": {},
    }
    wiersze: list[tuple] = []          # bez identyfikatorów, te przyjdą z sekwencji
    kolejka: list[tuple] = []
    # drzewo trzymamy jako (pozycja_rodzica_w_wierszach | None)
    rodzice: list[int | None] = []

    with psycopg.connect(POLACZENIE, autocommit=False) as baza:
        with baza.cursor(name="teksty") as kursor:
            kursor.itersize = OKNO_POBRANIA
            kursor.execute(
                "SELECT t.akt_id, a.klucz, a.plik_zrodlowy, t.tekst "
                "FROM prawo_miejscowe_budowa.tekst_aktu t "
                "JOIN prawo_miejscowe_budowa.akt_miejscowy a ON a.id = t.akt_id "
                "WHERE t.akt_id >= %s AND t.akt_id < %s "
                # Akt ponad 40 MB tekstu zabiera przy rozbiorze kilkanascie GB
                # pamieci na proces — przy osmiu procesach naraz to wiecej, niz
                # ma serwer. Takie akty (137 sztuk, najwiekszy 288 MB) sa uchwalami
                # budzetowymi z zalacznikami tabelarycznymi; ida osobnym biegiem
                # o malej rownoleglosci, nie w potoku.
                "  AND length(t.tekst) <= 40000000 "
                # Bieg jest wznawialny: akt raz pociety albo raz odlozony do kolejki
                # nie wraca do rozbioru, nawet gdy zakres zostanie powtorzony.
                "  AND NOT EXISTS (SELECT 1 FROM prawo_miejscowe_budowa.jednostka_redakcyjna j "
                "                  WHERE j.akt_id = t.akt_id) "
                "  AND NOT EXISTS (SELECT 1 FROM prawo_miejscowe_budowa.kolejka_reczna k "
                "                  WHERE k.klucz = a.klucz AND k.powod LIKE 'segmentacja:%%') "
                "ORDER BY t.akt_id",
                (od, do),
            )
            for akt_id, klucz, plik, tekst in kursor:
                licznik["aktow_wejscie"] += 1
                try:
                    wynik = lj.segmentuj(tekst)
                except Exception as blad:  # rozbiór nie ma prawa wywrócić biegu
                    wynik = lj.Wynik([], f"wyjątek rozbioru: {type(blad).__name__}", {})
                if wynik.powod_odrzucenia:
                    licznik["aktow_do_kolejki"] += 1
                    powod = f"segmentacja: {wynik.powod_odrzucenia}"
                    licznik["powody"][wynik.powod_odrzucenia] = (
                        licznik["powody"].get(wynik.powod_odrzucenia, 0) + 1
                    )
                    kolejka.append(
                        (
                            klucz,
                            plik,
                            "tekst",
                            powod,
                            json.dumps(
                                {"obszar": "segmentacja", "akt_id": akt_id, **wynik.miara},
                                ensure_ascii=False,
                            ),
                            bieg,
                        )
                    )
                    continue
                licznik["aktow_pocietych"] += 1
                baza_pozycji = len(wiersze)
                for j in wynik.jednostki:
                    licznik[j.poziom] += 1
                    wiersze.append((akt_id, j.poziom, j.oznaczenie, j.sciezka, j.tekst, j.kolejnosc))
                    rodzice.append(None if j.rodzic is None else baza_pozycji + j.rodzic)
        licznik["jednostek"] = len(wiersze)

        if wiersze:
            with baza.cursor() as kursor:
                kursor.execute(
                    f"SELECT nextval('{SEKWENCJA}') FROM generate_series(1, %s)", (len(wiersze),)
                )
                identyfikatory = [w[0] for w in kursor.fetchall()]
                with kursor.copy(
                    "COPY prawo_miejscowe_budowa.jednostka_redakcyjna "
                    "(id, akt_id, rodzic_id, poziom, oznaczenie, sciezka, tekst, kolejnosc, bieg) "
                    "FROM STDIN"
                ) as kopia:
                    for i, (akt_id, poziom, oznaczenie, sciezka, tekst, kolejnosc) in enumerate(wiersze):
                        rodzic = rodzice[i]
                        kopia.write_row(
                            (
                                identyfikatory[i],
                                akt_id,
                                None if rodzic is None else identyfikatory[rodzic],
                                poziom,
                                oznaczenie,
                                sciezka,
                                tekst,
                                kolejnosc,
                                bieg,
                            )
                        )
        if kolejka:
            with baza.cursor() as kursor:
                kursor.executemany(
                    "INSERT INTO prawo_miejscowe_budowa.kolejka_reczna "
                    "(klucz, plik_zrodlowy, obszar, powod, szczegoly, bieg) "
                    "VALUES (%s, %s, %s, %s, %s::jsonb, %s)",
                    kolejka,
                )
        baza.commit()
    return licznik


def _scal(suma: dict, czesc: dict) -> dict:
    for klucz, wartosc in czesc.items():
        if klucz == "powody":
            for p, n in wartosc.items():
                suma["powody"][p] = suma["powody"].get(p, 0) + n
        else:
            suma[klucz] = suma.get(klucz, 0) + wartosc
    return suma


def main() -> int:
    dzis = datetime.date.today().isoformat()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bieg", default=f"segmentacja-prawo-miejscowe-{dzis}")
    parser.add_argument("--procesow", type=int, default=8)
    parser.add_argument("--partia", type=int, default=3000)
    parser.add_argument("--od", type=int, default=None)
    parser.add_argument("--do", type=int, default=None)
    parser.add_argument("--bez-dziennika", action="store_true")
    args = parser.parse_args()

    with psycopg.connect(POLACZENIE) as baza:
        with baza.cursor() as kursor:
            kursor.execute("SELECT min(akt_id), max(akt_id) FROM prawo_miejscowe_budowa.tekst_aktu")
            najmniejszy, najwiekszy = kursor.fetchone()
    od = args.od if args.od is not None else najmniejszy
    do = args.do if args.do is not None else najwiekszy + 1

    # Partie idą po zakresach identyfikatorów; każda jest osobną transakcją.
    zadania = [(a, b, args.bieg) for a, b in _zakresy(od, do, args.partia)]
    start = time.time()

    dziennik_id = None
    if not args.bez_dziennika:
        with psycopg.connect(POLACZENIE) as baza:
            with baza.cursor() as kursor:
                kursor.execute(
                    "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka) "
                    "VALUES (%s, %s, now(), %s::jsonb) RETURNING id",
                    (
                        "segmentacja-prawo-miejscowe",
                        "baza/segmentacja/bieg_lokalne_jednostki.py",
                        json.dumps(
                            {
                                "bieg": args.bieg,
                                "procesow": args.procesow,
                                "partia": args.partia,
                                "cofniecie": (
                                    "DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna "
                                    f"WHERE bieg = '{args.bieg}'; DELETE FROM "
                                    f"prawo_miejscowe_budowa.kolejka_reczna WHERE bieg = '{args.bieg}'"
                                ),
                            },
                            ensure_ascii=False,
                        ),
                    ),
                )
                dziennik_id = kursor.fetchone()[0]
            baza.commit()

    suma = {"powody": {}}
    zrobione = 0
    with multiprocessing.Pool(args.procesow) as pula:
        for czesc in pula.imap_unordered(przerob_partie, zadania):
            _scal(suma, czesc)
            zrobione += 1
            print(
                f"[{zrobione}/{len(zadania)}] akty {suma.get('aktow_wejscie', 0)} "
                f"pocięte {suma.get('aktow_pocietych', 0)} kolejka {suma.get('aktow_do_kolejki', 0)} "
                f"jednostki {suma.get('jednostek', 0)}",
                flush=True,
            )
    sekund = round(time.time() - start, 1)
    suma["sekund"] = sekund
    suma["bieg"] = args.bieg
    print(json.dumps(suma, ensure_ascii=False, indent=2))

    if dziennik_id is not None:
        with psycopg.connect(POLACZENIE) as baza:
            with baza.cursor() as kursor:
                kursor.execute(
                    "UPDATE wspolne.dziennik_biegow SET koniec = now(), wejscie = %s, wyjscie = %s, "
                    "odrzucone = %s, wynik = 'ok', metryka = metryka || %s::jsonb WHERE id = %s",
                    (
                        suma.get("aktow_wejscie", 0),
                        suma.get("jednostek", 0),
                        suma.get("aktow_do_kolejki", 0),
                        json.dumps(suma, ensure_ascii=False),
                        dziennik_id,
                    ),
                )
            baza.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
