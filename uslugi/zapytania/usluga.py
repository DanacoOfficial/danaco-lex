#!/usr/bin/env python3
"""⛔ USŁUGA PRACUJE NA NIEPEŁNEJ BAZIE — DO PRZEBUDOWY PO DOMKNIĘCIU BAZY.

Wektory pokrywają 5 % przepisów i 0 % orzecznictwa; indeksy GIN skasowane
18.09.2026. Wyniki nie są miarodajne. Szczegóły i plan: UWAGA-NIEPELNA-BAZA.md
w tym katalogu. Nie rozbudowywać, nie odtwarzać indeksów pełnotekstowych.

Usługa zapytań Danaco LEX — dziewięć punktów z rozdz. 13.3.

**Usługa nie ma interfejsu dla człowieka.** Odbiorcą jest agent: wejście i wyjście
to JSON, nie ma stron, formularzy ani stylów. Nasłuch wyłącznie na 127.0.0.1.

| Punkt | Wejście | Wyjście |
|---|---|---|
| `POST /zapytanie` | `{"tekst", "stan_na", "limit"}` | lista obiektów z rozdz. 13.2 z wynikiem RRF |
| `GET /danacolex/{nr}` | numer dziesięciocyfrowy | byt dowolnego rodzaju w pełnej treści |
| `GET /akty/{eli}` | adres ELI | akt z pełnym tekstem, wersjami i jednostkami |
| `GET /akty/{eli}/{jednostka}` | adres trwały | obiekt z rozdz. 13.2 |
| `GET /akty/{eli}/{jednostka}/brzmienia` | adres trwały | wszystkie brzmienia z zakresami dat |
| `GET /orzeczenia/{nr}` | numer | orzeczenie z treścią, tezami, przepisem głównym |
| `GET /orzeczenia/{nr}/linia` | numer | linie, do których należy orzeczenie |
| `GET /repozytorium/{drzewo}/{sciezka}` | — | zdjęte 21.09.2026 z indeksem przejściowym; wraca z nowym silnikiem |
| `GET /stan` | — | liczby z ostatniego biegu; nigdy nie liczy na żywo |

Uruchomienie:
    jednostka systemd danaco-lex-zapytania.service (produkcja/jednostki/), ręcznie:
    lex-zapytania/srodowisko/bin/python -m uslugi.zapytania.usluga --adres 127.0.0.1 --port 8713
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import time
import traceback
from concurrent import futures
from dataclasses import dataclass
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz
from uslugi.zapytania import skroty, tory, zlozenie

ADRES = "127.0.0.1"
PORT = 8713
DZIENNIK = wspolne.DZIENNIKI / "usluga-zapytan-czasy.jsonl"

# Progi z rozdz. 13.3 — usługa ich nie wymusza, tylko odnotowuje przekroczenie.
PROG_ADRESOWANE_MS = 10.0


class BladZadania(ValueError):
    """Błąd po stronie pytającego — odpowiedź 400, nie 500 (07.10.2026, runda 3)."""


def _liczba(w, domyslna: int, lo: int, hi: int, pole: str = "limit") -> int:
    if isinstance(w, list):
        w = w[0] if w else None
    if w is None or w == "":
        return domyslna
    if isinstance(w, bool):
        raise BladZadania(f"pole `{pole}` musi być liczbą")
    try:
        return max(lo, min(hi, int(w)))
    except (TypeError, ValueError):
        raise BladZadania(f"pole `{pole}` musi być liczbą") from None


def _data(w, pole: str = "stan_na") -> str | None:
    if w is None or w == "":
        return None
    if not isinstance(w, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", w.strip()):
        raise BladZadania(f"pole `{pole}` musi być datą RRRR-MM-DD")
    try:
        return date.fromisoformat(w.strip()).isoformat()
    except ValueError:
        raise BladZadania(f"pole `{pole}` musi być datą RRRR-MM-DD") from None


def _kod_bledu(blad: BaseException) -> int:
    """400 dla błędnych danych wejściowych, 504 dla przekroczonego limitu czasu zapytania."""
    if isinstance(blad, (BladZadania, json.JSONDecodeError, UnicodeDecodeError)):
        return 400
    nazwy = {k.__name__ for k in type(blad).__mro__}
    if type(blad).__module__.startswith("psycopg"):
        if "QueryCanceled" in nazwy:
            return 504
        if "DataError" in nazwy:
            return 400
    return 500
PROG_OPISOWE_MS = 120.0
# Złożenie RAG plan liczy osobno: „rząd 20 ms na jednostkę".
PROG_ZLOZENIA_MS = 20.0



@dataclass
class Zlozone:
    """Byt po złożeniu: tożsamość, ślad toru i znamię trafienia adresowanego.

    RRF zdjęto 21.09.2026 razem z torem pełnotekstowym: przy jednym torze
    znaczeniowym nie ma czego składać rangami. Trafienie adresowane (numer
    DanacoLex, sygnatura, adres) idzie na czoło i zwiera obwód, reszta zachowuje
    kolejność toru.
    """

    trafienie: tory.Trafienie
    adresowane: bool = False
    tor: str = "wektorowy"

    def jako_json(self) -> dict:
        return {
            **self.trafienie.jako_json(),
            "adresowane": self.adresowane,
            "tory": ["dosłowny"] if self.adresowane else [self.tor],
        }


def zloz_tory(listy: dict[str, list[tory.Trafienie]],
              na_czolo: list[tory.Trafienie] | None = None,
              limit: int = 10) -> list[Zlozone]:
    """Trafienia adresowane w kolejności podania, potem tor znaczeniowy."""
    zlozone: list[Zlozone] = []
    zajete: set[str] = set()
    for trafienie in na_czolo or []:
        if trafienie.klucz in zajete:
            continue
        zajete.add(trafienie.klucz)
        zlozone.append(Zlozone(trafienie, adresowane=True, tor="dosłowny"))
    for nazwa, lista in listy.items():
        for trafienie in lista:
            if trafienie.klucz in zajete:
                continue
            zajete.add(trafienie.klucz)
            zlozone.append(Zlozone(trafienie, tor=nazwa))
    return zlozone[:limit]


class Silnik:
    """Jedno miejsce, w którym żyją tory, skład i indeksy — dzielone przez wątki."""

    def __init__(self) -> None:
        self.doslowny = tory.TorDoslowny()
        self.wektorowy = tory.TorWektorowy()
        self.sklad = zlozenie.Sklad()

    def rozgrzej(self) -> None:
        """Wczytuje to, co i tak wczyta się przy pierwszym pytaniu.

        Model zanurzeń wstaje na procesorze kilka sekund, indeks dosłowny to
        10 MB JSON, a odwrócony indeks etykiet powstaje z 56 742 wierszy.
        Bez rozgrzania pierwsze pytanie agenta kosztowałoby rząd 5 s — i to
        ono trafiłoby do dziennika czasów jako pomiar.
        """
        for nazwa, czynnosc in (
            # Słownik skrótów idzie pierwszy: tor dosłowny pyta go przy każdym
            # zapytaniu adresowanym, a wczytuje się z 964 wierszy `akty.akt`
            # i dwóch plików warstwy skrótów.
            ("słownik skrótów", lambda: print(
                f"   skróty: {json.dumps(skroty.SLOWNIK.stan(), ensure_ascii=False)}",
                flush=True)),
            ("indeks dosłowny", lambda: self.doslowny.szukaj(
                rz.rozbierz("art. 1 kc"), 1)),
            ("model zanurzeń", lambda: self.wektorowy.szukaj("rozgrzewka",
                                                             "lex_przepisy", 1)),
            ("indeks składu", lambda: self.sklad.jednostka(
                zlozenie.KluczJednostki("KC", "1"))),
        ):
            start = time.perf_counter()
            try:
                czynnosc()
                print(f"rozgrzane: {nazwa} ({(time.perf_counter() - start) * 1000:.0f} ms)",
                      flush=True)
            except Exception as blad:
                print(f"rozgrzewanie {nazwa} nie powiodło się: {blad}", flush=True)

    # ──────────────────────────── przegladanie ──────────────────────────

    def kategorie(self, sciezka: list[str], pytania: dict) -> dict:
        """Kategorie dokumentow i filtry z licznikami — uklad serwisu prawniczego.

        `/kategorie` — kategorie i podkategorie; `/kategorie/<kod>` — filtry tej
        kategorii (obowiazywanie, rodzaj, wydawnictwo, organ, dziedzina, dekada).
        Liczniki stoja wyliczone w `wspolne.filtr`, wiec odpowiedz nie liczy
        niczego po dwoch milionach wierszy.
        """
        pg = wspolne.postgres()
        ile = _liczba(pytania.get("limit"), 25, 1, 500)
        if not sciezka:
            kat = pg.pytaj("SELECT kod, nazwa, ile FROM wspolne.filtr "
                           "WHERE kategoria='kategorie' ORDER BY ile DESC")
            pod = pg.pytaj("SELECT kod, nazwa, ile FROM wspolne.filtr "
                           "WHERE kategoria='akty-prawne' AND wymiar='podkategoria' "
                           "ORDER BY ile DESC")
            return {"kategorie": [
                {"kod": k["kod"], "nazwa": k["nazwa"], "ile": k["ile"],
                 "adres": f"/kategorie/{k['kod']}",
                 **({"podkategorie": [{"nazwa": p["nazwa"], "ile": p["ile"]} for p in pod]}
                    if k["kod"] == "akty-prawne" else {})}
                for k in kat]}
        wiersze = pg.pytaj(
            "SELECT wymiar, kod, nazwa, ile FROM wspolne.filtr "
            " WHERE kategoria=%(k)s AND wymiar <> 'podkategoria' ORDER BY wymiar, ile DESC",
            {"k": sciezka[0]})
        filtry: dict[str, list] = {}
        for w in wiersze:
            filtry.setdefault(w["wymiar"], [])
            if len(filtry[w["wymiar"]]) < ile:
                filtry[w["wymiar"]].append({"nazwa": w["nazwa"], "ile": w["ile"]})
        return {"kategoria": sciezka[0], "filtry": filtry}

    # Zasoby: kategoria + wybrane kryteria + szukanie w wynikach, jak w oknie
    # „Zasoby" serwisu. Zwraca wybrane kryteria, liczbe wynikow, wyniki i liczniki
    # filtrow **przeliczone dla biezacego wyboru**, nie dla calosci.
    KRYTERIA = {
        "orzeczenia": {
            "organ": "o.organ = %(organ)s",
            "sad": "s.nazwa = %(sad)s",
            "dziedzina": "o.galaz = %(dziedzina)s",
            "rodzaj": "o.rodzaj = %(rodzaj)s",
            "rok": "extract(year FROM o.data_orzeczenia) = %(rok)s::int",
            "tresc": "(%(tresc)s <> 'tak' OR o.znakow_tresci > 0)",
        },
        "akty-prawne": {
            "rodzaj": "a.typ = %(rodzaj)s",
            "publikator": "a.publikator = %(publikator)s",
            "w-mocy": "(%(w-mocy)s <> 'tak' OR a.w_mocy)",
            "rok": "a.rok = %(rok)s::int",
        },
    }

    def zasoby(self, pytania: dict) -> dict:
        pg = wspolne.postgres()
        pobierz = lambda k, d=None: (pytania.get(k) or [d])[0]
        kategoria = pobierz("kategoria", "orzeczenia")
        if kategoria not in self.KRYTERIA:
            return {"blad": f"nieznana kategoria: {kategoria}",
                    "dostepne": sorted(self.KRYTERIA)}
        ile = _liczba(pobierz("limit", "20"), 20, 1, 100)
        warunki, dane = [], {}
        for nazwa, wzor in self.KRYTERIA[kategoria].items():
            wartosc = pobierz(nazwa)
            if wartosc:
                warunki.append(wzor)
                dane[nazwa] = wartosc
        fraza = pobierz("fraza")
        if fraza:
            dane["fraza"] = fraza
        gdzie = " AND ".join(warunki) or "true"

        if kategoria == "orzeczenia":
            if fraza:
                warunki.append("o.tresc ILIKE '%%' || %(fraza)s || '%%'")
                gdzie = " AND ".join(warunki)
            zrodlo = ("FROM orzecznictwo.orzeczenie o "
                      "LEFT JOIN wspolne.sad s ON s.id = o.sad_id WHERE " + gdzie)
            wynikow = pg.pytaj("SELECT count(*) AS ile " + zrodlo, dane)[0]["ile"]
            # Zapowiedź (left(tresc)) liczona dopiero po LIMIT: w jednym zapytaniu
            # PostgreSQL rozpakowywał treść wszystkich 2,8 mln orzeczeń przed
            # sortowaniem — 14 s, ponad limit 8 s, /zasoby bez kryteriów dawało
            # 500. Po zmianie 0,2 s (07.10.2026, runda 3).
            wiersze = pg.pytaj(
                "SELECT w.nr, w.sygnatura, w.data_orzeczenia, w.rodzaj, w.organ, w.sad, "
                "       left(t.tresc, 300) AS zapowiedz FROM ("
                "SELECT o.nr, o.sygnatura, o.data_orzeczenia, o.rodzaj, o.organ, s.nazwa AS sad " + zrodlo +
                " ORDER BY o.data_orzeczenia DESC NULLS LAST LIMIT %(ile)s) w"
                " JOIN orzecznictwo.orzeczenie t ON t.nr = w.nr"
                " ORDER BY w.data_orzeczenia DESC NULLS LAST", {**dane, "ile": ile})
            wyniki = [{"nr": wspolne.numer(w["nr"]), "sygnatura": w["sygnatura"],
                       "data": str(w["data_orzeczenia"]) if w["data_orzeczenia"] else None,
                       "rodzaj": w["rodzaj"], "organ": w["organ"], "sad": w["sad"],
                       "zapowiedz": (w["zapowiedz"] or "").strip()} for w in wiersze]
            filtry = {
                "organ": pg.pytaj("SELECT o.organ AS nazwa, count(*) AS ile " + zrodlo +
                                  " GROUP BY 1 ORDER BY 2 DESC LIMIT 12", dane),
                "rodzaj": pg.pytaj("SELECT o.rodzaj AS nazwa, count(*) AS ile " + zrodlo +
                                   " GROUP BY 1 ORDER BY 2 DESC LIMIT 10", dane),
                "dziedzina": pg.pytaj("SELECT o.galaz AS nazwa, count(*) AS ile " + zrodlo +
                                      " GROUP BY 1 ORDER BY 2 DESC LIMIT 12", dane),
            }
        else:
            if fraza:
                warunki.append("a.tytul ILIKE '%%' || %(fraza)s || '%%'")
                gdzie = " AND ".join(warunki)
            zrodlo = "FROM akty.akt a WHERE " + gdzie
            wynikow = pg.pytaj("SELECT count(*) AS ile " + zrodlo, dane)[0]["ile"]
            wiersze = pg.pytaj(
                "SELECT a.nr, a.eli, a.skrot, a.tytul, a.typ, a.rok, a.w_mocy " + zrodlo +
                " ORDER BY a.rok DESC, a.pozycja DESC LIMIT %(ile)s", {**dane, "ile": ile})
            wyniki = [{"nr": wspolne.numer(w["nr"]) if w["nr"] else None, "eli": w["eli"],
                       "skrot": w["skrot"], "tytul": w["tytul"], "rodzaj": w["typ"],
                       "rok": w["rok"], "w_mocy": w["w_mocy"]} for w in wiersze]
            filtry = {
                "rodzaj": pg.pytaj("SELECT a.typ AS nazwa, count(*) AS ile " + zrodlo +
                                   " GROUP BY 1 ORDER BY 2 DESC LIMIT 12", dane),
                "publikator": pg.pytaj("SELECT a.publikator AS nazwa, count(*) AS ile " + zrodlo +
                                       " GROUP BY 1 ORDER BY 2 DESC", dane),
            }
        return {
            "kategoria": kategoria,
            "kryteria": [{"wymiar": k, "wartosc": v} for k, v in dane.items() if k != "ile"],
            "wynikow": wynikow,
            "wyniki": wyniki,
            "filtry": {k: [{"nazwa": r["nazwa"], "ile": r["ile"]} for r in v if r["nazwa"]]
                       for k, v in filtry.items()},
        }

    def przegladaj(self, sciezka: list[str], pytania: dict) -> dict:
        """Polki przegladania: dziedziny, rodzaje, ustawy kodeksowe, terytorium."""
        pg = wspolne.postgres()
        ile = _liczba(pytania.get("limit"), 200, 1, 1000)
        if not sciezka:
            wiersze = pg.pytaj(
                "SELECT kod, nazwa FROM wspolne.polka "
                " WHERE poziom='polka' AND rodzic IS NULL ORDER BY kolejnosc")
            return {"polki": [{"kod": w["kod"], "nazwa": w["nazwa"],
                               "adres": f"/przegladaj/{w['kod']}"} for w in wiersze]}
        if sciezka[0] == "haslo" and len(sciezka) == 2:
            wiersze = pg.pytaj(
                """SELECT a.nr, a.eli, a.skrot, a.tytul, a.w_mocy
                     FROM akty.akt_haslo ah JOIN akty.akt a ON a.id = ah.akt_id
                    WHERE ah.haslo_id = %(h)s AND a.w_mocy
                    ORDER BY a.rok DESC NULLS LAST, a.tytul LIMIT %(ile)s""",
                {"h": _liczba(sciezka[1], 0, 0, 2**31 - 1, "haslo"), "ile": ile})
            return {"haslo": sciezka[1], "aktow": len(wiersze),
                    "akty": [{"nr": wspolne.numer(w["nr"]) if w["nr"] else None,
                              "eli": w["eli"], "skrot": w["skrot"],
                              "tytul": w["tytul"]} for w in wiersze]}
        wiersze = pg.pytaj(
            "SELECT poziom, kod, nazwa, aktow, nr, adres FROM wspolne.polka "
            "WHERE rodzic = %(k)s ORDER BY kolejnosc LIMIT %(ile)s",
            {"k": sciezka[0], "ile": ile})
        return {"polka": sciezka[0], "pozycji": len(wiersze),
                "pozycje": [{"kod": w["kod"], "nazwa": w["nazwa"], "aktow": w["aktow"],
                             "nr": wspolne.numer(w["nr"]) if w["nr"] else None,
                             "adres": (w["adres"]
                                       or (f"/przegladaj/haslo/{w['kod']}"
                                           if w["poziom"] == "haslo" else None)
                                       or (f"/przegladaj/{w['kod']}"
                                           if w["poziom"] == "polka" else None))}
                            for w in wiersze]}

    # ───────────────────────────── zapytanie ────────────────────────────

    def zapytanie(self, tekst: str, stan_na: str | None = None, limit: int = 10,
                  zloz_rag: bool = True, orzeczen: int = zlozenie.ORZECZEN_NA_STRONE) -> dict:
        zegar = wspolne.Zegar()
        r = rz.rozbierz(tekst)
        zegar.etap("rozbior")

        czolo: list[tory.Trafienie] = []
        listy: dict[str, list[tory.Trafienie]] = {}
        pominieto: list[str] = []

        if r.adresowane:
            # Trafienie adresowane zwiera obwód: wynik toru dosłownego idzie na
            # pozycję 1, wektor nie jest liczony (rozdz. 13.1).
            czolo = self.doslowny.szukaj(r, limit)
            zegar.etap("tor_doslowny")
            if czolo:
                pominieto.append("wektorowy — trafienie adresowane zwarło obwód")
                pominieto.append("pełnotekstowy — trafienie adresowane zwarło obwód")
            elif r.rodzaj == "przepis" and r.akt_skrot and not r.eli:
                # Zapytanie adresowane bez trafienia spada na tory opisowe,
                # a te oddają **cudzy** przepis o tym samym numerze („art. 145
                # ppsa" → art. 145 ustawy o pomocy społecznej). Prawnik musi
                # wiedzieć, że pozycja 1 nie jest tym, o co pytał.
                rozwiazany = skroty.rozwiaz(r.akt_skrot)
                r.uwagi.append(
                    (rozwiazany.powod if rozwiazany and rozwiazany.powod else
                     f"skrót „{r.akt_skrot}” rozwiązał się, ale jednostki nie ma w akcie")
                    + " — wynik pochodzi z torów opisowych i może wskazywać inny akt"
                )
            elif r.rodzaj == "sygnatura":
                # Sygnatury nie ma w bazie: tory opisowe liczą z samego tekstu
                # i oddają przepis o tym samym numerze („II CSK 123/45" → art. 123
                # k.p.). Bez uwagi odpowiedź wyglądałaby jak trafienie adresowane.
                r.uwagi.append(
                    f"sygnatury „{r.sygnatura}” nie ma w bazie orzeczeń — wynik pochodzi "
                    "z torów opisowych i nie jest tym orzeczeniem"
                )

        if not czolo:
            # Zapytanie opisowe albo adresowane bez trafienia: dwa tory równolegle.
            kolekcja = "lex_akty" if r.rodzaj == "akt" else "lex_przepisy"
            # Tory szly po kolei i czas odpowiedzi byl **suma** wszystkich, choc
            # zaden nie czeka na wynik drugiego: 2,6 s z czego 1,6 s nadzor,
            # 0,7 s prawo miejscowe. Ida teraz obok siebie, wiec czas to czas
            # najwolniejszego toru, nie suma piatki. Kazdy tor ma wlasne
            # polaczenie do bazy — `wspolne.postgres()` trzyma je w pamieci
            # watku, wiec rownoleglosc nie dzieli jednego gniazda.
            # Tory po pelnej tresci zostaly zdjete 17.09.2026. Powod nie byl
            # wydajnosciowy, tylko merytoryczny: pytanie „odpowiedzialnosc
            # czlonka zarzadu" dawalo 7 996 trafien w samym prawie miejscowym,
            # a w 2,87 mln orzeczen bylyby ich dziesiatki tysiecy. Nikt tego nie
            # przejrzy, a ranking po nakladaniu sie slow tego nie ratuje, bo
            # w kazdym orzeczeniu polowa slow jest ta sama.
            #
            # Zbiory boczne wracaja do wyszukiwania **krotkim wektorem na
            # dokument** — numer, nazwa aktu, tytul znaczeniowy — tak samo jak
            # przepisy. Pelny tekst zostaje wylacznie jako doscisniecie
            # wewnatrz zbioru juz zawezonego kategoria i filtrami.
            # Od 18.09.2026 zostaje sam tor wektorowy — pełnotekstowy zdjęto
            # (powód i liczby: `uslugi/zapytania/tory.py`, nota „tor pełnotekstowy
            # — zdjęty"). Układ równoległy zostaje, bo wróci do niego tor krótkich
            # wektorów po przebudowie.
            def _tor_wektorowy():
                try:
                    return self.wektorowy.szukaj(tekst, kolekcja, limit * 2)
                finally:
                    wspolne.zamknij_postgres_watku()

            zadania = {
                "wektorowy": _tor_wektorowy,
            }
            with futures.ThreadPoolExecutor(max_workers=len(zadania)) as pula:
                zlecone = {nazwa: pula.submit(bieg) for nazwa, bieg in zadania.items()}
                for nazwa, przyszly in zlecone.items():
                    try:  # tor niedostepny nie moze wywrocic zapytania
                        listy[nazwa] = przyszly.result()
                    except Exception as blad:
                        pominieto.append(f"{nazwa} niedostępny: {blad}")
            zegar.etap("tory_rownolegle")

        zlozone = zloz_tory(listy, na_czolo=czolo, limit=limit)
        zegar.etap("zlozenie_torow")

        wyniki = []
        for pozycja in zlozone:
            wpis = pozycja.jako_json()
            if zloz_rag and pozycja.trafienie.rodzaj == "jednostka":
                klucz = self._klucz(pozycja.trafienie, r)
                obiekt = zlozenie.zloz(self.sklad, klucz, stan_na, orzeczen=orzeczen)
                if obiekt is None:
                    zapasowy = self._klucz_po_eli(pozycja.trafienie, klucz)
                    if zapasowy is not None:
                        klucz = zapasowy
                        obiekt = zlozenie.zloz(self.sklad, klucz, stan_na, orzeczen=orzeczen)
                if obiekt is not None:
                    wpis.update(obiekt)
                else:
                    wpis["powod_braku_zlozenia"] = (
                        "jednostki nie ma w składzie pod kluczem "
                        f"{klucz.akt_skrot}|{klucz.numer_norm}"
                    )
            wyniki.append(wpis)
        zegar.etap("zlozenie")

        odpowiedz = {
            "zapytanie": tekst,
            "rozbior": r.jako_json(),
            "tor": "dosłowny" if czolo else "+".join(listy) or "brak",
            "pominieto": pominieto,
            "zrodlo_danych": wspolne.tryb(),
            "limit": limit,
            "wynikow": len(wyniki),
            "wyniki": wyniki,
            "czas_ms": zegar.podsumowanie(),
        }
        # Budżet z rozdz. 13.1 dotyczy samego wyszukania; złożenie RAG plan
        # liczy osobno („dodaje rząd 20 ms na jednostkę"), więc jego czas jest
        # odejmowany przed porównaniem i sprawdzany własnym progiem.
        # Próg adresowany (10 ms) dotyczy obwodu zwartego przez tor dosłowny.
        # Zapytanie adresowane bez trafienia przeszło drogą opisową — liczone
        # progiem opisowym, żeby nie zaniżać dotrzymania progu adresowanego.
        prog = PROG_ADRESOWANE_MS if czolo else PROG_OPISOWE_MS
        czas_zlozenia = zegar.etapy.get("zlozenie", 0.0)
        czas_szukania = round(zegar.razem_ms - czas_zlozenia, 2)
        odpowiedz["prog_ms"] = prog
        odpowiedz["czas_szukania_ms"] = czas_szukania
        odpowiedz["prog_dotrzymany"] = czas_szukania <= prog
        if zloz_rag and wyniki:
            na_jednostke = czas_zlozenia / len(wyniki)
            odpowiedz["prog_zlozenia_ms"] = PROG_ZLOZENIA_MS
            odpowiedz["prog_zlozenia_dotrzymany"] = na_jednostke <= PROG_ZLOZENIA_MS
        self._do_dziennika(odpowiedz)
        return odpowiedz

    def _klucz(self, trafienie: tory.Trafienie, r: rz.Rozbior) -> zlozenie.KluczJednostki:
        """Z trafienia toru robi klucz jednostki — tożsamość aktu i numer po normalizacji.

        Tor dosłowny rozstrzyga akt po ELI (rozwiązanie skrótu, `skroty.py`),
        więc jego ELI jest tożsamością i wchodzi do klucza. Skrót z rozbioru
        („kkw") dopisujemy tylko wtedy, gdy nie mamy nic pewniejszego: gdy
        poprawka imienników skierowała skrót na inny akt, ten akt skrótu w
        kolumnie `skrot` nie nosi i warunek po skrócie wyciąłby go z wyniku.
        """
        skrot = trafienie.akt_skrot
        eli = trafienie.eli if trafienie.tor == "dosłowny" else None
        if not skrot and not eli:
            skrot = r.akt_skrot
        numer = None
        if trafienie.oznaczenie:
            numer = zlozenie._numer_z_oznaczenia(trafienie.oznaczenie)
        if not numer and r.jednostka:
            numer = r.jednostka
        if not numer and trafienie.etykieta:
            numer = zlozenie._numer_z_oznaczenia(trafienie.etykieta.split("·")[0])
        return zlozenie.KluczJednostki(skrot, rz.norm_jednostka(numer) if numer else None,
                                       eli=eli)

    def _klucz_po_eli(self, trafienie: tory.Trafienie,
                      klucz: zlozenie.KluczJednostki) -> zlozenie.KluczJednostki | None:
        """Klucz zapasowy trafienia wektorowego: ELI z ładunku i numer, jaki nosi baza.

        Ładunek wektorów trzyma skrót aktu z dawnej lex.db („KRO”, „DU/1964/93”,
        „ORDYNACJA-PODATKOWA”), a `akty.akt.skrot` inny („KRIO”) albo żaden.
        Złożenie po skrócie nie znajdowało wtedy jednostki, a most API gubił
        trafienie w całości: „władza rodzicielska” i „rozwód z orzeczeniem
        o winie” dawały pusty wynik, choć wektor trafił w art. 93 i 57 KRO
        (07.10.2026). ELI ładunku jest tożsamością aktu; numer bierzemy dokładny,
        a gdy go nie ma — spłaszczony („613” w etykiecie to `61^3` w bazie).
        """
        if trafienie.tor == "dosłowny" or not trafienie.eli or not klucz.numer_norm:
            return None
        if wspolne.tryb() != "postgresql":
            return None
        w = wspolne.schemat
        numer = klucz.numer_norm
        wiersze = wspolne.postgres().pytaj(
            f"""SELECT j.numer_kanon
                FROM {w('akty')}.jednostka j
                JOIN {w('akty')}.akt a ON a.id = j.akt_id
                WHERE a.eli = %(eli)s
                  AND (j.numer_kanon = %(numer)s OR replace(j.numer_kanon, '^', '') = %(numer)s)
                ORDER BY (j.numer_kanon = %(numer)s) DESC, j.pozycja
                LIMIT 1""",
            {"eli": trafienie.eli, "numer": numer},
        )
        if not wiersze:
            return None
        return zlozenie.KluczJednostki(None, wiersze[0]["numer_kanon"], eli=trafienie.eli)

    def _do_dziennika(self, odpowiedz: dict) -> None:
        """Dziennik czasów — z niego liczy się dotrzymanie progów z rozdz. 13.3."""
        try:
            wspolne.DZIENNIKI.mkdir(parents=True, exist_ok=True)
            with DZIENNIK.open("a", encoding="utf-8") as plik:
                plik.write(json.dumps({
                    "kiedy": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "zapytanie": odpowiedz["zapytanie"][:200],
                    "rodzaj": odpowiedz["rozbior"]["rodzaj"],
                    "tor": odpowiedz["tor"],
                    "wynikow": odpowiedz["wynikow"],
                    "czas_ms": odpowiedz["czas_ms"],
                    "czas_szukania_ms": odpowiedz["czas_szukania_ms"],
                    "prog_ms": odpowiedz["prog_ms"],
                    "prog_dotrzymany": odpowiedz["prog_dotrzymany"],
                }, ensure_ascii=False) + "\n")
        except OSError:
            pass

    # ─────────────────────────── punkty proste ──────────────────────────

    def danacolex(self, nr: int) -> dict | None:
        """Rozwiązanie numeru na byt dowolnego rodzaju — w PostgreSQL przez `wspolne.indeks`."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            wiersze = wspolne.postgres().pytaj(
                f"SELECT nr, rodzaj, schemat, tabela, klucz, adres_trwaly, etykieta "
                f"FROM {w('wspolne')}.indeks WHERE nr = %(nr)s", {"nr": nr})
            if not wiersze:
                return None
            wpis = wiersze[0]
            if wpis["rodzaj"] == "orzeczenie":
                return {"rodzaj": "orzeczenie", **(self.sklad.orzeczenie(nr) or {})}
            if wpis["rodzaj"] == "akt":
                akt = wspolne.postgres().pytaj(
                    f"SELECT eli FROM {w('akty')}.akt WHERE nr = %(nr)s", {"nr": nr})
                return {"rodzaj": "akt", **(self.sklad.akt(akt[0]["eli"]) or {})}
            return {"rodzaj": wpis["rodzaj"], "adres": wpis["adres_trwaly"],
                    "nr": wpis["etykieta"]}

        # Skład plikowy: numery DanacoLex mają na razie wyłącznie orzeczenia
        # (rozdz. 10 nadaje je pozostałym bytom dopiero w PostgreSQL).
        orzeczenie = self.sklad.orzeczenie(nr)
        if orzeczenie is not None:
            return {"rodzaj": "orzeczenie", **orzeczenie}
        return None

    def stan(self) -> dict:
        """Liczby z ostatniego biegu — nigdy liczone na żywo (rozdz. 13.3)."""
        if wspolne.tryb() == "postgresql":
            w = wspolne.schemat
            wiersze = wspolne.postgres().pytaj(
                # Ostatni bieg każdego etapu, nie ostatni bieg w ogóle: etapy kończą się
                # w różnym czasie, a przekrój ma pokazywać stan całej budowy.
                f"""SELECT DISTINCT ON (etap)
                           etap, wyjscie AS wierszy, koniec::text AS zakonczono,
                           wynik, odrzucone, metryka AS uwagi
                    FROM {w('wspolne')}.dziennik_biegow
                    ORDER BY etap, id DESC""", {})
            return {"zrodlo_danych": "postgresql", "bieg": wiersze}

        import sqlite3

        wynik: dict = {"zrodlo_danych": "pliki", "indeks_uslugi": []}
        if zlozenie.BAZA_INDEKSU.exists():
            db = sqlite3.connect(f"file:{zlozenie.BAZA_INDEKSU}?mode=ro", uri=True)
            wynik["indeks_uslugi"] = [
                {"etap": e, "wierszy": w, "sekund": s, "zbudowano": k}
                for e, w, s, k in db.execute(
                    "SELECT etap, wierszy, sekund, zbudowano FROM metryka ORDER BY etap")
            ]
            db.close()
        wynik["qdrant"] = self._stan_qdrant()
        wynik["tory"] = {
            "dosłowny": "gotowy" if self.doslowny.gotowy else "brak indeksu",
            "wektorowy": "gotowy" if self.wektorowy.gotowy else "Qdrant nie odpowiada",
        }
        wynik["postgresql"] = {
            **wspolne.postgres().stan(),
            "uwaga": ("tor pełnotekstowy w pełni i `stan_na` działają dopiero, gdy "
                      "rozdz. 5–9 zapełnią `akty` i `orzecznictwo`"),
        }
        return wynik

    def _stan_qdrant(self) -> dict:
        import requests

        wynik: dict = {}
        for kolekcja in ("lex_przepisy", "lex_akty"):
            try:
                odpowiedz = requests.get(
                    f"{wspolne.QDRANT}/collections/{kolekcja}", headers=tory.naglowki_qdrant(), timeout=3)
                dane = odpowiedz.json().get("result", {})
                wynik[kolekcja] = {"punktow": dane.get("points_count"),
                                   "stan": dane.get("status")}
            except Exception as blad:
                wynik[kolekcja] = {"blad": str(blad)[:120]}
        return wynik


SILNIK = Silnik()


# ───────────────────────────── obsługa żądań ────────────────────────────────


class Obsluga(BaseHTTPRequestHandler):
    def finish(self) -> None:
        try:
            super().finish()
        finally:
            wspolne.zamknij_postgres_watku()

    server_version = "DanacoLEX/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        print(f"{self.address_string()} {format % args}", flush=True)

    def _odpowiedz(self, kod: int, dane) -> None:
        tresc = json.dumps(dane, ensure_ascii=False, indent=1).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.end_headers()
        self.wfile.write(tresc)

    def _blad(self, kod: int, powod: str) -> None:
        self._odpowiedz(kod, {"blad": powod, "zrodlo_danych": wspolne.tryb()})

    # — GET —

    def do_GET(self) -> None:
        rozbity = urlparse(self.path)
        czesci = [unquote(c) for c in rozbity.path.strip("/").split("/") if c]
        pytania = parse_qs(rozbity.query)
        try:
            if any("\x00" in c for c in czesci) or "\x00" in unquote(rozbity.query):
                raise BladZadania("adres zawiera niedozwolony znak NUL")
            self._kieruj_get(czesci, pytania)
        except Exception as blad:
            kod = _kod_bledu(blad)
            if kod == 500:
                traceback.print_exc()
            opis = f"{type(blad).__name__}: {blad}"
            if kod == 504:
                opis = "zapytanie przekroczyło limit czasu bazy (8 s) — zawęź kryteria"
            self._blad(kod, opis)

    def _kieruj_get(self, czesci: list[str], pytania: dict) -> None:
        if not czesci or czesci == ["stan"]:
            self._odpowiedz(200, SILNIK.stan())
            return

        # Przegladanie bez znajomosci numeru: polki wydawcy — kodeksy, hasla
        # przedmiotowe, terytorium. `/przegladaj` daje polki, `/przegladaj/<kod>`
        # ich zawartosc, `/przegladaj/haslo/<id>` akty opisane danym haslem.
        if czesci and czesci[0] == "zasoby":
            self._odpowiedz(200, SILNIK.zasoby(pytania))
            return

        if czesci and czesci[0] == "kategorie":
            self._odpowiedz(200, SILNIK.kategorie(czesci[1:], pytania))
            return

        if czesci and czesci[0] == "przegladaj":
            self._odpowiedz(200, SILNIK.przegladaj(czesci[1:], pytania))
            return

        if czesci[0] == "danacolex" and len(czesci) == 2:
            nr = wspolne.rozbierz_numer(czesci[1])
            if nr is None:
                self._blad(400, "numer DanacoLex to od pięciu do dziesięciu cyfr")
                return
            byt = SILNIK.danacolex(nr)
            self._odpowiedz(200 if byt else 404,
                            byt or {"blad": f"numer {czesci[1]} nie rozwiązuje się do bytu"})
            return

        if czesci[0] == "orzeczenia" and len(czesci) in (2, 3):
            nr = wspolne.rozbierz_numer(czesci[1]) or (
                int(czesci[1]) if czesci[1].isdigit() else None)
            if nr is None:
                self._blad(400, "numer orzeczenia musi być liczbą")
                return
            if len(czesci) == 3 and czesci[2] == "linia":
                self._odpowiedz(200, {"nr": wspolne.numer(nr),
                                      "linie": SILNIK.sklad.linie_orzeczenia(nr)})
                return
            z_trescia = pytania.get("tresc", ["tak"])[0] != "nie"
            orzeczenie = SILNIK.sklad.orzeczenie(nr, z_trescia)
            self._odpowiedz(200 if orzeczenie else 404,
                            orzeczenie or {"blad": f"brak orzeczenia {nr}"})
            return

        if czesci[0] == "akty" and len(czesci) >= 4:
            eli = "/".join(czesci[1:4])
            if len(czesci) == 4:
                akt = SILNIK.sklad.akt(eli)
                self._odpowiedz(200 if akt else 404, akt or {"blad": f"brak aktu {eli}"})
                return
            jednostka = czesci[4]
            klucz = _klucz_z_adresu(eli, jednostka)
            if klucz is None:
                # Adres poprawny, a jednostki w akcie nie ma — to 404, nie 400.
                if re.match(r"^(?:art|par|§)[-.]?\s*\d", jednostka, re.IGNORECASE):
                    self._blad(404, f"brak jednostki „{jednostka}” w akcie {eli}")
                else:
                    self._blad(400, f"nie rozumiem adresu jednostki „{jednostka}”")
                return
            if len(czesci) == 6 and czesci[5] == "brzmienia":
                self._odpowiedz(200, {"adres": f"/akty/{eli}/{jednostka}",
                                      "brzmienia": SILNIK.sklad.brzmienia(klucz)})
                return
            stan_na = _data(pytania.get("stan_na", [None])[0])
            obiekt = zlozenie.zloz(SILNIK.sklad, klucz, stan_na)
            self._odpowiedz(200 if obiekt else 404,
                            obiekt or {"blad": f"brak jednostki {jednostka} w akcie {eli}"})
            return

        if czesci[0] == "repozytorium":
            # Przeglądanie drzewa stało na indeksie przejściowym SQLite, zdjętym
            # 21.09.2026 razem z jego budowaniem. Wraca z nowym silnikiem, który
            # weźmie drzewo z PostgreSQL — do tego czasu punkt mówi prawdę.
            self._blad(501, "przeglądanie repozytorium wraca z nowym silnikiem "
                            "(indeks przejściowy zdjęty 21.09.2026)")
            return

        self._blad(404, f"nieznany punkt: /{'/'.join(czesci)}")

    # — POST —

    def do_POST(self) -> None:
        rozbity = urlparse(self.path)
        if rozbity.path.rstrip("/") != "/zapytanie":
            self._blad(404, "jedyny punkt POST to /zapytanie")
            return
        try:
            dlugosc = int(self.headers.get("Content-Length") or 0)
            zadanie = json.loads(self.rfile.read(dlugosc) or b"{}")
            if not isinstance(zadanie, dict):
                raise BladZadania("ciało żądania musi być obiektem JSON")
            tekst = zadanie.get("tekst")
            if tekst is not None and not isinstance(tekst, str):
                raise BladZadania("pole `tekst` musi być tekstem")
            tekst = (tekst or "").replace("\x00", " ").strip()
            if not tekst:
                self._blad(400, "pole `tekst` jest wymagane")
                return
            self._odpowiedz(200, SILNIK.zapytanie(
                tekst,
                stan_na=_data(zadanie.get("stan_na")),
                limit=_liczba(zadanie.get("limit"), 10, 1, 200),
                zloz_rag=bool(zadanie.get("zlozenie", True)),
                orzeczen=_liczba(zadanie.get("orzeczen"), zlozenie.ORZECZEN_NA_STRONE, 0, 500, "orzeczen"),
            ))
        except Exception as blad:
            kod = _kod_bledu(blad)
            if kod == 500:
                traceback.print_exc()
            self._blad(kod, f"{type(blad).__name__}: {blad}")


def _klucz_z_adresu(eli: str, jednostka: str) -> zlozenie.KluczJednostki | None:
    """`/akty/DU/1964/93/art-415` → klucz jednostki. Adres trwały jest tożsamością."""
    import re
    import sqlite3

    # Indeks górny w adresie: `art-385_1`, `art-385-1` (slug API), `art-385^1`, `art-385¹`.
    m = re.match(r"^(?:art|par|§)[-.]?\s*([0-9]+[a-z]*)(?:[-_^](\d+)|([⁰¹²³⁴⁵⁶⁷⁸⁹]+))?$", jednostka, re.IGNORECASE)
    if not m:
        return None
    numer = rz.norm_jednostka(m.group(1) + (f"^{m.group(2)}" if m.group(2) else m.group(3) or ""))
    if wspolne.tryb() == "postgresql":
        # Sam numer jednostki nie jest tożsamością — `art-415` ma kilkaset
        # aktów. Adres rozwiązujemy przez ELI, a skrót aktu dokładamy dla
        # dalszych kroków złożenia (orzeczenia, linie, komentarze).
        w = wspolne.schemat
        wiersze = wspolne.postgres().pytaj(
            f"""SELECT j.id, a.skrot
                FROM {w('akty')}.jednostka j
                JOIN {w('akty')}.akt a ON a.id = j.akt_id
                WHERE a.eli = %(eli)s AND j.numer_kanon = %(numer)s
                LIMIT 1""",
            {"eli": eli, "numer": numer},
        )
        if not wiersze:
            return None
        return zlozenie.KluczJednostki(wiersze[0]["skrot"], numer,
                                       id=wiersze[0]["id"], eli=eli)
    if not zlozenie.BAZA_INDEKSU.exists():
        return None
    db = sqlite3.connect(f"file:{zlozenie.BAZA_INDEKSU}?mode=ro", uri=True)
    # Skrót bierzemy z jednostek tego aktu, nie z wiersza aktu: gdy akt leży
    # w źródle pod dwoma skrótami, jednostki pokazują oba, a właściwy jest ten
    # kodeksowy — pod nim zapisane są powołania w orzeczeniach.
    skroty = [w[0] for w in db.execute(
        "SELECT DISTINCT akt_skrot FROM jednostka WHERE eli = ? AND numer_norm = ?",
        (eli, numer))]
    if not skroty:
        wiersz = db.execute("SELECT skrot FROM akt WHERE eli = ?", (eli,)).fetchone()
        skroty = [wiersz[0]] if wiersz and wiersz[0] else []
    db.close()
    wybrany = None
    for skrot in skroty:
        wybrany = wspolne.lepszy_skrot(wybrany, skrot)
    return zlozenie.KluczJednostki(wybrany, numer)


def main() -> int:
    p = argparse.ArgumentParser(description="Usługa zapytań Danaco LEX (odbiorcą jest agent).")
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--adres", default=ADRES, help="wyłącznie pętla zwrotna")
    p.add_argument("--bez-rozgrzania", action="store_true",
                   help="nie wczytuj modelu i indeksów przy starcie")
    a = p.parse_args()
    if a.adres not in ("127.0.0.1", "localhost", "::1"):
        sys.exit("Usługa nasłuchuje wyłącznie na pętli zwrotnej (rozdz. 13.3).")
    # Kolejka nasłuchu 128 zamiast domyślnych 5: przy serii równoczesnych
    # pytań z API i mostów jądro zrywało połączenia (07.10.2026).
    serwer = type("Serwer", (ThreadingHTTPServer,), {"request_queue_size": 128})((a.adres, a.port), Obsluga)
    print(f"usługa zapytań: http://{a.adres}:{a.port} · skład: {wspolne.tryb()}", flush=True)
    if not a.bez_rozgrzania:
        # Rozgrzanie w wątku pobocznym: gniazdo jest już otwarte, więc agent
        # może pytać od razu, a nie czeka na wczytanie modelu.
        threading.Thread(target=SILNIK.rozgrzej, daemon=True).start()
    print("punkty: POST /zapytanie · GET /danacolex/{nr} · /akty/{eli}[/{jednostka}"
          "[/brzmienia]] · /orzeczenia/{nr}[/linia] · /repozytorium/{drzewo}/{ścieżka}"
          " · /stan", flush=True)
    try:
        serwer.serve_forever()
    except KeyboardInterrupt:
        print("zatrzymano", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
