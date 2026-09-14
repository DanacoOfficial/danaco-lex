"""Etap 2 gałęzi wyższej — złożenie wykazu i metryki z wyniku skanu.

Wejściem są pliki pomiaru z etapu 1, po jednym wierszu na pozycję. Etap ten nie czyta
już treści: rozstrzyga, gdzie pozycja należy, wykrywa powtórzenia po sumie kontrolnej
treści i po sygnaturze, po czym rozpisuje materiał na trzy wykazy:

* `orzeczenia-wyzsze.jsonl` — orzeczenia SN, TK, NSA, WSA, TSUE i KIO,
* `interpretacje-podatkowe.jsonl` — pozycje, które orzeczeniem sądowym nie są,
* `inny-rozbior.jsonl` — pełny rozbiór worka „inny" wraz z organem ustalonym dla każdej
  pozycji; pozycje sądów powszechnych zostają tu wskazane właścicielowi tamtej gałęzi,
  a nie dopisane po cichu do wykazu tej.

Każda pozycja dostaje pole `rozstrzygniecie` i — gdy rozstrzygnięcia nie ma — pole
`powod_braku`. Pusto nie zostaje nigdzie.
"""

import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from organy_wyzsze import (  # noqa: E402
    charakter_z_rodzaju,
    organ_z_numeru_wydzialu,
    rozstrzygnij_organ,
)
from wspolne import normalizuj_sygnature  # noqa: E402

KATALOG_WEJSCIA = sys.argv[1] if len(sys.argv) > 1 else \
    "/danaco/projekty/danaco-lex/weryfikacja/wynik/etap1-wyzsze"
KATALOG_WYJSCIA = sys.argv[2] if len(sys.argv) > 2 else \
    "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"

ORGANY_GALEZI = ("SN", "NSA", "WSA", "TK", "TSUE", "KIO")
ORGANY_POWSZECHNE = ("SR", "SO", "SA", "powszechny")

POLA_WYKAZU = (
    "danaco_id", "id", "sygnatura", "sygnatura_norm", "kod", "data_wyroku",
    "data_z_naglowka", "sposob_odczytu_daty", "sygnatura_z_naglowka_norm",
    "sposob_odczytu_sygnatury", "sygnatura_meta_w_naglowku", "sad", "sad_typ",
    "rodzaj", "zrodlo", "organ_katalogu", "organ_z_kodu", "organ_z_pola",
    "organ_z_tresci", "organ_ustalony", "podstawa_organu", "znakow_tresci",
    "suma_tresci", "ma_teze", "lex_nr", "duplikat_danaco_id",
)


def wiersze(katalog):
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".jsonl") or nazwa.startswith("_"):
            continue
        with open(os.path.join(katalog, nazwa), "rb") as f:
            for surowy in f.read().split(b"\n"):
                if not surowy.strip():
                    continue
                try:
                    yield json.loads(surowy)
                except Exception:
                    yield {"wady": ["wiersz-json-uszkodzony"], "organ_katalogu": nazwa}


def main():
    os.makedirs(KATALOG_WYJSCIA, exist_ok=True)

    # Pierwszy przebieg — zliczenie powtórzeń. Rozdzielenie na dwa przebiegi jest tu
    # tańsze niż trzymanie całego wykazu w pamięci: liczymy same klucze, a pełne
    # rekordy przepływają dopiero w przebiegu drugim.
    # Klucz sygnatury musi być znormalizowany po obu stronach. Pole `sygnatura_norm`
    # z bazy zastanej bywa tylko przepisaną sygnaturą, więc ten sam wyrok wzięty
    # z dwóch źródeł („I Gz 86/15" i „I GZ 86/15") nie zszedłby się w jeden klucz
    # i powtórzenie między źródłami zostałoby niezauważone.
    licznik_sum = Counter()
    licznik_sygnatur = Counter()
    zrodla_sygnatury = {}
    nazwy_zrodel = {}
    for rek in wiersze(KATALOG_WEJSCIA):
        if rek.get("suma_tresci"):
            licznik_sum[rek["suma_tresci"]] += 1
        klucz = normalizuj_sygnature(rek.get("sygnatura_norm") or rek.get("sygnatura"))
        if klucz:
            licznik_sygnatur[klucz] += 1
            zrodlo = rek.get("zrodlo") or "(brak)"
            bit = nazwy_zrodel.setdefault(zrodlo, 1 << len(nazwy_zrodel))
            zrodla_sygnatury[klucz] = zrodla_sygnatury.get(klucz, 0) | bit
    powtorzone_sumy = {k for k, v in licznik_sum.items() if v > 1}
    powtorzone_sygnatury = {k for k, v in licznik_sygnatur.items() if v > 1}
    del licznik_sum, licznik_sygnatur
    bity_zrodel = {bit: nazwa for nazwa, bit in nazwy_zrodel.items()}

    metryka = {
        "pozycji_wejsciowych": 0,
        "wg_rozstrzygniecia": Counter(),
        "wg_organu_ustalonego": Counter(),
        "wg_podstawy_organu": Counter(),
        "wady": Counter(),
        "powody_braku": Counter(),
        "inny_wg_organu": Counter(),
        "interpretacje_wg_powodu": Counter(),
        "interpretacje_wg_lat": Counter(),
        "interpretacje_wg_katalogu": Counter(),
        "rodzaj_wg_organu": defaultdict(Counter),
        "nieorzeczenia_wg_rodzaju": Counter(),
        "charakter_z_rodzaju": Counter(),
        "sygnatura_w_wielu_zrodlach": Counter(),
        "orzeczenia_wg_organu_i_lat": defaultdict(Counter),
        "daty": Counter(),
        "sygnatury": Counter(),
        "tresc": Counter(),
    }

    widziane_sumy = set()
    wyjscia = {
        "wyzsze": open(os.path.join(KATALOG_WYJSCIA, "orzeczenia-wyzsze.jsonl"),
                       "w", encoding="utf-8"),
        "interpretacje": open(os.path.join(KATALOG_WYJSCIA, "interpretacje-podatkowe.jsonl"),
                              "w", encoding="utf-8"),
        "inny": open(os.path.join(KATALOG_WYJSCIA, "inny-rozbior.jsonl"),
                     "w", encoding="utf-8"),
        "nie_orzeczenia": open(os.path.join(KATALOG_WYJSCIA, "nie-orzeczenia.jsonl"),
                               "w", encoding="utf-8"),
    }

    for rek in wiersze(KATALOG_WEJSCIA):
        metryka["pozycji_wejsciowych"] += 1
        wady = list(rek.get("wady") or [])

        suma = rek.get("suma_tresci")
        if suma and suma in powtorzone_sumy:
            # Pierwsze wystąpienie zostaje pozycją wiodącą, każde następne dostaje
            # znacznik powtórzenia. Kolejność wynika z porządku plików rocznikowych,
            # więc jest powtarzalna między przebiegami.
            if suma in widziane_sumy:
                wady.append("powtorzenie-tresci")
            else:
                widziane_sumy.add(suma)
                wady.append("tresc-wystepuje-wielokrotnie")
        klucz_sygnatury = normalizuj_sygnature(
            rek.get("sygnatura_norm") or rek.get("sygnatura"))
        if klucz_sygnatury in powtorzone_sygnatury:
            wady.append("sygnatura-wystepuje-wielokrotnie")
            maska = zrodla_sygnatury.get(klucz_sygnatury, 0)
            zrodla = sorted(nazwa for bit, nazwa in bity_zrodel.items() if maska & bit)
            if len(zrodla) > 1:
                # Ta sama sygnatura w dwóch kanałach pobrania to najczęściej ten sam
                # dokument wzięty dwa razy. Suma kontrolna treści tego nie wychwyci,
                # bo zrzuty różnią się nagłówkiem i łamaniem wierszy.
                wady.append("sygnatura-w-wielu-zrodlach")
                metryka["sygnatura_w_wielu_zrodlach"]["+".join(zrodla)] += 1

        # Weryfikowalność metryki własną treścią. Rozróżnienie jest istotne: inaczej
        # pozycja, której nagłówka po prostu nie ma w zrzucie, liczyłaby się tak samo
        # jak pozycja z datą sprzeczną z dokumentem.
        ma_tresc = (rek.get("znakow_tresci") or 0) > 0
        if not rek.get("data_z_naglowka"):
            metryka["daty"]["niepotwierdzalna-brak-naglowka" if ma_tresc
                            else "niepotwierdzalna-brak-tresci"] += 1
        elif "data-rozna-od-naglowka" in wady:
            metryka["daty"]["rozna"] += 1
        elif "brak-daty-w-metryce" in wady:
            metryka["daty"]["brak-w-metryce"] += 1
        else:
            metryka["daty"]["zgodna"] += 1

        if rek.get("sygnatura_z_naglowka_norm"):
            metryka["sygnatury"]["rozna" if "sygnatura-rozna-od-naglowka" in wady
                                 else "zgodna"] += 1
        elif rek.get("sygnatura_meta_w_naglowku"):
            metryka["sygnatury"]["zgodna"] += 1
        else:
            metryka["sygnatury"]["niepotwierdzalna-brak-naglowka" if ma_tresc
                                 else "niepotwierdzalna-brak-tresci"] += 1

        if not ma_tresc:
            metryka["tresc"]["brak"] += 1
        elif "tresc-kadlubkowa" in wady:
            metryka["tresc"]["kadlubkowa"] += 1
        elif "tresc-uszkodzona-kodowaniem" in wady:
            metryka["tresc"]["uszkodzona-kodowaniem"] += 1
        else:
            metryka["tresc"]["pelna"] += 1

        # Rozstrzygnięcie organu liczymy tu na nowo z trzech torów zapisanych przez
        # etap 1, zamiast przepisywać jego wynik. Reguła większości powstała po obejrzeniu
        # sporów w pełnym materiale, a trzy tory są w pomiarze zachowane — nie ma więc
        # powodu, żeby dla zmiany reguły przechodzić 7 GB treści drugi raz.
        if rek.get("jest_interpretacja"):
            organ, podstawa = rek.get("organ_ustalony"), rek.get("podstawa_organu")
            zgodne = True
        else:
            organ, podstawa, zgodne = rozstrzygnij_organ(
                rek.get("organ_z_kodu"), rek.get("organ_z_pola"), rek.get("organ_z_tresci"))
            if organ is None:
                if "organ-nieustalony" not in wady:
                    wady.append("organ-nieustalony")
            elif not zgodne and "organ-sporny" not in wady:
                wady.append("organ-sporny")
            if zgodne and "organ-sporny" in wady:
                wady.remove("organ-sporny")
        if organ is None:
            # Ostatnia przesłanka, sięgana dopiero gdy kod i treść zawiodły: numer
            # wydziału w sygnaturze. Rozstrzyga kody dzielone przez Trybunał i sądy
            # powszechne, a dla pozostałych milczy.
            organ = organ_z_numeru_wydzialu(rek.get("kod"), rek.get("sygnatura_norm")
                                            or rek.get("sygnatura"))
            if organ:
                podstawa = "numer-wydzialu-w-sygnaturze"
                # Etap 1 oznaczył tę pozycję jako bez organu, bo nie znał jeszcze reguły
                # numeru wydziału. Skoro organ jest ustalony, znacznik musi zniknąć —
                # inaczej wykaz zgłaszałby wadę, której już nie ma.
                if "organ-nieustalony" in wady:
                    wady.remove("organ-nieustalony")
        rok = (rek.get("data_wyroku") or rek.get("data_z_naglowka") or "")[:4] or "brak-daty"

        # Pole `rodzaj` z metryki nazywa niektóre pozycje wprost: wiążąca informacja
        # stawkowa, odpowiedź na interpelację poselską, wyjaśnienia resortu. Rozpoznanie
        # po treści ich nie łapie, bo cytują te same przepisy co wyrok w tej sprawie.
        charakter = charakter_z_rodzaju(rek.get("rodzaj"))
        if charakter:
            metryka["charakter_z_rodzaju"][f"{rek.get('organ_katalogu')}|{charakter}|"
                                           f"{(rek.get('rodzaj') or '')[:40]}"] += 1
        if charakter == "niemerytoryczne":
            wady.append("czynnosc-sadu-nierozstrzygajaca-sprawy")

        if rek.get("jest_interpretacja") or charakter == "skarbowy":
            rozstrzygniecie = "interpretacja-podatkowa"
            metryka["interpretacje_wg_powodu"][
                "rodzaj-z-metryki" if charakter == "skarbowy"
                else rek.get("podstawa_organu")] += 1
            metryka["interpretacje_wg_lat"][rok] += 1
            # Interpretacja leżąca poza katalogiem `interpretacja` jest pozycją, która
            # trafiła do zbioru orzeczeń przez pomyłkę i musi zostać z niego wyjęta.
            metryka["interpretacje_wg_katalogu"][rek.get("organ_katalogu")] += 1
        elif organ in ORGANY_GALEZI:
            rozstrzygniecie = "orzeczenie-organu-wyzszego"
            metryka["orzeczenia_wg_organu_i_lat"][organ][rok] += 1
        elif charakter == "nieorzeczenie" or rek.get("nieorzeczenie"):
            rozstrzygniecie = "nie-jest-orzeczeniem"
        elif organ in ORGANY_POWSZECHNE:
            rozstrzygniecie = "orzeczenie-sadu-powszechnego"
        else:
            rozstrzygniecie = "nierozstrzygniete"

        powod = None
        if rozstrzygniecie == "nierozstrzygniete":
            if not ma_tresc and not rek.get("sygnatura"):
                powod = "brak-tresci-i-sygnatury"
            elif not ma_tresc:
                powod = "brak-tresci-do-rozpoznania-organu"
            elif podstawa == "brak-przeslanek":
                powod = "kod-wieloznaczny-i-brak-nazwy-organu-w-tresci"
            else:
                powod = "organ-rozpoznany-poza-znanymi-kategoriami"
            metryka["powody_braku"][powod] += 1

        if rek.get("nieorzeczenie"):
            metryka["nieorzeczenia_wg_rodzaju"][rek["nieorzeczenie"]] += 1
        if organ in ORGANY_GALEZI:
            metryka["rodzaj_wg_organu"][organ][(rek.get("rodzaj") or "(puste)")[:40]] += 1
        metryka["wg_rozstrzygniecia"][rozstrzygniecie] += 1
        metryka["wg_organu_ustalonego"][organ or "(nieustalony)"] += 1
        metryka["wg_podstawy_organu"][podstawa or "(brak)"] += 1
        for w in wady:
            metryka["wady"][w] += 1

        pozycja = {k: rek.get(k) for k in POLA_WYKAZU}
        pozycja["organ_ustalony"] = organ
        pozycja["podstawa_organu"] = podstawa
        pozycja["rozstrzygniecie"] = rozstrzygniecie
        pozycja["powod_braku"] = powod
        pozycja["wady"] = wady

        if rozstrzygniecie == "interpretacja-podatkowa":
            wyjscia["interpretacje"].write(json.dumps(pozycja, ensure_ascii=False) + "\n")
        elif rozstrzygniecie == "orzeczenie-organu-wyzszego":
            wyjscia["wyzsze"].write(json.dumps(pozycja, ensure_ascii=False) + "\n")
        elif rozstrzygniecie == "nie-jest-orzeczeniem":
            wyjscia["nie_orzeczenia"].write(json.dumps(pozycja, ensure_ascii=False) + "\n")

        if rek.get("organ_katalogu") == "inny":
            metryka["inny_wg_organu"][f"{organ or '(nieustalony)'}|{rozstrzygniecie}"] += 1
            wyjscia["inny"].write(json.dumps(pozycja, ensure_ascii=False) + "\n")

    for plik in wyjscia.values():
        plik.close()

    gotowa = {
        "pozycji_wejsciowych": metryka["pozycji_wejsciowych"],
        "wg_rozstrzygniecia": dict(metryka["wg_rozstrzygniecia"].most_common()),
        "wg_organu_ustalonego": dict(metryka["wg_organu_ustalonego"].most_common()),
        "wg_podstawy_organu": dict(metryka["wg_podstawy_organu"].most_common()),
        "powody_braku_rozstrzygniecia": dict(metryka["powody_braku"].most_common()),
        "wady": dict(metryka["wady"].most_common()),
        "daty": dict(metryka["daty"].most_common()),
        "sygnatury": dict(metryka["sygnatury"].most_common()),
        "tresc": dict(metryka["tresc"].most_common()),
        "rozbior_kategorii_inny": dict(metryka["inny_wg_organu"].most_common()),
        "interpretacje_wg_podstawy_rozpoznania": dict(
            metryka["interpretacje_wg_powodu"].most_common()),
        "interpretacje_wg_lat": dict(sorted(metryka["interpretacje_wg_lat"].items())),
        "interpretacje_wg_katalogu_zrodlowego": dict(
            metryka["interpretacje_wg_katalogu"].most_common()),
        "pozycje_niebedace_orzeczeniem_wg_naglowka": dict(
            metryka["nieorzeczenia_wg_rodzaju"].most_common()),
        "pozycje_rozpoznane_po_rodzaju": dict(metryka["charakter_z_rodzaju"].most_common(60)),
        "sygnatura_powtorzona_wg_zrodel": dict(
            metryka["sygnatura_w_wielu_zrodlach"].most_common(20)),
        "rodzaj_orzeczenia_wg_organu": {
            organ: dict(licz.most_common(12))
            for organ, licz in metryka["rodzaj_wg_organu"].items()
        },
        "orzeczenia_wg_organu_i_lat": {
            organ: dict(sorted(lata.items()))
            for organ, lata in metryka["orzeczenia_wg_organu_i_lat"].items()
        },
    }
    with open(os.path.join(KATALOG_WYJSCIA, "METRYKA-orz-wyzsze.json"), "w",
              encoding="utf-8") as f:
        json.dump(gotowa, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in gotowa.items()
                      if k not in ("orzeczenia_wg_organu_i_lat", "interpretacje_wg_lat")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
