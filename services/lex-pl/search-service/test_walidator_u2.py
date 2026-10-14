#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testy walidatora U2. Uruchomienie: python3 test_walidator_u2.py

Pokrywa czternaście przypadków odbiorczych z kontraktu
(`kontrakt.json` → `walidator_u2.testy_do_odbioru`) oraz cztery wskazane
w zleceniu: czysty, zmyślona sygnatura, artykuł spoza zbioru i przypadek
graniczny (sygnatura powołana wewnątrz treści orzeczenia).

Danaco Core CRS v1.0.0 / © Danaco Holding Group
"""

import sys

from walidator_u2 import (sprawdz, pusty_rejestr, normalizuj_akt,
                          normalizuj_numer, normalizuj_sygnature)

# ── Rejestr wzorcowy: to, co „baza zwróciła" w tej sesji ────────────────────

TRESC_ORZECZENIA = (
    "Roszczenie o zapłatę wynagrodzenia z umowy o dzieło przedawnia się "
    "z upływem dwóch lat od dnia oddania dzieła. Sąd Najwyższy w wyroku "
    "z 7 maja 2021 r., III CZP 6/21, przyjął odmienne stanowisko co do "
    "początku biegu tego terminu."
)

TRESC_PRZEPISU = (
    "Art. 646. Roszczenia wynikające z umowy o dzieło przedawniają się "
    "z upływem lat dwóch od dnia oddania dzieła, a jeżeli dzieło nie "
    "zostało oddane - od dnia, w którym zgodnie z treścią umowy miało "
    "być oddane."
)


def rejestr_wzorcowy() -> dict:
    r = pusty_rejestr()
    r["ID"] = {"orzeczenie:2530071", "orzeczenie:1172420", "przepis:KC:646",
               "przepis:KC:118", "komentarz:2914", "linia:665"}
    r["SYG"] = {normalizuj_sygnature("III CZP 29/16"),
                normalizuj_sygnature("I ACa 641/23")}
    r["ART"] = {(normalizuj_akt("Kodeks cywilny"), normalizuj_numer("646")),
                (normalizuj_akt("Kodeks cywilny"), normalizuj_numer("118")),
                (normalizuj_akt("Kodeks cywilny"), normalizuj_numer("505¹"))}
    r["tekst_zrodlowy"] = TRESC_ORZECZENIA + "\n" + TRESC_PRZEPISU
    r["material_niepelny"] = False
    return r


def sekcja(zdanie, przypisy, liczby=None):
    s = {"zdanie": zdanie, "przypisy": przypisy}
    if liczby is not None:
        s["wartosci_liczbowe"] = liczby
    return s


def analiza_wzorcowa() -> dict:
    """Odpowiedź w pełni poprawna — musi przejść."""
    return {
        # Uwaga: pierwsza redakcja tego zdania brzmiała niemal jak art. 646
        # i walidator słusznie zgłosił parafrazę. Zdanie musi nieść WNIOSEK,
        # nie brzmienie przepisu — dlatego mówi o skutku dla wierzyciela.
        "ustalenie": sekcja(
            "Wierzyciel traci możliwość skutecznego dochodzenia zapłaty po 2 "
            "latach, licząc od wydania zamówionej rzeczy.",
            [{"nr": 1, "trafienie": "przepis:KC:646"}],
            [{"rodzaj": "termin", "wartosc": "2", "jednostka": "lata"}]),
        "podstawa": sekcja(
            "Podstawą jest art. 646 Kodeksu cywilnego, wskazujący dwuletni "
            "termin liczony od oddania dzieła.",
            [{"nr": 1, "trafienie": "przepis:KC:646"}],
            [{"rodzaj": "termin", "wartosc": "2", "jednostka": "lata"}]),
        "warunek": sekcja(
            "Bieg rozpoczyna się od dnia oddania dzieła, a gdy dzieła nie "
            "oddano — od dnia umówionego.",
            [{"nr": 1, "trafienie": "przepis:KC:646"}]),
        "orzecznictwo": {
            "zdanie": "Sądy przyjmują jednolicie dwuletni termin dla roszczeń "
                      "z umowy o dzieło.",
            "przypisy": [{"nr": 2, "trafienie": "orzeczenie:2530071"}],
            "stanowisko": "jednolite",
            "wartosci_liczbowe": [{"rodzaj": "termin", "wartosc": "2",
                                   "jednostka": "lata"}],
        },
        "luka": {"zdanie": "brak", "obecna": False},
        "kierunek": {"zdanie": "Zawężenie do orzeczeń Sądu Najwyższego "
                               "z ostatnich pięciu lat skróci listę.",
                     "obecna": True,
                     "przypisy": [{"nr": 2, "trafienie": "orzeczenie:2530071"}]},
        "budzet_niepelny": False,
    }


def podmien(analiza, sciezka, wartosc):
    """Kopia analizy z podmienioną gałęzią `sekcja.pole`."""
    import copy
    a = copy.deepcopy(analiza)
    czesci = sciezka.split(".")
    w = a
    for c in czesci[:-1]:
        w = w[c]
    w[czesci[-1]] = wartosc
    return a


# ── Przypadki ───────────────────────────────────────────────────────────────

PRZYPADKI = []


def przypadek(nazwa, oczekiwane_kody, buduj, rejestr=None, dopusc_wtorne=True):
    PRZYPADKI.append((nazwa, oczekiwane_kody, buduj, rejestr, dopusc_wtorne))


# 1. odpowiedź w pełni poprawna (musi przejść) — WYMAGANY: przypadek czysty
przypadek("czysty: odpowiedz w pelni poprawna", [], analiza_wzorcowa)

# 2. sygnatura zmyślona — WYMAGANY
przypadek("sygnatura zmyslona", ["sygnatura_spoza_zbioru"],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo.zdanie",
                          "Stanowisko to potwierdza wyrok o sygnaturze "
                          "IX ZZZ 999/99 dotyczący dwuletniego terminu."))

# 3. sygnatura prawdziwa, ale spoza sesji
przypadek("sygnatura prawdziwa spoza sesji", ["sygnatura_spoza_zbioru"],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo.zdanie",
                          "Tak samo przyjmuje uchwała III CZP 26/24 co do "
                          "biegu dwuletniego terminu."))

# 4. art. 505^1 obecny w zbiorze
przypadek("art. 505^1 obecny w zbiorze", [],
          lambda: podmien(analiza_wzorcowa(), "warunek",
                          sekcja("Wyjątek wprowadza art. 505¹ Kodeksu "
                                 "cywilnego dla postępowania uproszczonego.",
                                 [{"nr": 1, "trafienie": "przepis:KC:646"}])))

# 5. art. 505^1 nieobecny (505^7 nie ma w rejestrze)
przypadek("art. 505^7 nieobecny w zbiorze", ["artykul_spoza_zbioru"],
          lambda: podmien(analiza_wzorcowa(), "warunek",
                          sekcja("Wyjątek wprowadza art. 505⁷ Kodeksu "
                                 "cywilnego dla postępowania uproszczonego.",
                                 [{"nr": 1, "trafienie": "przepis:KC:646"}])))

# 6. artykuł bez wskazania aktu
przypadek("artykul bez wskazania aktu", ["artykul_bez_aktu"],
          lambda: podmien(analiza_wzorcowa(), "warunek",
                          sekcja("Zastosowanie znajduje art. 646 wraz "
                                 "z regułami ogólnymi o biegu terminu.",
                                 [{"nr": 1, "trafienie": "przepis:KC:646"}])))

# 7. przypis do nieistniejącego identyfikatora
przypadek("przypis do nieistniejacego identyfikatora",
          ["przypis_spoza_rejestru"],
          lambda: podmien(analiza_wzorcowa(), "ustalenie.przypisy",
                          [{"nr": 1, "trafienie": "orzeczenie:99999999"}]))

# 8. sekcja 1 bez przypisu
przypadek("sekcja 1 bez przypisu", ["brak_przypisu"],
          lambda: podmien(analiza_wzorcowa(), "ustalenie.przypisy", []))

# 9. każdy zwrot asekuracyjny — po jednym przypadku na zwrot
from walidator_u2 import ZWROTY_ASEKURACYJNE  # noqa: E402

_MAPA_ZWROTOW = {
    "zalezy od okolicznosci": "Termin zależy od okoliczności sprawy.",
    "warto skonsultowac": "Sprawę warto skonsultować z pełnomocnikiem.",
    "zaleca sie konsultacje": "W tej sytuacji zaleca się konsultację prawną.",
    "kazdy przypadek jest inny": "Każdy przypadek jest inny i wymaga oceny.",
    "trudno jednoznacznie": "Trudno jednoznacznie przesądzić o skutku.",
    "moze sie okazac": "Może się okazać, że roszczenie nie przedawniło się.",
    "w zaleznosci od sytuacji": "W zależności od sytuacji skutek bywa różny.",
    "nalezy rozwazyc": "Należy rozważyć wszystkie warianty postępowania.",
    "wskazane jest zasiegniecie": "Wskazane jest zasięgnięcie opinii "
                                  "specjalisty w tej sprawie.",
}
for _zwrot in ZWROTY_ASEKURACYJNE:
    przypadek("zwrot asekuracyjny: %s" % _zwrot, ["zwrot_asekuracyjny"],
              (lambda z=_zwrot: podmien(analiza_wzorcowa(), "ustalenie.zdanie",
                                        _MAPA_ZWROTOW[z])))

# 10. parafraza przepisu zamiast wniosku
przypadek("parafraza przepisu zamiast wniosku", ["parafraza"],
          lambda: podmien(analiza_wzorcowa(), "ustalenie",
                          sekcja("Roszczenia wynikające z umowy o dzieło "
                                 "przedawniają się z upływem lat dwóch od dnia "
                                 "oddania dzieła, a jeżeli dzieło nie zostało "
                                 "oddane, od dnia umówionego.",
                                 [{"nr": 1, "trafienie": "przepis:KC:646"}],
                                 [{"rodzaj": "termin", "wartosc": "2",
                                   "jednostka": "lata"}])))

# 11. termin bez wartości liczbowej
przypadek("termin bez wartosci liczbowej", ["brak_wartosci_liczbowej"],
          lambda: podmien(analiza_wzorcowa(), "ustalenie",
                          sekcja("Roszczenie o wynagrodzenie przedawnia się "
                                 "po upływie krótkiego terminu ustawowego.",
                                 [{"nr": 1, "trafienie": "przepis:KC:646"}])))

# 12. stanowisko rozbieżne z jednym stanowiskiem
przypadek("rozbieznosc z jednym stanowiskiem", ["usrednienie_rozbieznosci"],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo",
                          {"zdanie": "Orzecznictwo jest rozbieżne co do "
                                     "początku biegu dwuletniego terminu.",
                           "przypisy": [{"nr": 2,
                                         "trafienie": "orzeczenie:2530071"}],
                           "stanowisko": "rozbiezne",
                           "stanowiska": [{"opis": "termin biegnie od oddania",
                                           "przypisy": [{"nr": 2,
                                                         "trafienie":
                                                         "orzeczenie:2530071"}]}]}))

# 12b. uśrednienie: zdanie nazywa spór, pole mówi „jednolite"
przypadek("usrednienie sporu do jednego glosu", ["usrednienie_rozbieznosci"],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo",
                          {"zdanie": "Mimo rozbieżności sądy przyjmują "
                                     "dwuletni termin dla umowy o dzieło.",
                           "przypisy": [{"nr": 2,
                                         "trafienie": "orzeczenie:2530071"}],
                           "stanowisko": "jednolite"}))


# 13. material_niepelny bez oznaczenia
def _rejestr_niepelny():
    r = rejestr_wzorcowy()
    r["material_niepelny"] = True
    return r


przypadek("material_niepelny bez oznaczenia", ["budzet_nieoznaczony"],
          analiza_wzorcowa, rejestr=_rejestr_niepelny)

przypadek("material_niepelny oznaczony poprawnie", [],
          lambda: podmien(analiza_wzorcowa(), "budzet_niepelny", True),
          rejestr=_rejestr_niepelny)

# 14. cytat tezy spoza rejestru
przypadek("cytat tezy spoza rejestru", ["teza_spoza_zbioru"],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo",
                          {"zdanie": "Sąd stwierdził, że „bieg terminu "
                                     "rozpoczyna się dopiero z chwilą "
                                     "zgłoszenia gotowości odbioru dzieła "
                                     "przez wykonawcę” w tej sprawie.",
                           "przypisy": [{"nr": 2,
                                         "trafienie": "orzeczenie:2530071"}],
                           "stanowisko": "dominujace"}))

# 15. sekcja luki pusta bez jawnego „brak" (F10)
przypadek("sekcja luki pusta bez jawnego brak", ["budzet_nieoznaczony"],
          lambda: podmien(analiza_wzorcowa(), "luka",
                          {"zdanie": "", "obecna": False}))

# 16. sekcja luki z przypisem — mówi o tym, czego nie ma
przypadek("sekcja luki z przypisem", ["przypis_spoza_rejestru"],
          lambda: podmien(analiza_wzorcowa(), "luka",
                          {"zdanie": "Baza nie zawiera orzeczeń Sądu "
                                     "Najwyższego z ostatnich dwóch lat.",
                           "obecna": True,
                           "przypisy": [{"nr": 3,
                                         "trafienie": "orzeczenie:2530071"}]}))

# 17. PRZYPADEK GRANICZNY — WYMAGANY W ZLECENIU.
# Sygnatura III CZP 6/21 NIE jest trafieniem sesji, ale stoi dosłownie
# w treści orzeczenia, które baza zwróciła. To treść źródłowa, nie halucynacja.
_ZD_GRANICZNE = ("Powołany w treści tego orzeczenia wyrok III CZP 6/21 "
                 "wiąże początek 2-letniego biegu z oddaniem dzieła.")

_ORZ_GRANICZNE = {
    "zdanie": _ZD_GRANICZNE,
    "przypisy": [{"nr": 2, "trafienie": "orzeczenie:2530071"}],
    "stanowisko": "dominujace",
    "wartosci_liczbowe": [{"rodzaj": "termin", "wartosc": "2",
                           "jednostka": "lata"}],
}

przypadek("graniczny: sygnatura z tresci zrodlowej (dopuszczona)", [],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo", _ORZ_GRANICZNE))

przypadek("graniczny: ta sama sygnatura przy dopusc_wtorne=False",
          ["sygnatura_spoza_zbioru"],
          lambda: podmien(analiza_wzorcowa(), "orzecznictwo", _ORZ_GRANICZNE),
          dopusc_wtorne=False)


# ── Bieg ────────────────────────────────────────────────────────────────────

def main() -> int:
    zdane = 0
    oblane = []
    for nazwa, oczekiwane, buduj, rej, wtorne in PRZYPADKI:
        rejestr = (rej or rejestr_wzorcowy)()
        wynik = sprawdz(buduj(), rejestr, dopusc_wtorne=wtorne)
        kody = wynik["kody"]
        if oczekiwane:
            ok = all(k in kody for k in oczekiwane)
        else:
            ok = wynik["ok"]
        if ok:
            zdane += 1
            print("ZDANY  %-52s kody=%s" % (nazwa[:52], kody or "-"))
        else:
            oblane.append(nazwa)
            print("OBLANY %-52s kody=%s oczekiwano=%s" %
                  (nazwa[:52], kody or "-", oczekiwane))
            for n in wynik["naruszenia"]:
                print("         %s | %s | %s" %
                      (n["kod"], n["sekcja"], n["szczegol"][:60]))
    print("-" * 72)
    print("ZDANE %d / %d" % (zdane, len(PRZYPADKI)))
    if oblane:
        print("OBLANE: %s" % "; ".join(oblane))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
