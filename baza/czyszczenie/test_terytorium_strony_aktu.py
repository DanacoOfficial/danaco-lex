"""Sprawdziany odczytu stron aktu dwustronnego.

Materialem sa komparycje przepisane z aktow prawa miejscowego - postacie, ktore
w pomiarze psuly odczyt: nazwisko doklejone lacznikiem, nazwa dwuczlonowa rozstrzelona
spacjami wokol lacznika, zapis wersalikami, gmina miejska i wiejska o tej samej nazwie,
strona spoza wojewodztwa publikatora, strona bez wlasnego terytorium.
"""
from __future__ import annotations

import os
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "baza", "segmentacja"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lokalne_terytorium as lt
import terytorium_nazwy_odmiana as tno
import terytorium_strony_aktu as tsa


@pytest.fixture(scope="module")
def rejestr():
    # Rejestr TERC (GUS) leży w katalogu biegów, nie w repozytorium — gdy go tam nie ma,
    # test się pomija, a nie wywala zbierania.
    try:
        terc = lt.domyslny_terc()
    except FileNotFoundError as brak:
        pytest.skip(str(brak))
    drzewo = lt.DrzewoTerytorialne(terc)
    return tsa.Rejestr(drzewo, tno.Odmiana(drzewo)), drzewo


def nazwy(rejestr, tekst, wojewodztwo):
    rej, drzewo = rejestr
    przypiete, nierozstrzygniete, poza = tsa.rozstrzygnij(rej, drzewo, tekst, wojewodztwo)
    return {(p, n) for _, p, n in przypiete}, nierozstrzygniete, poza


def test_dwie_gminy(rejestr):
    tekst = ("POROZUMIENIE zawarte pomiędzy Gminą Czernichów, ul. Gminna 1, reprezentowaną przez: "
             "Wójta Gminy Czernichów – Danutę Filipowicz a Gminą Zabierzów, Rynek 1, "
             "reprezentowaną przez: Wójta Gminy Zabierzów – Elżbietę Burtan")
    jednostki, nie, _ = nazwy(rejestr, tekst, "małopolskie")
    assert jednostki == {("gmina", "Czernichów"), ("gmina", "Zabierzów")}
    assert nie == []


def test_nazwisko_doklejone_lacznikiem(rejestr):
    """Nazwa strony konczy sie tam, gdzie zaczyna sie nazwisko - obcina rejestr."""
    tekst = ("POROZUMIENIE zawarte pomiędzy Gminą Wolbórz reprezentowaną przez Burmistrza "
             "Wolborza – Andrzeja Jarosa a Gminą Moszczenica reprezentowaną przez "
             "Wójta Gminy Moszczenica- Dariusza Magacza")
    jednostki, nie, _ = nazwy(rejestr, tekst, "łódzkie")
    assert jednostki == {("gmina", "Wolbórz"), ("gmina", "Moszczenica")}
    assert nie == []


def test_nazwa_dwuczlonowa_rozstrzelona(rejestr):
    tekst = ("POROZUMIENIE zawarte pomiędzy Gminą Czechowice – Dziedzice, z siedzibą w "
             "Czechowicach-Dziedzicach a Gminą Bielsko-Biała z siedzibą w Bielsku-Białej")
    jednostki, nie, _ = nazwy(rejestr, tekst, "śląskie")
    assert jednostki == {("gmina", "Czechowice-Dziedzice"), ("gmina", "Bielsko-Biała")}
    assert nie == []


def test_miasto_i_gmina_o_tej_samej_nazwie_to_dwie_jednostki(rejestr):
    tekst = ("POROZUMIENIE zawarte pomiędzy Miastem Rypin reprezentowanym przez Burmistrza "
             "Miasta Rypina a Gminą Rypin reprezentowaną przez Wójta Gminy Rypin")
    rej, drzewo = rejestr
    przypiete, nie, _ = tsa.rozstrzygnij(rej, drzewo, tekst, "kujawsko-pomorskie")
    assert nie == []
    assert len({t for t, _, _ in przypiete}) == 2
    assert {n for _, _, n in przypiete} == {"Rypin"}


def test_wersaliki_i_powiat_mala_litera(rejestr):
    tekst = ("POROZUMIENIE zawarte pomiędzy powiatem bieruńsko-lędzińskim reprezentowanym przez "
             "Zarząd Powiatu a MIASTEM GLIWICE reprezentowanym przez Prezydenta Miasta")
    jednostki, _nie, _ = nazwy(rejestr, tekst, "śląskie")
    assert jednostki == {("powiat", "bieruńsko-lędziński"), ("gmina", "Gliwice")}


def test_powiat_wskazany_siedziba(rejestr):
    tekst = ("POROZUMIENIE zawarte pomiędzy Zarządem Powiatu w Śremie, w imieniu którego działa: "
             "Starosta Śremski – Zenon Jahns a Gminą Brodnica reprezentowaną przez Wójta")
    jednostki, _nie, _ = nazwy(rejestr, tekst, "wielkopolskie")
    assert ("powiat", "śremski") in jednostki


def test_strona_spoza_wojewodztwa_publikatora(rejestr):
    """Gmina Kobylnica lezy w pomorskim, a akt oglosil dziennik zachodniopomorski."""
    tekst = ("POROZUMIENIE zawarte pomiędzy Gminą Kobylnica, ul. Główna 20, reprezentowaną przez "
             "Wójta Gminy Kobylnica a Gminą Postomino reprezentowaną przez Wójta")
    jednostki, nie, _ = nazwy(rejestr, tekst, "zachodniopomorskie")
    assert ("gmina", "Kobylnica") in jednostki
    assert nie == []


def test_nazwa_niejednoznaczna_w_kraju_nie_jest_zgadywana(rejestr):
    """Gmin Wasosz jest kilka; strona spoza wojewodztwa publikatora zostaje nierozstrzygnieta."""
    tekst = ("POROZUMIENIE zawarte pomiędzy Gminą Wąsosz, Plac Wolności 17, województwo "
             "dolnośląskie, reprezentowaną przez Burmistrza Wąsosza – Pawła Niedźwiedzia "
             "a Gminą Rawicz, z siedzibą przy ul. Piłsudskiego 21, reprezentowaną przez "
             "Burmistrza Gminy Rawicz- Grzegorza Kubik")
    jednostki, nie, _ = nazwy(rejestr, tekst, "wielkopolskie")
    assert jednostki == {("gmina", "Rawicz")}
    assert len(nie) == 1


def test_strona_bez_wlasnego_terytorium(rejestr):
    tekst = ("POROZUMIENIE zawarte pomiędzy Wojewodą Wielkopolskim – reprezentowanym przez "
             "Grzegorza Wojtasza a Powiatem Konińskim – reprezentowanym przez Zarząd Powiatu")
    jednostki, nie, poza = nazwy(rejestr, tekst, "wielkopolskie")
    assert jednostki == {("powiat", "koniński")}
    assert poza == ["wojewoda"]
    assert nie == []


def test_sprawozdanie_nie_ma_komparycji(rejestr):
    """Wyraz 'pomiedzy' pada takze poza aktem dwustronnym - to nie sa strony."""
    tekst = ("SPRAWOZDANIE z wykonania budżetu. Różnica pomiędzy Gminą Gierałtowice "
             "a planem wynosi 12 zł.")
    jednostki, nie, poza = nazwy(rejestr, tekst, "śląskie")
    assert (jednostki, nie, poza) == (set(), [], [])


def test_strona_dziennika_z_kilkoma_pozycjami_nie_jest_czytana(rejestr):
    """Plik z kilkoma pozycjami nalezy do biegu rozcinania stron, nie do terytorium."""
    tekst = ("Dziennik Urzędowy Województwa Śląskiego Nr 38 – 2704 – Poz. 893, 894 "
             "POROZUMIENIE zawarte pomiędzy Powiatem Wodzisławskim a Miastem Żory")
    jednostki, nie, poza = nazwy(rejestr, tekst, "śląskie")
    assert (jednostki, nie, poza) == (set(), [], [])
