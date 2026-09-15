"""Wstawienie wyników rozdz. 8–9 do bazy. Jeden silnik, trzy etapy.

Wszystko, co liczone, jest już policzone na plikach w ``baza/dane-posrednie/``. Ten
skrypt tylko przenosi to do bazy i wiąże kluczami obcymi:

* jednostkę adresujemy **kluczem naturalnym** ``(akt.eli, jednostka.numer_kanon)``,
  nie ``artykuly.id`` — ładowacz rozdz. 5 nadaje własne ``id`` i my go nie znamy;
* orzeczenie adresujemy numerem DanacoLex, który rozdz. 6 przenosi bez zmian.

Ładowacz **odmawia startu**, gdy tabel poprzedzających etapów nie ma albo są puste
(plan 3.4). Pozycja nierozstrzygnięta idzie do ``wspolne.kolejka_reczna`` z jawnym
powodem, nie do NULL po cichu.

    python3 baza/ladowanie/wstaw_89.py przepis-glowny
    python3 baza/ladowanie/wstaw_89.py graf
    python3 baza/ladowanie/wstaw_89.py pismiennictwo
    python3 baza/ladowanie/wstaw_89.py wszystko
"""

from __future__ import annotations

import argparse
import datetime
import os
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


class BrakPoprzednika(RuntimeError):
    """Etap poprzedzający nie postawił albo nie zasilił swojej tabeli."""


def wymagaj_tabele(schemat: str, tabela: str, minimum: int = 1) -> int:
    if not pg.istnieje_tabela(schemat, tabela):
        raise BrakPoprzednika(
            f"Brak tabeli {schemat}.{tabela} — etap poprzedzający jej nie postawił. "
            f"Ładowacz rozdz. 8–9 nie startuje."
        )
    ile = pg.liczba(f"SELECT count(*) FROM {schemat}.{tabela}")
    if ile < minimum:
        raise BrakPoprzednika(
            f"Tabela {schemat}.{tabela} ma {ile} wierszy, oczekuję co najmniej "
            f"{minimum}. Ładowacz rozdz. 8–9 nie startuje."
        )
    return ile


class KolizjaEtapu(RuntimeError):
    """Tabele etapu należą już do innego ładowacza — ten by je nadpisał."""


def odmow_gdy_wlasciciel_zaladowal() -> None:
    """Etap ``pismiennictwo`` zaczyna od TRUNCATE — nie wolno mu wejść na cudze.

    Komentarze i 1 115 linii źródłowych ładuje ``pismiennictwo_09_wczytaj.py``
    (pełna treść, 8 049 pozycji, pozycje bez przypięcia zachowane), a 552 351
    linii budowanych — ``pismiennictwo_03_linie_budowane.py``. Ten etap tamtego
    nie odtwarza, więc gdy tabele są już zasilone, odmawia zamiast kasować.
    Obejście świadome: ``WSTAW_89_NADPISZ_PISMIENNICTWO=1``.
    """
    if os.environ.get("WSTAW_89_NADPISZ_PISMIENNICTWO") == "1":
        return
    if not pg.istnieje_tabela("pismiennictwo", "komentarz"):
        return
    komentarzy = pg.liczba("SELECT count(*) FROM pismiennictwo.komentarz")
    linii = pg.liczba("SELECT count(*) FROM pismiennictwo.linia")
    if komentarzy or linii:
        raise KolizjaEtapu(
            f"pismiennictwo.komentarz ma {komentarzy} wierszy, pismiennictwo.linia "
            f"{linii} — zasilił je ładowacz dedykowany. Etap pismiennictwo "
            "zaczyna się od TRUNCATE i te dane by przepadły, więc nie startuje. "
            "Odświeżenie: python3 baza/ladowanie/pismiennictwo_09_wczytaj.py "
            "(komentarze, linie źródłowe) oraz "
            "python3 baza/ladowanie/pismiennictwo_03_linie_budowane.py "
            "(linie z cytowań, decyzje 44–45). Świadome nadpisanie: "
            "WSTAW_89_NADPISZ_PISMIENNICTWO=1."
        )


def rozpakuj(sciezka: Path, katalog: Path) -> Path:
    """.zst → plik zwykły (``\\copy`` czyta tylko pliki zwykłe)."""
    if sciezka.suffix != ".zst":
        return sciezka
    cel = katalog / sciezka.with_suffix("").name
    with open(cel, "wb") as wyj:
        subprocess.run(
            ["zstd", "-dcq", str(sciezka.resolve())], stdout=wyj, check=True
        )
    return cel


def kopiuj(tabela: str, kolumny: str, sciezka: Path, katalog: Path) -> None:
    plik = rozpakuj(sciezka, katalog)
    pg.wykonaj(
        f"\\copy {tabela} ({kolumny}) FROM '{plik}' "
        f"WITH (FORMAT csv, DELIMITER E'\\t', QUOTE E'\\b', NULL '')"
    )


# ---------------------------------------------------------------- etapy


def etap_przepis_glowny(katalog: Path) -> dict:
    wymagaj_tabele("akty", "jednostka", 1)
    wymagaj_tabele("akty", "akt", 1)
    wymagaj_tabele("orzecznictwo", "orzeczenie", 1)
    pg.plik(DDL)

    pg.wykonaj(
        """
        DROP TABLE IF EXISTS orzecznictwo_budowa_przepis_wsad;
        CREATE TEMP TABLE IF NOT EXISTS nic (x int);
        """
    )
    pg.wykonaj(
        """
        CREATE TABLE IF NOT EXISTS orzecznictwo.przepis_glowny_wsad (
          orzeczenie_nr bigint, artykul_id bigint, eli text,
          numer text, zrodlo text, pewnosc numeric(3,2)
        );
        TRUNCATE orzecznictwo.przepis_glowny_wsad;
        """
    )
    kopiuj(
        "orzecznictwo.przepis_glowny_wsad",
        "orzeczenie_nr, artykul_id, eli, numer, zrodlo, pewnosc",
        ROBOCZE / "przepis_glowny.tsv.zst",
        katalog,
    )
    wsad = pg.liczba("SELECT count(*) FROM orzecznictwo.przepis_glowny_wsad")

    pg.wykonaj(
        """
        UPDATE orzecznictwo.orzeczenie o
           SET przepis_glowny_id = j.id,
               przepis_glowny_zrodlo = w.zrodlo,
               przepis_glowny_pewnosc = w.pewnosc
          FROM orzecznictwo.przepis_glowny_wsad w
          JOIN akty.akt a ON a.eli = w.eli
          JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = w.numer
         WHERE o.nr = w.orzeczenie_nr AND w.zrodlo <> 'brak';

        UPDATE orzecznictwo.orzeczenie o
           SET przepis_glowny_id = NULL,
               przepis_glowny_zrodlo = 'brak',
               przepis_glowny_pewnosc = NULL
          FROM orzecznictwo.przepis_glowny_wsad w
         WHERE o.nr = w.orzeczenie_nr
           AND w.zrodlo = 'brak';
        """
    )

    # pozycje, którym jednostki w bazie nie odpowiada żadna — jawny powód
    pg.wykonaj(
        """
        INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)
        SELECT 'przepis-glowny', 'orzecznictwo', 'orzeczenie',
               w.orzeczenie_nr,
               CASE WHEN w.zrodlo = 'brak' THEN 'bez-przepisu-glownego'
                    ELSE 'jednostka-poza-aktem' END,
               jsonb_build_object('eli', w.eli, 'numer', w.numer, 'zrodlo', w.zrodlo)
          FROM orzecznictwo.przepis_glowny_wsad w
          LEFT JOIN akty.akt a ON a.eli = w.eli
          LEFT JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = w.numer
         WHERE w.zrodlo = 'brak' OR j.id IS NULL;
        """
    )

    rozklad = pg.wiersze(
        "SELECT przepis_glowny_zrodlo, count(*) AS ile "
        "FROM orzecznictwo.orzeczenie GROUP BY 1 ORDER BY 2 DESC"
    )
    niespojne = pg.liczba(
        "SELECT count(*) FROM orzecznictwo.orzeczenie "
        "WHERE przepis_glowny_id IS NULL AND przepis_glowny_zrodlo <> 'brak'"
    )
    pg.wykonaj("DROP TABLE IF EXISTS orzecznictwo.przepis_glowny_wsad")
    return {
        "wsad": wsad,
        "rozklad_zrodel": rozklad,
        "sprawdzenie_8_3_bez_przepisu_a_nie_brak": niespojne,
        "wynik": "ok" if niespojne == 0 else "blad",
    }


def etap_graf(katalog: Path) -> dict:
    wymagaj_tabele("orzecznictwo", "orzeczenie", 1)
    pg.plik(DDL)
    pg.wykonaj(
        """
        CREATE TABLE IF NOT EXISTS orzecznictwo.cytowanie_wsad (
          cytujace_nr bigint, cytowane_nr bigint, pewnosc numeric(3,2), zrodlo text
        );
        TRUNCATE orzecznictwo.cytowanie_wsad;
        TRUNCATE orzecznictwo.cytowanie;
        """
    )
    kopiuj(
        "orzecznictwo.cytowanie_wsad",
        "cytujace_nr, cytowane_nr, pewnosc, zrodlo",
        ROBOCZE / "cytowanie.tsv.zst",
        katalog,
    )
    wsad = pg.liczba("SELECT count(*) FROM orzecznictwo.cytowanie_wsad")
    pg.wykonaj(
        """
        INSERT INTO orzecznictwo.cytowanie (cytujace_nr, cytowane_nr, pewnosc, zrodlo)
        SELECT w.cytujace_nr, w.cytowane_nr, w.pewnosc, w.zrodlo
          FROM orzecznictwo.cytowanie_wsad w
          JOIN orzecznictwo.orzeczenie a ON a.nr = w.cytujace_nr
          JOIN orzecznictwo.orzeczenie b ON b.nr = w.cytowane_nr
         ON CONFLICT DO NOTHING;
        """
    )
    weszlo = pg.liczba("SELECT count(*) FROM orzecznictwo.cytowanie")
    wg_zrodla = pg.wiersze(
        "SELECT zrodlo, count(*) AS ile FROM orzecznictwo.cytowanie GROUP BY 1"
    )
    pg.wykonaj("DROP TABLE IF EXISTS orzecznictwo.cytowanie_wsad")
    # `orzeczenie.cytowan` jest licznikiem po biegu, nie przy odsłonie (rozdz. 14):
    # trzeci klucz porządku orzeczeń z rozdz. 13.2 bierze się stąd, a nie
    # z agregatu liczonego dla każdego orzeczenia przepisu przy każdej odpowiedzi.
    # Tablica cytowań właśnie się zmieniła, więc licznik przepisujemy tu i teraz.
    pg.wykonaj(
        """
        DROP TABLE IF EXISTS orzecznictwo.cytowan_wsad;
        CREATE UNLOGGED TABLE orzecznictwo.cytowan_wsad AS
        SELECT cytowane_nr AS nr, count(*)::integer AS cytowan
          FROM orzecznictwo.cytowanie GROUP BY 1;
        ALTER TABLE orzecznictwo.cytowan_wsad ADD PRIMARY KEY (nr);
        ANALYZE orzecznictwo.cytowan_wsad;

        UPDATE orzecznictwo.orzeczenie o SET cytowan = w.cytowan
          FROM orzecznictwo.cytowan_wsad w
         WHERE w.nr = o.nr AND o.cytowan IS DISTINCT FROM w.cytowan;

        UPDATE orzecznictwo.orzeczenie o SET cytowan = 0
         WHERE o.cytowan <> 0
           AND NOT EXISTS (SELECT 1 FROM orzecznictwo.cytowan_wsad w WHERE w.nr = o.nr);

        DROP TABLE IF EXISTS orzecznictwo.cytowan_wsad;
        """,
        timeout=7200,
    )
    suma_licznikow = pg.liczba("SELECT coalesce(sum(cytowan), 0) FROM orzecznictwo.orzeczenie")
    return {
        "wsad": wsad,
        "krawedzi_w_tabeli": weszlo,
        "odrzuconych_bo_brak_orzeczenia": wsad - weszlo,
        "wg_zrodla": wg_zrodla,
        "suma_cytowan_na_orzeczeniach": suma_licznikow,
        "licznik_zgodny_z_grafem": suma_licznikow == weszlo,
    }


def etap_pismiennictwo(katalog: Path) -> dict:
    wymagaj_tabele("akty", "jednostka", 1)
    wymagaj_tabele("orzecznictwo", "orzeczenie", 1)
    odmow_gdy_wlasciciel_zaladowal()
    pg.plik(DDL)

    pg.wykonaj(
        """
        CREATE TABLE IF NOT EXISTS pismiennictwo.publikacja_wsad (
          publikacja_id bigint, tytul text, wydawnictwo text, rok text);
        CREATE TABLE IF NOT EXISTS pismiennictwo.komentarz_wsad (
          id_zrodlowe bigint, artykul_id bigint, eli text, numer text,
          publikacja_id bigint, kodeks text, numer_artykulu text,
          stan_prawny text, kompletnosc text, licencja text, znakow integer,
          zrodlo text);
        CREATE TABLE IF NOT EXISTS pismiennictwo.linia_wsad (
          klucz text, rodzaj text, pochodzenie text, tytul text, autor text,
          rok text, status text, dziedzina text, artykul_id bigint, eli text,
          numer text, orzeczenie_wiodace bigint, orzeczen integer,
          cytowan integer, cytowan_rankingowych integer, wiazan_mocnych integer,
          ugruntowana boolean, plik_tekstu text);
        CREATE TABLE IF NOT EXISTS pismiennictwo.linia_orzeczenie_wsad (
          klucz text, orzeczenie_nr bigint, pozycja integer, sposob text,
          przeslanka text, do_rankingu boolean, miernik real);
        TRUNCATE pismiennictwo.publikacja_wsad, pismiennictwo.komentarz_wsad,
                 pismiennictwo.linia_wsad, pismiennictwo.linia_orzeczenie_wsad;
        TRUNCATE pismiennictwo.linia_orzeczenie, pismiennictwo.linia,
                 pismiennictwo.komentarz;
        """
    )
    pg.wykonaj(
        "\\copy pismiennictwo.publikacja_wsad FROM "
        f"'{ROBOCZE / 'publikacja.tsv'}' WITH (FORMAT csv, DELIMITER E'\\t', "
        "HEADER true, QUOTE E'\\b', NULL '')"
    )
    kopiuj(
        "pismiennictwo.komentarz_wsad",
        "id_zrodlowe, artykul_id, eli, numer, publikacja_id, kodeks, numer_artykulu, "
        "stan_prawny, kompletnosc, licencja, znakow, zrodlo",
        ROBOCZE / "komentarz.tsv.zst",
        katalog,
    )
    kopiuj(
        "pismiennictwo.linia_wsad",
        "klucz, rodzaj, pochodzenie, tytul, autor, rok, status, dziedzina, "
        "artykul_id, eli, numer, orzeczenie_wiodace, orzeczen, cytowan, "
        "cytowan_rankingowych, wiazan_mocnych, ugruntowana, plik_tekstu",
        ROBOCZE / "linia.tsv.zst",
        katalog,
    )
    kopiuj(
        "pismiennictwo.linia_orzeczenie_wsad",
        "klucz, orzeczenie_nr, pozycja, sposob, przeslanka, do_rankingu, miernik",
        ROBOCZE / "linia_orzeczenie.tsv.zst",
        katalog,
    )

    pg.wykonaj(
        """
        INSERT INTO pismiennictwo.publikacja (tytul, wydawnictwo, rok)
        SELECT tytul, wydawnictwo, rok FROM pismiennictwo.publikacja_wsad
         ON CONFLICT DO NOTHING;

        INSERT INTO pismiennictwo.komentarz
          (jednostka_id, publikacja_id, zrodlo, id_zrodlowe, kodeks, numer_artykulu,
           stan_prawny, kompletnosc, licencja, znakow)
        SELECT j.id, p.id, w.zrodlo, w.id_zrodlowe, w.kodeks, w.numer_artykulu,
               w.stan_prawny, w.kompletnosc, w.licencja, w.znakow
          FROM pismiennictwo.komentarz_wsad w
          JOIN pismiennictwo.publikacja_wsad pw ON pw.publikacja_id = w.publikacja_id
          JOIN pismiennictwo.publikacja p
            ON p.tytul = pw.tytul AND p.wydawnictwo = pw.wydawnictwo AND p.rok = pw.rok
          JOIN akty.akt a ON a.eli = w.eli
          JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = w.numer
         ON CONFLICT DO NOTHING;

        INSERT INTO pismiennictwo.linia
          (klucz, rodzaj, pochodzenie, tytul, autor, rok, status, dziedzina,
           jednostka_id, orzeczenie_wiodace, orzeczen, cytowan,
           cytowan_rankingowych, wiazan_mocnych, ugruntowana, plik_tekstu)
        SELECT w.klucz, w.rodzaj, coalesce(w.pochodzenie, ''),
               coalesce(w.tytul, ''), coalesce(w.autor, ''), coalesce(w.rok, ''),
               coalesce(w.status, ''), coalesce(w.dziedzina, ''), j.id, o.nr,
               coalesce(w.orzeczen, 0), coalesce(w.cytowan, 0),
               coalesce(w.cytowan_rankingowych, 0), coalesce(w.wiazan_mocnych, 0),
               coalesce(w.ugruntowana, false), coalesce(w.plik_tekstu, '')
          FROM pismiennictwo.linia_wsad w
          LEFT JOIN akty.akt a ON a.eli = w.eli
          LEFT JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = w.numer
          LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = w.orzeczenie_wiodace
         ON CONFLICT DO NOTHING;

        INSERT INTO pismiennictwo.linia_orzeczenie
          (linia_id, orzeczenie_nr, pozycja, sposob, przeslanka, do_rankingu, miernik)
        SELECT l.id, w.orzeczenie_nr, w.pozycja, coalesce(w.sposob, ''),
               coalesce(w.przeslanka, ''), coalesce(w.do_rankingu, false), w.miernik
          FROM pismiennictwo.linia_orzeczenie_wsad w
          JOIN pismiennictwo.linia l ON l.klucz = w.klucz
          JOIN orzecznictwo.orzeczenie o ON o.nr = w.orzeczenie_nr
         ON CONFLICT DO NOTHING;
        """
    )

    wynik = {
        "publikacji": pg.liczba("SELECT count(*) FROM pismiennictwo.publikacja"),
        "komentarzy": pg.liczba("SELECT count(*) FROM pismiennictwo.komentarz"),
        "linii": pg.wiersze(
            "SELECT rodzaj, count(*) AS ile FROM pismiennictwo.linia GROUP BY 1"
        ),
        "par_linia_orzeczenie": pg.liczba(
            "SELECT count(*) FROM pismiennictwo.linia_orzeczenie"
        ),
        "linii_bez_przepisu": pg.liczba(
            "SELECT count(*) FROM pismiennictwo.linia WHERE jednostka_id IS NULL"
        ),
        "art_415_kc_linii_budowanych": pg.liczba(
            "SELECT count(*) FROM pismiennictwo.linia l "
            "JOIN akty.jednostka j ON j.id = l.jednostka_id "
            "JOIN akty.akt a ON a.id = j.akt_id "
            "WHERE l.rodzaj = 'budowana' AND a.eli = 'DU/1964/93' "
            "AND j.numer_kanon = '415'"
        ),
    }
    pg.wykonaj(
        """
        DROP TABLE IF EXISTS pismiennictwo.publikacja_wsad;
        DROP TABLE IF EXISTS pismiennictwo.komentarz_wsad;
        DROP TABLE IF EXISTS pismiennictwo.linia_wsad;
        DROP TABLE IF EXISTS pismiennictwo.linia_orzeczenie_wsad;
        """
    )
    return wynik


ETAPY = {
    "przepis-glowny": etap_przepis_glowny,
    "graf": etap_graf,
    "pismiennictwo": etap_pismiennictwo,
}


def main() -> int:
    rozbior = argparse.ArgumentParser(description=__doc__)
    rozbior.add_argument("etap", choices=[*ETAPY, "wszystko"])
    opcje = rozbior.parse_args()
    wybrane = list(ETAPY) if opcje.etap == "wszystko" else [opcje.etap]

    if not pg.serwer_odpowiada():
        print("Serwer bazy nie odpowiada — ładowacz nie startuje.", file=sys.stderr)
        return 1

    wyniki: dict[str, object] = {
        "wygenerowano": datetime.datetime.now(_strefa.utc).isoformat(timespec="seconds"),
        "rozdzialy": "8-9",
    }
    with tempfile.TemporaryDirectory(prefix="danaco-lex-89-") as katalog:
        for nazwa in wybrane:
            try:
                wyniki[nazwa] = ETAPY[nazwa](Path(katalog))
                dziennik("wstaw-89.log", f"[{nazwa}] {wyniki[nazwa]}")
            except BrakPoprzednika as blad:
                wyniki[nazwa] = {"wynik": "odmowa-startu", "powod": str(blad)}
                dziennik("wstaw-89.log", f"[{nazwa}] odmowa startu: {blad}")
                metryka("METRYKA-wstaw-89.json", wyniki)
                return 1
    metryka("METRYKA-wstaw-89.json", wyniki)
    return 0


if __name__ == "__main__":
    sys.exit(main())
