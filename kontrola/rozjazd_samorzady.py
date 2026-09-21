#!/usr/bin/env python3
"""Kontrola rozjazdu gałęzi SamorzadZaw: wydawca — skład — baza, samorząd po samorządzie.

Trzy liczby muszą się zgadzać albo różnica musi mieć zapisany powód:

    wydawca   ile pozycji wystawia wydawca (zmierzone biegiem `--spis`)
    skład     ile plików tekstowych leży w zrodla_biblioteka/akty/SamorzadZaw
    baza      ile wierszy stoi w samorzady_budowa.akt

Cisza nie jest dowodem powodzenia: bieg, który zamelduje sukces i zostawi
materiał za sobą, wyjdzie na jaw dopiero z tego zestawienia. Dlatego liczby są
rozbite na samorządy, a nie podane sumą.

Samorząd, który nic nie ogłasza, NIE jest luką. Stoi w wykazie z powodem, żeby
następna sesja nie szukała go po raz drugi.

`kontrola/zgodnosc_galezi.py` liczy to samo dla pięciu gałęzi naraz, ale gałąź
`SamorzadZaw` widzi jako jeden wiersz. Ten skrypt rozbija ją na samorządy —
bo tu różnica „wydawca — skład" bierze się z innego powodu u każdego wydawcy.

Użycie:
    DANACO_LEX_DSN=… python-lex kontrola/rozjazd_samorzady.py
"""
from __future__ import annotations

import os
import pathlib
import sys

import psycopg

KORZEN = pathlib.Path(__file__).resolve().parents[1]
SKLAD = KORZEN / "zrodla_biblioteka" / "teksty" / "SamorzadZaw"
POZA = KORZEN / "zrodla_biblioteka" / "poza-baza" / "samorzady"
SCHEMAT = "samorzady_budowa"

# Wszystkie szesnaście samorządów zawodów zaufania publicznego.
# `wydawca` — ile pozycji wystawia, zmierzone żądaniem 16.09.2026, nie z pamięci.
# `stan`    — czemu liczby się nie zgadzają, gdy się nie zgadzają.
SAMORZADY: dict[str, dict] = {
    "nra":   {"zawod": "adwokaci", "wydawca": 48, "stan": "pobrane"},
    "kirp":  {"zawod": "radcowie prawni", "wydawca": 0,
              "stan": "brak zbioru publicznego: dokumenty rozrzucone po podstronach, "
                      "bip.kirp.pl nie odpowiada"},
    "krn":   {"zawod": "notariusze", "wydawca": 0,
              "stan": "NIE PUBLIKUJE: dział aktów w BIP pusty („Strona w przygotowaniu”)"},
    "krk":   {"zawod": "komornicy", "wydawca": 1,
              "stan": "ogłasza jeden akt własny (Kodeks Etyki 2020); reszta to "
                      "przedruki ustaw z ISAP, te stoją w gałęzi DzU"},
    "kidp":  {"zawod": "doradcy podatkowi", "wydawca": 6,
              "stan": "ogłasza sześć plików w dziale prawa korporacyjnego i tyle; "
                      "sitemap.xml ma 23 adresy, żadnego działu uchwał"},
    "pibr":  {"zawod": "biegli rewidenci", "wydawca": 1233, "stan": "pobrane"},
    "iarp":  {"zawod": "architekci", "wydawca": 1449, "stan": "pobrane"},
    "piib":  {"zawod": "inżynierowie budownictwa", "wydawca": 0,
              "stan": "ZBIÓR ZAMKNIĘTY: akty w Portalu PIIB za logowaniem członkowskim"},
    "nil":   {"zawod": "lekarze i dentyści", "wydawca": 8301, "stan": "pobrane (OCR)"},
    "kilw":  {"zawod": "lekarze weterynarii", "wydawca": 673, "stan": "pobrane"},
    "nia":   {"zawod": "farmaceuci", "wydawca": 177, "stan": "pobrane (OCR)"},
    "kidl":  {"zawod": "diagności laboratoryjni", "wydawca": 2695, "stan": "pobrane"},
    "pirp":  {"zawod": "rzecznicy patentowi", "wydawca": 6,
              "stan": "ogłasza sześć plików i tyle — uchwał Krajowej Rady nie publikuje"},
    "nipip": {"zawod": "pielęgniarki i położne", "wydawca": 2907,
              "stan": "pobrane; „wydawca” to wszystkie wpisy serwisu — oznaczenie "
                      "aktu niesie 294, reszta to aktualności"},
    "kif":   {"zawod": "fizjoterapeuci", "wydawca": 525, "stan": "pobrane"},
    "kirm":  {"zawod": "ratownicy medyczni", "wydawca": 398, "stan": "pobrane"},
}


def policz_pliki(katalog: pathlib.Path, wzor: str = "*") -> int:
    return sum(1 for p in katalog.glob(wzor) if p.is_file()) if katalog.is_dir() else 0


def main() -> int:
    dsn = os.environ.get("DANACO_LEX_DSN")
    if not dsn:
        sys.exit("brak DANACO_LEX_DSN")
    with psycopg.connect(dsn) as pol, pol.cursor() as k:
        k.execute(f"SELECT samorzad, count(*) FROM {SCHEMAT}.akt GROUP BY 1")
        w_bazie = dict(k.fetchall())
        k.execute(f"SELECT a.samorzad, count(*) FROM {SCHEMAT}.akt a"
                  f" JOIN {SCHEMAT}.tresc t ON t.akt_id = a.id GROUP BY 1")
        z_trescia = dict(k.fetchall())
        k.execute(f"SELECT a.samorzad, count(*) FROM {SCHEMAT}.akt a"
                  " JOIN wspolne.indeks i ON i.nr = a.nr GROUP BY 1")
        w_indeksie = dict(k.fetchall())

    naglowek = (f"{'kod':7}{'zawód':27}{'wydawca':>8}{'skład':>8}{'baza':>7}"
                f"{'treść':>7}{'indeks':>7}{'skany':>7}{'odrzuty':>8}")
    print(naglowek)
    print("-" * len(naglowek))
    rozjazdy = []
    sumy = dict.fromkeys(("wydawca", "sklad", "baza"), 0)
    for kod, opis in SAMORZADY.items():
        sklad = policz_pliki(SKLAD / kod, "*.txt")
        skany = policz_pliki(POZA / kod / "skany")
        odrzucone = POZA / kod / "do-przegladu.tsv"
        odrzuty = sum(1 for _ in odrzucone.open(encoding="utf-8")) if odrzucone.exists() else 0
        baza = w_bazie.get(kod, 0)
        print(f"{kod:7}{opis['zawod']:27}{opis['wydawca']:>8}{sklad:>8}{baza:>7}"
              f"{z_trescia.get(kod, 0):>7}{w_indeksie.get(kod, 0):>7}{skany:>7}{odrzuty:>8}")
        sumy["wydawca"] += opis["wydawca"]
        sumy["sklad"] += sklad
        sumy["baza"] += baza
        # Rozjazd, który boli: skład i baza muszą się zgadzać co do sztuki.
        # Różnica „wydawca — skład” ma powód (skan, martwy odnośnik) i nie jest błędem.
        if not sklad == baza == z_trescia.get(kod, 0) == w_indeksie.get(kod, 0):
            rozjazdy.append(kod)

    print("-" * len(naglowek))
    print(f"{'RAZEM':34}{sumy['wydawca']:>8}{sumy['sklad']:>8}{sumy['baza']:>7}")
    print()
    for kod, opis in SAMORZADY.items():
        if opis["stan"] != "pobrane":
            print(f"  {kod:7}{opis['stan']}")
    if rozjazdy:
        print(f"\nROZJAZD skład↔baza: {', '.join(rozjazdy)}")
        return 1
    print("\nSkład i baza zgadzają się co do sztuki dla każdego samorządu.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
