#!/usr/bin/env python3
"""Rozdz. 11 planu — indeksy dosłowne i pełnotekstowe.

Kolejność jest wiążąca (plan 11): najpierw btree (minuty), potem wypełnienie
kolumn `tsv` w rozłącznych zakresach klucza, potem wyzwalacze utrzymujące te
kolumny, potem GIN, na końcu trigramy i tor dosłowny.

Wypełnienie idzie osobnym połączeniem na zakres, bo sprowadzanie do tematu
słownikiem Hunspell kosztuje 781 tys. znaków na sekundę na połączenie (pomiar
z projektu architektury 5.3). Dla orzeczeń to 16 zakresów — plan mówi „rząd
60 minut" zamiast 16,1 godziny szeregowo.

Użycie:
    buduj_indeksy.py --sprawdz-schemat
    buduj_indeksy.py --buduj                 # cały etap
    buduj_indeksy.py --buduj --etap btree    # jeden krok
    buduj_indeksy.py --sprawdz               # EXPLAIN ANALYZE zapytań wzorcowych
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import polaczenie as pol

INDEKSY = Path(__file__).resolve().parent
ETAP = "indeksy"


@dataclass(frozen=True)
class CelTsv:
    schemat: str
    tabela: str
    kolumny: tuple[str, ...]      # kolumny źródłowe tekstu
    klucz: str                    # kolumna, po której dzielimy zakresy
    zakresow: int

    @property
    def pelna(self) -> str:
        return f"{self.schemat}.{self.tabela}"

    @property
    def wyzwalacz(self) -> str:
        return f"{self.tabela}_tsv_odswiez"


CELE_TSV: tuple[CelTsv, ...] = (
    # 45,3 mld znaków — jedyny cel, który naprawdę potrzebuje szesnastu zakresów.
    CelTsv("orzecznictwo", "orzeczenie", ("tresc",), "nr", 16),
    CelTsv("akty", "brzmienie", ("tekst",), "id", 8),
    CelTsv("pismiennictwo", "teza", ("teza", "cytat"), "id", 4),
    CelTsv("pismiennictwo", "autoteza", ("teza",), "id", 4),
    CelTsv("pismiennictwo", "komentarz", ("tresc",), "id", 2),
    CelTsv("pismiennictwo", "linia", ("tresc",), "id", 1),
)

# Indeksy, których ten etap NIE zakłada — powstają wcześniej jako klucze tabel.
Z_INNEGO_ETAPU = {
    "wspolne.indeks_pkey": "klucz główny rejestru (plan 4.2)",
    "akty.akt_eli_key": "UNIQUE (eli) w definicji tabeli (plan 5.1)",
    "akty.akt_oznaczenie_pkey": "klucz główny (oznaczenie, rodzaj) (plan 5.1)",
}


def sprawdz_schemat(glosno: bool = True) -> list[str]:
    braki: list[str] = []
    if not pol.serwer_odpowiada():
        return [f"serwer nie odpowiada na {pol.DSN} — plan 3.1 jeszcze nie zamknięty"]

    if pol.liczba("SELECT count(*) FROM pg_ts_config WHERE cfgname = 'polski';") == 0:
        braki.append("brak konfiguracji wyszukiwania 'polski' (plan 3.2)")
    for rozszerzenie in ("pg_trgm", "btree_gin"):
        if pol.liczba(f"SELECT count(*) FROM pg_extension WHERE extname = '{rozszerzenie}';") == 0:
            braki.append(f"brak rozszerzenia {rozszerzenie} (plan 3.1)")

    if pol.liczba("SELECT count(*) FROM wspolne.indeks;" if
                  pol.istnieje_tabela("wspolne", "indeks") else "SELECT 0;") == 0:
        braki.append("wspolne.indeks pusty — rozdz. 10 jeszcze nie zamknięty")

    for cel in CELE_TSV:
        if not pol.istnieje_tabela(cel.schemat, cel.tabela):
            braki.append(f"brak tabeli {cel.pelna}")
            continue
        obecne = pol.kolumny(cel.schemat, cel.tabela)
        puste = set(cel.kolumny) - obecne
        if puste:
            braki.append(f"{cel.pelna}: brak kolumn tekstu {', '.join(sorted(puste))}")
        if cel.klucz not in obecne:
            braki.append(f"{cel.pelna}: brak kolumny klucza {cel.klucz}")
        wierszy = pol.liczba(f"SELECT count(*) FROM {cel.pelna};")
        if wierszy == 0:
            braki.append(f"{cel.pelna}: tabela pusta — dane jeszcze nie wczytane")
        elif glosno:
            pol.pisz(f"  {cel.pelna}: {wierszy} wierszy")

    for schemat, tabela, kolumna in (("orzecznictwo", "orzeczenie", "przepis_glowny_id"),
                                     ("orzecznictwo", "orzeczenie", "stan_tezy"),
                                     ("orzecznictwo", "orzeczenie", "sygnatura_norm"),
                                     ("wspolne", "sad", "nazwa")):
        if pol.istnieje_tabela(schemat, tabela) and kolumna not in pol.kolumny(schemat, tabela):
            braki.append(f"{schemat}.{tabela}: brak kolumny {kolumna} "
                         "(indeks rozdz. 11 nie ma na czym stanąć)")
    return braki


# --- kroki budowy ----------------------------------------------------------

def krok_funkcje() -> None:
    pol.pisz("funkcje wspólne (00-funkcje.sql)")
    pol.plik(INDEKSY / "00-funkcje.sql")


def krok_btree(metryka: dict) -> None:
    pol.pisz("btree — indeksy dosłowne i liście repozytorium")
    try:
        pol.plik(INDEKSY / "11-btree.sql", timeout=7200)
    except pol.BladBazy as blad:
        if "duplicate key" in str(blad) or "could not create unique index" in str(blad):
            powtorzone = pol.wiersze(
                "SELECT akt_id, numer_kanon, count(*) AS ile FROM akty.jednostka "
                "GROUP BY 1, 2 HAVING count(*) > 1 ORDER BY 3 DESC LIMIT 20;")
            for w in powtorzone:
                pol.pisz(f"  POWTÓRZONE: akt_id={w['akt_id']} numer_kanon={w['numer_kanon']} "
                         f"× {w['ile']}")
            raise SystemExit(
                "akty.jednostka narusza UNIQUE (akt_id, numer_kanon) wymagane planem 5.3 — "
                "tor dosłowny nie może stanąć na danych z powtórzeniami") from blad
        raise
    metryka["btree"] = "ok"


def krok_kolumny_tsv(metryka: dict) -> None:
    pol.pisz("kolumny `tsv` (zwykłe, bez przepisania tabeli)")
    for cel in CELE_TSV:
        pol.wykonaj(f"ALTER TABLE {cel.pelna} ADD COLUMN IF NOT EXISTS tsv tsvector;")
    pol.plik(INDEKSY / "11-pelnotekstowe.sql")
    metryka["kolumny_tsv"] = [c.pelna for c in CELE_TSV]


def zakresy(cel: CelTsv) -> list[tuple[int, int]]:
    """Rozłączne zakresy klucza o zbliżonej liczbie wierszy."""
    if cel.zakresow <= 1:
        granice = pol.wiersze(f"SELECT min({cel.klucz}) AS od, max({cel.klucz}) AS do "
                              f"FROM {cel.pelna};")[0]
        if granice["od"] in (None, ""):
            return []
        return [(int(granice["od"]), int(granice["do"]))]

    wiersze = pol.wiersze(
        f"SELECT min({cel.klucz}) AS od, max({cel.klucz}) AS do FROM ("
        f"  SELECT {cel.klucz}, ntile({cel.zakresow}) OVER (ORDER BY {cel.klucz}) AS kubelek"
        f"    FROM {cel.pelna}) s GROUP BY kubelek ORDER BY kubelek;", timeout=3600)
    return [(int(w["od"]), int(w["do"])) for w in wiersze if w["od"] not in (None, "")]


def krok_wypelnienie(metryka: dict) -> None:
    wypelnione: dict[str, int] = {}
    for cel in CELE_TSV:
        brakuje = pol.liczba(f"SELECT count(*) FROM {cel.pelna} WHERE tsv IS NULL;")
        if brakuje == 0:
            pol.pisz(f"{cel.pelna}: tsv już wypełnione, pomijam")
            wypelnione[cel.pelna] = 0
            continue
        czesci = zakresy(cel)
        pol.pisz(f"{cel.pelna}: {brakuje} wierszy bez tsv, {len(czesci)} zakresów "
                 f"po {cel.klucz}")
        zrodlo = ", ".join(cel.kolumny)
        zadania = [
            (f"{cel.tabela} {od}-{do}",
             ("SET work_mem = '256MB';\n"
              f"UPDATE {cel.pelna} SET tsv = to_tsvector('polski', concat_ws(' ', {zrodlo}))"
              f" WHERE {cel.klucz} >= {od} AND {cel.klucz} <= {do} AND tsv IS NULL;"))
            for od, do in czesci]
        pol.rownolegle(zadania, watkow=min(len(zadania), cel.zakresow), timeout=86400)

        zostalo = pol.liczba(f"SELECT count(*) FROM {cel.pelna} WHERE tsv IS NULL;")
        if zostalo:
            raise SystemExit(f"{cel.pelna}: po wypełnieniu wciąż {zostalo} wierszy bez tsv")
        wypelnione[cel.pelna] = brakuje
        pol.pisz(f"{cel.pelna}: wypełnione {brakuje}")
    metryka["wypelnione_tsv"] = wypelnione


def krok_wyzwalacze(metryka: dict) -> None:
    """Dopiero po wypełnieniu — inaczej każdy wiersz liczyłby tsvector dwa razy."""
    pol.pisz("wyzwalacze utrzymujące `tsv`")
    for cel in CELE_TSV:
        argumenty = ", ".join(f"'{k}'" for k in cel.kolumny)
        pol.wykonaj(
            f"DROP TRIGGER IF EXISTS {cel.wyzwalacz} ON {cel.pelna};\n"
            f"CREATE TRIGGER {cel.wyzwalacz} BEFORE INSERT OR UPDATE ON {cel.pelna}\n"
            f"  FOR EACH ROW EXECUTE FUNCTION wspolne.tsv_odswiez({argumenty});")
    metryka["wyzwalacze"] = [c.wyzwalacz for c in CELE_TSV]


def krok_gin(metryka: dict) -> None:
    pol.pisz("GIN nad `tsv` — najdłuższy krok etapu")
    pol.plik(INDEKSY / "11-gin.sql", timeout=86400)
    metryka["gin"] = "ok"


def krok_trigram(metryka: dict) -> None:
    pol.pisz("trigramy — tytuł aktu, nazwa sądu, sygnatura")
    pol.plik(INDEKSY / "11-trigram.sql", timeout=86400)
    metryka["trigram"] = "ok"


def krok_tor_doslowny(metryka: dict) -> None:
    pol.pisz("tor dosłowny — funkcja wspolne.przepis_doslownie")
    pol.wykonaj(pol.bloki(INDEKSY / "11-tor-doslowny.sql")["funkcja"])
    wzorce = pol.wiersze(pol.bloki(INDEKSY / "11-tor-doslowny.sql")["wzorce"])
    for w in wzorce:
        pol.pisz(f"  {w['zapytanie']:16s} → {w['trafien']} trafień")
    metryka["wzorce_adresowane"] = {w["zapytanie"]: int(w["trafien"]) for w in wzorce}


def krok_analiza(metryka: dict) -> None:
    pol.pisz("ANALYZE — bez tego planista nie sięgnie po nowe indeksy")
    for cel in CELE_TSV:
        pol.wykonaj(f"ANALYZE {cel.pelna};", timeout=86400)
    for pelna in ("akty.akt", "akty.jednostka", "akty.akt_oznaczenie", "wspolne.indeks"):
        pol.wykonaj(f"ANALYZE {pelna};", timeout=86400)
    metryka["analyze"] = "ok"


KROKI = {
    "funkcje": lambda m: krok_funkcje(),
    "btree": krok_btree,
    "kolumny": krok_kolumny_tsv,
    "wypelnienie": krok_wypelnienie,
    "wyzwalacze": krok_wyzwalacze,
    "gin": krok_gin,
    "trigram": krok_trigram,
    "tor-doslowny": krok_tor_doslowny,
    "analiza": krok_analiza,
}


# --- sprawdzenie etapu -----------------------------------------------------

RX_CZAS = re.compile(r"Execution Time:\s*([\d.]+)\s*ms")
RX_INDEKS = re.compile(r"(Index Scan|Index Only Scan|Bitmap Index Scan|Bitmap Heap Scan)")

WZORCE = (
    ("plan-numer", "numer DanacoLex", 5.0),
    ("plan-przepis", "art. 415 k.c.", 5.0),
    ("plan-sygnatura", "sygnatura III CZP 34/20", 5.0),
    ("plan-przepis-glowny", "komplet orzecznictwa do art. 415 k.c.", 50.0),
    ("plan-stan-tezy", "liść repozytorium wg stanu tezy", 50.0),
    ("plan-pelnotekstowe", "„odpowiedzialność za zwierzęta”", 200.0),
)


def indeks_jest_uzywalny(blok: str) -> bool:
    """Czy indeks w ogóle istnieje i pasuje do zapytania — sprawdzane przez wyłączenie
    przeglądu tabeli. Jeżeli planista wtedy sięga po indeks, to indeks jest, a przegląd
    wybrał dlatego, że na tym zbiorze był tańszy."""
    try:
        # każde wywołanie to osobna sesja psql, więc SET gaśnie razem z nią
        plan = pol.wykonaj("SET enable_seqscan = off;\n" + blok, timeout=600)
    except pol.BladBazy:
        return False
    return bool(RX_INDEKS.search(plan))


def sprawdz(metryka: dict) -> bool:
    bloki = pol.bloki(INDEKSY / "11-sprawdzenie.sql")
    zdane = True

    pol.pisz("11 — słownik polszczyzny")
    slownik = pol.wiersze(bloki["slownik"])[0]
    metryka["slownik"] = slownik
    if slownik["konfiguracja"] != "1":
        pol.pisz("  NIE ZDANE: brak konfiguracji 'polski'")
        zdane = False
    elif slownik["wada_przedrostka"] == "t":
        pol.pisz("  NIE ZDANE: „czyn niedozwolony” trafia na „dozwolony” — "
                 "reguła przedrostka PFX b nie została usunięta (plan 3.2)")
        zdane = False
    else:
        pol.pisz(f"  zdane: temat „zobowiązania” → {slownik['temat_zobowiazania']}")

    pol.pisz("11 — obecność indeksów z tabeli rozdziału")
    brakujace = [w["nazwa"] for w in pol.wiersze(bloki["obecnosc"]) if w["jest"] != "t"]
    metryka["brakujace_indeksy"] = brakujace
    for nazwa in brakujace:
        powod = Z_INNEGO_ETAPU.get(nazwa, "")
        pol.pisz(f"  BRAK: {nazwa}{' — ' + powod if powod else ''}")
        zdane = False
    if not brakujace:
        pol.pisz("  zdane: wszystkie indeksy obecne")

    pol.pisz("11 — zapytania wzorcowe")
    pomiary: dict[str, dict] = {}
    for blok, opis, prog in WZORCE:
        try:
            plan = pol.wykonaj(bloki[blok], timeout=600)
        except pol.BladBazy as blad:
            pol.pisz(f"  NIE ZDANE: {opis} — {str(blad).splitlines()[0]}")
            zdane = False
            continue
        czas = RX_CZAS.search(plan)
        po_indeksie = bool(RX_INDEKS.search(plan))
        ms = float(czas.group(1)) if czas else None
        uwaga = ""
        if not po_indeksie and indeks_jest_uzywalny(bloki[blok]):
            # Na małym zbiorze przegląd tabeli bywa tańszy od indeksu i planista ma rację.
            # Rozróżniamy „indeksu nie ma" od „indeks jest, ale się nie opłacił".
            po_indeksie, uwaga = True, " (planista wybrał przegląd — zbiór za mały)"
        pomiary[opis] = {"ms": ms, "po_indeksie": po_indeksie, "prog_ms": prog,
                         "uwaga": uwaga.strip()}
        stan = "zdane" + uwaga
        if not po_indeksie:
            stan, zdane = "NIE ZDANE (bez indeksu)", False
        elif ms is None or ms > prog:
            stan, zdane = f"NIE ZDANE (próg {prog} ms)", False
        pol.pisz(f"  {opis:42s} {ms if ms is not None else '?':>9} ms  {stan}")
        if stan.startswith("NIE ZDANE"):
            for linia in plan.splitlines()[:6]:
                pol.pisz(f"      {linia}")
    metryka["pomiary"] = pomiary

    pol.pisz("11 — objętość indeksów")
    objetosc = pol.wiersze(bloki["objetosc"])
    metryka["objetosc"] = objetosc[:20]
    for w in objetosc[:12]:
        pol.pisz(f"  {w['schemat']}.{w['indeks']:38s} {w['objetosc']:>10s}")
    metryka["zdane"] = zdane
    return zdane


def main() -> int:
    p = argparse.ArgumentParser(description="Indeksy dosłowne i pełnotekstowe (plan rozdz. 11).")
    p.add_argument("--sprawdz-schemat", action="store_true")
    p.add_argument("--buduj", action="store_true")
    p.add_argument("--sprawdz", action="store_true")
    p.add_argument("--etap", choices=sorted(KROKI), help="jeden krok zamiast całości")
    a = p.parse_args()

    if a.sprawdz_schemat or not (a.buduj or a.sprawdz):
        braki = sprawdz_schemat()
        if braki:
            pol.pisz("ETAP NIEGOTOWY:")
            for b in braki:
                pol.pisz(f"  - {b}")
            return 2
        pol.pisz("schematy, dane i numery gotowe — można budować indeksy")
        return 0

    with pol.bieg(ETAP, "buduj_indeksy") as metryka:
        if a.buduj:
            braki = sprawdz_schemat(glosno=False)
            if braki and not a.etap:
                for b in braki:
                    pol.pisz(f"  - {b}")
                raise SystemExit("etap niegotowy — nie ruszam")
            for nazwa, krok in KROKI.items():
                if a.etap and nazwa != a.etap:
                    continue
                krok(metryka)
        if (a.sprawdz or (a.buduj and not a.etap)) and not sprawdz(metryka):
            raise SystemExit("sprawdzenie etapu rozdz. 11 nie zdane")
    pol.pisz("rozdz. 11 zamknięty")
    return 0


if __name__ == "__main__":
    sys.exit(main())
