"""Dopięcie metryki gałęzi wyższej o pomiary, które powstały poza etapem składania.

Etap 2 mierzy sam wykaz. Trzy pytania Operatora dotyczą jednak rzeczy spoza wykazu:
części wspólnej ze świeżymi kanałami TSUE i SN oraz braków wyliczonych z ciągłości
numeracji. Te pomiary mieszkają w osobnych plikach wyniku i tu wchodzą do jednej
metryki, żeby Operator nie musiał składać liczb z pięciu miejsc. Dodajemy też miarę
powtórzeń liczoną trójką (sygnatura, data, rodzaj), bo sama suma kontrolna treści
przepuszcza ten sam wyrok wzięty z dwóch kanałów o różnym łamaniu wierszy.
"""

import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import normalizuj_sygnature  # noqa: E402

KATALOG_ETAP1 = "/danaco/projekty/danaco-lex/weryfikacja/wynik/etap1-wyzsze"
KATALOG_WYNIKU = "/danaco/projekty/danaco-lex/weryfikacja/wynik"
METRYKA = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/METRYKA-orz-wyzsze.json"

ORGANY = ("SN", "NSA", "WSA", "TK", "TSUE", "KIO", "inny", "interpretacja")


def powtorzenia():
    """Powtórzenia w dwóch miarach naraz.

    Miara szeroka bierze samą sygnaturę i jest górną granicą: jedna sprawa bywa opisana
    kilkoma dokumentami (postanowienie o wstrzymaniu, potem wyrok), a to nie jest
    powtórzenie. Miara wąska bierze trójkę sygnatura-data-rodzaj i jest dolną granicą:
    ten sam dokument wzięty dwa razy ma te trzy pola identyczne. Prawda leży między
    nimi, więc podajemy obie, zamiast wybierać wygodniejszą.
    """
    wynik = {}
    for organ in ORGANY:
        wg_sygnatury = Counter()
        wg_trojki = Counter()
        zrodla_trojki = defaultdict(set)
        rekordow = 0
        for nazwa in sorted(os.listdir(KATALOG_ETAP1)):
            if not nazwa.startswith(organ + "__"):
                continue
            with open(os.path.join(KATALOG_ETAP1, nazwa), "rb") as f:
                for surowy in f.read().split(b"\n"):
                    if not surowy.strip():
                        continue
                    try:
                        rek = json.loads(surowy)
                    except Exception:
                        continue
                    rekordow += 1
                    klucz = normalizuj_sygnature(
                        rek.get("sygnatura_norm") or rek.get("sygnatura"))
                    if not klucz:
                        continue
                    wg_sygnatury[klucz] += 1
                    trojka = (klucz, (rek.get("data_wyroku") or "")[:10],
                              (rek.get("rodzaj") or "").strip().lower())
                    wg_trojki[trojka] += 1
                    zrodla_trojki[trojka].add(rek.get("zrodlo"))
        wynik[organ] = {
            "rekordow": rekordow,
            "roznych_sygnatur": len(wg_sygnatury),
            "ponad_pierwszy_na_sygnature": sum(v - 1 for v in wg_sygnatury.values() if v > 1),
            "ponad_pierwszy_na_trojke": sum(v - 1 for v in wg_trojki.values() if v > 1),
            "ponad_pierwszy_na_trojke_miedzy_zrodlami": sum(
                v - 1 for t, v in wg_trojki.items()
                if v > 1 and len(zrodla_trojki[t]) > 1),
        }
        print(organ, wynik[organ], flush=True)
    return wynik


def wczytaj(nazwa):
    sciezka = os.path.join(KATALOG_WYNIKU, nazwa)
    if not os.path.exists(sciezka):
        return {"brak_pomiaru": f"nie znaleziono {nazwa}"}
    with open(sciezka, encoding="utf-8") as f:
        return json.load(f)


def main():
    with open(METRYKA, encoding="utf-8") as f:
        metryka = json.load(f)

    metryka["powtorzenia"] = powtorzenia()
    metryka["czesc_wspolna_tsue"] = wczytaj("tsue-czesc-wspolna.json")
    metryka["czesc_wspolna_sn"] = wczytaj("sn-czesc-wspolna.json")
    metryka["ciaglosc_numeracji"] = {}
    for nazwa in ("ciaglosc-tk-tsue.json", "ciaglosc-sn.json"):
        metryka["ciaglosc_numeracji"].update(wczytaj(nazwa))
    metryka["uwagi_do_odczytu"] = [
        "Pole `rozstrzygniecie` ma wartość dla każdej pozycji; brak przypisania niesie "
        "pole `powod_braku`, nigdy pustka.",
        "Miara `ponad_pierwszy_na_sygnature` jest górną granicą powtórzeń — jedna sprawa "
        "bywa opisana kilkoma dokumentami. Miara `ponad_pierwszy_na_trojke` jest dolną.",
        "Dziury w ciągach numeracji są górnym oszacowaniem braków: numer wypada z ciągu "
        "także wtedy, gdy sprawa zakończyła się bez orzeczenia podlegającego publikacji.",
        "Liczby części wspólnej z kanałami TSUE i SN odnoszą się do stanu katalogów "
        "z chwili zapisanej w polu `znacznik_odczytu`; oba pobierania trwają.",
        "Rozbiór kategorii „inny" wskazuje właściwy organ, ale pozycji sądów powszechnych "
        "nie przenosi — należą do gałęzi sądów powszechnych i decyzję podejmuje Operator.",
    ]
    with open(METRYKA, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print("metryka dopieta", METRYKA)


if __name__ == "__main__":
    main()
