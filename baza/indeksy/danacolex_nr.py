#!/usr/bin/env python3
"""Rozdz. 10 planu — pełna indeksacja numerem DanacoLex.

Wymóg Operatora nr 1: tym samym numerem indeksowana jest CAŁA baza, nie tylko
orzeczenia. Numer jest jeden, dziesięciocyfrowy, `[DanacoLex nr 0000922791]`,
i po numerze nie da się odczytać rodzaju bytu — rodzaj daje `wspolne.indeks`.

Co robi ten skrypt:
  1. sprawdza, czy schematy i dane są na miejscu (`--sprawdz-schemat`),
  2. zakłada kolumnę zwrotną `nr` w sześciu tabelach (siódma, orzeczenia, ma ją
     jako klucz główny),
  3. nadaje numery i adresy trwałe w kolejności rozstrzygniętej w planie 10.2,
     rezerwując blok sekwencji na rodzaj bytu — dzięki temu druga budowa z tych
     samych źródeł nadaje te same numery,
  4. domyka kolumny (NOT NULL, klucz obcy do rejestru),
  5. wykonuje sprawdzenia z 10.3 i zapisuje zrzut rejestru z sumą SHA-256.

Użycie:
    danacolex_nr.py --sprawdz-schemat     # co jeszcze nie jest gotowe
    danacolex_nr.py --nadaj               # cały etap
    danacolex_nr.py --sprawdz             # samo sprawdzenie 10.3
    danacolex_nr.py --zrzut               # zrzut rejestru i suma kontrolna
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass, field
from pathlib import Path

import polaczenie as pol

INDEKSY = Path(__file__).resolve().parent
ETAP = "danacolex-nr"


@dataclass(frozen=True)
class Byt:
    nazwa: str
    schemat: str
    tabela: str
    z_sekwencji: bool
    kolumna_klucza: str
    wymagane: frozenset[str] = field(default_factory=frozenset)
    # Byty, którym numer nadaje własny ładowacz, a nie rozdz. 10 — ten etap ich nie rusza,
    # ale sprawdzenia rejestru mają je obejmować.
    nadawany: bool = True

    @property
    def pelna(self) -> str:
        return f"{self.schemat}.{self.tabela}"

    @property
    def schemat_bazy(self) -> str:
        """Nazwa schematu po podmianie z DANACO_LEX_SCHEMATY — taka, jaka stoi w rejestrze."""
        return pol.przystosuj(f"'{self.schemat}'").strip("'")


BYTY: tuple[Byt, ...] = (
    Byt("orzeczenie", "orzecznictwo", "orzeczenie", False, "nr", frozenset({"nr"})),
    Byt("akt", "akty", "akt", True, "id", frozenset({"id", "eli"})),
    Byt("jednostka", "akty", "jednostka", True, "id",
        frozenset({"id", "akt_id", "pozycja", "sciezka", "poziom", "numer_kanon"})),
    Byt("teza", "pismiennictwo", "teza", True, "id", frozenset({"id", "orzeczenie_nr"})),
    Byt("autoteza", "pismiennictwo", "autoteza", True, "id", frozenset({"id", "orzeczenie_nr"})),
    Byt("linia", "pismiennictwo", "linia", True, "id", frozenset({"id"})),
    Byt("komentarz", "pismiennictwo", "komentarz", True, "id",
        frozenset({"id", "jednostka_id", "publikacja_id"})),
    Byt("akt_miejscowy", "prawo_miejscowe", "akt_miejscowy", True, "id",
        frozenset({"id", "nr", "klucz", "wojewodztwo", "rok", "pozycja"}), nadawany=False),
)

SEKWENCJA = "wspolne.danacolex_nr_seq"


# --- sprawdzenie gotowości -------------------------------------------------

def sprawdz_schemat(glosno: bool = True) -> list[str]:
    """Zwraca listę braków. Pusta lista znaczy: można ruszać."""
    braki: list[str] = []
    if not pol.serwer_odpowiada():
        return [f"serwer nie odpowiada na {pol.DSN} — plan 3.1 jeszcze nie zamknięty"]

    if not pol.istnieje_tabela("wspolne", "indeks"):
        braki.append("brak tabeli wspolne.indeks (plan 4.2)")
    if not pol.istnieje_tabela("wspolne", "dziennik_biegow"):
        braki.append("brak tabeli wspolne.dziennik_biegow (plan 4.4)")
    if pol.liczba(f"SELECT count(*) FROM pg_class WHERE oid = to_regclass('{SEKWENCJA}');") == 0:
        braki.append(f"brak sekwencji {SEKWENCJA} (plan 4.2)")

    for byt in BYTY:
        if not pol.istnieje_tabela(byt.schemat, byt.tabela):
            braki.append(f"brak tabeli {byt.pelna}")
            continue
        obecne = pol.kolumny(byt.schemat, byt.tabela)
        puste = byt.wymagane - obecne
        if puste:
            braki.append(f"{byt.pelna}: brak kolumn {', '.join(sorted(puste))}")
        wierszy = pol.liczba(f"SELECT count(*) FROM {byt.pelna};")
        if wierszy == 0:
            braki.append(f"{byt.pelna}: tabela pusta — dane jeszcze nie wczytane")
        elif glosno:
            pol.pisz(f"  {byt.pelna}: {wierszy} wierszy")
    return braki


# --- nadanie numerów -------------------------------------------------------

def rezerwuj(ile: int) -> int:
    """Rezerwuje ciągły blok `ile` numerów z sekwencji i zwraca pierwszy z nich."""
    return int(pol.skalar(
        f"SELECT setval('{SEKWENCJA}', nextval('{SEKWENCJA}') + {ile} - 1) - {ile} + 1;"))


def kolizje_adresow(bloki: dict[str, str]) -> list[dict[str, str]]:
    return pol.wiersze(bloki["kolizje-jednostka"])


def nadaj(metryka: dict, tylko: str | None = None) -> None:
    bloki = pol.bloki(INDEKSY / "10-numer-nadanie.sql")

    pol.pisz("funkcje wspólne (00-funkcje.sql)")
    pol.plik(INDEKSY / "00-funkcje.sql")

    pol.pisz("kolumna zwrotna `nr` w sześciu tabelach (10-numer-kolumny.sql)")
    pol.plik(INDEKSY / "10-numer-kolumny.sql")

    nadane: dict[str, int] = {}
    przejete: dict[str, int] = {}
    for byt in BYTY:
        if tylko and byt.nazwa != tylko:
            continue
        if not byt.nadawany:
            pol.pisz(f"{byt.nazwa}: numer nadaje własny ładowacz — ten etap pomija")
            continue

        # Najpierw przejęcie numerów, które rejestr już zna — rejestr bywa zapełniony
        # wprost ze źródeł, zanim powstaną tabele bytów. Nadanie drugiego numeru temu
        # samemu bytowi byłoby błędem nie do odkręcenia.
        if byt.z_sekwencji:
            w_rejestrze = pol.liczba(
                "SELECT count(*) FROM wspolne.indeks "
                f"WHERE schemat = '{byt.schemat}' AND tabela = '{byt.tabela}';")
            if w_rejestrze:
                pol.wykonaj(bloki[f"przejmij-{byt.nazwa}"])
                ile = pol.liczba(f"SELECT count(*) FROM {byt.pelna} WHERE nr IS NOT NULL;")
                przejete[byt.nazwa] = ile
                pol.pisz(f"{byt.nazwa}: rejestr zna {w_rejestrze} numerów, "
                         f"przejęte do kolumny zwrotnej: {ile}")

        brakuje = pol.liczba(f"SELECT count(*) FROM {byt.pelna} WHERE nr IS NULL;"
                             if byt.z_sekwencji else
                             f"SELECT count(*) FROM {byt.pelna} o "
                             f"WHERE NOT EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.nr = o.nr);")
        if brakuje == 0:
            pol.pisz(f"{byt.nazwa}: wszystkie byty mają numer, nic do nadania")
            nadane[byt.nazwa] = 0
            continue

        if byt.nazwa == "jednostka":
            zle = kolizje_adresow(bloki)
            if zle:
                # Rozstrzyga je sam blok nadania przyrostkiem `/j-<id>`; tu chodzi o to,
                # żeby liczba adresów nieczystych była policzona, a nie przemilczana.
                metryka["kolizje_adresow_jednostek"] = len(zle)
                pol.pisz(f"{byt.nazwa}: {len(zle)} adresów powtórzonych albo zajętych — "
                         "kolejne wystąpienia dostaną przyrostek /j-<id>")
                for wiersz in zle[:10]:
                    pol.pisz(f"  {wiersz['adres']}: jednostki {wiersz['jednostki'][:120]}")

        if byt.z_sekwencji:
            baza = rezerwuj(brakuje)
            pol.pisz(f"{byt.nazwa}: {brakuje} bytów, blok {baza}–{baza + brakuje - 1}")
            pol.wykonaj(bloki[byt.nazwa], param={"baza": baza})
        else:
            pol.pisz(f"{byt.nazwa}: {brakuje} bytów, numery własne z wykazu v4")
            pol.wykonaj(bloki[byt.nazwa])

        zostalo = pol.liczba(f"SELECT count(*) FROM {byt.pelna} WHERE nr IS NULL;") \
            if byt.z_sekwencji else 0
        if zostalo:
            raise SystemExit(f"{byt.pelna}: po nadaniu wciąż {zostalo} bytów bez numeru")
        nadane[byt.nazwa] = brakuje
        pol.pisz(f"{byt.nazwa}: nadane {brakuje}")

    metryka["nadane"] = nadane
    metryka["przejete_z_rejestru"] = przejete
    metryka["wyjscie"] = sum(nadane.values()) + sum(przejete.values())

    if not tylko:
        pol.pisz("domknięcie kolumn (NOT NULL, klucz obcy do rejestru)")
        pol.plik(INDEKSY / "10-numer-domkniecie.sql")


# --- sprawdzenie etapu 10.3 ------------------------------------------------

def sprawdz(metryka: dict) -> bool:
    bloki = pol.bloki(INDEKSY / "10-sprawdzenie.sql")
    zdane = True

    def zle(tekst: str) -> None:
        nonlocal zdane
        zdane = False
        pol.pisz(f"  NIE ZDANE: {tekst}")

    pol.pisz("10.3 — każdy byt ma numer")
    sieroty = {w["rodzaj"]: int(w["bez_numeru"]) for w in pol.wiersze(bloki["sieroty"])}
    metryka["sieroty"] = sieroty
    for rodzaj, ile in sieroty.items():
        if ile:
            zle(f"{rodzaj}: {ile} bytów bez numeru")
    if all(v == 0 for v in sieroty.values()):
        pol.pisz("  zdane: 8 rodzajów bytów, zero sierot")

    pol.pisz("10.3 — każdy numer ma byt")
    bez_bytu = {w["rodzaj"]: int(w["bez_bytu"]) for w in pol.wiersze(bloki["sieroty-rejestru"])}
    metryka["rejestr_bez_bytu"] = bez_bytu
    for rodzaj, ile in bez_bytu.items():
        if ile:
            # Nie przerywa etapu: rejestr zapełniony ze źródeł może wyprzedzać ładowacze.
            # Ma być policzone i widoczne, nie przemilczane.
            pol.pisz(f"  UWAGA: {rodzaj} — {ile} numerów wskazuje byt, którego w tabeli nie ma")
    if all(v == 0 for v in bez_bytu.values()):
        pol.pisz("  zdane: każdy numer rejestru wskazuje istniejący byt")

    pol.pisz("10.3 — rozkład rejestru")
    rozklad = pol.wiersze(bloki["rozklad"])
    metryka["rozklad"] = rozklad
    for w in rozklad:
        pol.pisz(f"  {w['rodzaj']:11s} {int(w['bytow']):>10d}  "
                 f"{int(w['najmniejszy']):>10d}–{int(w['najwiekszy']):<10d}")

    for nazwa, opis in (("zakres-orzeczen", "orzeczenia poza zakresem 10.1"),
                        ("zakres-pozostalych", "byty z numerem poniżej sekwencji"),
                        ("etykieta-postac", "etykiety poza wzorcem"),
                        ("wskazanie-spojne", "wpisy wskazujące złą tabelę")):
        ile = pol.liczba(bloki[nazwa])
        metryka[nazwa] = ile
        if ile:
            zle(f"{opis}: {ile}")
        else:
            pol.pisz(f"  zdane: {opis} = 0")

    pol.pisz("10.3 — postać zewnętrzna")
    etykieta = pol.skalar(bloki["etykieta-wzorcowa"])
    metryka["etykieta_922791"] = etykieta
    if etykieta and etykieta != "[DanacoLex nr 0000922791]":
        zle(f"etykieta dla nr 922791 to {etykieta!r}")
    elif not etykieta:
        pol.pisz("  uwaga: nr 922791 nie ma w rejestrze — wzorca postaci nie sprawdzono")
    else:
        pol.pisz(f"  zdane: {etykieta}")

    pol.pisz("10.3 — adres trwały jednoznaczny")
    adresy = pol.wiersze(bloki["adres-jednoznaczny"])[0]
    metryka["adresow"] = int(adresy["adresow"])
    if adresy["adresow"] != adresy["roznych"]:
        zle(f"adresów {adresy['adresow']}, różnych {adresy['roznych']}")
    else:
        pol.pisz(f"  zdane: {adresy['adresow']} adresów, wszystkie różne")

    pol.pisz("10.3 — rozwiązanie w obie strony dla próby losowej")
    if not rozwiazanie_obustronne(bloki, metryka):
        zdane = False

    metryka["zdane"] = zdane
    return zdane


def rozwiazanie_obustronne(bloki: dict[str, str], metryka: dict) -> bool:
    """Rejestr → tabela → wiersz istnieje; wiersz → nr → ten sam numer (plan 10.3)."""
    probka = pol.wiersze(bloki["probka-losowa"])
    if not probka:
        pol.pisz("  uwaga: próba pusta — rejestr nie ma jeszcze wierszy")
        return True

    wedlug_tabeli: dict[tuple[str, str], list[tuple[int, int]]] = {}
    for w in probka:
        wedlug_tabeli.setdefault((w["schemat"], w["tabela"]), []).append(
            (int(w["klucz"]), int(w["nr"])))

    zdane = True
    sprawdzonych = 0
    for (schemat, tabela), pary in wedlug_tabeli.items():
        byt = next((b for b in BYTY
                    if b.schemat_bazy == schemat and b.tabela == tabela), None)
        if byt is None:
            pol.pisz(f"  NIE ZDANE: rejestr wskazuje nieznaną tabelę {schemat}.{tabela}")
            zdane = False
            continue
        wartosci = ", ".join(f"({k}::bigint, {n}::bigint)" for k, n in pary)
        trafien = pol.liczba(
            f"SELECT count(*) FROM (VALUES {wartosci}) AS p(klucz, nr) "
            f"JOIN {schemat}.{tabela} t ON t.{byt.kolumna_klucza} = p.klucz AND t.nr = p.nr;")
        sprawdzonych += len(pary)
        if trafien != len(pary):
            pol.pisz(f"  NIE ZDANE: {schemat}.{tabela} — {len(pary) - trafien} z {len(pary)} "
                     "numerów nie rozwiązuje się w obie strony")
            zdane = False
    metryka["probka_sprawdzonych"] = sprawdzonych
    if zdane:
        pol.pisz(f"  zdane: {sprawdzonych} numerów rozwiązanych w obie strony")
    return zdane


# --- powtarzalność ---------------------------------------------------------

def zrzut(metryka: dict) -> str:
    """Zrzut rejestru do pliku i suma SHA-256 — porównanie dwóch budów (plan 10.3)."""
    bloki = pol.bloki(INDEKSY / "10-sprawdzenie.sql")
    cel = pol.DZIENNIKI / "indeks-danacolex.csv"
    tresc = pol.wykonaj(bloki["zrzut"], timeout=3600)
    cel.write_text(tresc, encoding="utf-8")
    suma = hashlib.sha256(tresc.encode("utf-8")).hexdigest()
    plik_sumy = pol.DZIENNIKI / "indeks-danacolex.sha256"
    poprzednia = plik_sumy.read_text(encoding="utf-8").split()[0] if plik_sumy.exists() else None
    plik_sumy.write_text(f"{suma}  {cel.name}\n", encoding="utf-8")
    pol.pisz(f"zrzut: {cel} ({len(tresc.splitlines())} wierszy)")
    pol.pisz(f"SHA-256: {suma}")
    if poprzednia and poprzednia != suma:
        pol.pisz(f"UWAGA: poprzednia suma była inna ({poprzednia}) — budowa nie jest powtarzalna")
    elif poprzednia:
        pol.pisz("powtarzalność: suma zgodna z poprzednią budową")
    metryka["sha256"] = suma
    return suma


def main() -> int:
    p = argparse.ArgumentParser(description="Numer DanacoLex dla całej bazy (plan rozdz. 10).")
    p.add_argument("--sprawdz-schemat", action="store_true",
                   help="czy schematy i dane są gotowe; nic nie zmienia")
    p.add_argument("--nadaj", action="store_true", help="nadanie numerów i adresów trwałych")
    p.add_argument("--sprawdz", action="store_true", help="sprawdzenia z rozdz. 10.3")
    p.add_argument("--zrzut", action="store_true", help="zrzut rejestru i suma SHA-256")
    p.add_argument("--tylko", help="jeden rodzaj bytu, np. akt")
    a = p.parse_args()

    if a.sprawdz_schemat or not (a.nadaj or a.sprawdz or a.zrzut):
        braki = sprawdz_schemat()
        if braki:
            pol.pisz("ETAP NIEGOTOWY:")
            for b in braki:
                pol.pisz(f"  - {b}")
            return 2
        pol.pisz("schematy i dane gotowe — można nadawać numery")
        return 0

    with pol.bieg(ETAP, "danacolex_nr") as metryka:
        if a.nadaj:
            braki = sprawdz_schemat(glosno=False)
            if braki:
                for b in braki:
                    pol.pisz(f"  - {b}")
                raise SystemExit("etap niegotowy — nie ruszam")
            nadaj(metryka, a.tylko)
        if (a.nadaj or a.sprawdz) and not sprawdz(metryka):
            raise SystemExit("sprawdzenie etapu 10.3 nie zdane")
        if a.nadaj or a.zrzut:
            zrzut(metryka)
    pol.pisz("rozdz. 10 zamknięty")
    return 0


if __name__ == "__main__":
    sys.exit(main())
