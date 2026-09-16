#!/usr/bin/env python3
"""Sprawdziany pobieracza dzienników resortowych — bez ruchu sieciowego."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pobierz  # noqa: E402


def test_nazwa_pliku_niesie_oznaczenie_wydawcy():
    sciezka = pobierz.sciezka_aktu("DzUrzMin", "ministra-zdrowia", "mz", 2024, "1")
    assert sciezka.name == "DzUrzMin-mz_2024_00001.txt"
    assert sciezka.parent.name == "2024"
    assert sciezka.parent.parent.name == "ministra-zdrowia"


def test_wykaz_nie_trafia_do_skladu():
    assert pobierz.WYKAZY.is_relative_to(pobierz.KORZEN / "zrodla" / "01-akty-prawne")
    assert not pobierz.WYKAZY.is_relative_to(pobierz.SKLAD)


def test_klucz_czyta_obie_konwencje_nazw():
    assert pobierz.klucz({"pos": 7}, "pos") == "7"
    assert pobierz.klucz({"Pos": 7}, "pos") == "7"
    assert pobierz.klucz({"Pos": None}, "pos") == ""
    assert pobierz.klucz({}, "pos", "brak") == "brak"


def test_pozycje_z_zeszytow_sa_pomijane():
    # Roczniki sprzed 2012 mają Volume > 0 i nie mają warstwy tekstowej.
    assert pobierz.do_pobrania({"Pos": 1, "Volume": 0}) is True
    assert pobierz.do_pobrania({"Pos": 1, "Volume": 1}) is False
    assert pobierz.do_pobrania({"Pos": 0, "Volume": 0}) is False
    assert pobierz.do_pobrania({"Pos": None, "Volume": None}) is False


def test_wyciag_tekstu_z_html():
    surowy = b"<html><head><style>p{}</style></head><body><p>&sect; 1. Tekst</p>"
    surowy += b"<br/>drugi wiersz</body></html>"
    tekst = pobierz.na_tekst(surowy)
    assert "§ 1. Tekst" in tekst
    assert "drugi wiersz" in tekst
    assert "<" not in tekst and "p{}" not in tekst


def test_rejestr_publikatorow_ma_szesc_kolumn():
    publikatory = pobierz.czytaj_rejestr()
    assert publikatory, "rejestr nie może być pusty"
    for wpis in publikatory:
        assert wpis["grupa"] in pobierz.GALEZIE
        assert wpis["skrot"] == wpis["skrot"].lower()
        assert wpis["katalog"] == wpis["katalog"].lower()
        assert "_" not in wpis["katalog"]
