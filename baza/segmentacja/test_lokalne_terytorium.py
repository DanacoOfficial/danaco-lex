"""Sprawdzian przypięcia aktu prawa miejscowego do jednostki terytorialnej."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lokalne_terytorium as lt


@pytest.fixture(scope="module")
def drzewo():
    try:
        return lt.DrzewoTerytorialne(lt.domyslny_terc())
    except FileNotFoundError:
        pytest.skip("brak rejestru TERC w katalogu biegów (baza/miejsca.py)")


def test_rada_gminy_w_mianowniku(drzewo):
    p = drzewo.przypnij("RADY GMINY ZAWOJA", "małopolskie")
    assert (p.poziom, p.nazwa) == ("gmina", "Zawoja")
    assert p.teryt.startswith("1215")


def test_rada_miejska_w_miejscowniku(drzewo):
    p = drzewo.przypnij("RADY MIEJSKIEJ W OLKUSZU", "małopolskie")
    assert (p.poziom, p.nazwa) == ("gmina", "Olkusz")


def test_nazwa_z_e_ruchomym(drzewo):
    p = drzewo.przypnij("RADY MIEJSKIEJ W POŁAŃCU", "świętokrzyskie")
    assert (p.poziom, p.nazwa) == ("gmina", "Połaniec")


def test_zarzad_powiatu_przymiotnikiem(drzewo):
    p = drzewo.przypnij("ZARZĄDU POWIATU SUSKIEGO", "małopolskie")
    assert (p.poziom, p.nazwa) == ("powiat", "suski")


def test_powiat_wskazany_siedziba(drzewo):
    p = drzewo.przypnij("RADY POWIATU W PIŃCZOWIE", "świętokrzyskie")
    assert (p.poziom, p.nazwa) == ("powiat", "pińczowski")


def test_wojewoda_obejmuje_cale_wojewodztwo(drzewo):
    p = drzewo.przypnij("WOJEWODY MAŁOPOLSKIEGO", "małopolskie")
    assert (p.poziom, p.teryt) == ("wojewodztwo", "12")


def test_wojewodztwo_publikatora_rozstrzyga_nazwe(drzewo):
    """Gmina Wąsosz jest w dwóch województwach — rozstrzyga publikator."""
    dolnoslaskie = drzewo.przypnij("RADY MIEJSKIEJ W WĄSOSZU", "dolnośląskie")
    podlaskie = drzewo.przypnij("RADY GMINY WĄSOSZ", "podlaskie")
    assert dolnoslaskie.wojewodztwo_teryt == "02"
    assert podlaskie.wojewodztwo_teryt == "20"
    assert dolnoslaskie.teryt != podlaskie.teryt


def test_dwie_gminy_tej_samej_nazwy_w_wojewodztwie_do_kolejki(drzewo):
    """Trzy gminy Czarna w podkarpackiem — województwo nie rozstrzyga, idzie do kolejki."""
    p = drzewo.przypnij("RADY GMINY CZARNA", "podkarpackie")
    assert not p.przypiety
    assert "niejednoznaczna" in p.powod_kolejki


def test_organ_spoza_samorzadu_do_kolejki(drzewo):
    p = drzewo.przypnij("KOMISARZA WYBORCZEGO WE WROCŁAWIU II", "dolnośląskie")
    assert not p.przypiety
    assert "spoza samorządu" in p.powod_kolejki


def test_brak_organu_do_kolejki(drzewo):
    p = drzewo.przypnij(None, "małopolskie")
    assert not p.przypiety
    assert p.powod_kolejki == "brak nazwy organu"


def test_nazwa_nieznana_nie_jest_zgadywana(drzewo):
    p = drzewo.przypnij("RADY GMINY NIEISTNIEJĄCEJ WCALE", "małopolskie")
    assert not p.przypiety
    assert p.powod_kolejki.startswith("gmina:")


def test_drzewo_ma_komplet_wojewodztw(drzewo):
    assert len(drzewo.wojewodztwa) == 16
    assert sum(1 for j in drzewo.jednostki.values() if j.poziom == "powiat") == 380
