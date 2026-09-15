"""Wspólne elementy ładowaczy rozdziału 5 planu budowy — akty i przepisy.

Trzyma w jednym miejscu to, co robią tak samo `akty_wykaz.py`, `akty_tekst.py`
i `akty_jednostki.py`: kanoniczne ścieżki z manifestu, odmowę startu przy braku
pliku, mapę łańcucha tożsamości aktu, rozwiązywanie skrótów, połączenie z bazą,
metrykę biegu i kolejkę ręczną.

Moduł jest samowystarczalny celowo. `baza/ladowanie/wspolne.py` prowadzi inny
agent (rozdz. 6–9) i zmienia go w trakcie — ładowacze aktów nie mogą się psuć
od cudzej zmiany nazwy funkcji.

Tryb `na-sucho` (alias `--sucho`) liczy wszystko na plikach źródłowych i nie
dotyka bazy: etap da się sprawdzić, zanim inny agent postawi schematy.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections.abc import Iterator
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLA = KORZEN / "zrodla"
DZIENNIKI = KORZEN / "dzienniki"
ROBOCZE = KORZEN / "baza" / "dane-posrednie" / "akty"

ETAP = "akty"

# --- Pliki kanoniczne (MANIFEST-BAZY.md, 15.09.2026) ------------------------
# Ścieżki w postaci ustalonej przez drzewo źródeł (decyzja 36); stare
# `zrodla/wyciag/...` są dowiązaniami do tych samych i-węzłów.

WYKAZ = ZRODLA / "01-akty-prawne/wykaz/akty-wykaz.jsonl"
ARTYKULY = [
    ZRODLA / f"02-przepisy/artykuly/artykuly.000{i}.jsonl.zst" for i in range(1, 6)
]
HISTORYCZNE = [
    ZRODLA / f"02-przepisy/artykuly/artykuly_historyczne.000{i}.jsonl.zst"
    for i in (1, 2)
]
OS_CZASU = ZRODLA / "02-przepisy/N7-v1/przepisy-daty-v1.jsonl"

# Tablice bazy zastanej: rozwiązanie `akt_skrot` → ELI oraz daty wersji.
AKTY_ZRODLO = ZRODLA / "01-akty-prawne/wykaz/akty/akty_zrodlo.0001.jsonl.zst"
AKTY_WERSJE = ZRODLA / "01-akty-prawne/wykaz/akty/akty_wersje.0001.jsonl.zst"
AKTY_ALIASY = ZRODLA / "01-akty-prawne/wykaz/akty/akty_aliasy.0001.jsonl.zst"
AKTY_METRYKI = ZRODLA / "01-akty-prawne/wykaz/akty/akty.0001.jsonl.zst"

# Warstwa poprawki nad `akty_zrodlo` — skróty rozwiązywane na akty-imienniki
# ze złych lat. Produkt `baza/segmentacja/napraw_imienniki_skrotow.py`; nieobecność
# pliku nie jest błędem (wtedy obowiązuje samo `akty_zrodlo`) — ale skutkiem jest
# ciche zejście na akt-imiennik, np. `KKW` na kodeks z 1969 r. uchylony w 1998 r.
# Dlatego pierwszeństwo ma kopia wersjonowana w repozytorium.
_POPRAWKA_REPO = KORZEN / "baza/segmentacja/skroty/poprawka-skrotow.jsonl"
_POPRAWKA_ROBOCZA = KORZEN / "baza/dane-posrednie/skroty-v3/poprawka-skrotow.jsonl"
POPRAWKA_SKROTOW = _POPRAWKA_REPO if _POPRAWKA_REPO.exists() else _POPRAWKA_ROBOCZA

# Korpusy treści — reguła doboru z 5.2.
ELI_U = ZRODLA / "01-akty-prawne/eli-U"
ELI_T = ZRODLA / "01-akty-prawne/eli-T"
ELI_O_TEKST = ZRODLA / "01-akty-prawne/eli-O-tekst"
ELI_SEJM_HTML = ZRODLA / "01-akty-prawne/eli-sejm-html"
ELI_O_OCR = ZRODLA / "01-akty-prawne/eli-O-ocr"
ELI_O_OCR_STRONY = ZRODLA / "01-akty-prawne/eli-O-ocr-strony"
UZUPELNIENIA = ZRODLA / "01-akty-prawne/eli-uzupelnienia-2026-09-14"
MAPA_ZASTAPIEN = UZUPELNIENIA / "mapa-zastapien.jsonl"

# Rejestr ELI — źródło przypisania nazwy pliku do adresu aktu. Plik źródłowy,
# nie produkt pośredni: indeksy w `weryfikacja/` bywają sprzątane między biegami.
REJESTR_ELI = ZRODLA / "01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
# Produkt kontroli zbiorów — filtr S4 (manifest: zostawić, nie kasować).
S4_WADY = ZRODLA / "90-poza-baza/weryfikacja-S3-S5/S4-wady-plikow.jsonl"
# Rozstrzygnięcie po rejestrze ELI, co w `eli-T` nie jest tekstem jednolitym:
# wiersz na każdy z 13 444 plików, pole `do_wydzielenia`. Zastępuje filtr
# budowany z wad S4, który nie znał 320 orzeczeń TK o sufiksie `L`.
ELI_T_KLASYFIKACJA = (
    ZRODLA / "90-poza-baza/weryfikacja-S3-S5/S4-eli-t-klasyfikacja.jsonl"
)
OCR_WYKAZY = KORZEN / "baza/ladowanie/ocr-wykazy"

# Powołania — 1 974 postaci oznaczenia aktu do tablicy oznaczeń (5.1).
POWIAZANIA = ZRODLA / "wyciag/powiazania"

# Pamięć podręczna pełnych tekstów wydobytych z PDF. Nie w `zrodla/`.
TEKSTY = ROBOCZE / "tekst"


class BrakPliku(RuntimeError):
    """Ładowacz odmawia startu, gdy pliku kanonicznego nie ma na dysku."""


def wymagaj(*sciezki: Path) -> None:
    brakujace = [str(s) for s in sciezki if not Path(s).exists()]
    if brakujace:
        raise BrakPliku(
            "Brak plików kanonicznych, ładowacz nie startuje:\n  "
            + "\n  ".join(brakujace)
        )


# --- Czytanie strumieniowe --------------------------------------------------


def wiersze_jsonl(sciezka: Path) -> Iterator[dict]:
    """Wiersze JSONL, także spod `.zst`.

    Dzielimy po bajcie 0x0A, nie przez `splitlines()`: w tekstach przepisów
    stoją U+0085 i U+2028, które `splitlines()` bierze za koniec wiersza
    i po cichu rozrywa rekord JSON w połowie.
    """
    sciezka = Path(sciezka)
    if str(sciezka).endswith(".zst"):
        proces = subprocess.Popen(
            ["zstd", "-dcq", str(sciezka.resolve())],
            stdout=subprocess.PIPE,
            bufsize=1 << 22,
        )
        strumien = proces.stdout
        assert strumien is not None

        def zamknij() -> None:
            strumien.close()
            proces.wait()
    else:
        strumien = open(sciezka, "rb")
        zamknij = strumien.close  # type: ignore[assignment]
    try:
        for surowy in strumien:
            surowy = surowy.strip()
            if not surowy:
                continue
            yield json.loads(surowy.decode("utf-8", "replace"))
    finally:
        zamknij()


def wiersze_wielu(sciezki) -> Iterator[dict]:
    for s in sciezki:
        yield from wiersze_jsonl(s)


# --- Tożsamość aktu ---------------------------------------------------------

RE_ELI = re.compile(r"^(DU|MP)/[0-9]{4}/[0-9]+$")
RE_ISAP = re.compile(r"^W(DU|MP)([0-9]{4})([0-9]{3})([0-9]{4})$")
# Nazwa pliku w konwencji ELI: D/M + rocznik + numer pozycji z zerami.
RE_NAZWA_ELI = re.compile(r"^([DM])([0-9]{4})([0-9]{4})([A-Za-z]*)$")


def czy_eli(tekst: str | None) -> bool:
    return bool(tekst) and bool(RE_ELI.match(tekst))  # type: ignore[arg-type]


def eli_z_isap(oznaczenie: str) -> str | None:
    """`WDU19640160093` → `DU/1964/93`. Człon środkowy to numer dziennika."""
    dop = RE_ISAP.match(oznaczenie or "")
    if not dop:
        return None
    return f"{dop.group(1)}/{dop.group(2)}/{int(dop.group(4))}"


def eli_z_nazwy_pliku(nazwa: str) -> str | None:
    """`D19640093Lj.pdf` → `DU/1964/93`; `M20020741Lj.pdf` → `MP/2002/741`."""
    rdzen = re.sub(r"\.(pdf|doc|txt|json)$", "", nazwa, flags=re.IGNORECASE)
    dop = RE_NAZWA_ELI.match(rdzen)
    if not dop:
        return None
    publikator = "DU" if dop.group(1) == "D" else "MP"
    return f"{publikator}/{int(dop.group(2))}/{int(dop.group(3))}"


class Lancuchy:
    """Mapa pozycji rejestru → głowa łańcucha tożsamości aktu.

    Tożsamością aktu jest adres ELI głowy łańcucha (5.1). Plik postaci T albo U
    leży pod adresem pozycji łańcucha (tekst jednolity Kodeksu rodzinnego ma
    adres `DU/2026/236`, a akt ma tożsamość `DU/1964/59`) — bez tej mapy tekst
    trafiłby do nieistniejącego aktu albo do kolejki.
    """

    def __init__(self) -> None:
        self.glowa: dict[str, str] = {}
        self.akt: dict[str, dict] = {}

    @classmethod
    def wczytaj(cls) -> Lancuchy:
        wymagaj(WYKAZ)
        self = cls()
        for rekord in wiersze_jsonl(WYKAZ):
            eli = rekord.get("eli")
            self.akt[eli] = rekord
            self.glowa[eli] = eli
            for pozycja in rekord.get("pozycje_lancucha") or []:
                adres = pozycja.get("eli")
                if adres:
                    self.glowa.setdefault(adres, eli)
        return self

    def do_glowy(self, eli: str | None) -> str | None:
        if not eli:
            return None
        return self.glowa.get(eli)


def wczytaj_skroty() -> dict[str, str]:
    """`akt_skrot` bazy zastanej → adres ELI pozycji rejestru.

    Skrótem bywa i `KC`, i sam adres `DU/1918/17`, i postać `DU2026.100`
    z bufora pobierania — tablica `akty_zrodlo` rozwiązuje wszystkie trzy.

    Na wierzchu leży **warstwa poprawki imienników** (`POPRAWKA_SKROTOW`).
    `akty_zrodlo` odwzorowuje część skrótów na akty-imienniki ze złych lat
    (`ORDYNACJA-PODATKOWA` → Ordynacja z **1934 r.**, `PRAWO-BANKOWE` → Prawo
    bankowe z **1975 r.**, `KKW` → Kodeks karny wykonawczy z **1969 r.**).
    Warstwę wytwarza `baza/segmentacja/napraw_imienniki_skrotow.py`, a regułę
    doboru aktu (pokrycie zbioru numerów jednostek, czas, pierwszeństwo aktu
    nieuchylonego) opisuje `baza/segmentacja/rozwiazywanie_skrotow_v3.py`.
    Samego źródła nie ruszamy.
    """
    wymagaj(AKTY_ZRODLO)
    mapa: dict[str, str] = {}
    for rekord in wiersze_jsonl(AKTY_ZRODLO):
        skrot, eli = rekord.get("skrot"), rekord.get("eli")
        if skrot and eli:
            mapa[skrot] = eli
    if AKTY_ALIASY.exists():
        for rekord in wiersze_jsonl(AKTY_ALIASY):
            alias, skrot = rekord.get("alias"), rekord.get("skrot")
            if alias and skrot and alias not in mapa and skrot in mapa:
                mapa[alias] = mapa[skrot]
    if POPRAWKA_SKROTOW.exists():
        for rekord in wiersze_jsonl(POPRAWKA_SKROTOW):
            skrot, eli = rekord.get("skrot"), rekord.get("eli")
            if skrot and eli:
                mapa[skrot] = eli
    return mapa


# --- Nazwa potoczna aktu (5.1) ----------------------------------------------

# Formuła „Ustawa z dnia 23 kwietnia 1964 r. — Kodeks cywilny”: głowa przed
# „z dnia” to typ aktu z organem, reszta to nazwa potoczna. Kotwica na początku
# napisu jest konieczna — w 149 493 tytułach „z dnia” pada też w środku,
# w powołaniu na akt zmieniany, i cięcie tam dałoby bezsens.
RE_FORMULA = re.compile(
    r"^[^,]{0,120}?\s+z\s+dnia\s+\d{1,2}\s+\S+\s+\d{4}\s*r\.?\s*", re.IGNORECASE
)
RE_SEPARATOR = re.compile(r"^[-–—−:.,]+\s*")


def nazwa_potoczna(tytul: str | None) -> str | None:
    """Tytuł po odcięciu formuły „Ustawa z dnia … r.”. Bez formuły → None."""
    if not tytul:
        return None
    dop = RE_FORMULA.match(tytul)
    if not dop:
        return None
    reszta = RE_SEPARATOR.sub("", tytul[dop.end() :].strip()).strip()
    reszta = reszta.rstrip(" .")
    return reszta or None


# --- Numer kanoniczny i ścieżka jednostki (5.3) -----------------------------

GORNE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
RE_OZNACZENIE = re.compile(
    r"^\s*(?P<rodzaj>art\.?|§|ust\.?|pkt)\s*(?P<numer>[0-9]+[^\s]*)", re.IGNORECASE
)
RODZAJ_SKROT = {"art": "art", "§": "par", "ust": "ust", "pkt": "pkt"}


def numer_kanon(numer: str | None, oznaczenie: str | None = None) -> str | None:
    """Kanoniczna postać numeru jednostki: `415`, `415a`, `305_1`.

    Indeks górny (art. 305¹) rozwijamy do `305_1`, a nie do `3051`: oba zapisy
    stoją w materiale obok siebie i sklejenie ich bez rozdzielnika zlewałoby
    art. 305¹ z nieistniejącym art. 3051 (rozszczepienia z naprawy N7).
    """
    surowy = numer
    if not surowy and oznaczenie:
        dop = RE_OZNACZENIE.match(oznaczenie)
        if dop:
            surowy = dop.group("numer")
    if not surowy:
        return None
    tekst = unicodedata.normalize("NFKC", str(surowy)).strip()
    # NFKC rozwija indeks górny do zwykłej cyfry, więc znaczniki zbieramy przed.
    tekst = str(surowy).strip()
    for znak, cyfra in zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"):
        tekst = tekst.replace(znak, "_" + cyfra)
    tekst = tekst.replace(" ", "").replace("(", "").replace(")", "")
    tekst = re.sub(r"\^(\d+)", r"_\1", tekst)
    tekst = tekst.rstrip(".")
    tekst = re.sub(r"[^0-9A-Za-z_]", "", tekst.lower())
    return tekst or None


def sciezka_ltree(oznaczenie: str | None, kanon: str | None) -> str | None:
    """Ścieżka `ltree` jednostki: `art.415`, `par.12`.

    Materiał źródłowy niesie wyłącznie poziom artykułu albo paragrafu
    (`artykuly` to jedna jednostka na artykuł), więc ścieżka ma dwa człony:
    rodzaj i numer. Głębsze poziomy (ust., pkt) wejdą, gdy segmentacja N6
    wyjdzie z pilotażu — struktura ścieżki jest na to gotowa.
    """
    if not kanon:
        return None
    rodzaj = "art"
    if oznaczenie:
        dop = RE_OZNACZENIE.match(oznaczenie)
        if dop:
            klucz = dop.group("rodzaj").rstrip(".").lower()
            rodzaj = RODZAJ_SKROT.get(klucz, "art")
    czlon = re.sub(r"[^0-9A-Za-z_]", "_", kanon)
    if not czlon or not re.match(r"^[0-9A-Za-z_]+$", czlon):
        return None
    return f"{rodzaj}.{czlon}"


# --- Metryka biegu (3.4, 4.4) -----------------------------------------------


class Metryka:
    """Metryka JSON biegu. Zapisuje się do `dzienniki/`, a przy trybie `wstaw`
    także do `wspolne.dziennik_biegow`."""

    def __init__(self, etap: str, skrypt: str, tryb: str):
        self.etap = etap
        self.skrypt = skrypt
        self.tryb = tryb
        self.start = _dt.datetime.now(_dt.timezone.utc)
        self.wejscie = 0
        self.wyjscie = 0
        self.odrzucone = 0
        self.dane: dict = {}
        self.sprawdzenia: list[dict] = []

    def sprawdz(self, nazwa: str, warunek: bool, szczegol=None) -> bool:
        self.sprawdzenia.append(
            {"nazwa": nazwa, "wynik": "ok" if warunek else "blad", "szczegol": szczegol}
        )
        return warunek

    @property
    def wszystko_ok(self) -> bool:
        return all(s["wynik"] == "ok" for s in self.sprawdzenia)

    def tresc(self) -> dict:
        koniec = _dt.datetime.now(_dt.timezone.utc)
        return {
            "etap": self.etap,
            "skrypt": self.skrypt,
            "tryb": self.tryb,
            "start": self.start.isoformat(timespec="seconds"),
            "koniec": koniec.isoformat(timespec="seconds"),
            "sekund": round((koniec - self.start).total_seconds(), 1),
            "wejscie": self.wejscie,
            "wyjscie": self.wyjscie,
            "odrzucone": self.odrzucone,
            "sprawdzenia": self.sprawdzenia,
            "wynik": "ok" if self.wszystko_ok else "blad",
            "dane": self.dane,
        }

    def zapisz(self, nazwa_pliku: str) -> Path:
        DZIENNIKI.mkdir(parents=True, exist_ok=True)
        sciezka = DZIENNIKI / nazwa_pliku
        sciezka.write_text(
            json.dumps(self.tresc(), ensure_ascii=False, indent=1), encoding="utf-8"
        )
        return sciezka


# --- Baza -------------------------------------------------------------------


def polaczenie(dsn: str | None = None):
    """Połączenie z PostgreSQL. Import sterownika stoi tutaj, a nie na górze
    modułu, żeby tryb `na-sucho` działał, zanim baza w ogóle stanie."""
    try:
        import psycopg
    except ImportError as blad:  # pragma: no cover - zależne od środowiska
        raise RuntimeError(
            "Brak sterownika psycopg — tryb `wstaw` niedostępny. "
            "Do czasu postawienia bazy używaj trybu `na-sucho`."
        ) from blad
    return psycopg.connect(dsn or os.environ.get("DANACO_LEX_DSN", ""))


def tabela_istnieje(polacz, schemat: str, tabela: str) -> bool:
    with polacz.cursor() as kursor:
        kursor.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{schemat}.{tabela}",))
        return bool(kursor.fetchone()[0])


def kolejka_reczna(
    polacz, schemat: str, tabela: str, klucz, powod: str, dane: dict
) -> None:
    """Pozycja bez rozstrzygnięcia idzie do kolejki z jawnym powodem, nigdy
    do `NULL` po cichu (zasada z 4.4)."""
    with polacz.cursor() as kursor:
        kursor.execute(
            "INSERT INTO wspolne.kolejka_reczna "
            "(etap, schemat, tabela, klucz, powod, dane) VALUES (%s,%s,%s,%s,%s,%s)",
            (ETAP, schemat, tabela, klucz, powod, json.dumps(dane, ensure_ascii=False)),
        )


def zapisz_dziennik_biegow(polacz, metryka: Metryka) -> None:
    tresc = metryka.tresc()
    with polacz.cursor() as kursor:
        kursor.execute(
            "INSERT INTO wspolne.dziennik_biegow "
            "(etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                tresc["etap"],
                tresc["skrypt"],
                tresc["start"],
                tresc["koniec"],
                tresc["wejscie"],
                tresc["wyjscie"],
                tresc["odrzucone"],
                json.dumps(tresc, ensure_ascii=False),
                tresc["wynik"],
            ),
        )


class Kolejka:
    """Kolejka ręczna działająca w obu trybach.

    Na sucho zapisuje pozycje do pliku w `baza/dane-posrednie/akty/`, przy wstawianiu
    dodatkowo do `wspolne.kolejka_reczna`. Dzięki temu powody odrzutów widać,
    zanim baza stanie.
    """

    def __init__(self, nazwa: str, polacz=None):
        ROBOCZE.mkdir(parents=True, exist_ok=True)
        self.sciezka = ROBOCZE / nazwa
        self.plik = open(self.sciezka, "w", encoding="utf-8")
        self.polacz = polacz
        self.licznik: dict[str, int] = {}

    def dodaj(self, schemat: str, tabela: str, klucz, powod: str, dane: dict) -> None:
        self.licznik[powod] = self.licznik.get(powod, 0) + 1
        self.plik.write(
            json.dumps(
                {
                    "etap": ETAP,
                    "schemat": schemat,
                    "tabela": tabela,
                    "klucz": klucz,
                    "powod": powod,
                    "dane": dane,
                },
                ensure_ascii=False,
            )
            + "\n"
        )
        if self.polacz is not None:
            kolejka_reczna(self.polacz, schemat, tabela, klucz, powod, dane)

    @property
    def razem(self) -> int:
        return sum(self.licznik.values())

    def zamknij(self) -> None:
        self.plik.close()


# --- Wspólna linia poleceń --------------------------------------------------


def parser(opis: str) -> argparse.ArgumentParser:
    arg = argparse.ArgumentParser(description=opis)
    arg.add_argument(
        "--tryb",
        choices=("na-sucho", "wstaw"),
        default="na-sucho",
        help="na-sucho: liczy na plikach, nie dotyka bazy; wstaw: ładuje do bazy",
    )
    arg.add_argument(
        "--sucho",
        action="store_const",
        const="na-sucho",
        dest="tryb",
        help="to samo co --tryb na-sucho",
    )
    arg.add_argument("--dsn", default=None, help="DSN PostgreSQL (albo DANACO_LEX_DSN)")
    arg.add_argument(
        "--probka",
        type=int,
        default=0,
        help="ogranicz do pierwszych N rekordów wejścia (tylko na-sucho)",
    )
    return arg


def zakoncz(metryka: Metryka, nazwa_pliku: str) -> None:
    sciezka = metryka.zapisz(nazwa_pliku)
    print(f"\nMetryka: {sciezka}", file=sys.stderr)
    for s in metryka.sprawdzenia:
        znak = "OK  " if s["wynik"] == "ok" else "BŁĄD"
        print(f"  [{znak}] {s['nazwa']}: {s['szczegol']}", file=sys.stderr)
    sys.exit(0 if metryka.wszystko_ok else 1)
