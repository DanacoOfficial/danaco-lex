#!/usr/bin/env python3
"""TERYT dla obszarow wlasciwosci miejscowej sadow.

`wspolne.wlasciwosc_miejscowa` ma 10 074 obszary wyczytane z rozporzadzen
o ustaleniu siedzib i obszarow wlasciwosci — gminy, miejscowosci i dzielnice —
ale kolumna `teryt` stoi pusta we wszystkich wierszach. Kod terytorialny lezy
obok, w `prawo_miejscowe_budowa.jednostka_terytorialna` (TERC, 2 875 pozycji)
i w kartotece miejscowosci SIMC na dysku. Nikt tego nie zwiazal, wiec pytanie
„ktory sad jest wlasciwy dla tej gminy" nie ma odpowiedzi po kodzie, tylko po
napisie — a napisy sie powtarzaja.

Dopasowanie po nazwie znormalizowanej, dwustopniowo:

1. **Nazwa jednoznaczna w kraju** — jeden kandydat, wpisujemy wprost.
2. **Nazwa niejednoznaczna** — rozstrzygamy wojewodztwem sadu, czyli
   wojewodztwem tych obszarow tego samego sadu, ktore juz maja kod z kroku 1.
   Sad okregowy nie rozciaga sie na kilka wojewodztw, wiec to rozstrzyga
   wiekszosc powtorzen nazw (Nowa Wies, Lipniki, Dabrowa).

Czego nie robimy: nie zgadujemy przy dalej niejednoznacznych i nie wpisujemy
kodu gminy pod miejscowosc. Jawna luka jest lepsza od kodu wpisanego na
chybil trafil.

Zapis addytywny, rejestr cofniecia `naprawy.teryt_wlasciwosci_20260917`.

    python3 baza/naprawy/51_teryt_wlasciwosci_miejscowej.py --na-sucho
    python3 baza/naprawy/51_teryt_wlasciwosci_miejscowej.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import csv
import os
import unicodedata

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
SIMC = "/danaco/projekty/danaco-lex/zrodla/90-poza-baza/teryt/SIMC_Urzedowy_2026-09-16.csv"
BIEG = "teryt-wlasciwosci-2026-09-17"


def norm(s: str) -> str:
    """Nazwa do porownania. „ł" nie rozklada sie w NFKD, wiec zdejmujemy ja wprost."""
    s = (s or "").lower().replace("ł", "l")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(z for z in s if not unicodedata.combining(z))
    return " ".join(s.replace("-", " ").split())


def kandydaci(db) -> dict[str, dict[str, list[tuple[str, str]]]]:
    """Kartoteka osobno dla gmin i osobno dla miejscowosci.

    Rozdzial jest konieczny: gmina i miejscowosc nosza zwykle te sama nazwe,
    wiec kartoteka wspolna czyni **kazda** gmine niejednoznaczna. Rodzaj obszaru
    znamy z rozporzadzenia, wiec pytamy tylko wlasciwa kartoteke.
    """
    gminy: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    for nazwa, teryt, woj in db.execute(
            "SELECT nazwa, teryt, woj FROM prawo_miejscowe_budowa.jednostka_terytorialna "
            "WHERE poziom = 'gmina'"):
        gminy[norm(nazwa)].append((teryt, woj))
    miejscowosci: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    with open(SIMC, encoding="utf-8-sig") as f:
        for w in csv.DictReader(f, delimiter=";"):
            miejscowosci[norm(w["NAZWA"])].append((w["SYM"], w["WOJ"]))
    return {"gmina": gminy, "miejscowosc": miejscowosci, "dzielnica": miejscowosci}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    with psycopg.connect(DSN, autocommit=False) as db:
        mapa = kandydaci(db)
        wiersze = db.execute(
            "SELECT id, sad_id, rodzaj_obszaru, nazwa_obszaru FROM wspolne.wlasciwosc_miejscowa "
            "WHERE teryt IS NULL").fetchall()

        wynik: dict[int, str] = {}
        niepewne: list[tuple[int, int, list[tuple[str, str]]]] = []
        for ident, sad, rodzaj, nazwa in wiersze:
            k = mapa.get(rodzaj, {}).get(norm(nazwa), [])
            if len(k) == 1:
                wynik[ident] = k[0][0]
            elif k:
                niepewne.append((ident, sad, k))

        # Wojewodztwo sadu z obszarow juz rozstrzygnietych — klucz do powtorzen nazw.
        woj_sadu: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
        pewne_woj = {t: woj for kartoteka in mapa.values()
                     for lista in kartoteka.values() for t, woj in lista}
        for ident, sad, _rodzaj, _nazwa in wiersze:
            if ident in wynik:
                woj_sadu[sad][pewne_woj[wynik[ident]]] += 1

        # Sady apelacyjne i czesc okregowych obejmuja obszary z kilku wojewodztw,
        # wiec „wojewodztwo sadu" rozstrzyga tylko tam, gdzie sad naprawde stoi
        # w jednym: wymagamy, zeby 90 % jego rozstrzygnietych obszarow lezalo
        # w tym samym wojewodztwie.
        rozstrzygniete = 0
        for ident, sad, k in niepewne:
            licznik = woj_sadu[sad]
            if not licznik:
                continue
            woj, ile = licznik.most_common(1)[0]
            if ile / sum(licznik.values()) < 0.9:
                continue
            pasuje = [t for t, wj in k if wj == woj]
            if len(pasuje) == 1:
                wynik[ident] = pasuje[0]
                rozstrzygniete += 1

        print(f"obszarow bez kodu: {len(wiersze)}")
        print(f"  nazwa jednoznaczna:            {len(wynik) - rozstrzygniete}")
        print(f"  rozstrzygniete wojewodztwem:   {rozstrzygniete}")
        print(f"  dalej niejednoznaczne:         {len(niepewne) - rozstrzygniete}")
        print(f"  nazwy nieznane w TERYT:        {len(wiersze) - len(wynik) - (len(niepewne) - rozstrzygniete)}")
        if not w.wykonaj or not wynik:
            return

        db.execute("""CREATE TABLE IF NOT EXISTS naprawy.teryt_wlasciwosci_20260917
                      (id bigint PRIMARY KEY, teryt_po text, bieg text)""")
        with db.cursor() as kur:
            kur.executemany("INSERT INTO naprawy.teryt_wlasciwosci_20260917 VALUES (%s,%s,%s) "
                            "ON CONFLICT (id) DO NOTHING",
                            [(i, t, BIEG) for i, t in wynik.items()])
            kur.executemany("UPDATE wspolne.wlasciwosc_miejscowa SET teryt = %s "
                            "WHERE id = %s AND teryt IS NULL",
                            [(t, i) for i, t in wynik.items()])
        db.commit()
        print(f"wpisano: {len(wynik)}")


if __name__ == "__main__":
    main()
