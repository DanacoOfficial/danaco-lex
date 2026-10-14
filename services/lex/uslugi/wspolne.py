#!/usr/bin/env python3
"""Wspólny spód usług Danaco LEX — ścieżki, numer DanacoLex, dostęp do składów.

Warstwa zapytań (rozdz. 13) i repozytorium (rozdz. 14) czytają dane z dwóch
składów i muszą działać niezależnie od tego, który już stoi:

  postgresql  — skład docelowy planu (`wspolne.indeks`, `akty`, `orzecznictwo`,
                `pismiennictwo`, `repozytorium`); stawia go osobne zlecenie
  pliki       — kanoniczne pliki biblioteki wraz z indeksami usługi z
                katalogu biegów; tryb przejściowy — indeksy zdjęto 21.09.2026,
                więc do odtworzenia razem z nową warstwą wektorową

Tryb rozpoznaje `tryb()`: gdy PostgreSQL odpowiada, idzie do PostgreSQL, w innym
razie do plików. Kod wyżej nigdy nie zgaduje — pyta `tryb()` i zapisuje wynik
w polu `zrodlo_danych` odpowiedzi, żeby agent wiedział, skąd ma treść.

Zasada nadrzędna planu obowiązuje w obu trybach: treść prawa w odpowiedzi
pochodzi wyłącznie ze składu, nic nie jest generowane ani streszczane.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import subprocess
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

KORZEN = Path(__file__).resolve().parents[1]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)

# Dane projektu (biblioteka źródeł, biegi) leżą w environments/production/data projektu; zmienna DANACO_LEX_DANE podaje inny korzeń.
DANE = Path(os.environ.get("DANACO_LEX_DANE") or (KORZEN.parents[1] / "environments" / "production" / "data"))
ZRODLA = DANE / "zrodla_biblioteka"
# Etykiety wektorów i indeksy przejściowe usługi nie są źródłem prawa — w bibliotece
# nie stoją. Poprzedni skład (`wyciag/wektory`, `uslugi/indeksy`) zdjęto 21.09.2026
# razem z materiałem pośrednim; nowa warstwa wektorowa policzy je w katalogu biegów.
# Każdy odczyt jest osłonięty `.exists()`, więc usługa działa bez nich — odpowiada
# wtedy z PostgreSQL-a i Qdranta.
WEKTORY = _miejsca.roboczy("wektory")
INDEKSY = _miejsca.roboczy("indeksy-uslugi")
ROBOCZE = _miejsca.ROBOCZE
# Dziennik czasów działającej usługi to dziennik aplikacji — jednostka systemd podaje
# go zmienną LEX_DZIENNIKI (/danaco-server/danaco-services/logs/danaco-lex/production/zapytania);
# bez niej zostaje katalog biegów, jak przy uruchomieniu ręcznym.
DZIENNIKI = Path(os.environ["LEX_DZIENNIKI"]) if os.environ.get("LEX_DZIENNIKI") \
    else _miejsca.roboczy("dzienniki")

QDRANT = os.environ.get("LEX_QDRANT", "http://127.0.0.1:6333")
MODEL_ZANURZEN = os.environ.get("LEX_MODEL", str(KORZEN.parents[1] / "environments" / "production" / "zapytania" / "data" / "modele" / "embedder"))
PSQL = "/danaco-server/danaco-services/postgresql/app/bin/psql"
PSQL_BIBLIOTEKI = "/danaco-server/danaco-services/postgresql/app/usr/lib/x86_64-linux-gnu"

# Klaster `lex` z rozdz. 3.1 (dokumentacja/STAN-BUDOWY.md): nasłuch wyłącznie
# na 127.0.0.1, rola `lex_odczyt` z wymuszonym `default_transaction_read_only`,
# hasło z `~/.pgpass` (sekrety leżą w `/etc/danaco/secrets/danaco-lex/`, nie tutaj).
PG_DSN = os.environ.get("LEX_PG_DSN", "host=127.0.0.1 port=5432 dbname=lex user=lex_odczyt")
# Schematy budowy stoją bez przyrostka (STAN-BUDOWY.md, rozdz. 4.1); gdyby
# publikacja z rozdz. 15 wprowadziła przyrostek, wystarczy zmienna środowiskowa.
PG_PRZYROSTEK = os.environ.get("LEX_PG_PRZYROSTEK", "")

# Tabele, bez których tryb PostgreSQL nie ma czego zwrócić. Sam fakt, że serwer
# odpowiada, nie wystarcza: rozdz. 5–9 dopiero zapełniają schematy treścią,
# a usługa nie może w tym czasie zwracać pustych odpowiedzi „z bazy".
TABELE_TRESCI = ("akty.jednostka", "orzecznictwo.orzeczenie")

# Kanoniczne pliki biblioteki (dokumentacja/DRZEWO-BIBLIOTEKI.md).
P_AKTY_WYKAZ = ZRODLA / "akty-prawne" / "wykaz" / "akty-wykaz.jsonl"
P_AKTY = ZRODLA / "akty-prawne" / "wykaz" / "akty" / "akty.0001.jsonl.zst"
P_ARTYKULY = sorted((ZRODLA / "przepisy" / "artykuly").glob("artykuly.*.jsonl.zst"))
P_ORZECZENIA_WYKAZ = ZRODLA / "orzecznictwo" / "wykaz" / "orzeczenia-wykaz-v4.jsonl"
P_KORPUS = ZRODLA / "orzecznictwo" / "korpus"
P_POWIAZANIA = ZRODLA / "orzecznictwo" / "powiazania"
P_MAPA_ID = ZRODLA / "orzecznictwo" / "mapa-id-danaco.tsv"
P_SADY = ZRODLA / "orzecznictwo" / "pomocnicze" / "taksonomia" / "drzewo-sadow.json"
P_TEZY = ZRODLA / "tezy" / "tezy-zebrane.jsonl"
P_AUTOTEZY = ZRODLA / "tezy" / "autotezy-komplet-20260915.jsonl"
P_LINIE = ZRODLA / "linie-orzecznicze" / "jednostki" / "linie.0001.jsonl.zst"
P_LINIA_ORZ = ZRODLA / "linie-orzecznicze" / "jednostki" / "linia_orzeczenia.0001.jsonl.zst"
P_KOMENTARZE = ZRODLA / "komentarze" / "jednostki" / "komentarze.0001.jsonl.zst"
P_KOMENTARZE_ZAKUP = ZRODLA / "komentarze" / "jednostki" / "komentarze-zakup-2026.jsonl.zst"
P_PISMIENNICTWO = ZRODLA / "komentarze" / "pismiennictwo.jsonl"
P_ETYKIETY_PRZEPISY = WEKTORY / "etykiety-przepisy.jsonl"
P_ETYKIETY_AKTY = WEKTORY / "etykiety-akty.jsonl"
P_SKROT_ELI = WEKTORY / "skrot-eli.json"
P_INDEKS_DOSLOWNY = WEKTORY / "indeks-doslowny.json"


# ─────────────────────────── numer DanacoLex ────────────────────────────────

RX_NUMER = re.compile(r"\[DanacoLex nr (\d{10})\]")


def numer(nr: int | str | None) -> str | None:
    """Postać zewnętrzna numeru: dziesięć cyfr z zerami wiodącymi.

    W trybie PostgreSQL etykietę generuje kolumna `wspolne.indeks.etykieta`
    i ta funkcja nie jest wołana — plan zabrania składania numeru w kodzie
    usługi. W trybie plikowym składu generującego nie ma, więc numer składa
    się tutaj, w jednym miejscu, i tylko tutaj.
    """
    if nr in (None, ""):
        return None
    return f"[DanacoLex nr {int(nr):010d}]"


def rozbierz_numer(tekst: str) -> int | None:
    """Wyjmuje numer z postaci zewnętrznej albo z samych cyfr.

    Postać pokazywana ma zawsze dziesięć cyfr z zerami wiodącymi
    (`[DanacoLex nr 0000922791]`), ale prawnik przepisujący numer do pisma
    procesowego zera wiodące pomija — „DanacoLex 922791". Wymaganie równo
    dziesięciu cyfr sprawiało, że **żaden** numer przepisany ręcznie się nie
    rozwiązywał: w rejestrze nie ma ani jednego numeru dziesięciocyfrowego,
    są sześcio-, siedmio- i dziewięciocyfrowe.
    """
    m = RX_NUMER.search(tekst)
    if m:
        return int(m.group(1))
    goly = tekst.strip().lstrip("0") or "0"
    return int(goly) if re.fullmatch(r"\d{1,10}", goly) else None


# ─────────────────────────── czytanie plików ────────────────────────────────


def czytaj_jsonl(sciezka: Path) -> Iterator[dict]:
    """Strumień rekordów z pliku .jsonl albo .jsonl.zst — bez wczytywania całości."""
    if not sciezka.exists():
        return
    if sciezka.suffix == ".zst":
        proces = subprocess.Popen(
            ["zstd", "-d", "-c", "-q", str(sciezka)], stdout=subprocess.PIPE
        )
        strumien: Any = io.TextIOWrapper(proces.stdout, encoding="utf-8")  # type: ignore[arg-type]
    else:
        proces = None
        strumien = sciezka.open(encoding="utf-8")
    try:
        for linia in strumien:
            if linia.strip():
                try:
                    yield json.loads(linia)
                except json.JSONDecodeError:
                    continue
    finally:
        strumien.close()
        if proces is not None:
            proces.wait()


def zapisz_json(sciezka: Path, dane: Any) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    tymczasowy = sciezka.with_suffix(sciezka.suffix + ".tmp")
    tymczasowy.write_text(
        json.dumps(dane, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    tymczasowy.replace(sciezka)


def wczytaj_json(sciezka: Path, domyslnie: Any = None) -> Any:
    if not sciezka.exists():
        return domyslnie
    return json.loads(sciezka.read_text(encoding="utf-8"))


RX_PUBLIKATOR = re.compile(
    r"(Dz\.?\s*U\.?|M\.?\s*P\.?)\s*(?:z\s*)?(\d{4})\s*(?:r\.?)?\s*(?:nr\s*\d+\s*)?"
    r"poz\.?\s*(\d+)", re.IGNORECASE
)


RX_SKROT_JAK_ELI = re.compile(r"^(?:DU|MP)/\d{4}/\d+$")


def lepszy_skrot(a: str | None, b: str | None) -> str | None:
    """Który z dwóch skrótów tego samego aktu jest właściwy.

    Źródło przepisów niesie akt dwa razy: raz pod skrótem kodeksowym („KC",
    z tytułami jednostek), raz pod samym ELI („DU/1964/93", z wyciągu ELI).
    Powołania w orzeczeniach posługują się skrótem kodeksowym, więc to on musi
    wygrać — inaczej jednostka znaleziona po ELI nie dopina żadnych orzeczeń.
    """
    if a is None:
        return b
    if b is None:
        return a
    a_jak_eli = bool(RX_SKROT_JAK_ELI.match(a))
    b_jak_eli = bool(RX_SKROT_JAK_ELI.match(b))
    if a_jak_eli != b_jak_eli:
        return b if a_jak_eli else a
    return a


def mapa_skrot_eli() -> dict[str, str]:
    """Skrót aktu → ELI. Dwa źródła, w tej kolejności.

    `skrot-eli.json` rozwiązuje 287 skrótów kodeksowych — to za mało, bo wykaz
    treści ma 43 004 akty, a bez ELI akt nie ma adresu trwałego i wypada
    z drzewa aktów. Drugie źródło to pole `publikator` z wykazu treści
    („Dz.U. 2019 poz. 503" → `DU/2019/503`); przyjmowane jest wyłącznie wtedy,
    gdy złożony ELI **istnieje w rejestrze** `akty-wykaz.jsonl` — inaczej
    byłby to adres zmyślony. Razem: rząd 34 tysięcy skrótów.
    """
    mapa: dict[str, str] = dict(wczytaj_json(P_SKROT_ELI, {}) or {})
    znane = {r["eli"] for r in czytaj_jsonl(P_AKTY_WYKAZ) if r.get("eli")}
    for rekord in czytaj_jsonl(P_AKTY):
        skrot = rekord.get("skrot")
        if not skrot or skrot in mapa:
            continue
        m = RX_PUBLIKATOR.search(rekord.get("publikator") or "")
        if not m:
            continue
        rodzaj = m.group(1).upper().replace(".", "").replace(" ", "")
        publikator = "DU" if rodzaj.startswith("DZU") else "MP"
        eli = f"{publikator}/{int(m.group(2))}/{int(m.group(3))}"
        if eli in znane:
            mapa[skrot] = eli
    return mapa


# ───────────────────────────── PostgreSQL ───────────────────────────────────


class Postgres:
    """Odczyt z PostgreSQL. Dwie drogi, w tej kolejności.

    psycopg    — sterownik w procesie, jedyny mieszczący się w budżecie rozdz. 13.1
                 (10 ms adresowane); instalacja, gdy skład stanie:
                 `uv pip install --python lex-zapytania/srodowisko/bin/python psycopg[binary]`
    psql       — klient wiersza poleceń z /danaco-server/danaco-services/postgresql/app; koszt
                 uruchomienia procesu to rząd 10 ms, więc budżetu nie trzyma, ale
                 pozwala usłudze pracować, zanim sterownik zostanie doinstalowany
    """

    def __init__(self, dsn: str = PG_DSN) -> None:
        self.dsn = dsn
        self._psycopg = None
        self._polaczenie = None
        try:
            import psycopg  # type: ignore

            self._psycopg = psycopg
        except ImportError:
            self._psycopg = None

    @property
    def droga(self) -> str:
        if self._psycopg is not None:
            return "psycopg"
        return "psql" if Path(PSQL).exists() else "brak"

    def stoi(self) -> bool:
        """Czy serwer odpowiada. Pytanie tanie — wynik nie jest zapamiętywany na stałe."""
        try:
            return self.pytaj("SELECT 1 AS jeden") == [{"jeden": 1}]
        except Exception:
            return False

    def stan(self) -> dict:
        """Co w składzie stoi: serwer, schematy, tabele treści i ich zapełnienie."""
        wynik: dict = {"droga": self.droga, "dsn": self.dsn, "stoi": False,
                       "tabele": {}, "zdatny": False}
        try:
            wiersze = self.pytaj(
                "SELECT " + ", ".join(
                    f"to_regclass('{schemat(t.split('.')[0])}.{t.split('.')[1]}')::text "
                    f"AS t{i}" for i, t in enumerate(TABELE_TRESCI)
                )
            )
        except Exception as blad:
            wynik["blad"] = str(blad)[:200]
            return wynik
        wynik["stoi"] = True
        istnieja = []
        for i, nazwa in enumerate(TABELE_TRESCI):
            jest = wiersze[0][f"t{i}"] is not None
            wynik["tabele"][nazwa] = "jest" if jest else "brak"
            istnieja.append(jest)
        if all(istnieja):
            try:
                ile = self.pytaj(
                    f"SELECT count(*) AS ile FROM {schemat('akty')}.jednostka"
                )[0]["ile"]
                wynik["tabele"]["akty.jednostka.wierszy"] = int(ile)
                wynik["zdatny"] = int(ile) > 0
            except Exception as blad:
                wynik["blad"] = str(blad)[:200]
        return wynik

    def zdatny(self) -> bool:
        """Czy z PostgreSQL da się już odpowiadać treścią — nie tylko czy serwer żyje."""
        return bool(self.stan().get("zdatny"))

    def pytaj(self, sql: str, parametry: dict | None = None) -> list[dict]:
        if self._psycopg is not None:
            return self._pytaj_psycopg(sql, parametry or {})
        return self._pytaj_psql(sql, parametry or {})

    def _pytaj_psycopg(self, sql: str, parametry: dict) -> list[dict]:
        psycopg = self._psycopg
        if self._polaczenie is None or self._polaczenie.closed:
            self._polaczenie = psycopg.connect(self.dsn, autocommit=True)  # type: ignore[union-attr]
            # Zapytanie, ktore trafi na brakujacy indeks, potrafi liczyc
            # godzinami i zajac wszystkie watki uslugi — 17.09.2026 usluga
            # stanela w ten sposob dwa razy, bo tor prawa miejscowego liczyl
            # to_tsvector w locie po 31 mln jednostek. Limit zamienia zwis
            # calej uslugi w blad jednego pytania.
            # Osiem sekund, nie czterdziesci piec: tory ida po kolei, wiec jeden
            # tor na brakujacym indeksie opoznia **cala** odpowiedz o swoj limit.
            # Przy 45 s pytanie o prawo miejscowe trwalo ponad minute, choc samo
            # liczylo sie 0,3 s — reszte zjadl tor nadzoru czekajacy na indeks.
            self._polaczenie.execute("SET statement_timeout = '8s'")
        with self._polaczenie.cursor() as kursor:  # type: ignore[union-attr]
            kursor.execute(sql, parametry)
            if kursor.description is None:
                return []
            kolumny = [k.name for k in kursor.description]
            return [dict(zip(kolumny, w)) for w in kursor.fetchall()]

    def _pytaj_psql(self, sql: str, parametry: dict) -> list[dict]:
        """Ta sama treść zapytania, parametry wstawione przez `format` PostgreSQL.

        Parametry nie są sklejane w Pythonie: idą osobno jako `\\set` i są
        cytowane przez serwer, więc wstrzyknięcie przez wartość nie przechodzi.
        """
        ustawienia = "".join(
            f"\\set {nazwa} {_cytuj_psql(wartosc)}\n" for nazwa, wartosc in parametry.items()
        )
        tresc = ustawienia + f"SELECT coalesce(json_agg(t), '[]') FROM ({sql}) t;\n"
        for nazwa in parametry:
            tresc = tresc.replace(f"%({nazwa})s", f":'{nazwa}'")
        wynik = subprocess.run(
            [PSQL, self.dsn, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-f", "-"],
            input=tresc,
            capture_output=True,
            text=True,
            timeout=60,
            # libpq leży w paczce poza ścieżkami systemu (`srodowisko.sh`); bez tego
            # psql nie startuje: „libpq.so.5: cannot open shared object file”.
            env={**os.environ, "LD_LIBRARY_PATH": ":".join(
                filter(None, [PSQL_BIBLIOTEKI, os.environ.get("LD_LIBRARY_PATH")]))},
        )
        if wynik.returncode != 0:
            raise RuntimeError(f"psql: {wynik.stderr.strip()[:300]}")
        return json.loads(wynik.stdout.strip() or "[]")


def _cytuj_psql(wartosc: Any) -> str:
    return "'" + str(wartosc).replace("\\", "\\\\").replace("'", "''") + "'"


_pg_watku = threading.local()
_tryb: tuple[str, float] | None = None
_TRYB_WAZNY_SEK = 30.0


def postgres() -> Postgres:
    """Polaczenie **na watek**, nie jedno na caly proces.

    Jedna instancja trzyma jedno gniazdo, wiec tory puszczone obok siebie
    ustawialy sie w kolejke do tego samego polaczenia i rownoleglosc nic nie
    dawala — pomiar: piec torow po kolei 2,6 s, te same tory „rownolegle"
    tez 2,5 s. Wlasne polaczenie na watek zdejmuje te kolejke.
    """
    pol = getattr(_pg_watku, "pol", None)
    if pol is None:
        pol = _pg_watku.pol = Postgres()
    return pol


def zamknij_postgres_watku() -> None:
    """Zamyka połączenie bieżącego wątku (koniec żądania albo zadania toru).

    Serwer zakłada wątek na każde żądanie, a tory dokładają własne wątki.
    Połączenie wątku zostawało otwarte do sprzątania pamięci — po 600
    żądaniach przy 32 klientach wisiało do 27 bezczynnych połączeń z klastrem
    (limit 100), więc szczyt ruchu mógł wyczerpać pulę serwera (07.10.2026).
    """
    pol = getattr(_pg_watku, "pol", None)
    if pol is None:
        return
    _pg_watku.pol = None
    polaczenie = getattr(pol, "_polaczenie", None)
    if polaczenie is not None:
        try:
            polaczenie.close()
        except Exception:
            pass


def tryb(odswiez: bool = False) -> str:
    """„postgresql" albo „pliki". Sprawdzenie ważne 30 s, żeby nie pytać co żądanie.

    PostgreSQL wygrywa dopiero, gdy **ma czym odpowiedzieć**: tabele treści
    istnieją i są zapełnione. Sam działający serwer z pustymi schematami
    zostawia usługę na składzie plikowym — inaczej odpowiedź byłaby pusta,
    a to wyglądałoby jak brak przepisu w prawie.
    """
    global _tryb
    teraz = time.monotonic()
    if not odswiez and _tryb is not None and teraz - _tryb[1] < _TRYB_WAZNY_SEK:
        return _tryb[0]
    wynik = "postgresql" if postgres().zdatny() else "pliki"
    _tryb = (wynik, teraz)
    return wynik


def schemat(nazwa: str) -> str:
    """Nazwa schematu z przyrostkiem budowy, gdy publikacja jeszcze nie przemianowała."""
    return f"{nazwa}{PG_PRZYROSTEK}"


# ───────────────────────────── pomiar czasu ─────────────────────────────────


class Zegar:
    """Pomiar etapów potoku — trafia do pola `czas_ms` odpowiedzi i do dziennika."""

    def __init__(self) -> None:
        self.start = time.perf_counter()
        self.etapy: dict[str, float] = {}
        self._ostatni = self.start

    def etap(self, nazwa: str) -> None:
        teraz = time.perf_counter()
        self.etapy[nazwa] = round((teraz - self._ostatni) * 1000, 2)
        self._ostatni = teraz

    @property
    def razem_ms(self) -> float:
        return round((time.perf_counter() - self.start) * 1000, 2)

    def podsumowanie(self) -> dict:
        return {"razem": self.razem_ms, **self.etapy}
