#!/usr/bin/env python3
"""Bieg: strony aktu dwustronnego wczytane jako wiele jednostek na akt.

Najwieksza grupa otwarta w kolejce `terytorium` to porozumienia i aneksy miedzy
jednostkami samorzadu (37 256 pozycji). Model danych dopuszczal jedna jednostke na akt
(`akt_miejscowy.jednostka_teryt`), wiec druga strona nie miala gdzie stanac i cala
pozycja zostawala otwarta. Ten bieg zaklada tabele wiazaca `akt_jednostka` i wczytuje
do niej wszystkie strony odczytane z komparycji aktu.

Reguly odczytu stron opisuje `terytorium_strony_aktu`. Rozstrzyga rejestr TERC, nie
slownik wlasny.

Pozycja jest zamykana tylko wtedy, gdy rozstrzygniete sa WSZYSTKIE strony: kazdy blok
komparycji wskazuje jednostke rejestru albo organ bez wlasnego terytorium (wojewoda,
zwiazek miedzygminny, nadlesnictwo, policja). Pozycja z jedna strona rozstrzygnieta
i druga nierozstrzygnieta zostaje otwarta z zawezonym powodem - przypisanie polowiczne
wyglada na kompletne i jest gorsze niz zadne.

Zapisy addytywne. Slady poprzednich biegow (`bieg_v2`, `powod_przed`, `bieg_v3`,
`powod_przed_v3`, `droga_v3`) nie sa ruszane; ten bieg dokłada `bieg_v4`,
`powod_przed_v4`, `droga_v4`. Cofniecie w calosci:

    DELETE FROM prawo_miejscowe_budowa.akt_jednostka WHERE bieg = '<bieg>';
    UPDATE prawo_miejscowe_budowa.kolejka_reczna
       SET stan = 'otwarte', powod = szczegoly->>'powod_przed_v4',
           szczegoly = szczegoly - 'bieg_v4' - 'powod_przed_v4' - 'droga_v4'
     WHERE szczegoly->>'bieg_v4' = '<bieg>';

Partie ida w osobnych transakcjach. Tabela `akt_jednostka` jest nowa, wiec zadna tabela
nie jest przepisywana; indeksy zakladane sa razem z tabela, na pustym zbiorze.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import sys

import psycopg

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "baza", "segmentacja"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lokalne_terytorium as lt  # noqa: E402
import terytorium_nazwy_odmiana as tno  # noqa: E402
import terytorium_strony_aktu as tsa  # noqa: E402

S = "prawo_miejscowe_budowa"
POLACZENIE = os.environ["DANACO_LEX_DSN"]
BIEG = "terytorium-akt-dwustronny-2026-09-16"
GRUPA = "akt dwóch organów (porozumienie, aneks)%"
# Akt ponad tym progiem czytany jest tylko poczatkiem - komparycja stoi na pierwszej
# stronie, a w prawie miejscowym leza akty o tekscie ponad 40 MB.
OKNO_TEKSTU = 12000

DDL = f"""
CREATE TABLE IF NOT EXISTS {S}.akt_jednostka (
    akt_id  bigint NOT NULL REFERENCES {S}.akt_miejscowy(id),
    teryt   text   NOT NULL REFERENCES {S}.jednostka_terytorialna(teryt),
    poziom  text   NOT NULL,
    rola    text   NOT NULL DEFAULT 'strona',
    zrodlo  text   NOT NULL,
    bieg    text   NOT NULL,
    PRIMARY KEY (akt_id, teryt),
    CONSTRAINT akt_jednostka_poziom_chk
        CHECK (poziom IN ('wojewodztwo', 'powiat', 'gmina'))
);
CREATE INDEX IF NOT EXISTS akt_jednostka_teryt_idx ON {S}.akt_jednostka (teryt);
CREATE INDEX IF NOT EXISTS akt_jednostka_bieg_idx ON {S}.akt_jednostka (bieg);
"""

POBIERZ = f"""
SELECT k.id, k.powod, a.id, a.wojewodztwo, left(t.tekst, {OKNO_TEKSTU})
  FROM {S}.kolejka_reczna k
  JOIN {S}.akt_miejscowy a ON a.klucz = k.klucz
  LEFT JOIN {S}.tekst_aktu t ON t.akt_id = a.id
 WHERE k.obszar = 'terytorium' AND k.stan = 'otwarte'
   AND k.powod LIKE %s AND NOT (k.szczegoly ? 'bieg_v4')
 ORDER BY k.id
 LIMIT %s
"""

WSTAW = f"""
INSERT INTO {S}.akt_jednostka (akt_id, teryt, poziom, rola, zrodlo, bieg)
VALUES (%s, %s, %s, 'strona', 'komparycja', %s)
ON CONFLICT (akt_id, teryt) DO NOTHING
"""

ZAMKNIJ = f"""
UPDATE {S}.kolejka_reczna
   SET stan = 'rozstrzygniete', powod = %s, szczegoly = coalesce(szczegoly, '{{}}'::jsonb) || %s::jsonb
 WHERE id = %s
"""

ZAWEZ = f"""
UPDATE {S}.kolejka_reczna
   SET powod = %s, szczegoly = coalesce(szczegoly, '{{}}'::jsonb) || %s::jsonb
 WHERE id = %s
"""

POWOD_ZAWEZONY = {
    "czesciowe": "akt dwóch organów: część stron przypięta do rejestru, "
                 "co najmniej jedna strona nierozstrzygnięta",
    "jedna-strona": "akt dwóch organów: rozpoznana tylko jedna strona, "
                    "druga nie wskazuje jednostki ani organu",
    "strona-zbiorcza": "plik niesie całą stronę dziennika z kilkoma pozycjami — wada rozcięcia stron",
    "brak-komparycji": "akt dwóch organów: brak komparycji wymieniającej strony "
                       "— wada wydobycia tekstu, nie dopasowania nazwy",
}


def _slad(powod: str, droga: str, dodatki: dict | None = None) -> str:
    slad = {"bieg_v4": BIEG, "powod_przed_v4": powod, "droga_v4": droga}
    slad.update(dodatki or {})
    return json.dumps(slad, ensure_ascii=False)


class Bieg:
    """Rozstrzyganie pozycji kolejki partiami, kazda partia w osobnej transakcji."""

    def __init__(self, polaczenie, rejestr, drzewo, na_sucho: bool):
        self.pol = polaczenie
        self.rejestr = rejestr
        self.drzewo = drzewo
        self.na_sucho = na_sucho
        self.licz: collections.Counter = collections.Counter()
        self.jednostek = 0

    def partia(self, wiersze: list[tuple]) -> None:
        with self.pol.cursor() as kur:
            for kid, powod, akt_id, woj, tekst in wiersze:
                self._pozycja(kur, kid, powod, akt_id, woj, tekst or "")
        if self.na_sucho:
            self.pol.rollback()
        else:
            self.pol.commit()

    def _pozycja(self, kur, kid, powod, akt_id, woj, tekst) -> None:
        przypiete, nierozstrzygniete, poza = tsa.rozstrzygnij(self.rejestr, self.drzewo, tekst, woj)
        stron = len(przypiete) + len(poza)
        if not nierozstrzygniete and stron >= 2 and przypiete:
            for teryt, poziom, _nazwa in przypiete:
                kur.execute(WSTAW, (akt_id, teryt, poziom, BIEG))
                self.jednostek += 1
            nowy = (f"akt dwóch organów rozstrzygnięty: {len(przypiete)} "
                    f"jednostek w rejestrze" + (f", strony poza podziałem: {', '.join(poza)}" if poza else ""))
            kur.execute(ZAMKNIJ, (nowy, _slad(powod, "strony-komparycji",
                                              {"jednostki_v4": [t for t, _, _ in przypiete],
                                               "poza_podzialem_v4": poza}), kid))
            self.licz["zamkniete"] += 1
            self.licz[f"zamkniete-stron-{min(stron, 4)}"] += 1
            return
        if not tsa.komparycja(tekst):
            klucz = ("strona-zbiorcza" if tsa.WZ_STRONA_ZBIORCZA.search(tekst[:3000])
                     else "brak-komparycji")
        elif nierozstrzygniete:
            klucz = "czesciowe"
        else:
            klucz = "jedna-strona"
        dodatki = {"strony_v4": [f"{p}:{n}" for _, p, n in przypiete]} if przypiete else None
        kur.execute(ZAWEZ, (POWOD_ZAWEZONY[klucz], _slad(powod, klucz, dodatki), kid))
        self.licz[f"otwarte-{klucz}"] += 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--partia", type=int, default=1000)
    p.add_argument("--limit", type=int, help="najwyzej tyle pozycji - do proby")
    p.add_argument("--na-sucho", action="store_true")
    a = p.parse_args()

    drzewo = lt.DrzewoTerytorialne(lt.domyslny_terc())
    rejestr = tsa.Rejestr(drzewo, tno.Odmiana(drzewo))
    start = datetime.datetime.now(datetime.timezone.utc)

    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        # Tabela jest nowa i pusta, wiec jej zalozenie niczego nie przepisuje ani nie
        # blokuje; przy biegu na sucho powstaje tak samo, bo bez niej nie ma co sprawdzac.
        baza.execute(DDL)
        baza.commit()
        bieg = Bieg(baza, rejestr, drzewo, a.na_sucho)
        wejscie = 0
        while True:
            ile = a.partia if not a.limit else min(a.partia, a.limit - wejscie)
            if ile <= 0:
                break
            with baza.cursor() as kur:
                kur.execute(POBIERZ, (GRUPA, ile))
                wiersze = kur.fetchall()
            if not wiersze:
                break
            bieg.partia(wiersze)
            wejscie += len(wiersze)
            print(f"{wejscie}: {dict(bieg.licz)}", flush=True)
            if a.na_sucho:
                break

        metryka = {"bieg": BIEG, "partia": a.partia, "jednostek": bieg.jednostek,
                   "licznik": dict(bieg.licz), "okno_tekstu": OKNO_TEKSTU,
                   "cofniecie": (f"DELETE FROM {S}.akt_jednostka WHERE bieg = '{BIEG}'; "
                                 f"UPDATE {S}.kolejka_reczna SET stan = 'otwarte', "
                                 f"powod = szczegoly->>'powod_przed_v4', szczegoly = szczegoly "
                                 f"- 'bieg_v4' - 'powod_przed_v4' - 'droga_v4' - 'jednostki_v4' "
                                 f"- 'poza_podzialem_v4' - 'strony_v4' "
                                 f"WHERE szczegoly->>'bieg_v4' = '{BIEG}'")}
        if not a.na_sucho:
            baza.execute(
                "INSERT INTO wspolne.dziennik_biegow"
                " (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)"
                " VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
                ("terytorium-akt-dwustronny", "baza/czyszczenie/terytorium_akt_dwustronny.py",
                 start, wejscie, bieg.licz["zamkniete"], wejscie - bieg.licz["zamkniete"],
                 json.dumps(metryka, ensure_ascii=False)))
            baza.commit()
    print(json.dumps(metryka, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
