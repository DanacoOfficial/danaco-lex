#!/usr/bin/env python3
"""Rozdz. 9.2 — linie budowane z grafu cytowań (decyzje 44 i 45) do PostgreSQL.

Osobny krok, **nie** część etapu ``pismiennictwo`` w ``wstaw_89.py``. Powód:
komentarze i 1 115 linii źródłowych ładuje ``pismiennictwo_09_wczytaj.py``
(pełna treść komentarza, 8 049 pozycji, pozycje bez przypięcia zostają
z ``jednostka_id IS NULL``). Ten krok dokłada obok **552 351 linii z cytowań**
policzonych przez ``pismiennictwo_01_linie.py`` i **niczego cudzego nie rusza**:

* usuwa i wstawia wyłącznie wiersze ``pochodzenie = 'linia_z_cytowan'``;
* linii źródłowych nie kasuje — nadaje im tylko ``pochodzenie``;
* komentarzy, publikacji i tez nie dotyka.

Wejście
  baza/dane-posrednie/linia.tsv.zst             klucz, rodzaj, pochodzenie, tytul, autor,
                                         rok, status, dziedzina, artykul_id, eli,
                                         numer, orzeczenie_wiodace, orzeczen,
                                         cytowan, cytowan_rankingowych,
                                         wiazan_mocnych, ugruntowana, plik_tekstu
  baza/dane-posrednie/linia_orzeczenie.tsv.zst  klucz, orzeczenie_nr, pozycja, sposob,
                                         przeslanka, do_rankingu, miernik

Wyjście
  pismiennictwo.linia             + 552 351 wierszy ``rodzaj = 'budowana'``
  pismiennictwo.linia_orzeczenie  + wiązania z miernikiem dopasowania
  wspolne.indeks                  numer DanacoLex dla każdej nowej linii
  baza/dane-posrednie/METRYKA-linie-baza.json

Numer DanacoLex nadajemy **od razu przy wstawieniu** — ``pismiennictwo.linia.nr``
jest ``NOT NULL`` z kluczem obcym do ``wspolne.indeks`` (rozdz. 10 już domknięty),
więc wiersz bez numeru nie wejdzie. Numer bierzemy z ``wspolne.danacolex_nr_seq``,
tej samej sekwencji, z której rezerwuje bloki ``baza/indeksy/danacolex_nr.py`` —
kolizji nie ma, a blok ``@blok: linia`` w ``10-numer-nadanie.sql`` pomija te
wiersze, bo numeruje tylko ``nr IS NULL``.

Użycie
  python3 baza/ladowanie/pismiennictwo_03_linie_budowane.py
  python3 baza/ladowanie/pismiennictwo_03_linie_budowane.py --sprawdz  # tylko odczyt
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import subprocess
import sys
import tempfile
from datetime import timezone as _strefa
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(KORZEN / "baza" / "indeksy"))

import polaczenie as pg
from wspolne_89 import ROBOCZE, dziennik, metryka

DDL = KORZEN / "baza" / "schematy" / "20_rozdz_8_9.sql"
BLOK_DDL = "linie-decyzja-44-45"
POCHODZENIE = "linia_z_cytowan"

KOLUMNY_LINIA = (
    "klucz, rodzaj, pochodzenie, tytul, autor, rok, status, dziedzina, "
    "artykul_id, eli, numer, orzeczenie_wiodace, orzeczen, cytowan, "
    "cytowan_rankingowych, wiazan_mocnych, ugruntowana, plik_tekstu"
)
KOLUMNY_PARY = "klucz, orzeczenie_nr, pozycja, sposob, przeslanka, do_rankingu, miernik"


class BrakPoprzednika(RuntimeError):
    """Tabela poprzedzającego etapu nie stoi albo jest pusta."""


def wymagaj_tabele(schemat: str, tabela: str, minimum: int = 1) -> int:
    if not pg.istnieje_tabela(schemat, tabela):
        raise BrakPoprzednika(
            f"Brak tabeli {schemat}.{tabela}. Linie budowane nie startują."
        )
    ile = pg.liczba(f"SELECT count(*) FROM {schemat}.{tabela}")
    if ile < minimum:
        raise BrakPoprzednika(
            f"Tabela {schemat}.{tabela} ma {ile} wierszy, oczekuję co najmniej "
            f"{minimum}. Linie budowane nie startują."
        )
    return ile


def rozpakuj(sciezka: Path, katalog: Path) -> Path:
    """.zst → plik zwykły (``\\copy`` czyta tylko pliki zwykłe)."""
    cel = katalog / sciezka.with_suffix("").name
    with open(cel, "wb") as wyj:
        subprocess.run(["zstd", "-dcq", str(sciezka.resolve())], stdout=wyj, check=True)
    return cel


def kopiuj(tabela: str, kolumny: str, sciezka: Path, katalog: Path) -> None:
    plik = rozpakuj(sciezka, katalog)
    pg.wykonaj(
        f"\\copy {tabela} ({kolumny}) FROM '{plik}' "
        f"WITH (FORMAT csv, DELIMITER E'\\t', QUOTE E'\\b', NULL '')"
    )


def przeglad() -> dict:
    """Stan linii w bazie — po jednym zapytaniu na przekrój."""
    return {
        "linii": pg.wiersze(
            "SELECT coalesce(nullif(pochodzenie,''),'(bez pochodzenia)') AS pochodzenie, "
            "rodzaj, count(*) AS ile FROM pismiennictwo.linia GROUP BY 1,2 ORDER BY 1,2"
        ),
        "linii_ugruntowanych": pg.liczba(
            "SELECT count(*) FROM pismiennictwo.linia WHERE ugruntowana"
        ),
        "par": pg.liczba("SELECT count(*) FROM pismiennictwo.linia_orzeczenie"),
        "par_z_miernikiem": pg.liczba(
            "SELECT count(*) FROM pismiennictwo.linia_orzeczenie WHERE miernik IS NOT NULL"
        ),
        "par_do_rankingu": pg.liczba(
            "SELECT count(*) FROM pismiennictwo.linia_orzeczenie WHERE do_rankingu"
        ),
        "komentarzy": pg.liczba("SELECT count(*) FROM pismiennictwo.komentarz"),
        "w_rejestrze_numerow": pg.liczba(
            "SELECT count(*) FROM wspolne.indeks WHERE rodzaj = 'linia'"
        ),
    }


def main() -> int:
    rozbior = argparse.ArgumentParser(description=__doc__)
    rozbior.add_argument(
        "--sprawdz", action="store_true", help="tylko przekroje, bez pisania do bazy"
    )
    opcje = rozbior.parse_args()

    if opcje.sprawdz:
        for klucz, wartosc in przeglad().items():
            print(f"{klucz}: {wartosc}")
        return 0

    start = datetime.datetime.now(_strefa.utc)
    wymagaj_tabele("orzecznictwo", "orzeczenie", 1)
    wymagaj_tabele("akty", "jednostka", 1)
    if not pg.istnieje_tabela("pismiennictwo", "linia"):
        raise BrakPoprzednika(
            "Brak pismiennictwo.linia — najpierw pismiennictwo_09_wczytaj.py "
            "(komentarze i 1 115 linii źródłowych)."
        )

    przed = przeglad()
    dziennik("pismiennictwo.log", f"[linie-baza] stan przed: {przed}")

    # kolumny decyzji 44–45; blok jest idempotentny (ADD COLUMN IF NOT EXISTS)
    pg.wykonaj(pg.bloki(DDL)[BLOK_DDL])

    with tempfile.TemporaryDirectory(dir=str(ROBOCZE)) as katalog_s:
        katalog = Path(katalog_s)
        pg.wykonaj(
            """
            CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.linia_bud_wsad (
              klucz text, rodzaj text, pochodzenie text, tytul text, autor text,
              rok text, status text, dziedzina text, artykul_id bigint, eli text,
              numer text, orzeczenie_wiodace bigint, orzeczen integer,
              cytowan integer, cytowan_rankingowych integer, wiazan_mocnych integer,
              ugruntowana boolean, plik_tekstu text);
            CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.linia_orz_bud_wsad (
              klucz text, orzeczenie_nr bigint, pozycja integer, sposob text,
              przeslanka text, do_rankingu boolean, miernik real);
            TRUNCATE pismiennictwo.linia_bud_wsad, pismiennictwo.linia_orz_bud_wsad;
            """
        )
        kopiuj(
            "pismiennictwo.linia_bud_wsad",
            KOLUMNY_LINIA,
            ROBOCZE / "linia.tsv.zst",
            katalog,
        )
        kopiuj(
            "pismiennictwo.linia_orz_bud_wsad",
            KOLUMNY_PARY,
            ROBOCZE / "linia_orzeczenie.tsv.zst",
            katalog,
        )

    wsad_linii = pg.liczba(
        "SELECT count(*) FROM pismiennictwo.linia_bud_wsad "
        f"WHERE pochodzenie = '{POCHODZENIE}'"
    )
    wsad_par = pg.liczba(
        "SELECT count(*) FROM pismiennictwo.linia_orz_bud_wsad w "
        "JOIN pismiennictwo.linia_bud_wsad l ON l.klucz = w.klucz "
        f"WHERE l.pochodzenie = '{POCHODZENIE}'"
    )
    pg.wykonaj("ANALYZE pismiennictwo.linia_bud_wsad, pismiennictwo.linia_orz_bud_wsad")
    dziennik(
        "pismiennictwo.log",
        f"[linie-baza] wsad: {wsad_linii} linii budowanych, {wsad_par} wiązań",
    )

    # tylko linie z cytowań — źródłowe zostają nietknięte (materiał dodatkowy);
    # numer DanacoLex wraca do rejestru razem z wierszem (FK linia.nr → indeks.nr)
    pg.wykonaj(
        f"""
        WITH usuniete AS (
          DELETE FROM pismiennictwo.linia
           WHERE pochodzenie = '{POCHODZENIE}' RETURNING nr
        )
        DELETE FROM wspolne.indeks i USING usuniete u WHERE i.nr = u.nr;
        """
    )
    pg.wykonaj(
        f"""
        WITH nowe AS (
        INSERT INTO pismiennictwo.linia
          (nr, klucz, rodzaj, pochodzenie, tytul, autor, rok, status, dziedzina,
           jednostka_id, orzeczenie_wiodace, orzeczen, cytowan,
           cytowan_rankingowych, wiazan_mocnych, ugruntowana, plik_tekstu)
        -- pole puste w TSV wchodzi jako NULL (COPY … NULL ''), a kolumny
        -- opisowe są NOT NULL DEFAULT '' — stąd coalesce przy każdej
        SELECT nextval('wspolne.danacolex_nr_seq'),
               w.klucz, w.rodzaj, coalesce(w.pochodzenie, ''),
               coalesce(w.tytul, ''), coalesce(w.autor, ''), coalesce(w.rok, ''),
               coalesce(w.status, ''), coalesce(w.dziedzina, ''), j.id, o.nr,
               coalesce(w.orzeczen, 0), coalesce(w.cytowan, 0),
               coalesce(w.cytowan_rankingowych, 0), coalesce(w.wiazan_mocnych, 0),
               coalesce(w.ugruntowana, false), coalesce(w.plik_tekstu, '')
          FROM pismiennictwo.linia_bud_wsad w
          LEFT JOIN akty.akt a ON a.eli = w.eli
          LEFT JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = w.numer
          LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = w.orzeczenie_wiodace
         WHERE w.pochodzenie = '{POCHODZENIE}'
         ON CONFLICT (klucz) DO NOTHING
        RETURNING id, nr
        )
        INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
        SELECT nr, 'linia', 'pismiennictwo', 'linia', id, '/linie/' || nr FROM nowe;
        """
    )
    pg.wykonaj(
        f"""
        INSERT INTO pismiennictwo.linia_orzeczenie
          (linia_id, orzeczenie_nr, pozycja, sposob, przeslanka, do_rankingu, miernik)
        SELECT l.id, w.orzeczenie_nr, w.pozycja, coalesce(w.sposob, ''),
               coalesce(w.przeslanka, ''), coalesce(w.do_rankingu, false), w.miernik
          FROM pismiennictwo.linia_orz_bud_wsad w
          JOIN pismiennictwo.linia l ON l.klucz = w.klucz
           AND l.pochodzenie = '{POCHODZENIE}'
          JOIN orzecznictwo.orzeczenie o ON o.nr = w.orzeczenie_nr
         ON CONFLICT (linia_id, orzeczenie_nr) DO NOTHING;
        """
    )
    # linia źródłowa dostaje swoje pochodzenie, nic poza tym
    pg.wykonaj(
        "UPDATE pismiennictwo.linia SET pochodzenie = 'linia_zrodlowa' "
        "WHERE rodzaj = 'zrodlowa' AND pochodzenie = '';"
    )
    pg.wykonaj(
        """
        DROP TABLE IF EXISTS pismiennictwo.linia_bud_wsad;
        DROP TABLE IF EXISTS pismiennictwo.linia_orz_bud_wsad;
        ANALYZE pismiennictwo.linia;
        ANALYZE pismiennictwo.linia_orzeczenie;
        """
    )

    po = przeglad()
    wstawionych = pg.liczba(
        "SELECT count(*) FROM pismiennictwo.linia "
        f"WHERE pochodzenie = '{POCHODZENIE}'"
    )
    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9.2",
        "podstawa": "decyzja 44 (cytowanie = wiązanie) i decyzja 45 (miernik dopasowania)",
        "wsad_linii_budowanych": wsad_linii,
        "wsad_wiazan": wsad_par,
        "linii_budowanych_w_bazie": wstawionych,
        "linii_odrzuconych_przy_wstawieniu": wsad_linii - wstawionych,
        "par_odrzuconych_brak_orzeczenia": wsad_par - (po["par"] - przed["par"]),
        "stan_przed": przed,
        "stan_po": po,
        "rozklad_miernika_w_bazie": pg.wiersze(
            "SELECT width_bucket(miernik, 0, 1, 20) * 5 AS setne, count(*) AS ile "
            "FROM pismiennictwo.linia_orzeczenie WHERE miernik IS NOT NULL "
            "GROUP BY 1 ORDER BY 1"
        ),
        "najwieksze_linie": pg.wiersze(
            "SELECT klucz, orzeczenie_wiodace, cytowan, wiazan_mocnych, ugruntowana "
            "FROM pismiennictwo.linia WHERE pochodzenie = 'linia_z_cytowan' "
            "ORDER BY cytowan DESC LIMIT 10"
        ),
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-linie-baza.json", dane)
    dziennik(
        "pismiennictwo.log",
        f"[linie-baza] gotowe: {wstawionych} linii budowanych, "
        f"par w tabeli {po['par']}, ugruntowanych {po['linii_ugruntowanych']}, "
        f"komentarze nietknięte ({po['komentarzy']}), "
        f"czas {dane['sekund']:.0f} s",
    )
    print(
        f"linie budowane: {wstawionych}, wiązania: {po['par']}, "
        f"ugruntowane: {po['linii_ugruntowanych']}"
    )
    return 0


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt):
        sys.exit(main())
    sys.exit(130)
