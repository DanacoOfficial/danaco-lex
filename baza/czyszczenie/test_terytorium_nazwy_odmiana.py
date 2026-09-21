"""Sprawdziany regul dopasowania nazwy organu do rejestru TERC."""
from __future__ import annotations

import os
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "baza", "segmentacja"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lokalne_terytorium as lt
import terytorium_nazwy_odmiana as tno


@pytest.fixture(scope="module")
def dopasowanie():
    # Rejestr TERC (GUS) leży w katalogu biegów, nie w repozytorium — gdy go tam nie ma,
    # test się pomija, a nie wywala zbierania.
    try:
        terc = lt.domyslny_terc()
    except FileNotFoundError as brak:
        pytest.skip(str(brak))
    drzewo = lt.DrzewoTerytorialne(terc)
    return drzewo, tno.Odmiana(drzewo)


@pytest.mark.parametrize(("organ", "wojewodztwo", "poziom", "nazwa"), [
    # Miejscownik i dopelniacz nazwy jednoczlonowej.
    ("RADY MIEJSKIEJ W UJEŹDZIE", "opolskie", "gmina", "Ujazd"),
    ("RADY MIEJSKIEJ W CHODCZU", "kujawsko-pomorskie", "gmina", "Chodecz"),
    ("Rady Miejskiej w Kożuchowie", "lubuskie", "gmina", "Kożuchów"),
    ("RADY MIASTA OLSZTYNA", "warmińsko-mazurskie", "gmina", "Olsztyn"),
    # Dopelniacz przymiotnikowy wewnatrz nazwy zlozonej.
    ("Prezydenta Miasta Białegostoku", "podlaskie", "gmina", "Białystok"),
    # Nazwa dwuczlonowa odmieniona w obu czlonach.
    ("RADY MIEJSKIEJ W DOBRYM MIEŚCIE", "warmińsko-mazurskie", "gmina", "Dobre Miasto"),
    # Nazwa w mianowniku, bez przyimka.
    ("Rady Gminy Stare Babice", "mazowieckie", "gmina", "Stare Babice"),
    # Wtret, ktorego rejestr nie zna.
    ("RADY MIEJSKIEJ GMINY MIRSK", "dolnośląskie", "gmina", "Mirsk"),
    # Powiat wskazany siedziba - nazwa powiatu jest przymiotnikowa.
    ("RADY POWIATU W NOWYM MIEŚCIE LUBAWSKIM", "warmińsko-mazurskie", "powiat", "nowomiejski"),
    ("Rady Powiatu w Mońkach", "podlaskie", "powiat", "moniecki"),
    ("RADY POWIATU W TARNOWSKICH GÓRACH", "śląskie", "powiat", "tarnogórski"),
    # Ogon doklejony przy wydobyciu naglowka.
    ("RADY GMINY KRZESZÓW Data: 2012-04-18", "podkarpackie", "gmina", "Krzeszów"),
    ("RADY MIEJSKIEJ W ZELOWIE Public key: RSA/1024 bits", "łódzkie", "gmina", "Zelów"),
])
def test_przypina_nazwe_odmieniona(dopasowanie, organ, wojewodztwo, poziom, nazwa):
    drzewo, odmiana = dopasowanie
    wynik = tno.przypnij(drzewo, odmiana, organ, wojewodztwo)
    assert not isinstance(wynik, str), f"{organ}: {wynik}"
    assert (wynik.poziom, wynik.nazwa) == (poziom, nazwa)


@pytest.mark.parametrize(("organ", "wojewodztwo", "powod"), [
    # Nazwa wskazuje dwie gminy w wojewodztwie - rozstrzygniecia nie ma.
    ("RADY GMINY CZARNA", "podkarpackie", tno.NIEJEDNOZNACZNA),
    ("Rady Gminy Spytkowice", "małopolskie", tno.NIEJEDNOZNACZNA),
    # Nazwa historyczna: gmina przemianowana po dniu ogloszenia aktu.
    ("RADY GMINY STARGARD SZCZECIŃSKI", "zachodniopomorskie", tno.BRAK_JEDNOSTKI),
    ("RADY GMINY SITKÓWKA-NOWINY", "świętokrzyskie", tno.BRAK_JEDNOSTKI),
    # Napis nie jest nazwa organu samorzadowego.
    ("KOLEGIUM REGIONALNEJ IZBY OBRACHUNKOWEJ W KIELCACH", "świętokrzyskie", tno.BRAK_WZORCA),
])
def test_nie_zgaduje(dopasowanie, organ, wojewodztwo, powod):
    drzewo, odmiana = dopasowanie
    assert tno.przypnij(drzewo, odmiana, organ, wojewodztwo) == powod


@pytest.mark.parametrize(("organ", "rodzaj"), [
    ("KOLEGIUM REGIONALNEJ IZBY OBRACHUNKOWEJ W OLSZTYNIE", "regionalna-izba-obrachunkowa"),
    ("W IMIENIU RZECZYPOSPOLITEJ POLSKIEJ", "sad-administracyjny"),
    ("WOJEWÓDZKIEGO SĄDU ADMINISTRACYJNEGO W POZNANIU", "sad-administracyjny"),
    ("POWIATOWEGO LEKARZA WETERYNARII W LUBARTOWIE", "inspekcja-weterynaryjna"),
    ("ZGROMADZENIA ZWIĄZKU GMIN REGIONU PŁOCKIEGO", "zwiazek-jst"),
    ("KOMISARZA WYBORCZEGO W TARNOWIE I", "komisarz-wyborczy"),
    ("1663 Aneks Nr 1/2009 do porozumienia", "naglowek-nie-jest-organem"),
    ("w ramach zadań bieżących powierzonych gminom", "naglowek-nie-jest-organem"),
    # Organ samorzadowy nie moze wpasc w zaden z tych rodzajow.
    ("RADY MIEJSKIEJ W DOBRYM MIEŚCIE", None),
    ("Rady Gminy Stare Babice", None),
    ("STAROSTY PILSKIEGO", None),
])
def test_rodzaj_organu(organ, rodzaj):
    assert tno.rodzaj_organu(organ) == rodzaj


@pytest.mark.parametrize(("organ", "kilka"), [
    ("Burmistrza Wojnicza; Zarządu Powiatu Tarnowskiego", True),
    ("WÓJTA GMINY JODŁOWNIK, WÓJTA GMINY ŁAPANÓW", True),
    ("Rady Gminy Stare Babice", False),
    ("RADY POWIATU W NOWYM MIEŚCIE LUBAWSKIM", False),
])
def test_kilka_organow(organ, kilka):
    assert tno.kilka_organow(organ) is kilka


def test_oczysc_zdejmuje_ogon_i_powtorzenie():
    assert tno.oczysc("RADY GMINY PUŁAWY Public key: Data: 2012-01-31") == "RADY GMINY PUŁAWY"
    assert tno.oczysc("Rady Gminy Gniewino Rady Gminy Gniewino") == "Rady Gminy Gniewino"
    assert tno.oczysc("Rady Gminy Igo³omia-Wawrzeñczyce") == "Rady Gminy Igołomia-Wawrzeńczyce"
