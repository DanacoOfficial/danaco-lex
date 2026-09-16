"""Wyciecie bloku tabelarycznego wsunietego pod paragraf bez naglowka zalacznika.

Bierze dwie grupy kolejki tekstowej prawa miejscowego — „jednostka dluzsza niz prog"
i „jednostka gesta od cyfr" — i puszcza je przez rozbior z regula
`_wytnij_bloki_tabelaryczne` (`baza/segmentacja/lokalne_jednostki.py`). Blok
tabelaryczny idzie do jednostki `zalacznik`, wiec nic z tekstu nie ginie.

Zapisy sa wylacznie addytywne. Zaden slad poprzednich biegow nie jest nadpisywany:
akt, ktory przeszedl, dostaje wlasne wiersze w `jednostka_redakcyjna` oraz nowy
wiersz kolejki ze stanem `rozstrzygniete`; stary wiersz kolejki zostaje nietkniety.

Cofniecie:

    DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna WHERE bieg = '<bieg>';
    DELETE FROM prawo_miejscowe_budowa.kolejka_reczna       WHERE bieg = '<bieg>';
"""

from __future__ import annotations

import argparse
import datetime
import json
import multiprocessing
import os
import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "segmentacja"))
import lokalne_jednostki as lj

DSN = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
SEKWENCJA = "prawo_miejscowe_budowa.jednostka_redakcyjna_id_seq"
POWODY = (
    "segmentacja: jednostka dłuższa niż próg — tabela wzięta za treść przepisu",
    "segmentacja: jednostka gęsta od cyfr — tabela bez nagłówka w treści przepisu",
)
POWOD_NOWY = (
    "ponowiony po wycięciu bloku tabelarycznego: akt przeszedł rozbiór"
)
# Akt ponad 40 MB tekstu zabiera przy rozbiorze kilkanascie GB pamieci na proces.
MAKS_TEKSTU = 40_000_000


def klucze_do_roboty() -> list[int]:
    with psycopg.connect(DSN) as baza:
        kursor = baza.execute(
            "SELECT DISTINCT a.id "
            "FROM prawo_miejscowe_budowa.kolejka_reczna k "
            "JOIN prawo_miejscowe_budowa.akt_miejscowy a ON a.klucz = k.klucz "
            "JOIN prawo_miejscowe_budowa.tekst_aktu t ON t.akt_id = a.id "
            "WHERE k.obszar = 'tekst' AND k.stan = 'otwarte' AND k.powod = ANY(%s) "
            "  AND t.liczba_znakow <= %s "
            "  AND NOT EXISTS (SELECT 1 FROM prawo_miejscowe_budowa.jednostka_redakcyjna j "
            "                  WHERE j.akt_id = a.id) "
            "ORDER BY a.id",
            (list(POWODY), MAKS_TEKSTU),
        )
        return [w[0] for w in kursor.fetchall()]


def przerob_partie(zadanie: tuple[list[int], str]) -> dict:
    """Rozbiera jedna partie aktow i zapisuje ja w jednej transakcji."""
    identyfikatory, bieg = zadanie
    licznik = {"wejscie": 0, "przeszlo": 0, "dalej_odrzucone": 0, "jednostek": 0,
               "blokow_tabelarycznych": 0, "znakow_w_blokach": 0, "powody": {}}
    wiersze: list[tuple] = []
    rodzice: list[int | None] = []
    kolejka: list[tuple] = []

    with psycopg.connect(DSN, autocommit=False) as baza:
        kursor = baza.execute(
            "SELECT t.akt_id, a.klucz, a.plik_zrodlowy, a.przedmiot, t.tekst "
            "FROM prawo_miejscowe_budowa.tekst_aktu t "
            "JOIN prawo_miejscowe_budowa.akt_miejscowy a ON a.id = t.akt_id "
            "WHERE t.akt_id = ANY(%s)",
            (identyfikatory,),
        )
        for akt_id, klucz, plik, przedmiot, tekst in kursor:
            licznik["wejscie"] += 1
            try:
                wynik = lj.segmentuj(tekst, przedmiot)
            except Exception as blad:  # rozbior nie ma prawa wywrocic biegu
                wynik = lj.Wynik([], f"wyjątek rozbioru: {type(blad).__name__}", {})
            if wynik.powod_odrzucenia:
                licznik["dalej_odrzucone"] += 1
                licznik["powody"][wynik.powod_odrzucenia] = (
                    licznik["powody"].get(wynik.powod_odrzucenia, 0) + 1)
                continue
            tabele = [j for j in wynik.jednostki if j.poziom == "zalacznik"
                      and str(j.oznaczenie).startswith("tabela bez nagłówka")]
            licznik["przeszlo"] += 1
            licznik["blokow_tabelarycznych"] += len(tabele)
            licznik["znakow_w_blokach"] += sum(len(j.tekst) for j in tabele)
            baza_pozycji = len(wiersze)
            for j in wynik.jednostki:
                wiersze.append((akt_id, j.poziom, j.oznaczenie, j.sciezka, j.tekst, j.kolejnosc))
                rodzice.append(None if j.rodzic is None else baza_pozycji + j.rodzic)
            kolejka.append((klucz, plik, "tekst", POWOD_NOWY,
                            json.dumps({"obszar": "segmentacja", "akt_id": akt_id,
                                        "blokow_tabelarycznych": len(tabele),
                                        "znakow_w_blokach": sum(len(j.tekst) for j in tabele),
                                        **wynik.miara}, ensure_ascii=False),
                            "rozstrzygniete", bieg))
        licznik["jednostek"] = len(wiersze)

        if wiersze:
            with baza.cursor() as kur:
                kur.execute(f"SELECT nextval('{SEKWENCJA}') FROM generate_series(1, %s)",
                            (len(wiersze),))
                ident = [w[0] for w in kur.fetchall()]
                with kur.copy(
                    "COPY prawo_miejscowe_budowa.jednostka_redakcyjna "
                    "(id, akt_id, rodzic_id, poziom, oznaczenie, sciezka, tekst, kolejnosc, bieg) "
                    "FROM STDIN"
                ) as kopia:
                    for i, (akt_id, poziom, oznaczenie, sciezka, tekst, kolejnosc) in enumerate(wiersze):
                        rodzic = rodzice[i]
                        kopia.write_row((ident[i], akt_id,
                                         None if rodzic is None else ident[rodzic],
                                         poziom, oznaczenie, sciezka, tekst, kolejnosc, bieg))
        if kolejka:
            baza.cursor().executemany(
                "INSERT INTO prawo_miejscowe_budowa.kolejka_reczna "
                "(klucz, plik_zrodlowy, obszar, powod, szczegoly, stan, bieg) "
                "VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s)", kolejka)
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
    parser.add_argument("--bieg", default=f"tabela-bez-naglowka-{dzis}")
    parser.add_argument("--procesow", type=int, default=4)
    parser.add_argument("--partia", type=int, default=200)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    identyfikatory = klucze_do_roboty()
    if args.limit:
        identyfikatory = identyfikatory[: args.limit]
    partie = [(identyfikatory[i:i + args.partia], args.bieg)
              for i in range(0, len(identyfikatory), args.partia)]
    print(f"aktow do rozbioru: {len(identyfikatory)}, partii: {len(partie)}", flush=True)

    start = time.time()
    with psycopg.connect(DSN) as baza:
        (dziennik,) = baza.execute(
            "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, wejscie, metryka) "
            "VALUES ('segmentacja-prawo-miejscowe', %s, now(), %s, %s::jsonb) RETURNING id",
            (Path(__file__).name, len(identyfikatory),
             json.dumps({"bieg": args.bieg, "powody_wejscia": list(POWODY)},
                        ensure_ascii=False))).fetchone()
        baza.commit()

    suma = {"wejscie": 0, "przeszlo": 0, "dalej_odrzucone": 0, "jednostek": 0,
            "blokow_tabelarycznych": 0, "znakow_w_blokach": 0, "powody": {}}
    with multiprocessing.Pool(args.procesow) as pula:
        for i, czesc in enumerate(pula.imap_unordered(przerob_partie, partie), start=1):
            suma = _scal(suma, czesc)
            if i % 10 == 0:
                print(f"  partii {i}/{len(partie)}  przeszlo {suma['przeszlo']}"
                      f"  ({time.time() - start:.0f}s)", flush=True)

    with psycopg.connect(DSN) as baza:
        baza.execute(
            "UPDATE wspolne.dziennik_biegow SET koniec = now(), wyjscie = %s, "
            "odrzucone = %s, wynik = 'ok', metryka = metryka || %s::jsonb WHERE id = %s",
            (suma["przeszlo"], suma["dalej_odrzucone"],
             json.dumps(suma, ensure_ascii=False), dziennik))
        baza.commit()
    print(json.dumps(suma, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
