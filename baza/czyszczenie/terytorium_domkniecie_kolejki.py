#!/usr/bin/env python3
"""Domkniecie kolejki recznej prawa miejscowego w obszarze `terytorium`.

Reguly dopasowania opisuje `terytorium_nazwy_odmiana`. Bieg rozstrzyga trzy rzeczy:

1. **Przypiecie do jednostki** tam, gdzie nazwa organu po oczyszczeniu i uzgodnieniu
   odmiany wskazuje dokladnie jedna gmine albo jeden powiat w wojewodztwie publikatora.
2. **Rodzaj organu spoza samorzadu** (RIO, sad administracyjny, RDOS, inspekcja
   weterynaryjna, zwiazek miedzygminny) - pozycja zamknieta wlasciwym rozstrzygnieciem,
   bo taki organ nie ma wlasnej jednostki w podziale terytorialnym.
3. **Zawezenie powodu** tam, gdzie rozstrzygniecia nie ma: akt dwoch organow
   (porozumienie, aneks), naglowek niebedacy nazwa organu, brak nazwy organu.
   Pozycja zostaje otwarta.

Zapisy sa addytywne. Kazdy dotkniety wiersz kolejki dostaje w `szczegoly` klucz
`bieg_v2` ze znacznikiem biegu, a `akt_miejscowy.bez_terytorium_powod` wartosc
zaczynajaca sie od `v2-`. Cofniecie biegu w calosci:

    UPDATE prawo_miejscowe_budowa.akt_miejscowy
       SET jednostka_teryt = NULL, poziom_obowiazywania = NULL, bez_terytorium_powod = NULL
     WHERE bez_terytorium_powod LIKE 'v2-%';
    UPDATE prawo_miejscowe_budowa.kolejka_reczna
       SET stan = 'otwarte', powod = szczegoly->>'powod_przed', szczegoly = szczegoly - 'bieg_v2'
     WHERE szczegoly ? 'bieg_v2';

Partie ida w osobnych transakcjach. Tabele nie sa przepisywane, indeksow bieg nie zaklada.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

import psycopg

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "baza", "segmentacja"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lokalne_terytorium as lt
import terytorium_nazwy_odmiana as tno

POLACZENIE = os.environ.get("DANACO_LEX_DSN", "dbname=lex")
S = "prawo_miejscowe_budowa"

POWODY_DO_DOPASOWANIA = ("gmina: %", "powiat: %")
ZAWEZENIA = {
    "kilka-organow": "akt dwóch organów (porozumienie, aneks) — jedno terytorium nie istnieje",
    "naglowek-nie-jest-organem": "nagłówek nie jest nazwą organu — wada wydobycia nagłówka",
    "brak-organu": "brak nazwy organu w nagłówku — wada wydobycia nagłówka",
    "nazwa-poza-rejestrem": "nazwa jednostki rozpoznana, nie ma jej w rejestrze TERC wedle "
                            "stanu bieżącego — kandydat na nazwę historyczną",
    "brak-wzorca-organu": "napis nie pasuje do żadnego wzorca nazwy organu samorządowego",
    "nazwa-niejednoznaczna": "nazwa jednostki wskazuje kilka gmin w województwie — "
                             "rozstrzyga dopiero powiat albo siedziba organu",
}


def _pobierz(baza, powtorz: str | None) -> list[tuple]:
    with baza.cursor() as kur:
        kur.execute(
            f"""SELECT k.id, k.klucz, k.powod, k.szczegoly->>'organ', a.wojewodztwo
                  FROM {S}.kolejka_reczna k
                  JOIN {S}.akt_miejscowy a ON a.klucz = k.klucz
                 WHERE k.obszar = 'terytorium' AND k.stan = 'otwarte'
                   AND (NOT (k.szczegoly ? 'bieg_v2') OR k.powod = %s)""", (powtorz or "",))
        return kur.fetchall()


def rozstrzygnij(drzewo, odmiana, powod: str, organ: str | None, woj: str | None):
    """Zwraca (rodzaj_rozstrzygniecia, szczegol). rodzaj: 'przypiete' | 'organ' | 'zawezenie'."""
    if not organ:
        return "zawezenie", "brak-organu"
    rodzaj = tno.rodzaj_organu(organ)
    if rodzaj == "naglowek-nie-jest-organem":
        return "zawezenie", "naglowek-nie-jest-organem"
    if rodzaj:
        return "organ", rodzaj
    if tno.kilka_organow(organ):
        return "zawezenie", "kilka-organow"
    if not woj:
        return "zawezenie", "brak-organu"
    przypiecie = tno.przypnij(drzewo, odmiana, organ, woj)
    if isinstance(przypiecie, str):
        return "zawezenie", przypiecie
    return "przypiete", przypiecie


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bieg", default="terytorium-odmiana-2026-09-16")
    p.add_argument("--partia", type=int, default=2000)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--powtorz-powod", help="powtorzenie biegu na pozycjach o tym powodzie")
    p.add_argument("--audyt", help="plik JSONL z parami nazwa-w-akcie -> jednostka TERC")
    a = p.parse_args()

    drzewo = lt.DrzewoTerytorialne(lt.domyslny_terc())
    odmiana = tno.Odmiana(drzewo)

    with psycopg.connect(POLACZENIE) as baza:
        baza.execute("SET lock_timeout = '10s'")
        wiersze = _pobierz(baza, a.powtorz_powod)
        print(f"kolejka otwarta, obszar terytorium: {len(wiersze)}", flush=True)

        przypiete, organy, zawezenia = [], [], []
        pary = collections.Counter()
        for kid, klucz, powod, organ, woj in wiersze:
            rodzaj, szczegol = rozstrzygnij(drzewo, odmiana, powod, organ, woj)
            if rodzaj == "przypiete":
                przypiete.append((kid, klucz, szczegol.teryt, szczegol.poziom))
                pary[(tno.oczysc(organ)[:70], szczegol.poziom, szczegol.nazwa)] += 1
            elif rodzaj == "organ":
                organy.append((kid, klucz, szczegol))
            else:
                zawezenia.append((kid, klucz, szczegol, powod))

        licz_organ = collections.Counter(r for _, _, r in organy)
        licz_zaw = collections.Counter(r for _, _, r, _ in zawezenia)
        podsumowanie = {
            "bieg": a.bieg,
            "rejestr_teryt": os.path.basename(lt.domyslny_terc()),
            "w_kolejce": len(wiersze),
            "przypiete_do_jednostki": len(przypiete),
            "rozstrzygniete_rodzajem_organu": dict(licz_organ.most_common()),
            "zawezone_powody": dict(licz_zaw.most_common()),
        }
        print(json.dumps(podsumowanie, ensure_ascii=False, indent=2), flush=True)

        if a.audyt:
            with open(a.audyt, "w", encoding="utf-8") as f:
                f.writelines(json.dumps({"ile": ile, "w_akcie": napis, "poziom": poziom,
                                        "terc": nazwa}, ensure_ascii=False) + "\n" for (napis, poziom, nazwa), ile in pary.most_common())
            print(f"audyt par: {len(pary)} róznych -> {a.audyt}", flush=True)
        if a.na_sucho:
            return 0

        _zapisz(baza, a, przypiete, organy, zawezenia)
    return 0


def _partie(dane, ile):
    for i in range(0, len(dane), ile):
        yield dane[i:i + ile]


def _zapisz(baza, a, przypiete, organy, zawezenia) -> None:
    znacznik = json.dumps({"bieg_v2": a.bieg})
    zrobione = 0
    for partia in _partie(przypiete, a.partia):
        with baza.cursor() as kur:
            kur.executemany(
                f"UPDATE {S}.akt_miejscowy SET jednostka_teryt = %s, poziom_obowiazywania = %s, "
                "bez_terytorium_powod = 'v2-odmiana' WHERE klucz = %s AND jednostka_teryt IS NULL",
                [(t, p, k) for _, k, t, p in partia])
            kur.executemany(
                f"UPDATE {S}.kolejka_reczna SET stan = 'rozstrzygniete', "
                "szczegoly = jsonb_build_object('powod_przed', powod) || szczegoly "
                "|| %s::jsonb || jsonb_build_object('teryt', %s::text) WHERE id = %s",
                [(znacznik, t, kid) for kid, _, t, _ in partia])
        baza.commit()
        zrobione += len(partia)
        print(f"przypiete {zrobione}/{len(przypiete)}", flush=True)

    zrobione = 0
    for partia in _partie(organy, a.partia):
        with baza.cursor() as kur:
            kur.executemany(
                f"UPDATE {S}.akt_miejscowy SET bez_terytorium_powod = %s "
                "WHERE klucz = %s AND jednostka_teryt IS NULL AND bez_terytorium_powod IS NULL",
                [("v2-" + r, k) for _, k, r in partia])
            kur.executemany(
                f"UPDATE {S}.kolejka_reczna SET stan = 'rozstrzygniete', "
                "powod = 'organ spoza samorządu terytorialnego: ' || %s::text, "
                "szczegoly = jsonb_build_object('powod_przed', powod) || szczegoly || %s::jsonb "
                "WHERE id = %s",
                [(r, znacznik, kid) for kid, _, r in partia])
        baza.commit()
        zrobione += len(partia)
        print(f"rodzaj organu {zrobione}/{len(organy)}", flush=True)

    zrobione = 0
    for partia in _partie(zawezenia, a.partia):
        with baza.cursor() as kur:
            kur.executemany(
                f"UPDATE {S}.kolejka_reczna SET powod = %s, "
                "szczegoly = jsonb_build_object('powod_przed', powod) || szczegoly || %s::jsonb "
                "WHERE id = %s",
                [(ZAWEZENIA[r], znacznik, kid) for kid, _, r, _ in partia])
        baza.commit()
        zrobione += len(partia)
        print(f"zawezone {zrobione}/{len(zawezenia)}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
