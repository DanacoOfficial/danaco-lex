"""Kontrola plików SQL rozdz. 10 i 11 — to, co da się sprawdzić bez serwera bazy.

Etapy uruchamiane są na pełnej bazie i trwają godziny; błąd w pliku SQL wykryty
dopiero wtedy kosztuje cały bieg. Te testy pilnują rzeczy, które da się rozstrzygnąć
z samego tekstu: obecność bloków, wznawialność, kompletność wykazu indeksów
i to, że żaden plik nie kasuje danych.
"""
import re
from pathlib import Path

import pytest

import buduj_indeksy
import danacolex_nr
import polaczenie as pol

INDEKSY = Path(__file__).resolve().parents[1]
PLIKI_SQL = sorted(INDEKSY.glob("*.sql"))

NIEBEZPIECZNE = re.compile(
    r"\b(DROP\s+TABLE|DROP\s+SCHEMA|DROP\s+DATABASE|TRUNCATE|DELETE\s+FROM)\b", re.IGNORECASE)


def test_pliki_sa():
    nazwy = {p.name for p in PLIKI_SQL}
    assert {"00-funkcje.sql", "10-numer-kolumny.sql", "10-numer-nadanie.sql",
            "10-numer-domkniecie.sql", "10-sprawdzenie.sql", "11-btree.sql",
            "11-pelnotekstowe.sql", "11-gin.sql", "11-trigram.sql",
            "11-tor-doslowny.sql", "11-sprawdzenie.sql"} <= nazwy


@pytest.mark.parametrize("sciezka", PLIKI_SQL, ids=lambda p: p.name)
def test_nic_nie_kasuje(sciezka):
    """Nic w tych plikach nie kasuje danych — etap dokłada indeksy, nie sprząta."""
    tresc = sciezka.read_text(encoding="utf-8")
    bez_komentarzy = "\n".join(w.split("--", 1)[0] for w in tresc.splitlines())
    znalezione = NIEBEZPIECZNE.findall(bez_komentarzy)
    assert not znalezione, f"{sciezka.name}: {znalezione}"


@pytest.mark.parametrize("sciezka", PLIKI_SQL, ids=lambda p: p.name)
def test_bez_znakow_niewidocznych(sciezka):
    tresc = sciezka.read_text(encoding="utf-8")
    assert "\t" not in tresc, f"{sciezka.name}: tabulator w pliku SQL"
    assert " " not in tresc, f"{sciezka.name}: spacja nierozdzielająca"


def test_bloki_nadania_pokrywaja_wszystkie_byty():
    bloki = pol.bloki(INDEKSY / "10-numer-nadanie.sql")
    for byt in danacolex_nr.BYTY:
        if not byt.nadawany:
            continue
        assert byt.nazwa in bloki, f"brak bloku nadania dla bytu {byt.nazwa}"


def test_kazdy_byt_z_sekwencji_ma_blok_przejecia():
    """Rejestr bywa zapełniony przed tabelami bytów — wtedy numer się przejmuje,
    nie nadaje po raz drugi."""
    bloki = pol.bloki(INDEKSY / "10-numer-nadanie.sql")
    for byt in danacolex_nr.BYTY:
        if not byt.z_sekwencji or not byt.nadawany:
            continue
        nazwa = f"przejmij-{byt.nazwa}"
        assert nazwa in bloki, f"brak bloku {nazwa}"
        tresc = bloki[nazwa]
        assert "nr IS NULL" in tresc, f"{nazwa}: nadpisałby numer już przejęty"
        assert "INSERT" not in tresc.upper(), f"{nazwa}: przejęcie nie zmienia rejestru"
        assert f"i.tabela = '{byt.tabela}'" in tresc


def test_kazde_nadanie_jest_wznawialne_i_uporzadkowane():
    """Blok ma brać tylko byty bez numeru i sortować jednoznacznie — inaczej
    przerwany bieg podwoi numery, a druga budowa nada inne."""
    bloki = pol.bloki(INDEKSY / "10-numer-nadanie.sql")
    for byt in danacolex_nr.BYTY:
        if not byt.nadawany:
            continue
        tresc = bloki[byt.nazwa]
        assert "INSERT INTO wspolne.indeks" in tresc, f"{byt.nazwa}: nie zasila rejestru"
        if byt.z_sekwencji:
            assert "nr IS NULL" in tresc, f"{byt.nazwa}: blok nie jest wznawialny"
            assert ":baza" in tresc, f"{byt.nazwa}: nie bierze bloku sekwencji"
            assert "ORDER BY" in tresc, f"{byt.nazwa}: kolejność nadawania nieustalona"
        else:
            # Orzeczenia mają numer własny z wykazu v4 — wznawialność daje NOT EXISTS.
            assert "NOT EXISTS" in tresc, f"{byt.nazwa}: blok nie jest wznawialny"


def test_kolejnosc_tekstowa_jest_niezalezna_od_jezyka():
    """Sortowanie po `eli` musi iść COLLATE \"C\" — inaczej druga budowa na klastrze
    o innych ustawieniach językowych nada inne numery (powtarzalność z 10.3)."""
    bloki = pol.bloki(INDEKSY / "10-numer-nadanie.sql")
    for nazwa in ("akt", "jednostka"):
        kolejnosci = re.findall(r"row_number\(\) OVER \(\s*ORDER BY(.*?)\)",
                                bloki[nazwa], re.DOTALL)
        assert kolejnosci, f"{nazwa}: brak ustalonej kolejności nadawania"
        assert all('COLLATE "C"' in k for k in kolejnosci), \
            f"{nazwa}: sortowanie po eli bez COLLATE \"C\" — druga budowa nadałaby inne numery"


def test_adresy_trwale_wedlug_planu():
    bloki = pol.bloki(INDEKSY / "10-numer-nadanie.sql")
    assert "'/orzeczenia/'" in bloki["orzeczenie"]
    assert "'/akty/'" in bloki["akt"]
    assert "wspolne.adres_segment" in bloki["jednostka"]
    assert "'/tezy/'" in bloki["teza"]
    # Plan 10.2 pisze dla autotez „/tezy/<nr>", ale rejestr zapełniony 15.09 ma
    # „/autotezy/<nr>". Dwóch konwencji w jednej bazie być nie może — kod idzie
    # za tym, co w bazie już stoi.
    assert "'/autotezy/'" in bloki["autoteza"]
    assert "'/linie/'" in bloki["linia"]
    assert "'/komentarze/'" in bloki["komentarz"]


def test_sprawdzenia_rozdzialu_10_sa_komplet():
    bloki = pol.bloki(INDEKSY / "10-sprawdzenie.sql")
    assert {"sieroty", "rozklad", "zakres-orzeczen", "zakres-pozostalych",
            "etykieta-wzorcowa", "etykieta-postac", "adres-jednoznaczny",
            "wskazanie-spojne", "probka-losowa", "zrzut"} <= set(bloki)


def test_sieroty_obejmuja_wszystkie_rodzaje():
    """10.3 wymaga tego sprawdzenia dla każdego rodzaju bytu w rejestrze."""
    tresc = pol.bloki(INDEKSY / "10-sprawdzenie.sql")["sieroty"]
    for byt in danacolex_nr.BYTY:
        assert f"'{byt.nazwa}'" in tresc, f"sprawdzenie sierot pomija {byt.nazwa}"


def test_indeksy_zakladane_sa_odporne_na_powtorzenie():
    for nazwa in ("11-btree.sql", "11-gin.sql", "11-trigram.sql"):
        for linia in (INDEKSY / nazwa).read_text(encoding="utf-8").splitlines():
            if linia.strip().upper().startswith("CREATE") and "INDEX" in linia.upper():
                assert "IF NOT EXISTS" in linia.upper(), f"{nazwa}: {linia.strip()}"


def test_wykaz_obecnosci_pokrywa_zakladane_indeksy():
    """Każdy indeks zakładany przez etap ma być wymieniony w bloku `obecnosc`,
    inaczej sprawdzenie etapu przepuści brak."""
    obecnosc = pol.bloki(INDEKSY / "11-sprawdzenie.sql")["obecnosc"]
    zakladane = set()
    for nazwa in ("11-btree.sql", "11-gin.sql", "11-trigram.sql"):
        zakladane |= set(re.findall(r"CREATE (?:UNIQUE )?INDEX IF NOT EXISTS\s+(\w+)",
                                    (INDEKSY / nazwa).read_text(encoding="utf-8")))
    brakujace = [i for i in zakladane if f".{i}'" not in obecnosc]
    assert not brakujace, f"indeksy poza wykazem sprawdzenia: {sorted(brakujace)}"


def test_gin_dla_kazdego_celu_pelnotekstowego():
    """Każdy cel pełnotekstowy ma GIN — nad kolumną `tsv` albo nad wyrażeniem.

    Sprawdzian pisany był pod jeden kształt (`USING gin (tsv)`), a plan rozdz. 11
    świadomie odszedł od kolumny `tsv` wszędzie poza brzmieniami: kolumna
    GENERATED STORED przepisuje tabelę pod wyłącznym zamkiem, co na orzeczeniach
    (45,3 mld znaków) zamknęłoby usługę na godziny. Liczy się więc obecność GIN-u
    dla celu, nie jego postać — powód stoi w nagłówku `11-gin.sql`.
    """
    gin = re.sub(r"\s+", " ", (INDEKSY / "11-gin.sql").read_text(encoding="utf-8"))
    kolumny = re.sub(r"\s+", " ", (INDEKSY / "11-gin-kolumny.sql").read_text(encoding="utf-8"))
    for cel in buduj_indeksy.CELE_TSV:
        nad_kolumna = f"ON {cel.pelna} USING gin (tsv)" in gin + kolumny
        nad_wyrazeniem = f"ON {cel.pelna} USING gin (to_tsvector(" in gin
        assert nad_kolumna or nad_wyrazeniem, f"brak GIN dla {cel.pelna}"


def test_kolejnosc_krokow_rozdzialu_11():
    """Plan 11: najpierw btree, potem GIN; wyzwalacz po wypełnieniu, nie przed."""
    kroki = list(buduj_indeksy.KROKI)
    assert kroki.index("btree") < kroki.index("gin")
    assert kroki.index("kolumny") < kroki.index("wypelnienie") < kroki.index("wyzwalacze")
    assert kroki.index("wyzwalacze") < kroki.index("gin")
    assert kroki.index("gin") < kroki.index("analiza")


def test_orzeczenia_dziela_sie_na_szesnascie_zakresow():
    """Projekt architektury 5.3: pierwsze wypełnienie szesnastoma połączeniami."""
    cel = next(c for c in buduj_indeksy.CELE_TSV if c.pelna == "orzecznictwo.orzeczenie")
    assert cel.zakresow == 16
    assert cel.klucz == "nr"


def test_tor_doslowny_ma_funkcje_i_wykaz():
    bloki = pol.bloki(INDEKSY / "11-tor-doslowny.sql")
    assert {"funkcja", "wykaz-kluczy", "wzorce"} <= set(bloki)
    assert "wspolne.numer_doslowny" in bloki["funkcja"], \
        "tor dosłowny w bazie nie używa tej samej normalizacji numeru"
    assert "wspolne.numer_doslowny" in bloki["wykaz-kluczy"]


def test_indeks_funkcyjny_stoi_na_tej_samej_normalizacji():
    btree = (INDEKSY / "11-btree.sql").read_text(encoding="utf-8")
    assert "wspolne.numer_doslowny(numer_kanon)" in btree, \
        "brak indeksu funkcyjnego — zapytanie toru dosłownego poszłoby przeglądem tabeli"


def test_funkcje_sa_immutable():
    """Indeks funkcyjny nie stanie na funkcji, która nie jest IMMUTABLE."""
    tresc = (INDEKSY / "00-funkcje.sql").read_text(encoding="utf-8")
    naglowki = list(re.finditer(r"CREATE OR REPLACE FUNCTION\s+(\S+?)\(", tresc))
    assert naglowki, "00-funkcje.sql nie zakłada żadnej funkcji"
    for i, naglowek in enumerate(naglowki):
        koniec = naglowki[i + 1].start() if i + 1 < len(naglowki) else len(tresc)
        cialo = tresc[naglowek.start():koniec]
        assert "IMMUTABLE" in cialo, f"{naglowek.group(1)} nie jest IMMUTABLE"
        assert "PARALLEL SAFE" in cialo, f"{naglowek.group(1)} nie jest PARALLEL SAFE"
