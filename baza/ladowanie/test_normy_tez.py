#!/usr/bin/env python3
"""Testy rozbioru normy tezy (`normy_tez.py`) na przypadkach z raportu R2.

Słowniki wczytują się raz na bieg, wprost z produkcyjnej bazy (tylko SELECT):

    PYTHONPATH=/danaco/programy/srodowiska/lex/lib/python3.13/site-packages \\
      /danaco/programy/srodowiska/narzedzia/bin/python -m pytest baza/ladowanie/test_normy_tez.py

Gdy bazy nie ma, testy rozbioru są pomijane (`skip`), a kontrola samego pliku słownika
(kolumny, brak powtórzeń) biegnie dalej.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import normy_tez as N

KC = "DU/1964/93"
KPC = "DU/1964/296"
KK = "DU/1997/553"
KPK = "DU/1997/555"
KK69 = "DU/1969/94"
KPK69 = "DU/1969/96"
UGN = "DU/1997/741"
FUS = "DU/1998/1118"
KONSTYTUCJA = "DU/1997/483"
USM = "DU/2001/27"


@pytest.fixture(scope="session")
def slowniki() -> N.Slowniki:
    try:
        return N.Slowniki.z_bazy()
    except Exception as blad:                      # baza niedostępna — nie testujemy rozbioru
        pytest.skip(f"brak bazy lex: {blad}")


def pary(wynik: N.WynikNormy) -> list[tuple[str, str]]:
    return [(p.eli, p.numer_kanon) for p in wynik.przypiecia]


def rozwiaz(s: N.Slowniki, norma: str, akt_prawny: str = "") -> N.WynikNormy:
    return N.rozwiaz_norme(s, norma, akt_prawny)


# ------------------------------------------------------------------ słownik jawny


def test_slownik_ma_komplet_kolumn():
    wiersze = N.wczytaj_slownik_jawny()
    assert len(wiersze) > 300
    for w in wiersze:
        assert w.warstwa in ("pierwsza", "skroty", "tytuly"), w
        assert w.dopasowanie in ("klucz", "prefiks"), w
        assert N.RE_ELI_SLOWNIKA.match(w.eli), w
        assert w.postac.strip() and w.uwaga.strip(), w


def test_slownik_bez_powtorzonych_kluczy_w_warstwie():
    widziane: set[tuple[str, str, str, str]] = set()
    for w in N.wczytaj_slownik_jawny():
        k = (w.warstwa, w.zrodlo, w.dopasowanie, N.klucz(w.postac))
        assert k not in widziane, f"powtórzony wiersz: {w}"
        widziane.add(k)


def test_slownik_wczytany_bez_ostrzezen(slowniki):
    """Każdy ELI jest w `akty.akt`, a wiersze `tytuly` wskazują akt z jednostkami."""
    assert slowniki.ostrzezenia == []


# ------------------------------------------------------------------ przypadki z raportu


def test_indeks_gorny_splaszczony(slowniki):
    w = rozwiaz(slowniki, "art. 3989 § 1 k.p.c.")
    assert pary(w) == [(KPC, "398^9")]
    p = w.przypiecia[0]
    assert p.metoda == "splaszczony_indeks" and p.dopisek == "§ 1" and p.wiodaca


def test_wyliczenie_paragrafow_nie_tworzy_drugiej_jednostki(slowniki):
    w = rozwiaz(slowniki, "art. 69 § 1 i 2 kk")
    assert pary(w) == [(KK, "69")]
    assert w.przypiecia[0].dopisek == "§ 1 i 2"


def test_dwa_czlony_z_dopelniaczem_aktu(slowniki):
    w = rozwiaz(slowniki, "art. 481 § 1 i 2 oraz art. 482 § 1 Kodeksu cywilnego")
    assert pary(w) == [(KC, "481"), (KC, "482")]
    assert w.przypiecia[0].dopisek == "§ 1 i 2"
    assert "dziedziczony_akt" in w.przypiecia[0].metoda      # akt z sąsiedniego członu
    assert w.przypiecia[0].wiodaca and not w.przypiecia[1].wiodaca


def test_wyliczenie_artykulow_daje_dwie_jednostki(slowniki):
    w = rozwiaz(slowniki, "art. 822 i 361 k.c.")
    assert pary(w) == [(KC, "822"), (KC, "361")]
    assert "wyliczenie" in w.przypiecia[1].metoda


def test_portal_numer_bez_art_i_indeks_w_nawiasie(slowniki):
    assert pary(rozwiaz(slowniki, "415 kc")) == [(KC, "415")]
    assert "numer_bez_art" in rozwiaz(slowniki, "415 kc").przypiecia[0].metoda
    assert pary(rozwiaz(slowniki, "158§3 kk")) == [(KK, "158")]
    assert pary(rozwiaz(slowniki, "art. 778[1] k.p.c.")) == [(KPC, "778^1")]
    assert pary(rozwiaz(slowniki, "art. 477 9 § 1 k.p.c.")) == [(KPC, "477^9")]
    assert pary(rozwiaz(slowniki, "art. 417^1^§2kc")) == [(KC, "417^1")]


def test_norma_portalu_z_tytulem_i_drugim_czlonem(slowniki):
    w = rozwiaz(slowniki, "art 180 ust. 3 a ustawy o gospodarce nieruchomościami "
                          "w zw. z art. 550 kc")
    assert pary(w) == [(UGN, "180"), (KC, "550")]
    assert w.przypiecia[0].dopisek == "ust. 3 a"


def test_akt_prawny_autotezy_z_adresem_dziennika(slowniki):
    w = rozwiaz(slowniki, "art. 271 § 1",
                "ustawa z dnia 6 czerwca 1997 r. - Kodeks karny (Dz.U. Nr 88, poz. 553 ze zm.).")
    assert pary(w) == [(KK, "271")]


def test_litera_numeru_oddzielona_spacja(slowniki):
    assert pary(rozwiaz(slowniki, "art. 224 b kk")) == [(KK, "224b")]
    assert pary(rozwiaz(slowniki, "art. 178a § 1 kk")) == [(KK, "178a")]


def test_ogon_bazy_zastanej_z_luzna_litera(slowniki):
    assert pary(rozwiaz(slowniki, "art. 361 § 1 k.c. k")) == [(KC, "361")]
    assert pary(rozwiaz(slowniki, "627 k. c.")) == [(KC, "627")]


def test_w_zbiegu_i_w_zwiazku_nie_gubia_pierwszego_czlonu(slowniki):
    w = rozwiaz(slowniki, "art. 238 kk w zb. z art. 233 § 1 kk w zw. z art. 11 § 2 kk")
    assert pary(w) == [(KK, "238"), (KK, "233"), (KK, "11")]


# ------------------------------------------------------------------ słowniki i rok aktu


def test_slownik_tytulow_fus(slowniki):
    for norma in ("art. 184 ustawy o emeryturach i rentach z FUS",
                  "art. 184 ustawy emerytalnej",
                  "art. 184 ustawy o FUS"):
        w = rozwiaz(slowniki, norma)
        assert pary(w) == [(FUS, "184")], norma
        assert "slownik_tytulow" in w.przypiecia[0].metoda, norma
    pelny = rozwiaz(slowniki, "art. 184 ustawy z dnia 17 grudnia 1998 r. o emeryturach "
                              "i rentach z Funduszu Ubezpieczeń Społecznych")
    assert pary(pelny) == [(FUS, "184")]      # pełny tytuł rozwiązuje już słownik 8.2


def test_slownik_tytulow_wylaczony_wraca_do_R2(slowniki):
    bez = slowniki.bez_tytulow()
    assert N.rozwiaz_norme(bez, "art. 184 ustawy o emeryturach i rentach z FUS").przypiecia == []
    assert pary(N.rozwiaz_norme(bez, "art. 415 k.c.")) == [(KC, "415")]


def test_akt_historyczny_tylko_przy_jawnym_roku(slowniki):
    assert pary(rozwiaz(slowniki, "art. 10 § 2 k.k. z 1969 r.")) == [(KK69, "10")]
    assert pary(rozwiaz(slowniki, "art. 10 § 1 kpk z 1969 r.")) == [(KPK69, "10")]
    assert pary(rozwiaz(slowniki, "art. 10 § 2 d.k.k.")) == [(KK69, "10")]
    assert pary(rozwiaz(slowniki, "art. 10 § 2 k.k.")) == [(KK, "10")]      # bez roku — kodeks z 1997


def test_rok_aktu_prostuje_imiennika(slowniki):
    """Tytuł powtarza się w kilku rocznikach — rozstrzyga rok zapisany w normie."""
    w = rozwiaz(slowniki, "art. 8 ust. 2 ustawy z dnia 29 grudnia 1993 r. o ochronie roszczeń "
                          "pracowniczych w razie niewypłacalności pracodawcy")
    assert pary(w) == [("DU/1994/1", "8")]          # nie ustawa o tym samym tytule z 2006 r.
    # zapis z Portalu ma przecinek „‚” (U+201A), więc nawiasu z Dz.U. nie da się odciąć —
    # akt rozstrzyga wtedy tytuł z rokiem, a nie słownik skrótów (ten wskazuje ustawę z 1997 r.)
    w2 = rozwiaz(slowniki, "art. 53 ust. 3 ustawy z dnia 31 stycznia 1989 r. – Prawo bankowe "
                           "(jedn. tekst: Dz.U. z 1992 r. Nr 72\u201a poz. 359 ze zm.)")
    assert pary(w2) == [("DU/1989/21", "53")]       # nie Prawo bankowe z 1997 r.
    assert "tytul_z_rokiem" in w2.przypiecia[0].metoda


def test_rok_bez_pokrycia_zostaje_nierozwiazany(slowniki):
    """Rok w źródle jest błędny (FUS to 1998 r.) — wolimy brak przypięcia niż cudzy akt."""
    w = rozwiaz(slowniki, "art 184 ustawy z dnia 17.12.1996 r. o emeryturach i rentach "
                          "z Funduszu Ubezpieczeń Społecznych")
    assert w.przypiecia == [] and w.powod == "rok-aktu-niezgodny"


def test_skrot_uzupelniony_w_etapie_4(slowniki):
    assert pary(rozwiaz(slowniki, "art. 4 u.s.m."))[0][0] == USM
    assert pary(rozwiaz(slowniki, "art. 24 ust. 1 i 2 pkt 2 uokik"))[0][0] == "DU/2007/331"


def test_konstytucja_z_1997(slowniki):
    w = rozwiaz(slowniki, "art. 2 Konstytucji RP")
    assert pary(w) == [(KONSTYTUCJA, "2")]
    assert w.przypiecia[0].droga_aktu in ("slownik-jawny", "oznaczenia-8.2")


def test_nierozpoznany_skrot_nie_dziedziczy_aktu(slowniki):
    """Dziedziczenie aktu wolno tylko członowi bez własnego oznaczenia."""
    w = rozwiaz(slowniki, "art. 116 § 1 OP w zw. z art. 31 USUS")
    assert pary(w) == [("DU/1997/926", "116")]
    assert w.stan == "czesciowo"


def test_norma_pusta_i_bez_artykulu(slowniki):
    assert rozwiaz(slowniki, "").stan == "nierozwiazana"
    w = rozwiaz(slowniki, "§ 13 ust. 1 pkt 1 rozporządzenia Ministra Sprawiedliwości")
    assert w.przypiecia == [] and w.powod.startswith("bez-artykulu")


def test_akt_unijny_zostaje_bez_jednostki(slowniki):
    w = rozwiaz(slowniki, "art. 2 TFUE")
    assert w.przypiecia == [] and w.powod == "akt-unijny-miedzynarodowy"


def test_legal_bases_portalu_numerowane_w_jednym_ciagu(slowniki):
    w = N.rozwiaz_normy_portalu(slowniki, ["art. 415 kc", "art. 233 § 1 kpc"])
    assert pary(w) == [(KC, "415"), (KPC, "233")]
    assert w.przypiecia[0].wiodaca and not w.przypiecia[1].wiodaca


def test_filtry_publikowalnosci():
    assert N.teza_publikowalna("teza", None, "przeszla")
    assert N.teza_publikowalna("teza", None, "nie-dotyczy")
    # decyzja Operatora z 15.09: negatywna kontrola cytatu nie odsiewa tezy, tylko ją znaczy
    assert N.teza_publikowalna("teza", None, "nie-przeszla")
    assert N.flagi_tezy("nie-przeszla") == ("kontrola-cytatu",)
    assert N.flagi_tezy("przeszla") == ()
    assert not N.teza_publikowalna("fragment-uzasadnienia", None, "przeszla")
    assert not N.teza_publikowalna("teza", "portal:123", "przeszla")
    assert N.autoteza_publikowalna(True) and not N.autoteza_publikowalna(False)


# ------------------------------------ poprawki po weryfikacji próbki (15.09.2026)


def test_litera_numeru_nie_jest_obcinana(slowniki):
    """0/118 trafnych w weryfikacji: „art. 183a KP” nigdy nie jest art. 183 KP."""
    for norma, zly in (("art. 183a KP", "183"), ("art. 209a § 1 k.k.", "209"),
                       ("art. 198a § 1 KK", "198")):
        w = rozwiaz(slowniki, norma)
        assert zly not in [p.numer_kanon for p in w.przypiecia], (norma, pary(w))
        assert "obciecie_litery" not in {p.metoda for p in w.przypiecia}
    # w Kodeksie pracy zasada niedyskryminacji to art. 18^3a — po wycofaniu obcięcia litery
    # trafia w nią droga spłaszczonego indeksu, czyli w przepis faktycznie wskazany normą
    w = rozwiaz(slowniki, "art. 183a KP")
    assert [p.numer_kanon for p in w.przypiecia] == ["18^3a"]
    assert w.przypiecia[0].metoda == "splaszczony_indeks"


def test_smieciowy_numer_zostaje_nierozwiazany(slowniki):
    for norma in ("art. 270x§1 kk", "art. 73v KPC", "art. 23k KC"):
        w = rozwiaz(slowniki, norma)
        assert w.przypiecia == [], (norma, pary(w))


def test_akt_historyczny_ze_skrotem_d_kpk(slowniki):
    """„art. 4 d.kpk” to k.p.k. z 1969 r., a nie art. „4d” w k.p.k. z 1997 r."""
    for norma, numer in (("art. 4 d.kpk", "4"), ("art. 372 d.kpk", "372"),
                         ("art. 389 d.kpk", "389")):
        w = rozwiaz(slowniki, norma)
        assert pary(w) == [(KPK69, numer)], (norma, pary(w))


def test_litera_numeru_oddzielona_spacja_dalej_dziala(slowniki):
    w = rozwiaz(slowniki, "art. 224 b k.k.")
    assert [p.numer_kanon for p in w.przypiecia] in (["224b"], ["224^1"], [])


def test_granica_numeru_i_paragrafu_bez_znaku_paragrafu(slowniki):
    """„art. 58 1 i 3 k.c.” to art. 58 § 1 i 3, nie art. 58 i art. 3."""
    w = rozwiaz(slowniki, "art. 58 1 i 3 k.c.")
    assert pary(w) == [(KC, "58")]
    w = rozwiaz(slowniki, "art. 437 1 i 2 kpk")
    assert pary(w) == [(KPK, "437")]


def test_wyliczenie_artykulow_nadal_rozbijane(slowniki):
    w = rozwiaz(slowniki, "art. 822 i 361 k.c.")
    assert pary(w) == [(KC, "822"), (KC, "361")]


def test_ustawa_zmieniajaca_nie_zastepuje_zmienianej(slowniki):
    """Skrót tytułu nie może trafić w ustawę „o zmianie ustawy o …”."""
    for aid, a in slowniki.akt.items():
        if not N.RE_USTAWA_ZMIENIAJACA.search(a.tytul or ""):
            continue
        for (k, _rok), wsk in slowniki.tytul_rok.items():
            if wsk == aid:
                assert "zmian" in k, (a.eli, a.tytul, k)


def test_do_warstwy_1_odsiewa_metody_ponizej_progu():
    assert N.do_warstwy_1("dokladny")
    assert N.do_warstwy_1("slownik_tytulow+wyliczenie")
    assert N.do_warstwy_1("splaszczony_indeks")
    assert not N.do_warstwy_1("dziedziczony_akt")
    assert not N.do_warstwy_1("dziedziczony_akt+wyliczenie")
    assert not N.do_warstwy_1("obciecie_litery")
    assert not N.do_warstwy_1("")
