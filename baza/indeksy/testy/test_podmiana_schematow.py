"""Podmiana nazw schematów na czas budowy (plan 4.1: przyrostek `_budowa`)."""
import importlib

import pytest

import polaczenie as pol


@pytest.fixture
def z_podmiana(monkeypatch):
    monkeypatch.setenv("DANACO_LEX_SCHEMATY", "akty=akty_budowa,wspolne=wspolne_budowa")
    importlib.reload(pol)
    yield pol
    monkeypatch.delenv("DANACO_LEX_SCHEMATY")
    importlib.reload(pol)


def test_bez_zmiennej_nic_sie_nie_zmienia():
    sql = "SELECT * FROM akty.akt a JOIN wspolne.indeks i ON i.nr = a.nr;"
    assert pol.przystosuj(sql) == sql


def test_postac_kwalifikowana(z_podmiana):
    wynik = z_podmiana.przystosuj("SELECT * FROM akty.akt JOIN wspolne.indeks USING (nr);")
    assert "akty_budowa.akt" in wynik and "wspolne_budowa.indeks" in wynik


def test_literal_rodzaju_tez(z_podmiana):
    """Kolumna wspolne.indeks.schemat ma wskazywać schemat, w którym byt leży."""
    wynik = z_podmiana.przystosuj("SELECT 'akty', 'akt' FROM akty.akt;")
    assert "'akty_budowa'" in wynik
    assert "'akt'" in wynik, "nazwa tabeli nie jest schematem i nie wolno jej ruszać"


def test_nie_rusza_schematow_spoza_wykazu(z_podmiana):
    wynik = z_podmiana.przystosuj("SELECT * FROM pismiennictwo.teza, orzecznictwo.orzeczenie;")
    assert "pismiennictwo.teza" in wynik and "orzecznictwo.orzeczenie" in wynik


def test_zla_para_jest_odrzucona(monkeypatch):
    monkeypatch.setenv("DANACO_LEX_SCHEMATY", "akty")
    with pytest.raises(ValueError, match="nazwa=nazwa"):
        pol.przystosuj("SELECT 1;")
    monkeypatch.setenv("DANACO_LEX_SCHEMATY", "nieznany=x")
    with pytest.raises(ValueError, match="nieznany schemat"):
        pol.przystosuj("SELECT 1;")
