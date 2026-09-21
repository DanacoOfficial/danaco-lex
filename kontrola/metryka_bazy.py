#!/usr/bin/env python3
"""Metryka bazy Danaco LEX — bieżący stan składu plikowego i bazy danych.

Wynik: METRYKA-BAZY.md w katalogu biegów (baza/miejsca.py) — wykazy i metryki nie leżą w bibliotece.
Uruchamiaj po każdym większym biegu; dokument nadpisuje się w całości.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
from datetime import datetime
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla_biblioteka" / "akty"
_spec_n = importlib.util.spec_from_file_location("nazwy", KORZEN / "baza" / "nazwy_galezi.py")
nazwy = importlib.util.module_from_spec(_spec_n)
_spec_n.loader.exec_module(nazwy)


def katalog_galezi(skrot: str) -> Path:
    """Katalog publikatora w bibliotece; nosi pełną nazwę, nie skrót (od 21.09.2026)."""
    return SKLAD / nazwy.katalog(skrot)
WYNIK = ROBOCZE / "METRYKA-BAZY.md"

WOJ = {
    "dolnoslaskie": "dolnośląskie", "kujawsko-pomorskie": "kujawsko-pomorskie",
    "lubelskie": "lubelskie", "lubuskie": "lubuskie", "lodzkie": "łódzkie",
    "malopolskie": "małopolskie", "mazowieckie": "mazowieckie", "opolskie": "opolskie",
    "podkarpackie": "podkarpackie", "podlaskie": "podlaskie", "pomorskie": "pomorskie",
    "slaskie": "śląskie", "swietokrzyskie": "świętokrzyskie",
    "warminsko-mazurskie": "warmińsko-mazurskie", "wielkopolskie": "wielkopolskie",
    "zachodniopomorskie": "zachodniopomorskie",
}


def pyt(sql: str) -> list[list[str]]:
    """Zapytanie do bazy; zwraca wiersze rozbite na pola."""
    srodowisko = dict(os.environ, PGUSER="lex_budowa", PGHOST="127.0.0.1", PGPORT="5432")
    srodowisko["LD_LIBRARY_PATH"] = "/danaco/programy/postgresql-18/usr/lib/x86_64-linux-gnu"
    wynik = subprocess.run(
        ["/danaco/programy/postgresql-18/bin/psql", "-d", "lex", "-At", "-F", "\t", "-c", sql],
        capture_output=True, text=True, env=srodowisko, timeout=600,
    )
    if wynik.returncode != 0:
        return []
    return [w.split("\t") for w in wynik.stdout.strip().splitlines() if w]


def licz(sql: str) -> str:
    w = pyt(sql)
    return f"{int(w[0][0]):,}".replace(",", " ") if w else "—"


def main() -> int:
    L = []
    teraz = datetime.now().strftime("%d.%m.%Y, godz. %H:%M")
    L.append("# Metryka bazy Danaco LEX\n")
    L.append(f"Stan na **{teraz}**. Dokument wytwarzany automatycznie — "
             "`kontrola/metryka_bazy.py`.\n")

    akty_c = licz("select count(*) from akty.akt")
    akty_m = licz("select count(*) from prawo_miejscowe_budowa.akt_miejscowy")
    akty_ue = licz("select count(*) from prawo_ue_budowa.akt_ue")
    inter = licz("select count(*) from interpretacje_budowa.interpretacja")

    def na_liczbe(x: str) -> int:
        return int(x.replace(" ", "")) if x != "—" else 0

    akty_res = licz("select count(*) from dzienniki_resortowe_budowa.akt_resortowy")
    akty_sam = licz("select count(*) from samorzady_budowa.akt")
    razem = (na_liczbe(akty_c) + na_liczbe(akty_m) + na_liczbe(akty_ue)
             + na_liczbe(akty_res) + na_liczbe(akty_sam))

    L.append("## Akty prawne\n")
    L.append("| Zbiór | Aktów |")
    L.append("|---|---:|")
    L.append(f"| **Razem** | **{razem:,}**".replace(",", " ") + " |")
    L.append(f"| Dziennik Ustaw i Monitor Polski | {akty_c} |")
    L.append(f"| Prawo miejscowe | {akty_m} |")
    L.append(f"| Prawo Unii Europejskiej | {akty_ue} |")
    L.append(f"| Dzienniki urzędowe ministrów i urzędów | {akty_res} |")
    L.append(f"| Akty samorządów zawodowych | {akty_sam} |")
    L.append("")
    L.append(f"Poza tym w bazie: interpretacje podatkowe — {inter}.")
    L.append("")

    L.append("### Postać tekstu aktów centralnych\n")
    L.append("| Postać | Aktów |")
    L.append("|---|---:|")
    opis = {"tekst ogloszony": "brzmienie pierwotne z dziennika urzędowego",
            "tekst jednolity": "urzędowy tekst jednolity",
            "tekst ujednolicony (rejestr ELI)":
                "brzmienie nieurzędowe złożone przez rejestr ELI",
            "tekst ujednolicony (sklad Danaco LEX)":
                "brzmienie nieurzędowe złożone z brzmień w bazie"}
    for r in pyt("select postac, count(*) from akty.akt_tekst group by 1 order by 2 desc"):
        L.append(f"| {r[0]} — {opis.get(r[0], '')} | {int(r[1]):,}".replace(",", " ") + " |")
    L.append("")

    L.append("## Klasyfikacja aktów — hasła przedmiotowe wydawcy\n")
    # Klasyfikacja pochodzi wylacznie od wydawcy (ELI Sejmu). Wlasny podzial na
    # dziedziny wycofano 16.09.2026 - patrz dokumentacja/KLASYFIKACJA-AKTOW.md.
    sur = {k: int(pyt(q)[0][0]) for k, q in {
        "hasel": "select count(*) from wspolne.haslo_przedmiotowe",
        "uzytych": "select count(distinct haslo_id) from akty.akt_haslo",
        "z_haslem": "select count(distinct akt_id) from akty.akt_haslo",
        "powiazan": "select count(*) from akty.akt_haslo",
        "bez": "select count(*) from akty.akt a where not exists "
               "(select 1 from akty.akt_haslo h where h.akt_id = a.id)",
    }.items()}
    L.append("| Miara | Wartość |")
    L.append("|---|---:|")
    for etykieta, klucz in (("haseł w słowniku wydawcy", "hasel"),
                            ("haseł faktycznie użytych", "uzytych"),
                            ("aktów z hasłem wydawcy", "z_haslem"),
                            ("aktów bez hasła u wydawcy", "bez"),
                            ("powiązań akt–hasło", "powiazan")):
        L.append(f"| {etykieta} | {sur[klucz]:,}".replace(",", " ") + " |")
    if sur["z_haslem"]:
        L.append(f"| haseł na akt (średnio) | {sur['powiazan'] / sur['z_haslem']:.2f} |")
    L.append("")

    L.append("### Najliczniejsze hasła\n")
    L.append("| Hasło | Aktów |")
    L.append("|---|---:|")
    for r in pyt("""select h.nazwa, count(*) from akty.akt_haslo ah
                    join wspolne.haslo_przedmiotowe h on h.id = ah.haslo_id
                    group by 1 order by 2 desc limit 25"""):
        # Nazwa hasla bywa z przecinkiem - liczbe formatujemy osobno, inaczej
        # zamiana przecinka na spacje kaleczylaby tekst hasla.
        L.append(f"| {r[0]} | " + f"{int(r[1]):,}".replace(",", " ") + " |")
    L.append("")

    L.append("## Prawo miejscowe wedle województw\n")
    L.append("| Województwo | Aktów w bazie | Plików w składzie |")
    L.append("|---|---:|---:|")
    # W bazie województwo zapisane jest nazwą z polskimi znakami, a katalog
    # składu nazwą bez nich — łączymy po nazwie wyświetlanej, nie po katalogu.
    w_bazie = {r[0]: int(r[1]) for r in pyt(
        "select wojewodztwo, count(*) from prawo_miejscowe_budowa.akt_miejscowy group by 1")}
    for kat, nazwa in sorted(WOJ.items(), key=lambda x: x[1]):
        d = katalog_galezi("DzUrzWoj") / kat
        plikow = sum(1 for _ in d.rglob("*.txt")) if d.is_dir() else 0
        b = w_bazie.get(nazwa, w_bazie.get(kat, 0))
        L.append(f"| {nazwa} | {b:,} | {plikow:,} |".replace(",", " "))
    L.append("")

    L.append("## Prawo Unii Europejskiej i akty resortowe\n")
    L.append("| Gałąź składu | Plików |")
    L.append("|---|---:|")
    for etykieta, pod in [
        ("Dziennik Urzędowy UE", "DzUrzUE"),
        ("Dzienniki urzędowe ministrów", "DzUrzMin"),
        ("Dzienniki urzędowe urzędów centralnych", "DzUrzCentr"),
    ]:
        d = katalog_galezi(pod)
        n = sum(1 for _ in d.rglob("*.txt")) if d.is_dir() else 0
        L.append(f"| {etykieta} (`{pod}/`) | {n:,} |".replace(",", " "))
    L.append("")

    L.append("### Prawo UE w bazie\n")
    L.append("| Zasób | Pozycji |")
    L.append("|---|---:|")
    for nazwa, sql in [
        ("Akty UE", "select count(*) from prawo_ue_budowa.akt_ue"),
        ("— z treścią", "select count(*) from prawo_ue_budowa.tekst_aktu"),
        ("Powiązania między aktami UE", "select count(*) from prawo_ue_budowa.powiazanie_ue"),
        ("Odesłania polskich aktów do dyrektyw", "select count(*) from prawo_ue_budowa.odeslanie_polskie"),
        ("Deskryptory EuroVoc", "select count(*) from prawo_ue_budowa.deskryptor_eurovoc"),
    ]:
        L.append(f"| {nazwa} | {licz(sql)} |")
    L.append("")

    L.append("### Dzienniki resortowe w bazie\n")
    L.append("| Zasób | Pozycji |")
    L.append("|---|---:|")
    for nazwa, sql in [
        ("Publikatory", "select count(*) from dzienniki_resortowe_budowa.publikator"),
        ("Akty resortowe", "select count(*) from dzienniki_resortowe_budowa.akt_resortowy"),
        ("— z treścią", "select count(*) from dzienniki_resortowe_budowa.tekst_aktu"),
    ]:
        L.append(f"| {nazwa} | {licz(sql)} |")
    L.append("")

    L.append("## Interpretacje podatkowe\n")
    L.append("| Zasób | Pozycji |")
    L.append("|---|---:|")
    for nazwa, sql in [
        ("Interpretacje", "select count(*) from interpretacje_budowa.interpretacja"),
        ("— z treścią", "select count(*) from interpretacje_budowa.tresc"),
    ]:
        L.append(f"| {nazwa} | {licz(sql)} |")
    L.append("")

    L.append("## Pozostałe zasoby bazy\n")
    L.append("| Zasób | Pozycji |")
    L.append("|---|---:|")
    for nazwa, sql in [
        ("Jednostki redakcyjne aktów centralnych", "select count(*) from akty.jednostka"),
        ("Brzmienia przepisów (oś czasu)", "select count(*) from akty.brzmienie"),
        ("— w tym obowiązujące dziś", "select count(*) from akty.brzmienie where upper_inf(obowiazuje)"),
        ("Orzeczenia", "select count(*) from orzecznictwo.orzeczenie"),
        ("Powołania przepisów w orzeczeniach", "select count(*) from orzecznictwo.powolanie"),
        ("Tezy — łącznie", "select count(*) from pismiennictwo.teza"),
        # Rozdzielenie wymuszone tym, że sama liczba tez wprowadzała w błąd:
        # 82 % pozycji tabeli to fragmenty uzasadnień, które normy tezy nie mają
        # z natury. Patrz dokumentacja/TEZY-I-FRAGMENTY-UZASADNIEN.md.
        ("— w tym tezy właściwe", ("select count(*) from pismiennictwo.teza"
                                  " where postac = 'teza'")),
        ("— w tym fragmenty uzasadnień (bez normy z natury)",
         ("select count(*) from pismiennictwo.teza"
         " where postac = 'fragment-uzasadnienia'")),
        ("— tezy właściwe z przypisaną normą",
         ("select count(distinct t.id) from pismiennictwo.teza t"
         " join pismiennictwo.norma_tezy n on n.teza_id = t.id"
         " where t.postac = 'teza'")),
        ("Autotezy", "select count(*) from pismiennictwo.autoteza"),
        ("— autotezy z przypisaną normą",
         ("select count(distinct autoteza_id) from pismiennictwo.norma_tezy"
         " where autoteza_id is not null")),
        ("Linie orzecznicze", "select count(*) from pismiennictwo.linia"),
        ("Komentarze", "select count(*) from pismiennictwo.komentarz"),
        ("**Indeks Danaco LEX — wszystkie byty**", "select count(*) from wspolne.indeks"),
    ]:
        L.append(f"| {nazwa} | {licz(sql)} |")
    L.append("")

    L.append("## Skład plikowy\n")
    for etykieta, pod in [("Prawo miejscowe", "DzUrzWoj"), ("Dziennik Ustaw", "DzU"),
                          ("Monitor Polski", "MP"), ("Dziennik Urzędowy UE", "DzUrzUE"),
                          ("Dzienniki ministrów", "DzUrzMin"), ("Urzędy centralne", "DzUrzCentr"),
                          ("Samorządy zawodowe", "SamorzadZaw")]:
        d = katalog_galezi(pod)
        n = sum(1 for _ in d.rglob("*.txt")) if d.is_dir() else 0
        L.append(f"- **{etykieta}** (`{pod}/`): {n:,} plików".replace(",", " "))
    wszystkie = sum(1 for _ in SKLAD.rglob("*.txt"))
    L.append(f"- **Razem w składzie**: {wszystkie:,} plików".replace(",", " "))
    L.append("")
    L.append(f"Katalog składu: `{SKLAD}`\n")

    WYNIK.write_text("\n".join(L), encoding="utf-8")
    print(f"zapisano {WYNIK} ({WYNIK.stat().st_size} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
