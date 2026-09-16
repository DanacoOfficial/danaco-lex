"""Sprostowanie powodu w kolejce tam, gdzie żadnej luki w numeracji nie ma.

Grupa `ciag-pelny` (bieg `ksztalt-luki-numeracji-2026-09-16`) ma numerację paragrafów
biegnącą ciągiem 1..k bez dziur, a mimo to leży w kolejce z powodem „luka w numeracji".
Powód jest nieprawdziwy i wprowadza w błąd następną sesję.

Pomiar na próbce 600 z 3 072 pozycji mówi, czym te akty są naprawdę:

| ustalenie | udział |
|---|---:|
| akt zmieniający — znacznik to cudza numeracja przytoczona w treści | 76,5 % |
| powód nieustalony przy pełnym ciągu numeracji | 18,0 % |
| akt przechodzi po dzisiejszych poprawkach — do ponowienia | 3,5 % |
| inny powód odrzucenia | 2,0 % |

Skrypt nie tnie i nie naprawia — porządkuje powody. Akt, który przechodzi rozbiór,
odsyła do ponowienia; reszcie nadaje powód zgodny z tym, co widać w treści.

Zapis addytywny: stary powód zostaje w `szczegoly.powod_przed`, bieg w
`szczegoly.bieg_sprostowania`. Cofnięcie:

    UPDATE prawo_miejscowe_budowa.kolejka_reczna
       SET powod = szczegoly->>'powod_przed', stan = 'otwarte',
           szczegoly = szczegoly - 'powod_przed' - 'bieg_sprostowania'
     WHERE szczegoly->>'bieg_sprostowania' = '<bieg>';
"""

from __future__ import annotations

import argparse
import os

import psycopg

import lokalne_jednostki as LJ

POWOD_ZMIENIAJACY = (
    "segmentacja: znacznik cudzej numeracji w akcie zmieniającym — "
    "numeracja własna aktu jest pełna"
)
POWOD_NIEUSTALONY = (
    "segmentacja: znacznik paragrafu w treści przy pełnym ciągu numeracji — "
    "powód nieustalony"
)


def rozstrzygnij(tekst: str) -> tuple[str, str]:
    """Zwraca (stan, powód) dla jednej pozycji kolejki."""
    wynik = LJ.segmentuj(tekst)
    if wynik.powod_odrzucenia is None:
        return "rozstrzygniete", "ponowiony po poprawce przeskoku numeracji: "
    if "luka w numeracji" not in wynik.powod_odrzucenia:
        return "otwarte", f"segmentacja: {wynik.powod_odrzucenia}"
    korpus_w, _ = LJ.podziel_na_korpus_i_zalaczniki(LJ._znormalizuj(tekst))
    korpus = "\n".join(LJ._obetnij_podpis(korpus_w))
    if LJ.WZ_JEDNOSTKA_ZMIENIAJACA.search(korpus):
        return "otwarte", POWOD_ZMIENIAJACY
    return "otwarte", POWOD_NIEUSTALONY


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bieg", default="sprostowanie-ciag-pelny-2026-09-16")
    parser.add_argument("--partia", type=int, default=1000)
    args = parser.parse_args()
    dsn = os.environ["DANACO_LEX_DSN"]
    czytanie, zapis = psycopg.connect(dsn), psycopg.connect(dsn)
    wiersze = czytanie.execute(
        "select k.id, t.tekst, k.powod from prawo_miejscowe_budowa.kolejka_reczna k "
        "join prawo_miejscowe_budowa.tekst_aktu t "
        "  on t.akt_id = (k.szczegoly->>'akt_id')::bigint "
        "where k.obszar = 'tekst' and k.stan = 'otwarte' "
        "  and k.szczegoly->>'ksztalt_luki' = 'ciag-pelny'").fetchall()
    rozklad: dict[str, int] = {}
    paczka = []
    for identyfikator, tekst, powod_przed in wiersze:
        stan, powod = rozstrzygnij(tekst)
        if stan == "rozstrzygniete":
            powod = powod + powod_przed
        rozklad[powod[:60]] = rozklad.get(powod[:60], 0) + 1
        paczka.append((stan, powod,
                       psycopg.types.json.Jsonb({"powod_przed": powod_przed,
                                                 "bieg_sprostowania": args.bieg}),
                       identyfikator))
    for poczatek in range(0, len(paczka), args.partia):
        with zapis.transaction():
            zapis.cursor().executemany(
                "update prawo_miejscowe_budowa.kolejka_reczna "
                "set stan = %s, powod = %s, szczegoly = szczegoly || %s where id = %s",
                paczka[poczatek:poczatek + args.partia])
    print({"sprostowane": len(paczka), "rozklad": rozklad})
    with zapis.transaction():
        zapis.execute(
            "insert into wspolne.dziennik_biegow "
            "(etap, skrypt, start, koniec, wejscie, wyjscie, metryka, wynik) "
            "values (%s, %s, now(), now(), %s, %s, %s, 'ok')",
            ("sprostowanie-powodow-prawo-miejscowe",
             "baza/segmentacja/powod_ciag_pelny.py", len(paczka), len(paczka),
             psycopg.types.json.Jsonb({
                 "bieg": args.bieg, "rozklad": rozklad,
                 "cofniecie":
                     "UPDATE prawo_miejscowe_budowa.kolejka_reczna SET powod = "
                     "szczegoly->>'powod_przed', stan = 'otwarte', szczegoly = "
                     "szczegoly - 'powod_przed' - 'bieg_sprostowania' WHERE "
                     f"szczegoly->>'bieg_sprostowania' = '{args.bieg}'"})))


if __name__ == "__main__":
    main()
