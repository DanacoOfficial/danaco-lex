"""Zgodność normalizacji numeru: baza/indeksy wobec baza/segmentacja/tor_doslowny.py.

Indeks w PostgreSQL ma zastąpić plik `indeks-doslowny.json`. Jeśli obie strony
normalizują numer inaczej, wyniki się rozjadą i tego nie widać aż do zapytania
użytkownika. Dlatego zgodność jest sprawdzana na całym zbiorze kluczy pliku,
nie na próbce.
"""
import json
from pathlib import Path

import pytest
import tor_doslowny as wzorzec

import normalizacja as norm

PLIK_INDEKSU = (Path(__file__).resolve().parents[3]
                / "zrodla_biblioteka" / "wyciag" / "wektory" / "indeks-doslowny.json")

PRZYPADKI = [
    ("415", "415"),
    ("415 ", "415"),
    (" 415", "415"),
    ("415.", "415"),
    ("398⁹", "398_9"),
    ("398⁴", "398_4"),
    ("233", "233"),
    ("4a", "4a"),
    ("4A", "4a"),
    ("7^2", "7^2"),
    ("5_3", "5_3"),
    ("1 2", "12"),
    ("", ""),
    ("KC", "kc"),
]


@pytest.mark.parametrize(("wejscie", "oczekiwane"), PRZYPADKI)
def test_postac_wzorcowa(wejscie, oczekiwane):
    assert norm.numer_doslowny(wejscie) == oczekiwane


@pytest.mark.parametrize(("wejscie", "_"), PRZYPADKI)
def test_zgodnosc_z_torem_poza_baza(wejscie, _):
    assert norm.numer_doslowny(wejscie) == wzorzec.norm_numer(wejscie)


def test_none_nie_wywraca():
    assert norm.numer_doslowny(None) == ""
    assert norm.numer_z_oznaczenia(None) is None


def test_wszystkie_indeksy_gorne():
    for znak, cyfra in zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789", strict=True):
        assert norm.numer_doslowny(f"398{znak}") == f"398_{cyfra}"


def test_wyjecie_numeru_z_oznaczenia():
    assert norm.numer_z_oznaczenia("art. 415 § 1") == "415"
    assert norm.numer_z_oznaczenia("Art. 398⁹") == "398_9"
    assert norm.numer_z_oznaczenia("§ 12") == "12"
    assert norm.numer_z_oznaczenia("Rozdział II") is None


def test_rozbior_zapytania_adresowanego():
    assert norm.rozbierz_zapytanie("art. 415 kc") == ("KC", "415")
    assert norm.rozbierz_zapytanie("art. 233 § 1 k.p.c.") == ("KPC", "233")
    assert norm.rozbierz_zapytanie("przedawnienie roszczeń") is None


def test_rozbior_zgodny_z_torem_poza_baza():
    for zapytanie in ("art. 415 kc", "art. 233 § 1 k.p.c.", "art. 7 kpa",
                      "§ 12 rozporzadzenia", "art. 398⁹ kpc"):
        moje = norm.rozbierz_zapytanie(zapytanie)
        trafienie = wzorzec.RX_ZAP.match(zapytanie)
        if trafienie is None:
            assert moje is None
            continue
        skrot = trafienie.group(3).lower().replace(".", "")
        assert moje == (wzorzec.SKROTY.get(skrot, skrot), wzorzec.norm_numer(trafienie.group(1)))


@pytest.mark.skipif(not PLIK_INDEKSU.exists(), reason="brak indeks-doslowny.json")
def test_klucze_pliku_sa_juz_znormalizowane():
    """Każdy klucz pliku ma przechodzić przez naszą normalizację bez zmiany."""
    klucze = json.loads(PLIK_INDEKSU.read_text(encoding="utf-8")).keys()
    niezgodne = []
    for klucz in klucze:
        skrot, _, numer = klucz.partition("|")
        if norm.klucz_doslowny(skrot, numer) != klucz:
            niezgodne.append(klucz)
    assert not niezgodne[:20], f"{len(niezgodne)} kluczy poza postacią znormalizowaną"


@pytest.mark.skipif(not PLIK_INDEKSU.exists(), reason="brak indeks-doslowny.json")
def test_indeksy_gorne_sa_w_pliku():
    """Postać `_cyfra` ma naprawdę występować — inaczej test zgodności nic nie sprawdza."""
    klucze = json.loads(PLIK_INDEKSU.read_text(encoding="utf-8")).keys()
    z_gornym = [k for k in klucze if "_" in k.partition("|")[2]]
    assert z_gornym, "w pliku nie ma ani jednego numeru z indeksem górnym"
