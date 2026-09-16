"""Sprawdzian rozbioru nagłówka aktu prawa miejscowego.

Przypadki wzięte z rzeczywistych aktów z dzienników urzędowych województw.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lokalne_naglowek as ln

UCHWALA = """
                    DZIENNIK URZĘDOWY
                         WOJEWÓDZTWA MAŁOPOLSKIEGO

                            Kraków, dnia 2 kwietnia 2026 r.       Podpisany przez:
                                                                  Artur Słowik
                                                                  Data: 02.04.2026 16:04:15
                                           Poz. 1932


                              UCHWAŁA NR XXIV/293/2026
                                RADY GMINY ZAWOJA

                               z dnia 26 marca 2026 roku

              w sprawie zmiany uchwały budżetowej Gminy Zawoja na rok 2026


   Na podstawie art. 18 ust 2 pkt 4 ustawy z dnia 8 marca 1990 r. o samorządzie
gminnym (t.j. Dz. U. z 2024 r. poz. 609 z późn. zm.) Rada Gminy uchwala:
   § 1. Zmienia się budżet.
"""

ROZSTRZYGNIECIE = """
                      DZIENNIK URZĘDOWY
                           WOJEWÓDZTWA PODKARPACKIEGO

                          Rzeszów, dnia 8 kwietnia 2026 r.
                                         Poz. 1629


                   ROZSTRZYGNIĘCIE NADZORCZE Nr P.II.4131.2.70.26
                         WOJEWODY PODKARPACKIEGO
                                z dnia 7 kwietnia 2026 r.

   Działając na podstawie art. 85 ustawy z dnia 8 marca 1990 r. o samorządzie gminnym
(Dz.U. z 2025r. poz.1153 z późn. zm.)
                                    stwierdzam nieważność
  § 10 ust.1 uchwały Nr XXIX/276/2026 Rady Gminy Bukowsko z dnia 23 lutego 2026 r.
w sprawie uchwalenia miejscowego planu zagospodarowania przestrzennego.
                                         Uzasadnienie
"""

POROZUMIENIE = """
                     DZIENNIK URZĘDOWY
                           WOJEWÓDZTWA PODKARPACKIEGO

                         Rzeszów, dnia 26 stycznia 2026 r.
                                         Poz. 408


                             POROZUMIENIE MIĘDZYGMINNE
                                z dnia 22 grudnia 2025 r.
       w sprawie przejęcia przez Gminę Miasta Dębica zadania transportu zbiorowego
   Na podstawie art. 74 ust. 1 ustawy z dnia 8 marca 1990 r. o samorządzie gminnym
(Dz. U. z 2025 r. poz. 1153) zostaje zawarte porozumienie.
"""

DATA_CYFROWA = """
                      DZIENNIK URZĘDOWY
                                WOJEWÓDZTWA POMORSKIEGO

                              Gdańsk, dnia 03.01.2024 r.
                                         Poz. 1

                              UCHWAŁA NR LXIII/785/2023
                                RADY MIEJSKIEJ RUMI

                               z dnia 30 listopada 2023 r.

     w sprawie odstąpienia od naliczania opłaty za usługę komunalną
"""


def test_uchwala_pelny_naglowek():
    n = ln.rozbierz(UCHWALA)
    assert n.wojewodztwo == "małopolskie"
    assert (n.rok, n.pozycja) == (2026, 1932)
    assert n.data_ogloszenia == "2026-04-02"
    assert n.typ == "uchwała"
    assert n.numer_aktu == "XXIV/293/2026"
    assert n.organ == "RADY GMINY ZAWOJA"
    assert n.data_podjecia == "2026-03-26"
    assert n.przedmiot == "zmiany uchwały budżetowej Gminy Zawoja na rok 2026"
    assert n.kompletny
    assert n.klucz == "malopolskie-2026-1932"


def test_uchwala_podstawa_prawna():
    n = ln.rozbierz(UCHWALA)
    assert len(n.podstawy_prawne) == 1
    p = n.podstawy_prawne[0]
    assert p["rodzaj"] == "ustawa"
    assert p["data_aktu"] == "1990-03-08"
    assert "samorządzie" in p["tytul"]
    assert p["adresy"] == [{"dziennik": "Dz.U.", "rok": 2024, "pozycja": 609}]


def test_rozstrzygniecie_nadzorcze_wskazuje_akt():
    n = ln.rozbierz(ROZSTRZYGNIECIE)
    assert n.typ == "rozstrzygnięcie-nadzorcze"
    assert n.organ == "WOJEWODY PODKARPACKIEGO"
    assert n.numer_aktu == "P.II.4131.2.70.26"
    assert n.akt_uchylany is not None
    assert n.akt_uchylany["numer_aktu"] == "XXIX/276/2026"
    assert n.akt_uchylany["organ"] == "Rady Gminy Bukowsko"
    assert n.akt_uchylany["data_podjecia"] == "2026-02-23"
    assert n.kompletny


def test_porozumienie_bez_organu_jest_kompletne():
    n = ln.rozbierz(POROZUMIENIE)
    assert n.typ == "porozumienie"
    assert n.organ is None
    assert n.data_podjecia == "2025-12-22"
    assert n.przedmiot.startswith("przejęcia przez Gminę Miasta Dębica")
    assert n.kompletny


def test_data_ogloszenia_w_zapisie_cyfrowym():
    n = ln.rozbierz(DATA_CYFROWA)
    assert n.data_ogloszenia == "2024-01-03"
    assert n.rok == 2024
    assert n.klucz == "pomorskie-2024-1"


def test_tytul_rozstrzelony_spacjami():
    n = ln.rozbierz(POROZUMIENIE.replace(
        "POROZUMIENIE MIĘDZYGMINNE", "P O R O Z U M I E N I E"))
    assert n.typ == "porozumienie"


def test_brak_danych_nie_jest_zgadywany():
    n = ln.rozbierz("zupełnie inny dokument bez nagłówka")
    assert n.klucz is None
    assert not n.kompletny
    assert "wojewodztwo" in n.braki
