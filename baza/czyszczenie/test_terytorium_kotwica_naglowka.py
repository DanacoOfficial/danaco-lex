"""Sprawdziany kotwicy nagłówka i rozstrzygnięcia gminy niejednoznacznej powiatem."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import terytorium_kotwica_naglowka as tkn
import terytorium_powiat_rozstrzyga as tpr

UCHWALA_BEZ_PAGINY = """UCHWAŁA Nr XXVII/159/2009
       RADY GMINY DĄBROWA BISKUPIA
       z dnia 23 kwietnia 2009 r.
w sprawie wyłapywania bezdomnych zwierząt na terenie gminy Dąbrowa Biskupia.
       Na podstawie art. 11 ust. 3 ustawy z dnia 8 marca 1990 r. o samorządzie
gminnym (Dz.U. z 2001 r. Nr 142, poz. 1591, z późn. zm.) uchwala się, co następuje:
       § 1. Wyłapywanie zwierząt bezdomnych ma charakter stały.
"""

UCHWALA_Z_PAGINA = """                      DZIENNIK URZĘDOWY
                          WOJEWÓDZTWA WIELKOPOLSKIEGO
                     Poznań, dnia 22 czerwca 2012 r.
                                     Poz. 2805
                          UCHWAŁA NR XIX/133/2012
                     RADY GMINY CHRZYPSKO WIELKIE
                          z dnia 31 maja 2012 r.
W sprawie: określenia górnych stawek opłat za usługi składowania.
       Na podstawie art. 7 ust. 1 pkt 3 ustawy o samorządzie gminnym
(Dz.U. z 2001 r. Nr 142, poz. 1591) uchwala się, co następuje:
"""


def test_kotwica_pomija_cytat_dzu_z_poz_1591():
    """Bez żywej paginy kotwicą nie może być `poz. 1591` z podstawy prawnej."""
    n = tkn.rozbierz(UCHWALA_BEZ_PAGINY, 1057)
    assert n.organ == "RADY GMINY DĄBROWA BISKUPIA"
    assert n.typ == "uchwała"
    assert n.data_podjecia == "2009-04-23"


def test_stary_rozbior_gubi_organ_na_tym_samym_tekscie():
    """Wada, którą kotwica usuwa — dowód, że sprawdzian mierzy to, co trzeba."""
    assert tkn.ln.rozbierz(UCHWALA_BEZ_PAGINY).organ is None


def test_kotwica_trafia_w_zywa_pagine_gdy_ta_jest():
    n = tkn.rozbierz(UCHWALA_Z_PAGINA, 2805)
    assert n.organ == "RADY GMINY CHRZYPSKO WIELKIE"
    assert n.wojewodztwo == "wielkopolskie"


def test_kotwica_nie_bierze_cudzej_pozycji():
    """Numer pozycji sprawdza kotwicę: pagina sąsiedniego aktu nie jest kotwicą."""
    wiersze = ["Województwa Pomorskiego  Poz. 1799, 1800", "UCHWAŁA Nr XXXI/216/2001"]
    assert tkn._kotwica(wiersze, 1800) == 0
    assert tkn._kotwica(wiersze, 1234) is None


class _Jedn:
    def __init__(self, teryt, nazwa, rodzic):
        self.teryt, self.nazwa, self.rodzic_teryt = teryt, nazwa, rodzic


class _Drzewo:
    def __init__(self):
        self.jednostki = {
            "1803032": _Jedn("1803032", "Czarna", "1803"),
            "1810032": _Jedn("1810032", "Czarna", "1810"),
            "1803": _Jedn("1803", "dębicki", None),
            "1810": _Jedn("1810", "łańcucki", None),
        }


def test_powiat_z_tresci_rozstrzyga_jednoznacznie():
    d = _Drzewo()
    j, skad = tpr.rozstrzygnij(d, ["1803032", "1810032"], "RADY GMINY CZARNA",
                               "Uchwała dotyczy terenu Powiatu Łańcuckiego w całości.")
    assert (j.teryt, skad) == ("1810032", "powiat-z-tresc")


def test_powiat_wskazujacy_kilku_nie_rozstrzyga():
    d = _Drzewo()
    j, skad = tpr.rozstrzygnij(d, ["1803032", "1810032"], "RADY GMINY CZARNA",
                               "porozumienie powiatu dębickiego z powiatem łańcuckim")
    assert j is None and skad == "powiat-z-tresc-wskazuje-kilku"


def test_brak_wskazania_zostawia_otwarte():
    d = _Drzewo()
    j, skad = tpr.rozstrzygnij(d, ["1803032", "1810032"], "RADY GMINY CZARNA",
                               "Uchwała w sprawie stawek podatku rolnego.")
    assert j is None and skad == "powiat-nie-wskazany"


def test_powiat_z_nawiasu_przy_nazwie_organu():
    d = _Drzewo()
    j, skad = tpr.rozstrzygnij(d, ["1803032", "1810032"],
                               "Rady Gminy w Czarnej (pow. dębicki)", "")
    assert (j.teryt, skad) == ("1803032", "powiat-z-nawias")


def test_kandydaci_czytane_z_powodu_sprzed_biegu():
    powod = "gmina: nazwa niejednoznaczna w województwie: Wiśniewo (1413102), Wiśniew (1426112)"
    assert tpr.kandydaci(powod) == ["1413102", "1426112"]
