"""Zawężenie powodu „luka w numeracji" w kolejce ręcznej prawa miejscowego.

Powód `znacznik paragrafu został w treści jednostki — luka w numeracji` zbiera
53 tysiące pozycji o różnym kształcie wady, a część z nich wadą wcale nie jest.
Skrypt nie naprawia niczego — opisuje kształt luki, żeby następny bieg brał się
za jednorodną grupę, nie za worek.

Kształt liczony jest z ciągu numerów paragrafów w korpusie (po odsianiu żywej
paginy, podpisu i przytoczeń aktu zmieniającego — tak samo, jak robi to
segmentator):

* `ciag-pelny`         — numery biegną 1..k bez dziur; znacznik odrzucono gdzie indziej;
* `jeden-brakujacy`    — ciąg rośnie, brakuje jednego numeru;
* `brakujacy-zakres`   — ciąg rośnie, brakuje kilku numerów pod rząd;
* `wiele-dziur`        — ciąg rośnie, dziur jest więcej niż jedna;
* `jedno-cofniecie`    — numer raz spada (przytoczenie albo sąsiedni łam);
* `wiele-cofniec`      — numer spada wielokrotnie — dwa łamy czytane w poprzek;
* `start-nie-od-1`     — pierwszy numer nie jest jedynką; akt prawdopodobnie urwany;
* `brak-znacznikow`    — w korpusie nie ma ani jednego znacznika.

Do tego `numer_nieobecny`: czy brakujących numerów nie ma w korpusie w ogóle.
Gdy numer jest obecny, luka jest pozorna — znacznik stoi w tekście, tylko został
odrzucony przez sprawdzian kolejności. Gdy numeru nie ma, luka może być zgodna
z prawem: akt uchylający kilka paragrafów numeruje z przeskokiem.

Zapis jest addytywny: do `szczegoly` dochodzą klucze `ksztalt_luki`,
`numery_paragrafow`, `numer_nieobecny` i `bieg_ksztalt`. Cofnięcie biegu:

    UPDATE prawo_miejscowe_budowa.kolejka_reczna
       SET szczegoly = szczegoly - 'ksztalt_luki' - 'numery_paragrafow'
                                 - 'numer_nieobecny' - 'bieg_ksztalt'
     WHERE szczegoly->>'bieg_ksztalt' = '<bieg>';
"""

from __future__ import annotations

import argparse
import itertools
import os
import re

import psycopg

import lokalne_jednostki as LJ

# Znacznik paragrafu w korpusie. Kropka po numerze wymagana — tak samo jak w
# segmentatorze; `re.MULTILINE`, bo znacznik stoi na początku wiersza albo za kropką.
WZ_ZNACZNIK = re.compile(
    r"(?:^|(?<=[.;:!?\)]))\s*(?<![„\"])§\s*(\d{1,3})\s*[a-z]?\.(?=\s)", re.MULTILINE)

POWOD = "segmentacja: znacznik paragrafu został w treści jednostki — luka w numeracji"


def numery_paragrafow(tekst: str) -> tuple[list[int], str]:
    """Ciąg numerów paragrafów w korpusie i sam korpus."""
    t = LJ._znormalizuj(tekst)
    korpus_w, _ = LJ.podziel_na_korpus_i_zalaczniki(t)
    korpus = "\n".join(LJ._obetnij_podpis(korpus_w))
    poza_cytatem = LJ._bez_cytatow(korpus)
    numery = []
    for trafienie in WZ_ZNACZNIK.finditer(poza_cytatem):
        if LJ.WZ_ZWROT_ZMIANY.match(poza_cytatem[trafienie.end():]):
            continue
        if LJ.WZ_ZWROT_ZMIANY_PRZED.search(poza_cytatem[: trafienie.start()]):
            continue
        numery.append(int(trafienie.group(1)))
    return numery, korpus


def ksztalt(numery: list[int]) -> str:
    if not numery:
        return "brak-znacznikow"
    if numery[0] != 1:
        return "start-nie-od-1"
    spadki = sum(1 for a, b in itertools.pairwise(numery) if b <= a)
    if spadki == 1:
        return "jedno-cofniecie"
    if spadki > 1:
        return "wiele-cofniec"
    dziury = [b - a - 1 for a, b in itertools.pairwise(numery) if b - a > 1]
    if not dziury:
        return "ciag-pelny"
    if len(dziury) > 1:
        return "wiele-dziur"
    return "jeden-brakujacy" if dziury[0] == 1 else "brakujacy-zakres"


def numer_nieobecny(numery: list[int], korpus: str) -> bool | None:
    """Czy żadnego z brakujących numerów nie ma w korpusie przy znaku paragrafu.

    Nic nie zwraca, gdy dziury w ciągu nie ma — pytanie wtedy nie powstaje.
    """
    brakujace = [n for a, b in itertools.pairwise(numery) for n in range(a + 1, b)]
    if not brakujace:
        return None
    return all(not re.search(rf"§\s*{n}\b", korpus) for n in brakujace)


def przebiegnij(dsn: str, bieg: str, partia: int, limit: int | None) -> dict:
    polaczenie = psycopg.connect(dsn)
    czytanie = psycopg.connect(dsn)
    identyfikatory = [
        r[0] for r in czytanie.execute(
            "select id from prawo_miejscowe_budowa.kolejka_reczna "
            "where obszar = 'tekst' and stan = 'otwarte' and powod = %s "
            "and not (szczegoly ? 'ksztalt_luki') order by id", (POWOD,)).fetchall()
    ]
    if limit:
        identyfikatory = identyfikatory[:limit]
    rozklad: dict[str, int] = {}
    opisane = 0
    for poczatek in range(0, len(identyfikatory), partia):
        kawalek = identyfikatory[poczatek:poczatek + partia]
        wiersze = czytanie.execute(
            "select k.id, t.tekst from prawo_miejscowe_budowa.kolejka_reczna k "
            "join prawo_miejscowe_budowa.tekst_aktu t "
            "  on t.akt_id = (k.szczegoly->>'akt_id')::bigint "
            "where k.id = any(%s)", (kawalek,)).fetchall()
        zapis = []
        for identyfikator, tekst in wiersze:
            numery, korpus = numery_paragrafow(tekst)
            k = ksztalt(numery)
            rozklad[k] = rozklad.get(k, 0) + 1
            zapis.append((
                psycopg.types.json.Jsonb({
                    "ksztalt_luki": k,
                    "numery_paragrafow": numery[:60],
                    "numer_nieobecny": numer_nieobecny(numery, korpus),
                    "bieg_ksztalt": bieg,
                }),
                identyfikator,
            ))
        with polaczenie.transaction():
            polaczenie.cursor().executemany(
                "update prawo_miejscowe_budowa.kolejka_reczna "
                "set szczegoly = szczegoly || %s where id = %s", zapis)
        opisane += len(zapis)
        print(f"  opisane {opisane}/{len(identyfikatory)}", flush=True)
    return {"opisane": opisane, "rozklad": rozklad}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bieg", default="ksztalt-luki-numeracji-2026-09-16")
    parser.add_argument("--partia", type=int, default=2000)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    dsn = os.environ["DANACO_LEX_DSN"]
    miara = przebiegnij(dsn, args.bieg, args.partia, args.limit)
    print(miara)
    dziennik = psycopg.connect(dsn)
    with dziennik.transaction():
        dziennik.execute(
            "insert into wspolne.dziennik_biegow "
            "(etap, skrypt, start, koniec, wejscie, wyjscie, metryka, wynik) "
            "values (%s, %s, now(), now(), %s, %s, %s, 'ok')",
            ("zawezenie-kolejki-prawo-miejscowe",
             "baza/segmentacja/ksztalt_luki_numeracji.py",
             miara["opisane"], miara["opisane"],
             psycopg.types.json.Jsonb({
                 "bieg": args.bieg,
                 "rozklad": miara["rozklad"],
                 "cofniecie":
                     "UPDATE prawo_miejscowe_budowa.kolejka_reczna SET szczegoly = "
                     "szczegoly - 'ksztalt_luki' - 'numery_paragrafow' - "
                     "'numer_nieobecny' - 'bieg_ksztalt' WHERE "
                     f"szczegoly->>'bieg_ksztalt' = '{args.bieg}'",
             })))


if __name__ == "__main__":
    main()
