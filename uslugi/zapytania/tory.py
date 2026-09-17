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

import os
import json
import math
import re
import sys
import threading
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import requests

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz
from uslugi.zapytania import skroty


# Sprawy łączone w jednej sygnaturze: KIO rozdziela je kreską, TSUE spójnikiem
# „i" (w `sygnatura_norm` „I") albo samą spacją przed kolejnym „C-".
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
    """Zapytania adresowane. Pomiar z `zrodla/wyciag/wektory/KONTROLA.md`: 4/4.

    Indeks dosłowny buduje `uslugi/zapytania/tory.py --buduj` (55 164 klucze).
    Indeksy sygnatur i numerów DanacoLex buduje `uslugi/zapytania/buduj_indeksy.py`.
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


# ───────────────────────────── tor pełnotekstowy ────────────────────────────

RX_TOKEN = re.compile(r"[0-9a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ]+")
# Słowa bez mocy rozróżniającej — nie wnoszą nic do dopasowania, a psują miarę.
NIEISTOTNE = {
    "i", "w", "z", "na", "do", "o", "od", "po", "za", "przez", "dla", "przy",
    "oraz", "albo", "lub", "a", "u", "ze", "we", "nie", "się", "jest", "są",
    "art", "ust", "pkt", "par", "lit", "to", "co", "czy", "jak", "ten", "tego",
}


def tokeny(tekst: str) -> list[str]:
    """Podział na tokeny z prostym skróceniem fleksji.

    W trybie plikowym nie ma słownika polskiego, więc wyraz dłuższy niż sześć
    znaków jest ucinany do sześciu — „przedawnienie", „przedawnienia",
    „przedawnieniu" dają ten sam token. To namiastka, nie odmiana: w trybie
    PostgreSQL zastępuje ją `to_tsvector('polski', …)` z rozdz. 11.
    """
    wynik = []
    for surowy in RX_TOKEN.findall((tekst or "").lower()):
        if surowy in NIEISTOTNE or len(surowy) < 2:
            continue
        wynik.append(surowy[:6] if len(surowy) > 6 and not surowy.isdigit() else surowy)
    return wynik


class TorPelnotekstowy:
    """Dopasowanie po słowach. Dwie drogi, ta sama umowa wyjścia.

    PostgreSQL — `GIN` po `to_tsvector('polski', …)` na brzmieniach, tezach
    i orzeczeniach, wg rozdz. 11 planu; to jest droga docelowa.
    Pliki — odwrócony indeks po etykietach przepisów z BM25. Etykieta niesie
    numer, nazwę aktu i tytuł jednostki, więc pokrywa zapytanie o nazwę
    instytucji prawnej, ale nie pokrywa pełnego brzmienia. Dopóki PostgreSQL
    nie stanie, tor jest **częściowy** i mówi to o sobie polem `pelnia`.
    """

    K1 = 1.2
    B = 0.75

    def __init__(self) -> None:
        self._postings: dict[str, list[tuple[int, int]]] | None = None
        self._rekordy: list[dict] = []
        self._dlugosci: list[int] = []
        self._srednia: float = 0.0
        self._zamek = threading.Lock()

    @property
    def pelnia(self) -> str:
        if wspolne.tryb() == "postgresql":
            return "pełny — brzmienia, tezy i orzeczenia w PostgreSQL"
        return "częściowy — etykiety przepisów, bez brzmień (PostgreSQL nie stoi)"

    def _zaladuj(self) -> None:
        if self._postings is not None:
            return
        with self._zamek:
            if self._postings is not None:
                return
            postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
            rekordy: list[dict] = []
            dlugosci: list[int] = []
            for rekord in wspolne.czytaj_jsonl(wspolne.P_ETYKIETY_PRZEPISY):
                pozycja = len(rekordy)
                rekordy.append(rekord)
                liczby: dict[str, int] = defaultdict(int)
                for token in tokeny(rekord.get("etykieta", "")):
                    liczby[token] += 1
                for token, ile in liczby.items():
                    postings[token].append((pozycja, ile))
                dlugosci.append(sum(liczby.values()) or 1)
            self._rekordy = rekordy
            self._dlugosci = dlugosci
            self._srednia = (sum(dlugosci) / len(dlugosci)) if dlugosci else 1.0
            self._postings = dict(postings)

    def szukaj(self, zapytanie: str, ile: int = 10) -> list[Trafienie]:
        if wspolne.tryb() == "postgresql":
            return self._szukaj_pg(zapytanie, ile)
        return self._szukaj_pliki(zapytanie, ile)

    # Brzmienie dłuższe niż tyle znaków nie wchodzi do rankingu: to zwykle
    # artykuł-worek (słowniczek, delegacja z dwudziestoma punktami) albo cały akt
    # nowelizujący w jednym „art. 1" — trafia każde słowo, a o niczym nie mówi.
    MAKS_ZNAKOW = 10000
    # Ten sam próg liczony na rozmiarze składowanym (po kompresji TOAST, ~2:1
    # dla polskiego tekstu) — da się go sprawdzić bez rozpakowania tekstu.
    MAKS_BAJTOW = 6000
    # Ilu najlepszych kandydatów po samym rankingu przechodzi do złączenia z aktem.
    # Premie aktu (skrót ×2, w mocy ×1,5) mnożą najwyżej ×3, więc jednostka spoza
    # pięciuset najlepszych surowych nie wchodzi do pierwszej dziesiątki.
    TOP_RANKINGU = 500
    # Słowo, którego wszystkie formy mają mniej liter, nie wybiera kandydatów:
    # „o", „po", „bez" pasują do setek tysięcy brzmień i zamieniały skan indeksu
    # w skan całej tabeli (1,5 s na zapytanie).
    MIN_LITER = 4
    # Z tylu najdłuższych słów składamy pary kandydatów (C(5,2) = 10 par).
    MAKS_SLOW = 5

    @staticmethod
    def _grupy(tsquery: str) -> list[list[str]]:
        """`( 'umowy' | 'umowa' ) & 'praca'` → [['umowy', 'umowa'], ['praca']]."""
        grupy = []
        for czesc in tsquery.split(" & "):
            leksemy = [x.strip().strip("()").strip().strip("'")
                       for x in czesc.split(" | ")]
            leksemy = [x for x in leksemy if x]
            if leksemy:
                grupy.append(leksemy)
        return grupy

    @staticmethod
    def _tsquery(grupy: list[list[str]], lacznik: str) -> str:
        def grupa(g: list[str]) -> str:
            return "(" + " | ".join("'" + x.replace("'", "''") + "'" for x in g) + ")"
        return f" {lacznik} ".join(grupa(g) for g in grupy)

    def _zapytania_tsquery(self, pg, zapytanie: str) -> tuple[str, str] | None:
        """Zwraca (kandydaci, wszystkie) jako tekst tsquery albo None, gdy nie ma słów.

        Kandydat to jednostka, w której stoją **co najmniej dwa** znaczące słowa
        zapytania — pary słów łączone przez LUB. Przy jednym słowie — to słowo.
        """
        wiersz = pg.pytaj("SELECT plainto_tsquery('polski', %(q)s)::text AS t",
                          {"q": zapytanie})
        grupy = self._grupy(wiersz[0]["t"] if wiersz else "")
        znaczace = [g for g in grupy if max(len(x) for x in g) >= self.MIN_LITER]
        if not znaczace:
            return None
        wszystkie = self._tsquery(znaczace, "&")
        if len(znaczace) == 1:
            return wszystkie, wszystkie
        najdluzsze = sorted(znaczace, key=lambda g: -max(len(x) for x in g))[:self.MAKS_SLOW]
        pary = [f"({self._tsquery([a, b], '&')})"
                for i, a in enumerate(najdluzsze) for b in najdluzsze[i + 1:]]
        return " | ".join(pary), wszystkie

    def _szukaj_pg(self, zapytanie: str, ile: int) -> list[Trafienie]:
        """Brzmienia przepisów — GIN nad `akty.brzmienie.tsv` (rozdz. 11).

        Kandydatów dobieramy w dwóch podejściach, bo pary słów łączone przez LUB
        zarzucają za szeroką sieć przy zapytaniach z samych częstych słów.
        Pomiar 15.09 dla „wypowiedzenie umowy o pracę bez wypowiedzenia":

        * pary przez LUB — 6 640 brzmień do rankingu, **137 ms**; koszt siedzi
          w odczycie sterty (39 tys. bloków) i rozpakowaniu tylu wektorów `tsv`,
          nie w samym indeksie (skan indeksu to 6 ms);
        * wszystkie słowa przez I — 466 brzmień, **16 ms**.

        Idziemy więc najpierw ścieżką ścisłą i tylko wtedy, gdy nie starczyło
        wyników, dobieramy parami. Jakości to nie psuje: zapytanie i tak dawało
        dopasowaniu pełnemu premię ×4, więc pary i tak lądowały poniżej.

        Kolumny `akty.jednostka.szukajka`, o którą tor pytał wcześniej, w bazie
        nie ma — tor był martwy i wynik opisowy składał sam tor wektorowy.

        Ranking ustawiony na próbie zapytań opisowych, na których surowe
        `ts_rank_cd` wynosiło na szczyt ustawy nowelizujące i artykuły
        „(uchylony)":

        * kandydat musi mieć co najmniej dwa znaczące słowa zapytania, a jednostka
          zawierająca **wszystkie** dostaje ×4;
        * `ts_rank_cd(…, 2|32)` — miara dzielona przez długość dokumentu;
        * tylko brzmienie obowiązujące (`upper_inf(obowiazuje)`), bez aktów
          zmieniających i bez jednostek uchylonych albo pominiętych;
        * akt ze skrótem (kodeks, ustawa z nazwą) ×2, akt w mocy ×1,5.

        Instytucji nienazwanej w brzmieniu (art. 172 k.c. nie zawiera słowa
        „zasiedzenie") tor nie znajdzie — od tego jest tor wektorowy po tytułach.
        """
        pg = wspolne.postgres()
        zap = self._zapytania_tsquery(pg, zapytanie)
        if zap is None:
            return []
        kandydaci_q, wszystkie_q = zap
        wynik = self._ranking_pg(pg, wszystkie_q, wszystkie_q, ile)
        if len(wynik) >= ile or kandydaci_q == wszystkie_q:
            return wynik
        # Ścisłe I dało za mało — dopiero teraz płacimy za szeroką sieć.
        return self._ranking_pg(pg, kandydaci_q, wszystkie_q, ile)

    def _ranking_pg(self, pg, kandydaci_q: str, wszystkie_q: str,
                    ile: int) -> list[Trafienie]:
        w = wspolne.schemat
        wiersze = pg.pytaj(
            f"""WITH zap AS (
                   SELECT %(kand)s::tsquery AS kand, %(wszystkie)s::tsquery AS wszystkie
                 ),
                 -- Etap 1, tani: indeks częściowy nad brzmieniami obowiązującymi,
                 -- ranking na samym tsvector, rozmiar tekstu z nagłówka TOAST
                 -- (`pg_column_size` nie rozpakowuje tekstu, `length` tak — to było
                 -- 800 ms z 880). Zostaje TOP_RANKINGU najlepszych.
                 ranking AS (
                   SELECT b.id, b.jednostka_id,
                          ts_rank_cd(b.tsv, zap.kand, 2|32)
                            * CASE WHEN b.tsv @@ zap.wszystkie THEN 4 ELSE 1 END AS miara
                     FROM {w('akty')}.brzmienie b CROSS JOIN zap
                    WHERE b.tsv @@ zap.kand
                      AND upper_inf(b.obowiazuje)
                      AND pg_column_size(b.tekst) < %(maks_bajtow)s
                    ORDER BY miara DESC
                    LIMIT %(top)s
                 ),
                 -- Etap 2, drogi, już tylko na kilkuset wierszach: odsiew jednostek
                 -- „(uchylony)" / „(pominięty)" po początku tekstu.
                 kandydaci AS (
                   SELECT r.jednostka_id, r.miara
                     FROM ranking r
                     JOIN {w('akty')}.brzmienie b ON b.id = r.id
                    WHERE left(b.tekst, 80) !~* '^[[:space:]]*(art[.]|§)[[:space:]]*[^[:space:]]+[[:space:]]*[(](uchylony|pominięty)[)]'
                 )
                 SELECT j.id, j.nr, j.numer_kanon, j.tytul, j.poziom, a.eli, a.skrot,
                        a.tytul AS tytul_aktu, a.typ AS typ_aktu,
                        max(k.miara)
                          * CASE WHEN a.skrot IS NOT NULL AND a.skrot !~ '^DU[0-9]'
                                 THEN 2 ELSE 1 END
                          * CASE WHEN a.w_mocy THEN 1.5 ELSE 0.5 END AS miara
                   FROM kandydaci k
                   JOIN {w('akty')}.jednostka j ON j.id = k.jednostka_id
                   JOIN {w('akty')}.akt a ON a.id = j.akt_id
                  WHERE NOT j.uchylony
                    AND a.tytul !~* 'o zmianie|zmieniając'
                  GROUP BY j.id, j.nr, j.numer_kanon, j.tytul, j.poziom, a.eli, a.skrot,
                           a.tytul, a.typ, a.w_mocy
                  ORDER BY miara DESC, j.id
                  LIMIT %(ile)s""",
            {"kand": kandydaci_q, "wszystkie": wszystkie_q, "ile": ile,
             "maks_bajtow": self.MAKS_BAJTOW, "top": self.TOP_RANKINGU},
        )
        return [
            Trafienie(x["id"], etykieta_jednostki(x),
                      "pełnotekstowy", float(x["miara"]), akt_skrot=x["skrot"],
                      eli=x["eli"], oznaczenie=x["numer_kanon"], nr=x["nr"],
                      numer_kanon=x["numer_kanon"])
            for x in wiersze
        ]

    def _szukaj_pliki(self, zapytanie: str, ile: int) -> list[Trafienie]:
        self._zaladuj()
        assert self._postings is not None
        pytane = tokeny(zapytanie)
        if not pytane:
            return []
        liczba = len(self._rekordy)
        punkty: dict[int, float] = defaultdict(float)
        for token in set(pytane):
            lista = self._postings.get(token)
            if not lista:
                continue
            idf = math.log(1 + (liczba - len(lista) + 0.5) / (len(lista) + 0.5))
            for pozycja, ile_razy in lista:
                dl = self._dlugosci[pozycja]
                licznik = ile_razy * (self.K1 + 1)
                mianownik = ile_razy + self.K1 * (1 - self.B + self.B * dl / self._srednia)
                punkty[pozycja] += idf * licznik / mianownik
        najlepsze = sorted(punkty.items(), key=lambda x: -x[1])[:ile]
        wynik = []
        for pozycja, miara in najlepsze:
            r = self._rekordy[pozycja]
            wynik.append(
                Trafienie(r.get("id"), r.get("etykieta", ""), "pełnotekstowy", miara,
                          akt_skrot=r.get("akt"), eli=r.get("eli"),
                          oznaczenie=r.get("oznaczenie"))
            )
        return wynik


# ───────────────────────────── tor wektorowy ────────────────────────────────


class TorPrawaMiejscowego:
    """Uchwały rad gmin, zarządzenia wójtów, rozstrzygnięcia nadzorcze — 11,5 mln
    jednostek redakcyjnych prawa miejscowego.

    Gałąź stała w bazie od początku, ale usługa jej nie pytała: tory opisowe
    znały wyłącznie `akty` (Dz.U. i M.P.). Prawnik pytający o „opłata targowa
    Czempiń" dostawał ustawę o opłatach, nigdy uchwały, która tę opłatę ustala.

    Tor jest **osobną listą** składaną RRF-em razem z pozostałymi, a nie
    domieszką do listy centralnej: prawo miejscowe odpowiada na inne pytania
    i nie ma się przepychać z ustawą o ten sam wiersz wyniku. Trafienia mają
    `rodzaj='jednostka-miejscowa'`, więc złożenie RAG (skład aktów centralnych)
    ich nie dotyczy i nie zgłasza braku.

    Podstawa: indeks `jednostka_miejscowa_tekst_tsv`
    (GIN, `to_tsvector('polski', left(tekst, 200000))`).
    """

    MIN_LITER = 4
    MAKS_SLOW = 6
    # Dopasowanie idzie po 200 tys. znakow (tak stoi w indeksie GIN i tak musi
    # zostac, inaczej planista indeksu nie uzyje), ale **ocena trafnosci po
    # 20 tys.**: `ts_rank_cd` przelicza `to_tsvector` od nowa dla kazdego
    # kandydata, wiec 438 jednostek po 200 tys. znakow kosztowalo 15,6 s przy
    # samym dopasowaniu w 0,2 s. Na 20 tys. to 3,9 s, na 5 tys. 1,5 s.
    # Wybieramy 20 tys., bo polowa jednostek ma 4 tys. znakow i miesci sie
    # w calosci; dluzsze sa oceniane po poczatku, ale **znajdowane nadal po
    # calosci** — przycina to ranking, nie zakres wyszukiwania.
    DLUGOSC_OCENY = 20000
    TOP_RANKINGU = 400
    # Galaz prawa miejscowego stoi jeszcze w schemacie budowy; `wspolne.schemat`
    # doklada przyrostek publikacji, ktory dla `akty` jest juz pusty.
    SCHEMAT = os.environ.get("LEX_SCHEMAT_PRAWO_MIEJSCOWE", "prawo_miejscowe_budowa")

    def szukaj(self, zapytanie: str, ile: int = 10) -> list[Trafienie]:
        pg = wspolne.postgres()
        wiersz = pg.pytaj("SELECT plainto_tsquery('polski', %(q)s)::text AS t",
                          {"q": zapytanie})
        zap = (wiersz[0]["t"] if wiersz else "") or ""
        if not zap.strip():
            return []
        pm = self.SCHEMAT
        w = wspolne.schemat
        wiersze = pg.pytaj(
            f"""WITH ranking AS (
                   SELECT j.id, j.akt_id, j.oznaczenie, j.sciezka,
                          ts_rank_cd(to_tsvector('polski', left(j.tekst, 20000)),
                                     %(zap)s::tsquery, 2|32) AS miara
                     FROM {pm}.jednostka_redakcyjna j
                    WHERE to_tsvector('polski', left(j.tekst, 200000)) @@ %(zap)s::tsquery
                    ORDER BY miara DESC
                    LIMIT %(top)s
                 )
                 SELECT r.id, i.nr, r.oznaczenie, r.sciezka, r.miara,
                        a.przedmiot, a.typ, a.wojewodztwo, a.rok, a.pozycja, a.organ_surowy
                   FROM ranking r
                   JOIN {pm}.akt_miejscowy a ON a.id = r.akt_id
                   -- numer DanacoLex jednostki stoi w rejestrze wspolnym, nie w tabeli
                   LEFT JOIN {w('wspolne')}.indeks i
                          ON i.schemat = '{pm}' AND i.tabela = 'jednostka_redakcyjna'
                         AND i.klucz = r.id
                  ORDER BY r.miara DESC, r.id
                  LIMIT %(ile)s""",
            {"zap": zap, "ile": ile, "top": self.TOP_RANKINGU},
        )
        return [
            Trafienie(
                x["id"],
                self._etykieta(x),
                "prawo-miejscowe",
                float(x["miara"]),
                akt_skrot=None,
                eli=f'DzUrzWoj/{x["wojewodztwo"]}/{x["rok"]}/{x["pozycja"]}',
                oznaczenie=x["sciezka"],
                rodzaj="jednostka-miejscowa",
                nr=x["nr"],
            )
            for x in wiersze
        ]

    @staticmethod
    def _etykieta(x: dict) -> str:
        organ = (x.get("organ_surowy") or "").strip().rstrip(",")
        przedmiot = (x.get("przedmiot") or "").strip()
        czlony = [x["sciezka"] or "", (x.get("typ") or "akt prawa miejscowego")]
        if organ:
            czlony.append(organ)
        if przedmiot:
            czlony.append(przedmiot[:160])
        return " · ".join(c for c in czlony if c)


class TorGalezi:
    """Trzy gałęzie tytułowe: dzienniki resortowe, samorządy zawodowe, prawo UE.

    Nie mają rozbioru na jednostki redakcyjne w tej samej postaci co akty
    centralne, więc tor pyta o tytuł aktu i oddaje sam akt. Jedna lista dla
    trzech gałęzi — razem to 148 tys. aktów, czyli rząd mniejszy niż prawo
    miejscowe, a pytania do nich są tego samego rodzaju („komunikat Prezesa
    GUS", „uchwała Krajowej Rady Radców Prawnych", „rozporządzenie Komisji").
    """

    SCHEMAT_RESORT = os.environ.get("LEX_SCHEMAT_RESORTOWE", "dzienniki_resortowe_budowa")
    SCHEMAT_SAMORZAD = os.environ.get("LEX_SCHEMAT_SAMORZADY", "samorzady_budowa")
    SCHEMAT_UE = os.environ.get("LEX_SCHEMAT_UE", "prawo_ue_budowa")

    def szukaj(self, zapytanie: str, ile: int = 10) -> list[Trafienie]:
        pg = wspolne.postgres()
        wiersz = pg.pytaj("SELECT plainto_tsquery('polski', %(q)s)::text AS t",
                          {"q": zapytanie})
        zap = (wiersz[0]["t"] if wiersz else "") or ""
        if not zap.strip():
            return []
        wiersze = pg.pytaj(
            f"""(SELECT 'dziennik resortowy' AS galaz, r.id, NULL::bigint AS nr,
                        r.tytul, r.eli AS adres,
                        ts_rank_cd(to_tsvector('polski', coalesce(r.tytul,'')),
                                   %(zap)s::tsquery, 2|32) AS miara
                   FROM {self.SCHEMAT_RESORT}.akt_resortowy r
                  WHERE to_tsvector('polski', coalesce(r.tytul,'')) @@ %(zap)s::tsquery
                  ORDER BY miara DESC LIMIT %(ile)s)
               UNION ALL
                (SELECT 'samorząd zawodowy', s.id, s.nr, s.tytul, s.oznaczenie,
                        ts_rank_cd(to_tsvector('polski', coalesce(s.tytul,'')),
                                   %(zap)s::tsquery, 2|32)
                   FROM {self.SCHEMAT_SAMORZAD}.akt s
                  WHERE to_tsvector('polski', coalesce(s.tytul,'')) @@ %(zap)s::tsquery
                  ORDER BY 6 DESC LIMIT %(ile)s)
               UNION ALL
                (SELECT 'prawo UE', u.id, u.nr, u.tytul, u.celex,
                        ts_rank_cd(to_tsvector('polski', coalesce(u.tytul,'')),
                                   %(zap)s::tsquery, 2|32)
                   FROM {self.SCHEMAT_UE}.akt_ue u
                  WHERE to_tsvector('polski', coalesce(u.tytul,'')) @@ %(zap)s::tsquery
                  ORDER BY 6 DESC LIMIT %(ile)s)
               UNION ALL
                (SELECT 'prawo UE, artykuł', j.id, i.nr,
                        'art. ' || j.oznaczenie || ' · ' || coalesce(u2.tytul,''), u2.celex,
                        ts_rank_cd(to_tsvector('polski', left(j.tekst, 20000)),
                                   %(zap)s::tsquery, 2|32)
                   FROM {self.SCHEMAT_UE}.jednostka_ue j
                   JOIN {self.SCHEMAT_UE}.akt_ue u2 ON u2.id = j.akt_id
                   LEFT JOIN wspolne.indeks i ON i.schemat = '{self.SCHEMAT_UE}'
                         AND i.tabela = 'jednostka_ue' AND i.klucz = j.id
                  WHERE to_tsvector('polski', left(j.tekst, 200000)) @@ %(zap)s::tsquery
                  ORDER BY 6 DESC LIMIT %(ile)s)
               UNION ALL
                (SELECT 'dziennik resortowy, ' || j.poziom, j.id, i.nr,
                        j.sciezka || ' · ' || coalesce(r2.tytul,''), r2.eli,
                        ts_rank_cd(to_tsvector('polski', left(j.tekst, 20000)),
                                   %(zap)s::tsquery, 2|32)
                   FROM {self.SCHEMAT_RESORT}.jednostka_redakcyjna j
                   JOIN {self.SCHEMAT_RESORT}.akt_resortowy r2 ON r2.id = j.akt_id
                   LEFT JOIN wspolne.indeks i ON i.schemat = '{self.SCHEMAT_RESORT}'
                         AND i.tabela = 'jednostka_redakcyjna' AND i.klucz = j.id
                  WHERE to_tsvector('polski', left(j.tekst, 200000)) @@ %(zap)s::tsquery
                  ORDER BY 6 DESC LIMIT %(ile)s)
               UNION ALL
                (SELECT 'samorząd zawodowy, ' || j.poziom, j.id, i.nr,
                        j.sciezka || ' · ' || coalesce(s2.tytul,''), s2.oznaczenie,
                        ts_rank_cd(to_tsvector('polski', left(j.tekst, 20000)),
                                   %(zap)s::tsquery, 2|32)
                   FROM {self.SCHEMAT_SAMORZAD}.jednostka_redakcyjna j
                   JOIN {self.SCHEMAT_SAMORZAD}.akt s2 ON s2.id = j.akt_id
                   LEFT JOIN wspolne.indeks i ON i.schemat = '{self.SCHEMAT_SAMORZAD}'
                         AND i.tabela = 'jednostka_redakcyjna' AND i.klucz = j.id
                  WHERE to_tsvector('polski', left(j.tekst, 200000)) @@ %(zap)s::tsquery
                  ORDER BY 6 DESC LIMIT %(ile)s)
               ORDER BY miara DESC LIMIT %(ile)s""",
            {"zap": zap, "ile": ile},
        )
        return [
            Trafienie(
                x["id"],
                f'{x["galaz"]} · {(x["tytul"] or "")[:180]}',
                "gałęzie",
                float(x["miara"]),
                eli=x["adres"],
                rodzaj="akt-galezi",
                nr=x["nr"],
            )
            for x in wiersze
        ]


class TorNadzoru:
    """Rozstrzygnięcia nadzorcze wojewodów i uchwały kolegiów RIO — 56 tys. aktów.

    Gałąź weszła do bazy 17.09.2026 i wcześniej nie istniała w niej wcale.
    Prawnik samorządowy pyta o nią inaczej niż o ustawę: nie „co stanowi
    przepis", tylko „czy wojewoda uchylał już taką uchwałę". Dlatego tor pyta
    równolegle tytuł z przedmiotem (metryka niesie zwięzły opis, czego
    rozstrzygnięcie dotyczy) i pełną treść.

    Osobna lista, jak prawo miejscowe: rozstrzygnięcie nadzorcze nie ma się
    przepychać z ustawą o ten sam wiersz wyniku.
    """

    SCHEMAT = os.environ.get("LEX_SCHEMAT_NADZOR", "nadzor_budowa")
    NAZWA = {"rozstrzygniecie_nadzorcze": "rozstrzygnięcie nadzorcze",
             "uchwala_rio": "uchwała kolegium RIO"}

    def szukaj(self, zapytanie: str, ile: int = 10) -> list[Trafienie]:
        pg = wspolne.postgres()
        wiersz = pg.pytaj("SELECT plainto_tsquery('polski', %(q)s)::text AS t",
                          {"q": zapytanie})
        zap = (wiersz[0]["t"] if wiersz else "") or ""
        if not zap.strip():
            return []
        wiersze = pg.pytaj(
            f"""(SELECT a.id, a.nr, a.rodzaj, a.wojewodztwo, a.tytul, a.przedmiot,
                        a.rok, a.pozycja,
                        ts_rank_cd(to_tsvector('polski',
                            coalesce(a.tytul,'') || ' ' || coalesce(a.przedmiot,'')),
                            %(zap)s::tsquery, 2|32) AS miara
                   FROM {self.SCHEMAT}.akt_nadzoru a
                  WHERE to_tsvector('polski',
                            coalesce(a.tytul,'') || ' ' || coalesce(a.przedmiot,''))
                        @@ %(zap)s::tsquery
                  ORDER BY miara DESC LIMIT %(ile)s)
               UNION ALL
                (SELECT a.id, a.nr, a.rodzaj, a.wojewodztwo, a.tytul, a.przedmiot,
                        a.rok, a.pozycja,
                        ts_rank_cd(to_tsvector('polski', left(t.tekst, 20000)),
                                   %(zap)s::tsquery, 2|32)
                   FROM {self.SCHEMAT}.tresc t
                   JOIN {self.SCHEMAT}.akt_nadzoru a ON a.id = t.akt_id
                  WHERE to_tsvector('polski', left(t.tekst, 200000)) @@ %(zap)s::tsquery
                  ORDER BY 9 DESC LIMIT %(ile)s)
               ORDER BY miara DESC LIMIT %(ile)s""",
            {"zap": zap, "ile": ile})
        return [
            Trafienie(
                x["id"],
                f'{self.NAZWA.get(x["rodzaj"], x["rodzaj"])} · {x["wojewodztwo"]} '
                f'{x["rok"]}/{x["pozycja"]} · {(x["przedmiot"] or x["tytul"] or "")[:180]}',
                "nadzór",
                float(x["miara"]),
                eli=f'/nadzor/{x["wojewodztwo"]}/{x["rok"]}/{x["pozycja"]}',
                rodzaj="akt-nadzoru",
                nr=x["nr"],
            )
            for x in wiersze
        ]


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
            odpowiedz = requests.get(f"{wspolne.QDRANT}/collections", timeout=3)
            return odpowiedz.status_code == 200
        except requests.RequestException:
            return False

    def szukaj(self, zapytanie: str, kolekcja: str = "lex_przepisy",
               ile: int = 10) -> list[Trafienie]:
        wektor = self._zanurz(zapytanie)
        odpowiedz = requests.post(
            f"{wspolne.QDRANT}/collections/{kolekcja}/points/search",
            json={"vector": wektor, "limit": ile, "with_payload": True},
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
        ("pełnotekstowy", TorPelnotekstowy().szukaj(zapytanie, 5)),
    ):
        print(f"\n— {nazwa} —")
        for i, t in enumerate(trafienia, 1):
            print(f"{i:2d}. [{t.miara:.3f}] {t.etykieta[:120]}")
