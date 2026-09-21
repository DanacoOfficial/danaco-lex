#!/usr/bin/env python3
"""Filtry przegladania w ukladzie, jakiego uzywaja serwisy prawnicze.

Operator wskazal wzorzec (SIP LEX): nie drzewo katalogow, tylko **kategorie
dokumentow** plus **filtry z licznikami** — obowiazywanie, rodzaj, wydawnictwo,
organ, dziedzina, daty. Ta tablica trzyma wyliczone liczniki, zeby przegladanie
odpowiadalo bez liczenia po 2 mln wierszy.

    python3 baza/indeksy/filtry_przegladania.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "filtry-przegladania-2026-09-17"

TABELA = """
CREATE TABLE IF NOT EXISTS wspolne.filtr (
    kategoria text   NOT NULL,
    wymiar    text   NOT NULL,
    kod       text   NOT NULL,
    nazwa     text   NOT NULL,
    ile       bigint NOT NULL,
    kolejnosc integer NOT NULL DEFAULT 0,
    bieg      text   NOT NULL,
    PRIMARY KEY (kategoria, wymiar, kod))
"""

# Stan obowiazywania — nazwy wydawcy sprowadzone do czterech pol, jak w serwisach.
OBOWIAZYWANIE = """
SELECT CASE
         WHEN status = 'obowiązujący' AND wejscie_w_zycie > current_date THEN 'oczekujacy'
         WHEN status = 'obowiązujący' THEN 'obowiazujacy'
         WHEN status IN ('uchylony','uznany za uchylony','wygaśnięcie aktu',
                         'nieobowiązujący - uchylona podstawa prawna') THEN 'utracil-moc'
         WHEN status IN ('akt indywidualny','akt jednorazowy','akt objęty tekstem jednolitym',
                         'akt posiada tekst jednolity') THEN 'nieoceniany'
         ELSE 'nieoceniany' END AS kod,
       count(*) FROM akty.akt GROUP BY 1
"""
NAZWY_OBOWIAZYWANIA = {"obowiazujacy": "Akt obowiązujący",
                       "oczekujacy": "Akt oczekujący",
                       "utracil-moc": "Akt utracił moc",
                       "nieoceniany": "Akt nieoceniany"}

ORGAN = r"""
SELECT coalesce(substring(tytul from '(?i)^(?:[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+((?:Ministra|Prezesa Rady Ministrów|Rady Ministrów|Prezydenta Rzeczypospolitej Polskiej|Sejmu|Senatu|Prezesa|Ministrów)[^z]{0,60}?)\s+z dnia'),
                'organ nierozpoznany w tytule') AS kod, count(*)
  FROM akty.akt GROUP BY 1 ORDER BY 2 DESC LIMIT 60
"""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()
    pol = psycopg.connect(DSN, autocommit=False)
    pol.execute(TABELA)
    pol.execute("GRANT SELECT ON wspolne.filtr TO lex_odczyt")
    pol.execute("DELETE FROM wspolne.filtr")

    def wstaw(kategoria, wymiar, wiersze, nazwy=None):
        for i, (kod, ile) in enumerate(wiersze, start=1):
            if kod is None:
                continue
            nazwa = (nazwy or {}).get(kod, str(kod))
            # Liczniki musza sie odswiezac: DO NOTHING zostawialo stan sprzed
            # zmiany danych i katalog klamal (np. worek „powszechny" pokazywal
            # 161 758 jeszcze dlugo po tym, jak zostalo w nim 18 159).
            pol.execute("INSERT INTO wspolne.filtr (kategoria, wymiar, kod, nazwa, ile, kolejnosc, bieg) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s) "
                        "ON CONFLICT (kategoria, wymiar, kod) DO UPDATE SET "
                        "nazwa = EXCLUDED.nazwa, ile = EXCLUDED.ile, "
                        "kolejnosc = EXCLUDED.kolejnosc, bieg = EXCLUDED.bieg",
                        (kategoria, wymiar, str(kod), nazwa, ile, i, BIEG))

    licznik = {}
    # Kategorie dokumentow
    kategorie = [
        ("akty-prawne", "Akty prawne",
         ("SELECT (SELECT count(*) FROM akty.akt)+(SELECT count(*) FROM prawo_miejscowe_budowa.akt_miejscowy)"
         "+(SELECT count(*) FROM prawo_ue_budowa.akt_ue)+(SELECT count(*) FROM dzienniki_resortowe_budowa.akt_resortowy)"
         "+(SELECT count(*) FROM samorzady_budowa.akt)")),
        ("orzeczenia", "Orzeczenia i pisma urzędowe", "SELECT count(*) FROM orzecznictwo.orzeczenie"),
        ("tezy", "Tezy z piśmiennictwa", "SELECT count(*) FROM pismiennictwo.teza"),
        ("linie", "Linie orzecznicze", "SELECT count(*) FROM pismiennictwo.linia"),
        ("komentarze", "Komentarze i publikacje", "SELECT count(*) FROM pismiennictwo.komentarz"),
        ("interpretacje", "Interpretacje podatkowe", "SELECT count(*) FROM interpretacje_budowa.interpretacja"),
        ("wzory", "Wzory pism", "SELECT count(*) FROM wzory_budowa.wzor"),
    ]
    for kod, nazwa, zapytanie in kategorie:
        ile = pol.execute(zapytanie).fetchone()[0]
        pol.execute("INSERT INTO wspolne.filtr (kategoria, wymiar, kod, nazwa, ile, bieg) "
                    "VALUES ('kategorie','kategoria',%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (kod, nazwa, ile, BIEG))
        licznik[kod] = ile

    # Podkategorie aktow prawnych — uklad, ktory wskazal Operator
    wstaw("akty-prawne", "podkategoria", [
        ("Dz.U. i M.P.", pol.execute("SELECT count(*) FROM akty.akt").fetchone()[0]),
        ("Akty prawa miejscowego", pol.execute("SELECT count(*) FROM prawo_miejscowe_budowa.akt_miejscowy").fetchone()[0]),
        ("Dzienniki UE", pol.execute("SELECT count(*) FROM prawo_ue_budowa.akt_ue").fetchone()[0]),
        ("Dzienniki resortowe", pol.execute("SELECT count(*) FROM dzienniki_resortowe_budowa.akt_resortowy").fetchone()[0]),
        ("Akty korporacyjne", pol.execute("SELECT count(*) FROM samorzady_budowa.akt").fetchone()[0]),
    ])

    # Filtry orzeczen — organ orzekajacy w ukladzie, ktory wskazal Operator:
    # najpierw wielkie organy nazwane wprost, potem szczeble sadow powszechnych.
    ORGANY = {
        "WSA": "Wojewódzkie sądy administracyjne", "NSA": "Naczelny Sąd Administracyjny",
        "SN": "Sąd Najwyższy", "SO": "Sądy okręgowe", "SR": "Sądy rejonowe",
        "SA": "Sądy apelacyjne", "KIO": "Krajowa Izba Odwoławcza",
        "TSUE": "Trybunał Sprawiedliwości", "TK": "Trybunał Konstytucyjny",
        "ETPCz": "Europejski Trybunał Praw Człowieka",
        "powszechny": "Sądy powszechne — szczebel nierozpoznany", "inny": "Inne organy",
    }
    wstaw("orzeczenia", "organ", pol.execute(
        "SELECT organ, count(*) FROM orzecznictwo.orzeczenie GROUP BY 1 ORDER BY 2 DESC").fetchall(),
        ORGANY)
    wstaw("orzeczenia", "sad", pol.execute(
        "SELECT s.nazwa, count(*) FROM orzecznictwo.orzeczenie o JOIN wspolne.sad s ON s.id=o.sad_id "
        "GROUP BY 1 ORDER BY 2 DESC LIMIT 80").fetchall())
    wstaw("orzeczenia", "dekada", pol.execute(
        "SELECT (extract(year FROM data_orzeczenia)::int/10*10)::text || '–' "
        "       || (extract(year FROM data_orzeczenia)::int/10*10+9)::text, count(*) "
        "  FROM orzecznictwo.orzeczenie WHERE data_orzeczenia IS NOT NULL "
        " GROUP BY 1 ORDER BY 1 DESC").fetchall())
    wstaw("orzeczenia", "rodzaj", pol.execute(
        "SELECT rodzaj, count(*) FROM orzecznictwo.orzeczenie WHERE rodzaj IS NOT NULL "
        "GROUP BY 1 ORDER BY 2 DESC LIMIT 20").fetchall())

    # Tresc i tezy — dwa pytania, ktore uzytkownik zadaje najczesciej przy orzeczeniu
    wstaw("orzeczenia", "tresc", [
        ("Dokumenty z treścią", pol.execute(
            "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE znakow_tresci > 0").fetchone()[0]),
        ("Dokumenty bez treści", pol.execute(
            "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE znakow_tresci = 0").fetchone()[0]),
    ])
    wstaw("orzeczenia", "tezy", [
        ("Dokumenty z tezami", pol.execute(
            "SELECT count(DISTINCT orzeczenie_nr) FROM pismiennictwo.teza "
            " WHERE orzeczenie_nr IS NOT NULL").fetchone()[0]),
    ])
    wstaw("orzeczenia", "dziedzina", pol.execute(
        "SELECT galaz, count(*) FROM orzecznictwo.orzeczenie WHERE galaz IS NOT NULL "
        "GROUP BY 1 ORDER BY 2 DESC LIMIT 30").fetchall())

    # Filtry wzorow pism — podstawa prawna wzoru, wprost z jego tytulu
    wstaw("wzory", "podstawa", pol.execute(
        "SELECT coalesce(podstawa,'bez podstawy w tytule'), count(*) FROM wzory_budowa.wzor "
        "GROUP BY 1 ORDER BY 2 DESC LIMIT 40").fetchall())
    wstaw("wzory", "zbior", pol.execute(
        "SELECT zbior, count(*) FROM wzory_budowa.wzor GROUP BY 1 ORDER BY 2 DESC").fetchall())

    # Filtry dla aktow prawnych
    wstaw("akty-prawne", "obowiazywanie", pol.execute(OBOWIAZYWANIE).fetchall(), NAZWY_OBOWIAZYWANIA)
    wstaw("akty-prawne", "rodzaj", pol.execute(
        "SELECT typ, count(*) FROM akty.akt WHERE typ IS NOT NULL GROUP BY 1 ORDER BY 2 DESC").fetchall())
    wstaw("akty-prawne", "wydawnictwo", [
        ("Dziennik Ustaw", pol.execute("SELECT count(*) FROM akty.akt WHERE publikator='DU'").fetchone()[0]),
        ("Monitor Polski", pol.execute("SELECT count(*) FROM akty.akt WHERE publikator='MP'").fetchone()[0]),
        ("Dzienniki urzędowe województw", pol.execute("SELECT count(*) FROM prawo_miejscowe_budowa.akt_miejscowy").fetchone()[0]),
        ("Dziennik Urzędowy Unii Europejskiej", pol.execute("SELECT count(*) FROM prawo_ue_budowa.akt_ue").fetchone()[0]),
        ("Dzienniki urzędowe ministrów i urzędów", pol.execute("SELECT count(*) FROM dzienniki_resortowe_budowa.akt_resortowy").fetchone()[0]),
        ("Samorządy zawodowe", pol.execute("SELECT count(*) FROM samorzady_budowa.akt").fetchone()[0]),
    ])
    wstaw("akty-prawne", "organ", pol.execute(ORGAN).fetchall())
    wstaw("akty-prawne", "dziedzina", pol.execute(
        "SELECT nazwa, aktow FROM wspolne.polka WHERE poziom='dziedzina' ORDER BY aktow DESC").fetchall())
    wstaw("akty-prawne", "dekada", pol.execute(
        "SELECT (rok/10*10)::text || '–' || (rok/10*10+9)::text, count(*) FROM akty.akt "
        "GROUP BY rok/10 ORDER BY rok/10 DESC").fetchall())

    if a.wykonaj:
        pol.commit()
    else:
        pol.rollback()
    licznik["wymiarow"] = pol.execute(
        "SELECT count(DISTINCT wymiar) FROM wspolne.filtr").fetchone()[0]
    licznik["pozycji"] = pol.execute("SELECT count(*) FROM wspolne.filtr").fetchone()[0]
    print(json.dumps(licznik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
