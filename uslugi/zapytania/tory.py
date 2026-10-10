#!/usr/bin/env python3
"""Trzy tory wyszukiwania z rozdz. 13.1 — dosłowny, pełnotekstowy, wektorowy.

Każdy tor zwraca listę `Trafienie` uporządkowaną malejąco po własnej mierze.
Miary torów są nieporównywalne (1,0 dosłownego, BM25 pełnotekstowego, cosinus
wektorowego) i nigdy nie są dodawane — składa je wyłącznie RRF z `rrf.py`,
po rangach.

  TOR DOSŁOWNY        klucz (skrót aktu, numer jednostki), sygnatura, numer
                      DanacoLex, ELI; indeks w pamięci; rząd 0,5 ms
  TOR PEŁNOTEKSTOWY   PostgreSQL: GIN po `to_tsvector('polish', …)` wg rozdz. 11
                      pliki: odwrócony indeks etykiet w pamięci, miara BM25
  TOR WEKTOROWY       etykieta → BGE-M3 → Qdrant `lex_przepisy` / `lex_akty`
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import requests

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz
from uslugi.zapytania import skroty

# Sprawy łączone w jednej sygnaturze: KIO rozdziela je kreską, TSUE spójnikiem
# „i" (w `sygnatura_norm` „I") albo samą spacją przed kolejnym „C-".
# Klucz API Qdranta (nagłówek api-key): zmienna LEX_QDRANT_KLUCZ albo wiersz QDRANT__SERVICE__API_KEY= z pliku
# LEX_QDRANT_KLUCZ_PLIK (domyślnie /danaco-server/danaco-config/secrets/danaco-lex/qdrant.env, ten sam plik czyta kontener). Brak klucza = bez nagłówka.
PLIK_KLUCZA_QDRANT = Path(os.environ.get("LEX_QDRANT_KLUCZ_PLIK", "/danaco-server/danaco-config/secrets/danaco-lex/qdrant.env"))


def naglowki_qdrant() -> dict[str, str]:
    klucz = os.environ.get("LEX_QDRANT_KLUCZ", "")
    if not klucz:
        try:
            for wiersz in PLIK_KLUCZA_QDRANT.read_text(encoding="utf-8").splitlines():
                if wiersz.startswith("QDRANT__SERVICE__API_KEY="):
                    klucz = wiersz.split("=", 1)[1].strip()
        except OSError:
            klucz = ""
    return {"api-key": klucz} if klucz else {}


RX_SYGNATURA_LACZONA = re.compile(r"^(?:KIO(?:/[A-Z]{1,3})? |[CTF]-)\d")
RX_CZLONY_SPRAW_LACZONYCH = re.compile(r"\s*\|\s*|\s+I\s+(?=[CTF]-\d)|\s+(?=[CTF]-\d)")

RE_OZNACZENIE_NUMER = re.compile(r"^\s*(?:art\.?|§)\s*([0-9]+[a-z]*[⁰¹²³⁴⁵⁶⁷⁸⁹]*)", re.IGNORECASE)
# `akty.jednostka.numer_kanon` przechowuje indeks górny spłaszczony („art. 393³" → „3933"),
# więc etykieta „Art. 685¹" musi dać „6851", inaczej zleje się z art. 685.
INDEKS_GORNY = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def numer_z_oznaczenia(oznaczenie: str | None) -> str | None:
    """„Art. 117" → „117", „art. 243 UKom" → „243", „§ 5a" → „5a".

    Ładunek punktów `lex_przepisy` z etykiet v2 nie niesie `numer_kanon`, tylko
    oznaczenie — a złączenie torów potrzebuje numeru, żeby rozpoznać tę samą
    jednostkę w wyniku wektorowym i pełnotekstowym.
    """
    if not oznaczenie:
        return None
    dop = RE_OZNACZENIE_NUMER.match(oznaczenie)
    return dop.group(1).lower().translate(INDEKS_GORNY) if dop else None


# Formuła identyfikacyjna na początku tytułu aktu — ta sama reguła, którą
# `baza/wektory/buduj_etykiety_v2.py` składa etykiety wektorów, żeby wszystkie tory
# pokazywały jednostkę jednakowo: „Art. 415 · Kodeks cywilny · …".
RE_FORMULA_AKTU = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie)"
    r"(?:\s+[^,]{0,80}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*",
    re.IGNORECASE)


def nazwa_aktu(tytul: str | None, typ: str | None = None) -> str:
    bez = RE_FORMULA_AKTU.sub("", tytul or "").strip().rstrip(".").strip()
    if bez.lower().startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    if bez.lower().startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def etykieta_jednostki(x: dict) -> str:
    """Etykieta jednostki z wiersza PostgreSQL w postaci etykiet wektorowych.

    Tor dosłowny i pełnotekstowy pokazywały dotąd „415 · KC · " — bez nazwy aktu
    i bez tytułu jednostki. Pomiar rozdz. 13 porównuje pozycję 1 z „Art. 415 …
    Kodeks cywilny" i liczył to jako chybienie, choć jednostka była właściwa.
    """
    przedrostek = "§" if x.get("poziom") == "par" else "Art."
    nazwa = nazwa_aktu(x.get("tytul_aktu"), x.get("typ_aktu")) or (x.get("skrot") or "")
    if len(nazwa) > 120:
        nazwa = nazwa[:120].rsplit(" ", 1)[0]
    tytul = " ".join((x.get("tytul") or "").split())[:150]
    return " · ".join(c for c in (f"{przedrostek} {adres_jednostki(x['numer_kanon'])}",
                                  nazwa, tytul) if c)


def adres_jednostki(numer_kanon: str) -> str:
    """Numer kanoniczny → adres, jak pisze go prawnik.

    Podjednostki niosą numer złożony (`59_ust4`, `6_ust1_pkt2`), bo tak wygląda
    klucz w składzie. W etykiecie ma stać „59 ust. 4", a nie klucz bazy.
    """
    czlony = (numer_kanon or "").split("_")
    wynik = czlony[:1]
    for czlon in czlony[1:]:
        for przyrostek in ("ust", "pkt", "lit"):
            if czlon.startswith(przyrostek):
                wynik.append(f"{przyrostek}. {czlon[len(przyrostek):]}")
                break
        else:
            wynik.append(czlon)
    return " ".join(wynik)


def _numery_adresu(r) -> list[str]:
    """Numery kanoniczne adresu od najgłębszego do artykułu.

    „art. 6 ust. 2 pkt 3" → `['6_ust2_pkt3', '6_ust2', '6']`. Kolejność jest
    kolejnością szczegółowości; pierwszy obecny w składzie rozstrzyga.
    """
    podstawa = r.jednostka
    if not podstawa:
        return []
    kolejne = []
    if r.ustep and r.punkt:
        kolejne.append(f"{podstawa}_ust{r.ustep}_pkt{r.punkt}")
    if r.ustep:
        kolejne.append(f"{podstawa}_ust{r.ustep}")
    if r.punkt:
        # Punkt bywa podpięty wprost pod artykuł, gdy ustępów w nim nie ma.
        kolejne.append(f"{podstawa}_pkt{r.punkt}")
    kolejne.append(podstawa)
    return kolejne


@dataclass
class Trafienie:
    """Jedna jednostka (przepis) albo akt z jednego toru."""

    id: int | None
    etykieta: str
    tor: str
    miara: float
    akt_skrot: str | None = None
    eli: str | None = None
    oznaczenie: str | None = None
    rodzaj: str = "jednostka"  # jednostka · akt · orzeczenie
    nr: int | None = None
    dodatkowe: dict = field(default_factory=dict)
    numer_kanon: str | None = None

    @property
    def klucz(self) -> str:
        """Tożsamość na potrzeby złączenia — ten sam byt z różnych torów to jeden klucz.

        Jednostka ma klucz (ELI, numer kanoniczny), bo tory nie mówią o niej tym
        samym identyfikatorem: wektorowy zwraca identyfikator punktu Qdranta
        (dawne `artykuly.id`, bez numeru DanacoLex), pełnotekstowy i dosłowny —
        `akty.jednostka.id` z numerem. Klucz po `nr` rozdzielał art. 117 k.c.
        z obu torów na dwie pozycje wyniku.
        """
        if self.rodzaj == "jednostka" and self.eli and self.numer_kanon:
            # `numer_kanon` w bazie ma dwie postaci indeksu górnego — „449^9" (k.c.)
            # i spłaszczoną „3933" (k.p.c.) — a etykieta wektorowa pisze „449⁹".
            # Do klucza wszystko sprowadzamy do cyfr bez daszka.
            numer = self.numer_kanon.replace("^", "").translate(INDEKS_GORNY).lower()
            return f"jednostka:{self.eli}:{numer}"
        if self.nr is not None:
            return f"nr:{self.nr}"
        if self.rodzaj == "akt":
            return f"akt:{self.eli}"
        return f"{self.rodzaj}:{self.id}"

    def jako_json(self) -> dict:
        return {
            "id": self.id,
            "nr": wspolne.numer(self.nr) if self.nr is not None else None,
            "rodzaj": self.rodzaj,
            "etykieta": self.etykieta,
            "akt": self.akt_skrot,
            "eli": self.eli,
            "oznaczenie": self.oznaczenie,
            "tor": self.tor,
            "miara": round(self.miara, 4),
        }


# ─────────────────────────────── tor dosłowny ───────────────────────────────


def liczebnik(n: int, jeden: str, kilka: str, wiele: str) -> str:
    """„1 orzeczenie", „3 orzeczenia", „12 orzeczeń" — polska forma po liczebniku."""
    if n == 1:
        forma = jeden
    elif n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        forma = kilka
    else:
        forma = wiele
    return f"{n} {forma}"


class TorDoslowny:
    """Zapytania adresowane. Pomiar z 15.09.2026: 4/4 (zrzut zdjęty 21.09).

    Indeks dosłowny buduje `uslugi/zapytania/tory.py --buduj` (55 164 klucze).
    Indeksy sygnatur i numerów DanacoLex wracają z nowym silnikiem — budowanie
    indeksu przejściowego zdjęto 21.09.2026 (dane z PostgreSQL).
    """

    def __init__(self) -> None:
        self._indeks: dict[str, list] | None = None
        self._sygnatury: dict[str, list] | None = None
        self._eli_skrot: dict[str, str] | None = None
        self._zamek = threading.Lock()

    # Ładowanie leniwe: usługa wstaje od razu, indeks wchodzi przy pierwszym pytaniu.
    def _zaladuj(self) -> None:
        if self._indeks is not None:
            return
        with self._zamek:
            if self._indeks is not None:
                return
            self._indeks = wspolne.wczytaj_json(wspolne.P_INDEKS_DOSLOWNY, {}) or {}
            self._sygnatury = wspolne.wczytaj_json(
                wspolne.INDEKSY / "sygnatury.json", {}
            ) or {}
            skrot_eli = wspolne.wczytaj_json(wspolne.P_SKROT_ELI, {}) or {}
            self._eli_skrot = {eli: skrot for skrot, eli in skrot_eli.items()}

    @property
    def gotowy(self) -> bool:
        return wspolne.P_INDEKS_DOSLOWNY.exists()

    def szukaj(self, r: rz.Rozbior, ile: int = 10) -> list[Trafienie]:
        if wspolne.tryb() == "postgresql":
            return self._szukaj_pg(r, ile)
        return self._szukaj_pliki(r, ile)

    # — PostgreSQL —

    def _szukaj_pg(self, r: rz.Rozbior, ile: int) -> list[Trafienie]:
        pg = wspolne.postgres()
        w = wspolne.schemat
        if r.rodzaj == "numer":
            wiersze = pg.pytaj(
                f"SELECT i.nr, i.rodzaj, i.adres_trwaly, i.etykieta "
                f"FROM {w('wspolne')}.indeks i WHERE i.nr = %(nr)s",
                {"nr": r.numer},
            )
            return [
                Trafienie(None, x["adres_trwaly"], "dosłowny", 1.0,
                          rodzaj=x["rodzaj"], nr=x["nr"])
                for x in wiersze
            ]
        if r.rodzaj == "przepis":
            # Skrót z zapytania („ppsa") sprowadzamy do ELI, zanim spytamy bazę.
            # `akty.akt.skrot` trzyma postać kodową („PPSA"), a porównanie w SQL
            # jest wrażliwe na wielkość liter — bez rozwiązania małymi literami
            # rozwiązywało się 15 skrótów z 964, a reszta spadała po cichu na
            # tor wektorowy i oddawała cudzy przepis (rozdz. 13.1 § trafność).
            eli, skrot = r.eli, r.akt_skrot
            if not eli and skrot:
                rozwiazany = skroty.rozwiaz(skrot)
                if rozwiazany is not None and rozwiazany.eli:
                    # ELI jest tożsamością; skrót już nie filtruje, bo akt
                    # wskazany poprawką v3 skrótu w kolumnie `skrot` nie nosi.
                    eli, skrot = rozwiazany.eli, None
            # Adres bywa głębszy niż artykuł: „art. 6 ust. 2 pkt 3". Pytamy o
            # wszystkie stopnie naraz, od najgłębszego, i zwracamy ten
            # najgłębszy, który w składzie jest — artykuł zostaje odpowiedzią
            # zapasową, a nie odpowiedzią pierwszą.
            numery = _numery_adresu(r)
            wiersze = pg.pytaj(
                f"""SELECT j.id, j.nr, j.numer_kanon, j.tytul, j.poziom, a.eli, a.skrot,
                           a.tytul AS tytul_aktu, a.typ AS typ_aktu
                    FROM {w('akty')}.jednostka j
                    JOIN {w('akty')}.akt a ON a.id = j.akt_id
                    WHERE (%(eli)s::text IS NULL OR a.eli = %(eli)s)
                      AND (%(skrot)s::text IS NULL OR a.skrot = %(skrot)s)
                      AND j.numer_kanon = ANY(%(numery)s)
                    ORDER BY array_position(%(numery)s::text[], j.numer_kanon)
                    LIMIT %(ile)s""",
                {"eli": eli, "skrot": skrot, "numery": numery, "ile": ile},
            )
            return [
                Trafienie(x["id"], etykieta_jednostki(x),
                          "dosłowny", 1.0, akt_skrot=x["skrot"], eli=x["eli"],
                          oznaczenie=x["numer_kanon"], nr=x["nr"],
                          numer_kanon=x["numer_kanon"])
                for x in wiersze
            ]
        if r.rodzaj == "sygnatura":
            return self._sygnatura_pg(pg, w, r, ile)
        if r.rodzaj == "eli":
            wiersze = pg.pytaj(
                f"""SELECT a.nr, a.eli, a.tytul FROM {w('akty')}.akt a
                    WHERE a.eli = %(eli)s""",
                {"eli": r.eli},
            )
            return [
                Trafienie(None, x["tytul"], "dosłowny", 1.0, rodzaj="akt",
                          eli=x["eli"], nr=x["nr"])
                for x in wiersze
            ]
        return []

    # Szczebel sądu z `wspolne.sad` dla organu ze wskazówki — orzeczenia sądów
    # powszechnych mają w bazie często organ „powszechny" albo „inny".
    SZCZEBEL_ORGANU = {"SA": "apelacyjny", "SO": "okregowy", "SR": "rejonowy",
                       "WSA": "wojewodzki", "SN": "najwyzszy", "NSA": "najwyzszy"}

    def _sygnatura_pg(self, pg, w, r: rz.Rozbior, ile: int) -> list[Trafienie]:
        """Orzeczenia o sygnaturze z zapytania — równość z `sygnatura_norm`.

        `sygnatura_norm` jest w bazie pisana wersalikami bez polskich znaków
        („III AUA 943/18", „I SA/LD 917/01"), a zapytanie przychodzi tak, jak je
        wpisano („sygn. akt III AUa 943/18"). Klucze sprowadzamy do postaci
        z bazy i porównujemy równością — `lower()` albo ILIKE na 2,87 mln
        wierszy nie wezmą indeksu `orzeczenie_sygnatura_norm_idx`.

        Tę samą sygnaturę nosi czasem kilkadziesiąt spraw różnych sądów
        („I C 474/14", do 79 wierszy na klucz), więc pobieramy wszystkie
        i porządkujemy według wskazówek z ramy cytatu (data, organ,
        miejscowość), a w etykiecie pokazujemy sąd, nie kategorię organu.
        """
        tekst = r.tekst or r.sygnatura or ""
        klucze = rz.klucze_sygnatury(tekst)
        if not klucze:
            return []
        wiersze = self._orzeczenia_po_kluczach(pg, w, klucze)
        if not wiersze and RX_SYGNATURA_LACZONA.match(klucze[0]):
            wiersze = self._sygnatura_w_sprawach_laczonych(pg, w, klucze[0], ile)
        if not wiersze:
            # Lista sygnatur wklejona z uzasadnienia: pytamy o każdą sprawę.
            czlony = rz.czlony_sygnatury(tekst)
            if czlony:
                klucze = czlony
                wiersze = self._orzeczenia_po_kluczach(pg, w, czlony)
        if not wiersze:
            return []

        wsk = r.wskazowki or {}
        pozycja_klucza = {k: i for i, k in enumerate(klucze)}

        def zgodnosc(x: dict) -> int:
            punkty = 0
            data = str(x.get("data") or "")
            if wsk.get("data") and data == wsk["data"]:
                punkty += 4
            elif wsk.get("rok") and data[:4] == str(wsk["rok"]):
                punkty += 2
            organ = wsk.get("organ")
            if organ and (x["organ"] == organ or (
                    x.get("szczebel") and x["szczebel"] == self.SZCZEBEL_ORGANU.get(organ)
                    and x["organ"] in ("powszechny", "inny"))):
                punkty += 2
            if wsk.get("miejsce") and wsk["miejsce"] in rz.klucz_sygnatury(x.get("sad") or ""):
                punkty += 1
            return punkty

        # SQL oddaje oryginały przed duplikatami i od najnowszej daty; sortowanie
        # jest stabilne, więc ten porządek zostaje wewnątrz równych ocen.
        wiersze = sorted(wiersze, key=lambda x: (-zgodnosc(x),
                                                  pozycja_klucza.get(x["sygnatura_norm"], len(klucze)),
                                                  bool(x["duplikat"])))
        orzeczen = len({x["nr"] for x in wiersze})
        sadow = len({x.get("sad") or x["organ"] for x in wiersze})
        if orzeczen > ile:
            r.uwagi.append(
                f"sygnaturę „{r.sygnatura}” nosi {liczebnik(orzeczen, 'orzeczenie', 'orzeczenia', 'orzeczeń')}"
                f" ({liczebnik(sadow, 'sąd', 'sądy', 'sądów')}); pokazano {ile} — "
                "dopisz do zapytania sąd albo datę orzeczenia")
        elif sadow > 1:
            r.uwagi.append(
                f"sygnaturę „{r.sygnatura}” nosi {liczebnik(orzeczen, 'orzeczenie', 'orzeczenia', 'orzeczeń')}"
                f" z {sadow} różnych sądów — sąd i data są w etykiecie")
        pelna = (4 if wsk.get("data") else 2 if wsk.get("rok") else 0) + \
            (2 if wsk.get("organ") else 0) + (1 if wsk.get("miejsce") else 0)
        if pelna and zgodnosc(wiersze[0]) < pelna:
            r.uwagi.append(
                f"żadne orzeczenie o sygnaturze „{r.sygnatura}” nie zgadza się ze wszystkimi "
                f"wskazówkami zapytania ({', '.join(f'{k}: {v}' for k, v in wsk.items())})")
        return [
            Trafienie(None, " · ".join(c for c in (
                rz.sygnatura_do_etykiety(x["sygnatura"], x["sygnatura_norm"]),
                x.get("sad") or x["organ"], str(x["data"]) if x.get("data") else "") if c),
                      "dosłowny", 1.0, rodzaj="orzeczenie", nr=x["nr"])
            for x in wiersze[:ile]
        ]

    @staticmethod
    def _orzeczenia_po_kluczach(pg, w, klucze: list[str]) -> list[dict]:
        """Wszystkie orzeczenia o `sygnatura_norm` z listy — z nazwą i szczeblem sądu.

        Klucze idą jako parametry skalarne, bo droga przez psql nie przenosi
        tablic. Na klucz przypada najwyżej 79 wierszy (15.09.2026), więc
        ograniczenie 500 nie tnie żadnej sygnatury.
        """
        parametry = {f"k{i}": k for i, k in enumerate(klucze[:20])}
        lista = ", ".join(f"%({n})s" for n in parametry)
        return pg.pytaj(
            f"""SELECT o.nr, o.sygnatura, o.sygnatura_norm, o.organ,
                       o.data_orzeczenia::text AS data, o.duplikat_do IS NOT NULL AS duplikat,
                       s.nazwa AS sad, s.szczebel
                FROM {w('orzecznictwo')}.orzeczenie o
                LEFT JOIN {w('wspolne')}.sad s ON s.id = o.sad_id
                WHERE o.sygnatura_norm IN ({lista})
                ORDER BY o.duplikat_do IS NOT NULL, o.data_orzeczenia DESC NULLS LAST, o.nr
                LIMIT 500""",
            parametry,
        )

    @staticmethod
    def _sygnatura_w_sprawach_laczonych(pg, w, klucz: str, ile: int) -> list[dict]:
        """Jedna sygnatura z postanowienia wydanego w sprawach łączonych.

        KIO i TSUE zapisują sprawy łączone jedną sygnaturą („KIO 2991/26|KIO
        3021/26", „C-621/10 I C-129/11"), więc „KIO 3021/26" nie trafia
        równością. Indeks trigramowy zawęża kandydatów (kilka ms), a o trafieniu
        rozstrzyga dopiero równość z całym członem listy — „KIO 302/26" nie
        może trafić w „KIO 3021/26".
        """
        wiersze = pg.pytaj(
            f"""SELECT o.nr, o.sygnatura, o.sygnatura_norm, o.organ,
                       o.data_orzeczenia::text AS data, o.duplikat_do IS NOT NULL AS duplikat,
                       s.nazwa AS sad, s.szczebel
                FROM {w('orzecznictwo')}.orzeczenie o
                LEFT JOIN {w('wspolne')}.sad s ON s.id = o.sad_id
                WHERE o.sygnatura_norm LIKE %(wzor)s
                ORDER BY o.duplikat_do IS NOT NULL, o.data_orzeczenia DESC NULLS LAST, o.nr
                LIMIT 200""",
            {"wzor": "%" + klucz.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"},
        )
        return [x for x in wiersze
                if klucz in RX_CZLONY_SPRAW_LACZONYCH.split(x["sygnatura_norm"] or "")][:ile]

    # — pliki —

    def _szukaj_pliki(self, r: rz.Rozbior, ile: int) -> list[Trafienie]:
        self._zaladuj()
        assert self._indeks is not None and self._sygnatury is not None

        if r.rodzaj == "numer":
            wpis = self._sygnatury.get(f"nr:{r.numer}")
            if wpis:
                return [Trafienie(None, wpis[0]["etykieta"], "dosłowny", 1.0,
                                  rodzaj="orzeczenie", nr=r.numer)]
            return []

        if r.rodzaj == "sygnatura":
            # Klucze indeksu plikowego są pisane małymi literami; ta sama
            # normalizacja co w PostgreSQL, a na końcu dawna postać klucza.
            klucze = [k.lower() for k in rz.klucze_sygnatury(r.tekst or r.sygnatura or "")]
            klucze.append(rz.norm_sygnatura(r.sygnatura or "").lower())
            for klucz in dict.fromkeys(klucze):
                wpisy = self._sygnatury.get(f"syg:{klucz}", [])
                if wpisy:
                    return [
                        Trafienie(None, t["etykieta"], "dosłowny", 1.0,
                                  rodzaj="orzeczenie", nr=t.get("nr"))
                        for t in wpisy[:ile]
                    ]
            return []

        if r.rodzaj == "eli":
            assert self._eli_skrot is not None
            skrot = self._eli_skrot.get(r.eli or "")
            return [Trafienie(None, r.eli or "", "dosłowny", 1.0, rodzaj="akt",
                              eli=r.eli, akt_skrot=skrot)]

        if r.rodzaj == "przepis":
            kandydaci: list[str] = []
            if r.akt_skrot:
                kandydaci.append(r.akt_skrot)
                # Ta sama droga, co w PostgreSQL: „ppsa" → `PPSA`. Indeks
                # plikowy trzyma klucze po skrócie, więc bierzemy stąd postać
                # kodową, a nie ELI.
                rozwiazany = skroty.rozwiaz(r.akt_skrot)
                if (rozwiazany is not None and rozwiazany.skrot
                        and rozwiazany.skrot not in kandydaci):
                    kandydaci.append(rozwiazany.skrot)
            if r.eli:
                assert self._eli_skrot is not None
                z_eli = self._eli_skrot.get(r.eli)
                if z_eli and z_eli not in kandydaci:
                    kandydaci.append(z_eli)
            trafienia: list[Trafienie] = []
            for skrot in kandydaci:
                for t in self._indeks.get(f"{skrot.lower()}|{r.jednostka}", []):
                    trafienia.append(
                        Trafienie(t["id"], t["etykieta"], "dosłowny", 1.0,
                                  akt_skrot=skrot, oznaczenie=f"art. {r.jednostka}")
                    )
            return trafienia[:ile]
        return []


# ─────────────────────── tor pełnotekstowy — zdjęty ─────────────────────────
#
# Klasa `TorPelnotekstowy` (dopasowanie po słowach: GIN nad `to_tsvector('polski')`)
# została usunięta 18.09.2026 decyzją Operatora, razem z indeksami GIN, kolumną
# `akty.brzmienie.tsv` i wyzwalaczem `brzmienie_tsv_odswiez`.
#
# Powód jest zmierzony, nie uznaniowy (`kontrola/wskaznik/ABLACJA-TOROW-20260915.json`,
# n=149): na pytaniach opisowych sam tor pełnotekstowy trafia na pozycji 1 w 4,7 %
# przypadków wobec 26,8 % dla samego wektora, a dołożony do wektora OBNIŻA pierwszą
# pozycję z 0,268 do 0,235. Wygrywał wyłącznie na zapytaniach adresowych — a te
# w obecnej koncepcji obsługuje tor dosłowny i numer DanacoLex, nie przegląd treści.
#
# NIE PRZYWRACAĆ. Pełny zapis rozstrzygnięcia wraz z liczbami:
# `dokumentacja/WYSZUKIWANIE-ZALOZENIA-OPERATORA.md`, rozdział „Tor pełnotekstowy
# zdjęty".


# ───────────────────────────── tor wektorowy ────────────────────────────────


class TorWektorowy:
    """Znaczenie, nie słowa. Kolekcje `lex_przepisy` i `lex_akty` w Qdrant.

    Pomiar z KONTROLA.md: opisowe 5/6 na pozycji 1, adresowane 0/4 — dlatego
    plan kieruje adresowane do toru dosłownego i wektor je pomija.
    """

    # Pomiar 15.09: tor wektorowy zjadał 420–910 ms zapytania opisowego, z czego
    # Qdrant tylko 6–10 ms — resztę brało zanurzenie zapytania na procesorze.
    # Przyczyną było rozproszenie jednego krótkiego zdania na wszystkie 12 wątków
    # obciążonej maszyny: 12 wątków 1 218–1 451 ms, 8 wątków 119 ms, 4 wątki 112 ms,
    # 2 wątki 199 ms. Zapytanie ma 128 tokenów — synchronizacja kosztuje więcej
    # niż sam rachunek, więc wątki ograniczamy do czterech.
    WATKI_ZANURZENIA = 4
    # Agent pyta seriami o to samo zagadnienie, a bufor zdejmuje z powtórek nawet
    # te 112 ms.
    POJEMNOSC_BUFORA = 512

    def __init__(self) -> None:
        self._model = None
        self._zamek = threading.Lock()
        self._bufor: OrderedDict[str, list[float]] = OrderedDict()
        self._zamek_bufora = threading.Lock()
        self.trafien_bufora = 0
        self.chybien_bufora = 0

    def _zanurz(self, zapytanie: str) -> list[float]:
        klucz = " ".join(zapytanie.lower().split())
        with self._zamek_bufora:
            if klucz in self._bufor:
                self._bufor.move_to_end(klucz)
                self.trafien_bufora += 1
                return self._bufor[klucz]
        model = self._zaladuj()
        import torch

        with torch.inference_mode():
            wektor = model.encode([zapytanie],
                                  normalize_embeddings=True)[0].tolist()
        with self._zamek_bufora:
            self.chybien_bufora += 1
            self._bufor[klucz] = wektor
            while len(self._bufor) > self.POJEMNOSC_BUFORA:
                self._bufor.popitem(last=False)
        return wektor

    def _zaladuj(self):
        if self._model is None:
            with self._zamek:
                if self._model is None:
                    import torch
                    from sentence_transformers import SentenceTransformer

                    # Ograniczenie ustawiamy raz, przy wczytaniu modelu — patrz
                    # komentarz przy `WATKI_ZANURZENIA`. Nie podnosimy go z powrotem:
                    # usługa liczy pojedyncze zapytania, nie wsady.
                    if torch.get_num_threads() > self.WATKI_ZANURZENIA:
                        torch.set_num_threads(self.WATKI_ZANURZENIA)
                    model = SentenceTransformer(wspolne.MODEL_ZANURZEN, device="cpu")
                    model.max_seq_length = 128
                    self._model = model
        return self._model

    @property
    def gotowy(self) -> bool:
        try:
            odpowiedz = requests.get(f"{wspolne.QDRANT}/collections", headers=naglowki_qdrant(), timeout=3)
            return odpowiedz.status_code == 200
        except requests.RequestException:
            return False

    def szukaj(self, zapytanie: str, kolekcja: str = "lex_przepisy",
               ile: int = 10) -> list[Trafienie]:
        wektor = self._zanurz(zapytanie)
        odpowiedz = requests.post(
            f"{wspolne.QDRANT}/collections/{kolekcja}/points/search",
            json={"vector": wektor, "limit": ile, "with_payload": True},
            headers=naglowki_qdrant(),
            timeout=60,
        )
        if odpowiedz.status_code != 200:
            raise RuntimeError(f"Qdrant {kolekcja}: {odpowiedz.status_code} "
                               f"{odpowiedz.text[:200]}")
        wynik = []
        for punkt in odpowiedz.json().get("result", []):
            ladunek = punkt.get("payload") or {}
            wynik.append(
                Trafienie(
                    punkt.get("id"),
                    ladunek.get("etykieta", ""),
                    "wektorowy",
                    float(punkt.get("score", 0.0)),
                    akt_skrot=ladunek.get("akt"),
                    eli=ladunek.get("eli"),
                    oznaczenie=ladunek.get("oznaczenie"),
                    rodzaj="akt" if kolekcja == "lex_akty" else "jednostka",
                    numer_kanon=ladunek.get("numer_kanon")
                    or numer_z_oznaczenia(ladunek.get("oznaczenie")),
                )
            )
        return wynik


if __name__ == "__main__":
    zapytanie = sys.argv[1] if len(sys.argv) > 1 else "przedawnienie roszczeń majątkowych"
    r = rz.rozbierz(zapytanie)
    print(f"rozbiór: {json.dumps(r.jako_json(), ensure_ascii=False)}")
    for nazwa, trafienia in (
        ("dosłowny", TorDoslowny().szukaj(r, 5)),
    ):
        print(f"\n— {nazwa} —")
        for i, t in enumerate(trafienia, 1):
            print(f"{i:2d}. [{t.miara:.3f}] {t.etykieta[:120]}")
