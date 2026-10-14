#!/usr/bin/env python3
"""Złożenie odpowiedzi RAG — rozdz. 13.2. Jeden kształt obiektu, wszystko z bazy.

Dla każdej jednostki z listy wyników usługa zwraca obiekt o stałym kształcie:
przepis w pełnym brzmieniu, orzeczenia dopięte **po przepisie głównym**, linie
orzecznicze z grafu i **wszystkie** komentarze przypięte do jednostki. Żadne
pole nie jest streszczane ani uzupełniane przez model — jeżeli czegoś nie ma
w składzie, pole jest puste i niesie powód.

Porządek orzeczeń wg tabeli rozdz. 13.2: stan tezy, ranga organu, liczba
cytowań malejąco, data malejąco. Pierwsza strona 20 pozycji, stronicowanie po
`nr`, łączna liczba zawsze podana.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz

BAZA_INDEKSU = wspolne.INDEKSY / "lex.sqlite"

# Ranga organu wg rozdz. 13.2 — drugie kryterium porządku orzeczeń.
RANGA_ORGANU = {
    "TK": 1, "SN": 2, "NSA": 3, "TSUE": 4, "ETPCz": 5, "SA": 6, "WSA": 7,
    "SO": 8, "SR": 9, "KIO": 10, "inny": 11, "powszechny": 12,
}
KOLEJNOSC_STANU = {"z-teza": 0, "z-autoteza": 1, "bez-tezy": 2}
ORZECZEN_NA_STRONE = 20
# Decyzja 45: „6–10 najbardziej dopasowanych połączeń" — tyle linii wchodzi do
# złożenia. Górna granica przedziału, bo budżet rozdz. 13.1 ją utrzymuje.
LINII_NA_ODPOWIEDZ = 10


# ───────────── porządek orzeczeń z rozdz. 13.2 jako wyrażenia SQL ─────────────
#
# Jedno źródło prawdy dla trzech miejsc: zapytania PostgreSQL, zapytania
# w składzie plikowym i **indeksu** `orzeczenie_porzadek_13_2`, który ten
# porządek realizuje bez sortowania. Indeks zakłada `baza/naprawy/10_budzet_zlozenia.py`
# i bierze wyrażenia właśnie stąd — gdyby mapowanie rang zmieniło się tutaj,
# a indeks został stary, zapytanie nadal zwróci **ten sam** wynik, tylko przez
# sortowanie (wolno). Skrypt to sprawdza i mówi wprost.


def stan_sql(alias: str = "o.") -> str:
    """Kolejność stanu tezy (`z-teza`, `z-autoteza`, reszta) jako wyrażenie SQL."""
    return (f"CASE {alias}stan_tezy "
            + " ".join(f"WHEN '{stan}' THEN {kolejnosc}"
                       for stan, kolejnosc in KOLEJNOSC_STANU.items()
                       if stan != "bez-tezy")
            + f" ELSE {KOLEJNOSC_STANU['bez-tezy']} END")


def ranga_sql(alias: str = "o.") -> str:
    """Ranga organu z tabeli rozdz. 13.2 jako wyrażenie SQL."""
    return (f"CASE {alias}organ "
            + " ".join(f"WHEN '{organ}' THEN {ranga}"
                       for organ, ranga in RANGA_ORGANU.items())
            + " ELSE 99 END")


def porzadek_pg_sql(alias: str = "o.") -> str:
    """Pełny porządek orzeczeń nad schematem PostgreSQL — także treść indeksu.

    `cytowan` jest kolumną zmaterializowaną (`orzecznictwo.orzeczenie.cytowan`),
    nie liczbą liczoną przy odsłonie: plan (rozdz. 14) każe liczniki liczyć raz
    po biegu. Liczenie ich złączeniem bocznym po `orzecznictwo.cytowanie`
    kosztowało 145 ms na jedną odpowiedź przy `art. 138 KPA`.
    """
    return (f"{stan_sql(alias)}, {ranga_sql(alias)}, "
            f"{alias}cytowan DESC, {alias}data_orzeczenia DESC, {alias}nr")


@dataclass
class KluczJednostki:
    """Tożsamość jednostki: skrót aktu i numer po normalizacji, a gdy znane — ELI.

    Skrót aktu nie zawsze wystarcza. `akty.akt.skrot` bywa przypięty do
    aktu-imiennika ze złego rocznika (`KKW` do kodeksu z 1969 r. zamiast
    z 1997 r.) i wtedy warstwa poprawki v3 kieruje skrót na **inny** akt — ten
    właściwy skrótu w kolumnie `skrot` w ogóle nie nosi. Dlatego tożsamością
    jest ELI, gdy tor go ustalił; skrót zostaje dla składu plikowego, który
    ELI nie indeksuje.
    """

    akt_skrot: str | None
    numer_norm: str | None
    id: int | None = None
    eli: str | None = None


class Sklad:
    """Dostęp do treści. Dwie drogi za jedną umową — PostgreSQL albo indeks plikowy."""

    def __init__(self) -> None:
        self._sqlite: sqlite3.Connection | None = None
        self._kolejka: int | None = None
        # Licznik kolejki ręcznej na akt. Zmienia się wyłącznie przy biegu
        # ładowania, nie między odpowiedziami — więc jest buforowany tak samo,
        # jak gałąź plikowa buforuje swój licznik z metryki biegu.
        self._kolejka_aktu: dict[str, int] = {}

    # — połączenie plikowe —

    def sqlite(self) -> sqlite3.Connection:
        if self._sqlite is None:
            if not BAZA_INDEKSU.exists():
                raise RuntimeError(
                    f"Brak indeksu przejściowego ({BAZA_INDEKSU}). Zdjęty 21.09.2026 "
                    "razem z jego budowaniem — gałąź plikowa nie działa, dane idą "
                    "z PostgreSQL."
                )
            self._sqlite = sqlite3.connect(f"file:{BAZA_INDEKSU}?mode=ro", uri=True,
                                           check_same_thread=False)
            self._sqlite.row_factory = sqlite3.Row
        return self._sqlite

    def zamknij(self) -> None:
        if self._sqlite is not None:
            self._sqlite.close()
            self._sqlite = None

    # — numer DanacoLex w składzie plikowym —

    def nr_bytu(self, rodzaj: str, klucz: int | None) -> str | None:
        """Numer bytu z rejestru `indeks-danacolex.tsv` wczytanego do indeksu usługi.

        To ten sam rejestr, który budowa bazy ładuje do `wspolne.indeks`, więc
        numer z trybu plikowego i z PostgreSQL jest tym samym numerem.
        """
        nr, _adres = self.byt(rodzaj, klucz)
        return nr

    def byt(self, rodzaj: str, klucz: int | None) -> tuple[str | None, str | None]:
        """Numer **i adres trwały** bytu z rejestru — obie tożsamości naraz.

        Adres z rejestru bywa rozstrzygnięty inaczej niż złożony z ELI i numeru
        artykułu: gdy dwie jednostki trafiają pod ten sam adres, rejestr dokłada
        człon rozróżniający (`…/art-415/j-110051`). Tożsamością jest adres
        z rejestru, więc usługa podaje ten, a nie własny.
        """
        if klucz is None:
            return None, None
        try:
            wiersz = self.sqlite().execute(
                "SELECT nr, adres_trwaly FROM danacolex WHERE rodzaj = ? AND klucz = ?",
                (rodzaj, int(klucz)),
            ).fetchone()
        except sqlite3.Error:
            return None, None
        if wiersz is None:
            return None, None
        return wspolne.numer(wiersz["nr"]), wiersz["adres_trwaly"]

    def nr_adresu(self, adres: str | None) -> str | None:
        """Numer bytu po adresie trwałym — tak adresowane są akty i jednostki."""
        if not adres:
            return None
        try:
            wiersz = self.sqlite().execute(
                "SELECT nr FROM danacolex WHERE adres_trwaly = ?", (adres,)
            ).fetchone()
        except sqlite3.Error:
            return None
        return wspolne.numer(wiersz["nr"]) if wiersz else None

    # ───────────────────────────── przepis ──────────────────────────────

    def jednostka(self, klucz: KluczJednostki, stan_na: str | None = None) -> dict | None:
        """Jednostka w brzmieniu na dzień. Brak `stan_na` = brzmienie bieżące.

        Uzupełnia `klucz.id` o tożsamość, którą rozstrzygnął skład. Dalsze kroki
        złożenia (orzeczenia) pytają wtedy wprost po `przepis_glowny_id`, zamiast
        drugi raz przechodzić po skrócie aktu i numerze — a że `przepis_glowny_id`
        jest wtedy stałą, PostgreSQL bierze stronę orzeczeń gotowym porządkiem
        z indeksu, bez sortowania całego kompletu orzecznictwa przepisu.
        """
        if wspolne.tryb() == "postgresql":
            return self._jednostka_pg(klucz, stan_na)
        return self._jednostka_pliki(klucz, stan_na)

    def _jednostka_pg(self, klucz: KluczJednostki, stan_na: str | None) -> dict | None:
        w = wspolne.schemat
        # Etykieta numeru pochodzi z kolumny generowanej `wspolne.indeks.etykieta`;
        # plan zabrania składania postaci numeru w kodzie usługi.
        wiersze = wspolne.postgres().pytaj(
            f"""SELECT j.id, ij.etykieta AS nr, j.numer_kanon, j.tytul, ij.adres_trwaly,
                       b.tekst AS brzmienie, b.obowiazuje::text AS obowiazuje,
                       ia.etykieta AS akt_nr, a.eli, a.tytul AS akt_tytul,
                       a.nazwa_potoczna, a.skrot,
                       (SELECT count(*) FROM {w('akty')}.brzmienie h
                         WHERE h.jednostka_id = j.id) - 1 AS brzmien_historycznych
                FROM {w('akty')}.jednostka j
                JOIN {w('akty')}.akt a ON a.id = j.akt_id
                JOIN {w('wspolne')}.indeks ij ON ij.nr = j.nr
                JOIN {w('wspolne')}.indeks ia ON ia.nr = a.nr
                LEFT JOIN {w('akty')}.brzmienie b ON b.jednostka_id = j.id
                     AND b.obowiazuje @> coalesce(%(stan)s::date, current_date)
                WHERE (%(id)s::bigint IS NULL OR j.id = %(id)s)
                  AND (%(eli)s::text IS NULL OR a.eli = %(eli)s)
                  AND (%(skrot)s::text IS NULL OR a.skrot = %(skrot)s)
                  AND (%(numer)s::text IS NULL OR j.numer_kanon = %(numer)s)
                LIMIT 1""",
            {"id": klucz.id, "eli": klucz.eli, "skrot": klucz.akt_skrot,
             "numer": klucz.numer_norm, "stan": stan_na},
        )
        if not wiersze:
            return None
        x = wiersze[0]
        klucz.id = int(x["id"])
        return {
            "nr": x["nr"],
            "adres": x["adres_trwaly"],
            "akt": {"nr": x["akt_nr"], "eli": x["eli"],
                    "tytul": x["akt_tytul"], "nazwa_potoczna": x["nazwa_potoczna"],
                    "skrot": x["skrot"]},
            "numer_kanon": x["numer_kanon"],
            "tytul": x["tytul"],
            "brzmienie": x["brzmienie"],
            "obowiazuje": x["obowiazuje"],
            "brzmienia_historyczne": max(0, int(x["brzmien_historycznych"] or 0)),
        }

    def _jednostka_pliki(self, klucz: KluczJednostki, stan_na: str | None) -> dict | None:
        db = self.sqlite()
        if klucz.id is not None:
            wiersz = db.execute(
                "SELECT * FROM jednostka WHERE id = ? AND historyczna = 0", (klucz.id,)
            ).fetchone()
        else:
            wiersz = db.execute(
                # Gdy akt występuje pod dwoma skrótami (kodeksowym i „ELI jako
                # skrót"), pierwszeństwo ma wpis kodeksowy — to jego szukają
                # powołania w orzeczeniach.
                "SELECT * FROM jednostka WHERE akt_skrot = ? AND numer_norm = ? "
                "AND historyczna = 0 "
                "ORDER BY (akt_skrot LIKE 'DU/%' OR akt_skrot LIKE 'MP/%'), pozycja "
                "LIMIT 1",
                (klucz.akt_skrot, klucz.numer_norm),
            ).fetchone()
        if wiersz is None:
            return None
        akt = db.execute("SELECT * FROM akt WHERE eli = ? OR skrot = ? LIMIT 1",
                         (wiersz["eli"], wiersz["akt_skrot"])).fetchone()
        historycznych = db.execute(
            "SELECT count(*) FROM jednostka WHERE akt_skrot = ? AND numer_norm = ? "
            "AND historyczna = 1", (wiersz["akt_skrot"], wiersz["numer_norm"]),
        ).fetchone()[0]
        eli = wiersz["eli"] or (akt["eli"] if akt else None)
        zlozony = f"/akty/{eli}/art-{wiersz['numer_norm']}" if eli else None
        # Numer i adres pochodzą z rejestru `indeks-danacolex.tsv`; gdy rejestru
        # nie wczytano, zostaje adres złożony z ELI i numeru, a `nr` jest pusty
        # zamiast udawać numer, którego rejestr nie nadał.
        nr, adres = self.byt("jednostka", wiersz["id"])
        return {
            "nr": nr,
            "adres": adres or zlozony,
            "akt": {
                "nr": self.nr_adresu(f"/akty/{eli}") if eli else None,
                "eli": eli,
                "tytul": akt["tytul"] if akt else None,
                "nazwa_potoczna": (akt["nazwa_potoczna"] if akt else None)
                                  or wiersz["akt_skrot"],
                "skrot": wiersz["akt_skrot"],
            },
            "numer_kanon": wiersz["oznaczenie"],
            "tytul": wiersz["tytul"],
            "brzmienie": wiersz["tekst"],
            "obowiazuje": None if wiersz["uchylony"] else "brzmienie bieżące",
            "uchylony": bool(wiersz["uchylony"]),
            "brzmienia_historyczne": historycznych,
            "uwaga_stan_na": (
                None if stan_na is None else
                "skład plikowy nie niesie zakresów dat brzmień — `stan_na` "
                "działa dopiero w PostgreSQL (rozdz. 7)"
            ),
        }

    def brzmienia(self, klucz: KluczJednostki) -> list[dict]:
        """Wszystkie brzmienia jednostki z zakresami dat — punkt `…/brzmienia`.

        `akty.brzmienie` nie ma i nigdy nie miała kolumny `wersja_id` — wersję
        niesie sam zakres `obowiazuje` (`daterange`), a nie osobny klucz. Punkt
        wywracał się na tym zapytaniu (`column b.wersja_id does not exist`) przy
        każdym wywołaniu; kształt tablicy na 15.09.2026 to
        `id · jednostka_id · obowiazuje · tekst · zrodlo · pewnosc ·
        akt_zmieniajacy · tsv`.

        Pytanie idzie po `jednostka_id`, gdy punkt go zna — a zna go zawsze, bo
        adres rozwiązuje się przez ELI. Poprzednia postać pytała po `a.skrot`,
        więc dla 154 075 aktów **bez** skrótu nie zwracała nic, nawet gdyby
        zapytanie nie wywracało się wcześniej.
        """
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            jednostka_id = self._id_jednostki_pg(klucz)
            if jednostka_id is None:
                return []
            wiersze = wspolne.postgres().pytaj(
                f"""SELECT b.id, j.numer_kanon AS oznaczenie, j.tytul,
                           b.tekst, b.zrodlo, b.pewnosc,
                           b.obowiazuje::text AS obowiazuje,
                           lower(b.obowiazuje)::text AS obowiazuje_od,
                           upper(b.obowiazuje)::text AS obowiazuje_do,
                           upper_inf(b.obowiazuje) AS biezace,
                           b.akt_zmieniajacy
                    FROM {w('akty')}.brzmienie b
                    JOIN {w('akty')}.jednostka j ON j.id = b.jednostka_id
                    WHERE b.jednostka_id = %(jednostka)s
                    ORDER BY lower(b.obowiazuje) NULLS FIRST, b.id""",
                {"jednostka": jednostka_id},
            )
            return [
                {"id": x["id"], "oznaczenie": x["oznaczenie"], "tytul": x["tytul"],
                 "tekst": x["tekst"], "obowiazuje": x["obowiazuje"],
                 "obowiazuje_od": x["obowiazuje_od"],
                 "obowiazuje_do": x["obowiazuje_do"],
                 "postac": "bieżące" if x["biezace"] else "historyczne",
                 "zrodlo": x["zrodlo"], "pewnosc": x["pewnosc"],
                 "akt_zmieniajacy": x["akt_zmieniajacy"]}
                for x in wiersze
            ]
        db = self.sqlite()
        wiersze = db.execute(
            "SELECT id, oznaczenie, tytul, tekst, uchylony, historyczna FROM jednostka "
            "WHERE akt_skrot = ? AND numer_norm = ? ORDER BY historyczna, pozycja",
            (klucz.akt_skrot, klucz.numer_norm),
        ).fetchall()
        return [
            {"id": w["id"], "oznaczenie": w["oznaczenie"], "tytul": w["tytul"],
             "tekst": w["tekst"], "uchylony": bool(w["uchylony"]),
             "postac": "historyczne" if w["historyczna"] else "bieżące",
             "obowiazuje": None}
            for w in wiersze
        ]

    # ──────────────────────────── orzeczenia ────────────────────────────

    def orzeczenia_po_przepisie(
        self, klucz: KluczJednostki, od_nr: int | None = None,
        ile: int = ORZECZEN_NA_STRONE,
    ) -> tuple[list[dict], int]:
        """Orzeczenia dopięte po przepisie głównym. Zwraca stronę i łączną liczbę."""
        if wspolne.tryb() == "postgresql":
            return self._orzeczenia_pg(klucz, od_nr, ile)
        return self._orzeczenia_pliki(klucz, od_nr, ile)

    def _id_jednostki_pg(self, klucz: KluczJednostki) -> int | None:
        """Tożsamość jednostki po ELI albo skrócie aktu — gdy woła ją ktoś bez `id`."""
        if klucz.id is not None:
            return klucz.id
        # Bez którejkolwiek tożsamości aktu nie ma czego szukać: sam numer
        # jednostki („415") mają setki aktów.
        if not klucz.eli and not klucz.akt_skrot:
            return None
        w = wspolne.schemat
        wiersze = wspolne.postgres().pytaj(
            f"""SELECT j.id FROM {w('akty')}.jednostka j
                JOIN {w('akty')}.akt a ON a.id = j.akt_id
                WHERE (%(eli)s::text IS NULL OR a.eli = %(eli)s)
                  AND (%(skrot)s::text IS NULL OR a.skrot = %(skrot)s)
                  AND j.numer_kanon = %(numer)s
                LIMIT 1""",
            {"eli": klucz.eli, "skrot": klucz.akt_skrot, "numer": klucz.numer_norm},
        )
        if not wiersze:
            return None
        klucz.id = int(wiersze[0]["id"])
        return klucz.id

    def _orzeczenia_pg(self, klucz: KluczJednostki, od_nr: int | None,
                       ile: int) -> tuple[list[dict], int]:
        """Strona orzeczeń przepisu — po `przepis_glowny_id`, porządkiem z indeksu.

        Pytanie idzie po **tożsamości jednostki**, a nie po parze skrót aktu +
        numer, z jednego powodu: dopiero wtedy `przepis_glowny_id` jest dla
        planisty stałą i indeks `orzeczenie_porzadek_13_2` daje dwadzieścia
        wierszy gotowym porządkiem. Przy złączeniu przez `akty.akt` planista
        musiał wyciągnąć **wszystkie** orzeczenia przepisu (49 764 przy
        `art. 138 KPA`), policzyć każdemu cytowania i posortować komplet, żeby
        oddać dwadzieścia — 163 ms na odpowiedź. Skrót aktu jest jednoznaczny
        (`akty.akt`: 964 skróty, zero powtórzeń), więc wynik jest ten sam.
        """
        w = wspolne.schemat
        jednostka_id = self._id_jednostki_pg(klucz)
        if jednostka_id is None:
            return [], 0
        parametry = {"jednostka": jednostka_id, "od": od_nr, "ile": ile}
        razem = wspolne.postgres().pytaj(
            f"""SELECT count(*) AS ile FROM {w('orzecznictwo')}.orzeczenie o
                WHERE o.przepis_glowny_id = %(jednostka)s""", parametry)[0]["ile"]
        # Liczba cytowań stoi w kolumnie `orzeczenie.cytowan` policzonej po
        # biegu grafu (rozdz. 9.1), a nie liczy się przy odsłonie — inaczej
        # porządek rozdz. 13.2 wymaga przejścia po całym orzecznictwie przepisu.
        wiersze = wspolne.postgres().pytaj(
            f"""SELECT o.nr, {w('wspolne')}.etykieta_nr(o.nr) AS nr_etykieta,
                       o.sygnatura, o.organ, s.nazwa AS sad,
                       o.data_orzeczenia::text AS data,
                       o.stan_tezy, o.cytowan
                FROM {w('orzecznictwo')}.orzeczenie o
                LEFT JOIN {w('wspolne')}.sad s ON s.id = o.sad_id
                WHERE o.przepis_glowny_id = %(jednostka)s
                  AND (%(od)s::bigint IS NULL OR o.nr > %(od)s)
                ORDER BY {porzadek_pg_sql()}
                LIMIT %(ile)s""",
            parametry,
        )
        return [self._orzeczenie_json(x) for x in wiersze], int(razem)

    # Porządek z rozdz. 13.2 w składzie plikowym: te same dwa wyrażenia rangi,
    # co w PostgreSQL (`stan_sql`, `ranga_sql` — jedno źródło), ale data nazywa
    # się tu `data`, a liczba cytowań przychodzi ze złączonej tablicy `cytowania`.
    _PORZADEK = (f"{stan_sql()}, {ranga_sql()}, "
                 "coalesce(c.cytowan, 0) DESC, o.data DESC, o.nr")

    def _orzeczenia_pliki(self, klucz: KluczJednostki, od_nr: int | None,
                          ile: int) -> tuple[list[dict], int]:
        db = self.sqlite()
        razem = db.execute(
            "SELECT count(*) FROM przepis_glowny WHERE akt_skrot = ? AND numer_norm = ?",
            (klucz.akt_skrot, klucz.numer_norm),
        ).fetchone()[0]
        if not razem:
            return [], 0
        # Stronicowanie po `nr`: pozycja orzeczenia w porządku wyznacza odstęp,
        # więc agent przewraca stronę numerem ostatniej pozycji, nie licznikiem.
        wiersze = db.execute(
            f"""WITH uporzadkowane AS (
                  SELECT o.nr, o.sygnatura, o.organ, o.sad, o.data, o.stan_tezy,
                         coalesce(c.cytowan, 0) AS cytowan, p.zrodlo, p.pewnosc,
                         row_number() OVER (ORDER BY {self._PORZADEK}) AS pozycja
                  FROM przepis_glowny p
                  JOIN orzeczenie o ON o.nr = p.nr
                  LEFT JOIN cytowania c ON c.nr = o.nr
                  WHERE p.akt_skrot = ? AND p.numer_norm = ?
                )
                SELECT * FROM uporzadkowane
                WHERE pozycja > coalesce(
                      (SELECT pozycja FROM uporzadkowane WHERE nr = ?), 0)
                ORDER BY pozycja LIMIT ?""",
            (klucz.akt_skrot, klucz.numer_norm, od_nr, ile),
        ).fetchall()
        return [self._orzeczenie_json(dict(x)) for x in wiersze], int(razem)

    def _orzeczenie_json(self, x: dict) -> dict:
        # W trybie PostgreSQL postać numeru przychodzi z `wspolne.etykieta_nr`;
        # w składzie plikowym takiej funkcji nie ma i składa ją `wspolne.numer`.
        wynik = {
            "nr": x.get("nr_etykieta") or wspolne.numer(x["nr"]),
            "sygnatura": x.get("sygnatura"),
            "sad": x.get("sad"),
            "organ": x.get("organ"),
            "data": x.get("data"),
            "stan_tezy": x.get("stan_tezy"),
            "tezy": self.tezy(int(x["nr"])),
            "cytowan": int(x.get("cytowan") or 0),
            "adres": f"/orzeczenia/{int(x['nr'])}",
        }
        if x.get("zrodlo"):
            wynik["przepis_glowny_zrodlo"] = x["zrodlo"]
            wynik["przepis_glowny_pewnosc"] = x.get("pewnosc")
        return wynik

    def orzeczenie(self, nr: int, z_trescia: bool = True) -> dict | None:
        """Pojedyncze orzeczenie z treścią, tezami i przepisem głównym."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            wiersze = wspolne.postgres().pytaj(
                f"""SELECT o.nr, o.sygnatura, o.organ, s.nazwa AS sad,
                           wy.nazwa AS wydzial,
                           o.data_orzeczenia::text AS data, o.stan_tezy, o.tresc,
                           o.cytowan,
                           j.numer_kanon, a.skrot, a.eli
                    FROM {w('orzecznictwo')}.orzeczenie o
                    LEFT JOIN {w('akty')}.jednostka j ON j.id = o.przepis_glowny_id
                    LEFT JOIN {w('akty')}.akt a ON a.id = j.akt_id
                    LEFT JOIN {w('wspolne')}.sad s ON s.id = o.sad_id
                    LEFT JOIN {w('wspolne')}.wydzial wy ON wy.id = o.wydzial_id
                    WHERE o.nr = %(nr)s""",
                {"nr": nr},
            )
            if not wiersze:
                return None
            x = wiersze[0]
            return {
                "nr": wspolne.numer(nr), "sygnatura": x["sygnatura"],
                "organ": x["organ"], "sad": x["sad"], "wydzial": x["wydzial"],
                "data": x["data"], "stan_tezy": x["stan_tezy"],
                "cytowan": x["cytowan"], "tezy": self.tezy(nr),
                "przepis_glowny": {"akt": x["skrot"], "eli": x["eli"],
                                   "numer_kanon": x["numer_kanon"]},
                "tresc": x["tresc"] if z_trescia else None,
            }

        db = self.sqlite()
        wiersz = db.execute("SELECT * FROM orzeczenie WHERE nr = ?", (nr,)).fetchone()
        if wiersz is None:
            return None
        glowny = db.execute(
            "SELECT akt_skrot, numer_norm, zrodlo, pewnosc FROM przepis_glowny WHERE nr = ?",
            (nr,)).fetchone()
        cytowan = db.execute("SELECT cytowan FROM cytowania WHERE nr = ?", (nr,)).fetchone()
        return {
            "nr": wspolne.numer(nr),
            "sygnatura": wiersz["sygnatura"],
            "organ": wiersz["organ"],
            "sad": wiersz["sad"],
            "wydzial": wiersz["wydzial"],
            "data": wiersz["data"],
            "data_pewna": bool(wiersz["data_pewna"]),
            "galaz": wiersz["galaz"],
            "rodzaj": wiersz["rodzaj"],
            "stan_tezy": wiersz["stan_tezy"],
            "cytowan": int(cytowan["cytowan"]) if cytowan else 0,
            "tezy": self.tezy(nr),
            "przepis_glowny": (
                {"akt": glowny["akt_skrot"], "numer": glowny["numer_norm"],
                 "zrodlo": glowny["zrodlo"], "pewnosc": glowny["pewnosc"]}
                if glowny else {"zrodlo": "brak"}
            ),
            "tresc": self._tresc_orzeczenia(wiersz["plik"], nr) if z_trescia else None,
        }

    def _tresc_orzeczenia(self, plik: str | None, nr: int) -> str | None:
        """Treść z korpusu. Plik jest spakowany, więc czytany jest tylko ten jeden."""
        if not plik:
            return None
        sciezka = wspolne.P_KORPUS / plik
        if not sciezka.exists():
            return None
        for rekord in wspolne.czytaj_jsonl(sciezka):
            if rekord.get("danaco_id") == nr:
                return rekord.get("tresc") or rekord.get("tekst")
        return None

    # ─────────────────────────────── tezy ───────────────────────────────

    def tezy(self, nr: int) -> list[str]:
        """Treść tez orzeczenia — dokładnie tak, jak leży w składzie."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            return [
                x["teza"] for x in wspolne.postgres().pytaj(
                    f"""SELECT t.teza FROM {w('pismiennictwo')}.teza t
                        WHERE t.orzeczenie_nr = %(nr)s ORDER BY t.postac, t.id""",
                    {"nr": nr})
            ]
        db = self.sqlite()
        wynik: list[str] = []
        for w in db.execute(
                "SELECT plik, przesuniecie, dlugosc FROM teza WHERE nr = ? "
                "ORDER BY postac, id LIMIT 20", (nr,)):
            tresc = _czytaj_z_przesunieciem(w["plik"], w["przesuniecie"], w["dlugosc"])
            if tresc:
                wynik.append(tresc)
        return wynik

    # ─────────────────────────────── linie ──────────────────────────────

    def linie(self, klucz: KluczJednostki) -> tuple[list[dict], int]:
        """Linie orzecznicze przypięte do jednostki — rozdz. 9.

        Zwraca **czołówkę** i łączną liczbę linii przypiętych do jednostki.
        Decyzja 45 mówi „6–10 najbardziej dopasowanych połączeń", więc do
        odpowiedzi idzie dziesięć pierwszych po porządku miernika,
        a nie cały zbiór: po przebudowie linii (decyzja 44 — próg spadł do
        jednego cytowania) popularny przepis ma ich tysiące. `art. 138 KPA`
        ma 17 839 linii i wyciąganie ich wszystkich do pamięci przekraczało
        budżet złożenia z rozdz. 13.1 kilkunastokrotnie.

        Łączna liczba jest podana zawsze — tak samo jak przy orzeczeniach
        (rozdz. 13.2) — żeby ucięcie nie było ciche.
        """
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            jednostka_id = self._id_jednostki_pg(klucz)
            if jednostka_id is None:
                return [], 0
            parametry = {"jednostka": jednostka_id, "ile": LINII_NA_ODPOWIEDZ}
            zrodlo = (f"FROM {w('pismiennictwo')}.linia l "
                      "WHERE l.jednostka_id = %(jednostka)s")
            razem = wspolne.postgres().pytaj(
                f"SELECT count(*) AS ile {zrodlo}", parametry)[0]["ile"]
            wiersze = wspolne.postgres().pytaj(
                # Decyzje 44–45: linia powstaje z cytowania, a jej wagę niesie
                # liczba mocno dopasowanych wiązań i znacznik ugruntowania.
                # Pytanie po `jednostka_id` (nie po skrócie aktu) z tego samego
                # powodu, co przy orzeczeniach: dopiero stała pozwala wziąć
                # czołówkę z indeksu `linia_jednostka_porzadek`, zamiast sortować
                # wszystkie 17 839 linii `art. 138 KPA`, żeby oddać dziesięć.
                f"""SELECT l.nr, l.rodzaj, l.tytul, l.orzeczen, l.orzeczenie_wiodace,
                           l.pochodzenie, l.cytowan, l.wiazan_mocnych, l.ugruntowana
                    {zrodlo}
                    ORDER BY l.ugruntowana DESC, l.wiazan_mocnych DESC,
                             l.orzeczen DESC, l.nr
                    LIMIT %(ile)s""",
                parametry,
            )
            return [
                {"nr": wspolne.numer(x["nr"]), "rodzaj": x["rodzaj"],
                 "tytul": x["tytul"], "orzeczen": x["orzeczen"],
                 "pochodzenie": x["pochodzenie"], "cytowan": x["cytowan"],
                 "wiazan_mocnych": x["wiazan_mocnych"],
                 "ugruntowana": x["ugruntowana"],
                 "orzeczenie_wiodace": wspolne.numer(x["orzeczenie_wiodace"])}
                for x in wiersze
            ], int(razem)
        db = self.sqlite()
        razem = db.execute(
            "SELECT count(*) FROM linia WHERE akt_skrot = ? AND numer_norm = ?",
            (klucz.akt_skrot, klucz.numer_norm),
        ).fetchone()[0]
        return [
            {"nr": self.nr_bytu("linia", x["id"]), "id": x["id"], "rodzaj": x["rodzaj"],
             "tytul": x["tytul"],
             "autor": x["autor"], "dziedzina": x["dziedzina"], "orzeczen": x["orzeczen"],
             "orzeczenie_wiodace": wspolne.numer(x["orzeczenie_wiodace"]),
             "sciezka": x["sciezka"]}
            for x in db.execute(
                "SELECT * FROM linia WHERE akt_skrot = ? AND numer_norm = ? "
                "ORDER BY orzeczen DESC LIMIT ?",
                (klucz.akt_skrot, klucz.numer_norm, LINII_NA_ODPOWIEDZ))
        ], int(razem)

    def linie_orzeczenia(self, nr: int) -> list[dict]:
        """Linie, do których należy orzeczenie — punkt `/orzeczenia/{nr}/linia`."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            return wspolne.postgres().pytaj(
                f"""SELECT l.nr, l.rodzaj, l.tytul, l.orzeczen, l.ugruntowana,
                           lo.miernik, lo.przeslanka, lo.do_rankingu
                    FROM {w('pismiennictwo')}.linia l
                    JOIN {w('pismiennictwo')}.linia_orzeczenie lo ON lo.linia_id = l.id
                    WHERE lo.orzeczenie_nr = %(nr)s
                    ORDER BY l.ugruntowana DESC, lo.miernik DESC NULLS LAST, l.nr""",
                {"nr": nr},
            )
        db = self.sqlite()
        return [
            {"id": x["id"], "rodzaj": x["rodzaj"], "tytul": x["tytul"],
             "autor": x["autor"], "orzeczen": x["orzeczen"], "sciezka": x["sciezka"]}
            for x in db.execute(
                "SELECT l.* FROM linia l JOIN linia_orzeczenie lo ON lo.linia_id = l.id "
                "WHERE lo.nr = ?", (nr,))
        ]

    # ──────────────────────────── komentarze ────────────────────────────

    def komentarze(self, klucz: KluczJednostki) -> list[dict]:
        """Wszystkie komentarze do jednostki, w pełnej treści, stan prawny malejąco."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            jednostka_id = self._id_jednostki_pg(klucz)
            if jednostka_id is None:
                return []
            wiersze = wspolne.postgres().pytaj(
                f"""SELECT k.nr, p.tytul AS publikacja, k.autor,
                           k.stan_prawny::text AS stan_prawny, k.tresc
                    FROM {w('pismiennictwo')}.komentarz k
                    LEFT JOIN {w('pismiennictwo')}.publikacja p
                           ON p.id = k.publikacja_id
                    WHERE k.jednostka_id = %(jednostka)s
                    ORDER BY k.stan_prawny DESC NULLS LAST""",
                {"jednostka": jednostka_id},
            )
            return [
                {"nr": wspolne.numer(x["nr"]), "publikacja": x["publikacja"],
                 "autor": x["autor"], "stan_prawny": x["stan_prawny"],
                 "tresc": x["tresc"]}
                for x in wiersze
            ]
        db = self.sqlite()
        wiersze = db.execute(
            "SELECT * FROM komentarz WHERE akt_skrot = ? AND numer_norm = ? "
            "ORDER BY coalesce(stan_prawny, '') DESC",
            (klucz.akt_skrot, klucz.numer_norm),
        ).fetchall()
        return [
            {"nr": self.nr_bytu("komentarz", x["zrodlo_id"]), "id": x["id"],
             "publikacja": x["publikacja"] or x["tytul"],
             "autor": x["autor"], "stan_prawny": x["stan_prawny"],
             "kompletnosc": x["kompletnosc"], "znakow": x["znakow"],
             "tresc": x["tresc"]}
            for x in wiersze
        ]

    # ──────────────────────────── akt w całości ─────────────────────────

    def akt(self, eli: str, z_jednostkami: bool = True) -> dict | None:
        """Akt z pełnym tekstem, wersjami i jednostkami. Usługa nigdy nie skraca tekstu."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            wiersze = wspolne.postgres().pytaj(
                # W bazie rodzaj aktu nazywa się `typ` (`akty.akt`); na zewnątrz
                # zostaje nazwa `rodzaj` z rozdz. 14.1, żeby drzewo i usługa
                # mówiły o tym samym jednym słowem.
                f"""SELECT a.nr, a.eli, a.tytul, a.nazwa_potoczna,
                           a.typ AS rodzaj, a.status, t.tekst
                    FROM {w('akty')}.akt a
                    LEFT JOIN {w('akty')}.akt_tekst t ON t.akt_id = a.id
                    WHERE a.eli = %(eli)s""",
                {"eli": eli},
            )
            if not wiersze:
                return None
            x = wiersze[0]
            jednostki = wspolne.postgres().pytaj(
                f"""SELECT j.nr, j.numer_kanon, j.tytul FROM {w('akty')}.jednostka j
                    JOIN {w('akty')}.akt a ON a.id = j.akt_id
                    WHERE a.eli = %(eli)s ORDER BY j.pozycja""",
                {"eli": eli},
            ) if z_jednostkami else []
            return {
                "nr": wspolne.numer(x["nr"]), "eli": x["eli"], "tytul": x["tytul"],
                "nazwa_potoczna": x["nazwa_potoczna"], "rodzaj": x["rodzaj"],
                "status": x["status"], "tekst": x["tekst"],
                "jednostki": [
                    {"nr": wspolne.numer(j["nr"]), "numer_kanon": j["numer_kanon"],
                     "tytul": j["tytul"]} for j in jednostki
                ],
            }

        db = self.sqlite()
        wiersz = db.execute("SELECT * FROM akt WHERE eli = ?", (eli,)).fetchone()
        if wiersz is None:
            return None
        jednostki = []
        tekst_czesci: list[str] = []
        if z_jednostkami and wiersz["skrot"]:
            for j in db.execute(
                    "SELECT id, oznaczenie, tytul, numer_norm, uchylony, tekst "
                    "FROM jednostka WHERE akt_skrot = ? AND historyczna = 0 "
                    "ORDER BY pozycja", (wiersz["skrot"],)):
                jednostki.append(
                    {"nr": self.nr_bytu("jednostka", j["id"]), "id": j["id"],
                     "numer_kanon": j["oznaczenie"],
                     "tytul": j["tytul"], "uchylony": bool(j["uchylony"]),
                     "adres": f"/akty/{eli}/art-{j['numer_norm']}"}
                )
                if j["tekst"]:
                    tekst_czesci.append(j["tekst"])
        return {
            "nr": self.nr_adresu(f"/akty/{eli}"),
            "eli": wiersz["eli"],
            "skrot": wiersz["skrot"],
            "tytul": wiersz["tytul"],
            "nazwa_potoczna": wiersz["nazwa_potoczna"],
            "rodzaj": wiersz["typ"],
            "status": wiersz["status"],
            "w_mocy": bool(wiersz["w_mocy"]),
            "adres_publikacyjny": wiersz["adres_publikacyjny"],
            "dziedzina": wiersz["dziedzina"],
            "powod_braku_tekstu": wiersz["powod_braku_tekstu"],
            # Skład plikowy nie ma osobnej tabeli `akty.akt_tekst`; pełny tekst
            # jest sumą brzmień jednostek w kolejności pozycji — i tak jest
            # nazwany, żeby nie udawać, że pochodzi z innego miejsca. Tekst nie
            # jest skracany (rozdz. 13.2: usługa nigdy nie skraca tekstu aktu).
            "tekst": "\n\n".join(tekst_czesci) if tekst_czesci else None,
            "zrodlo_tekstu": ("złożony z brzmień jednostek redakcyjnych "
                              "(skład plikowy; w PostgreSQL: akty.akt_tekst)"),
            "jednostki": jednostki,
        }

    # ─────────────────────────────── kolejka ────────────────────────────

    def kolejka_aktu(self, klucz: KluczJednostki, eli: str | None = None) -> dict:
        """Ile orzeczeń powołujących **ten akt** nie ma jeszcze przepisu głównego.

        Pole `kolejka` z rozdz. 13.2 mówi agentowi, na ile komplet orzecznictwa
        przy tym przepisie jest kompletny. Liczone są pozycje kolejki ręcznej
        etapu `przepis-glowny`, które wskazały ELI tego aktu: orzeczenie powołało
        przepis tego aktu, ale jednostki nie ma w `akty.jednostka`, więc przepisu
        głównego nie dostało (`jednostka-poza-aktem`, 60 277 pozycji).

        Pozycje z powodem `bez-przepisu-glownego` (868 296) do żadnego aktu nie
        należą — mają `dane->>'eli'` puste, bo w orzeczeniu nie dało się rozwiązać
        **żadnego** powołania. Do licznika „w akcie" nie wchodzą i wchodzić nie
        mogą; poprzednia postać zapytania liczyła właśnie je, bez warunku na akt,
        i zwracała tę samą globalną liczbę przy każdej odpowiedzi — 55–67 ms na
        pełne przejście po `wspolne.kolejka_reczna` (1,69 mln wierszy).
        """
        if wspolne.tryb() == "postgresql":
            if not eli:
                return {"orzeczen_bez_przepisu_glownego_w_akcie": None,
                        "powod_braku": "nie znam ELI aktu, więc nie ma po czym liczyć"}
            if eli not in self._kolejka_aktu:
                w = wspolne.schemat
                wiersze = wspolne.postgres().pytaj(
                    f"""SELECT count(*) AS ile FROM {w('wspolne')}.kolejka_reczna k
                        WHERE k.etap = 'przepis-glowny'
                          AND k.rozstrzygnieto IS NULL
                          AND k.dane->>'eli' = %(eli)s""", {"eli": eli})
                self._kolejka_aktu[eli] = int(wiersze[0]["ile"])
            return {"orzeczen_bez_przepisu_glownego_w_akcie": self._kolejka_aktu[eli],
                    "zrodlo_licznika": "wspolne.kolejka_reczna, etap przepis-glowny"}
        # Licznik pochodzi z metryki biegu indeksu, nie z liczenia przy odsłonie —
        # przejście po 2,87 mln orzeczeń kosztowałoby rząd 300 ms na każdą
        # złożoną odpowiedź.
        if self._kolejka is None:
            wiersz = self.sqlite().execute(
                "SELECT wierszy FROM metryka WHERE etap = 'kolejka-bez-przepisu-glownego'"
            ).fetchone()
            self._kolejka = int(wiersz["wierszy"]) if wiersz else -1
        return {
            "orzeczen_bez_przepisu_glownego": self._kolejka,
            "zrodlo_licznika": "metryka biegu indeksu usługi",
        }


# ───────────────────────────── funkcje pomocnicze ───────────────────────────


def _czytaj_z_przesunieciem(nazwa_pliku: str, przesuniecie: int,
                            dlugosc: int) -> str | None:
    """Czyta jeden rekord tezy wprost z pliku źródłowego po przesunięciu bajtowym."""
    katalog = wspolne.ZRODLA / "tezy"
    sciezka = katalog / nazwa_pliku
    if not sciezka.exists():
        return None
    with sciezka.open("rb") as plik:
        plik.seek(przesuniecie)
        surowy = plik.read(dlugosc)
    try:
        rekord = json.loads(surowy)
    except json.JSONDecodeError:
        return None
    return rekord.get("teza")


# ───────────────────────────────── złożenie ─────────────────────────────────


def zloz(sklad: Sklad, klucz: KluczJednostki, stan_na: str | None = None,
         od_nr: int | None = None, orzeczen: int = ORZECZEN_NA_STRONE) -> dict | None:
    """Obiekt o kształcie z rozdz. 13.2 dla jednej jednostki."""
    przepis = sklad.jednostka(klucz, stan_na)
    if przepis is None:
        return None
    klucz_pelny = KluczJednostki(
        akt_skrot=klucz.akt_skrot or przepis.get("akt", {}).get("skrot"),
        numer_norm=klucz.numer_norm
                   or rz.norm_jednostka(_numer_z_oznaczenia(przepis["numer_kanon"])),
        id=klucz.id,
        eli=klucz.eli or przepis.get("akt", {}).get("eli"),
    )
    strona, razem = sklad.orzeczenia_po_przepisie(klucz_pelny, od_nr, orzeczen)
    linie, linii_razem = sklad.linie(klucz_pelny)
    return {
        "przepis": przepis,
        "orzeczenia": strona,
        "orzeczen_razem": razem,
        "orzeczen_nastepna_strona": strona[-1]["nr"] if len(strona) == orzeczen else None,
        "linie": linie,
        "linii_razem": linii_razem,
        "komentarze": sklad.komentarze(klucz_pelny),
        "kolejka": sklad.kolejka_aktu(klucz_pelny, przepis.get("akt", {}).get("eli")),
        "zrodlo_danych": wspolne.tryb(),
    }


def _numer_z_oznaczenia(oznaczenie: str | None) -> str:
    import re

    # Indeks górny należy do numeru: „Art. 385¹” to 385^1, nie art. 385 (07.10.2026).
    m = re.search(r"(?:art\.?|§)\s*([0-9]+[a-z]*(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+|\^\d+|\[\d+\])?)", oznaczenie or "", re.IGNORECASE)
    return m.group(1) if m else ""


if __name__ == "__main__":
    sklad = Sklad()
    klucz = KluczJednostki("KC", "415")
    if len(sys.argv) > 2:
        klucz = KluczJednostki(sys.argv[1], rz.norm_jednostka(sys.argv[2]))
    wynik = zloz(sklad, klucz)
    if wynik is None:
        print("brak jednostki w składzie")
    else:
        print(json.dumps(wynik, ensure_ascii=False, indent=1)[:4000])
