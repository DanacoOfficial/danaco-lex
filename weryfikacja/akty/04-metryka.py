"""Krok 4. Metryka wykazu zbiorczego.

Liczy to, co ma być rozliczone: ile aktów, ile z każdą postacią tekstu, ile
z wadą każdego rodzaju, ile z tekstem odpowiadającym stanowi bieżącemu.

Osobno wydziela podzbiór, dla którego istnieją wcześniejsze pomiary — akty
normatywne Dziennika Ustaw pozostające w mocy — żeby dało się sprawdzić, czy
wykaz zgadza się z tym, co już zmierzono, a rozbieżność żeby była widoczna,
a nie ukryta w sumie ogólnej.

Wynik: zrodla/01-akty-prawne/wykaz/METRYKA-akty-wykaz.json
"""

import collections
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reguly import KATALOG_WYCIAGU, KATALOG_WYNIKU  # noqa: E402

PLIK_WYKAZU = os.path.join(KATALOG_WYCIAGU, "akty-wykaz.jsonl")
PLIK_METRYKI = os.path.join(KATALOG_WYCIAGU, "METRYKA-akty-wykaz.json")

TYPY_NORMATYWNE = {
    "Ustawa", "Rozporządzenie", "Dekret", "Uchwała", "Zarządzenie",
    "Umowa międzynarodowa", "Konwencja", "Protokół", "Traktat", "Układ",
    "Porozumienie", "Statut", "Przepisy", "Instrukcja",
}


def policz_pliki():
    """Wady na poziomie pojedynczych plików, w podziale na korpusy."""
    wg_korpusu = collections.defaultdict(
        lambda: {"plikow": 0, "wady": collections.Counter(), "znakow": 0}
    )
    for nazwa in ("indeks-plikow.jsonl", "indeks-starych.jsonl"):
        sciezka = os.path.join(KATALOG_WYNIKU, nazwa)
        if not os.path.exists(sciezka):
            continue
        with open(sciezka, encoding="utf-8") as plik:
            for wiersz in plik:
                wpis = json.loads(wiersz)
                cel = wg_korpusu[wpis["korpus"]]
                cel["plikow"] += 1
                cel["znakow"] += wpis.get("znakow") or 0
                for wada in wpis.get("wady") or []:
                    cel["wady"][wada] += 1
    return {
        korpus: {
            "plikow": dane["plikow"],
            "znakow_tekstu": dane["znakow"],
            "plikow_z_wada": 0,  # uzupełniane w main, liczone na wpisach
            "wady": dict(dane["wady"].most_common()),
        }
        for korpus, dane in sorted(wg_korpusu.items())
    }


def policz_pliki_z_wada():
    """Ile plików ma co najmniej jedną wadę — osobno, bo plik miewa ich kilka."""
    wynik = collections.Counter()
    ogolem = collections.Counter()
    for nazwa in ("indeks-plikow.jsonl", "indeks-starych.jsonl"):
        sciezka = os.path.join(KATALOG_WYNIKU, nazwa)
        if not os.path.exists(sciezka):
            continue
        with open(sciezka, encoding="utf-8") as plik:
            for wiersz in plik:
                wpis = json.loads(wiersz)
                ogolem[wpis["korpus"]] += 1
                if wpis.get("wady"):
                    wynik[wpis["korpus"]] += 1
    return wynik, ogolem


def main():
    start = time.time()
    liczniki = {
        "aktow": 0,
        "postac_najlepszego_tekstu": collections.Counter(),
        "stan_biezacy": collections.Counter(),
        "wady_aktow": collections.Counter(),
        "braki_pokrycia": collections.Counter(),
        "aktow_z_wada": 0,
        "aktow_bez_wady": 0,
        "wg_publikatora": collections.Counter(),
        "wg_statusu": collections.Counter(),
        "wg_typu": collections.Counter(),
        "w_mocy": collections.Counter(),
        "dlugosc_lancucha": collections.Counter(),
        "zrodel_na_akt": collections.Counter(),
    }
    # Podzbiór do porównania z wcześniejszymi pomiarami.
    normatywne_du = {
        "aktow": 0,
        "z_tekstem_jednolitym": 0,
        "tekst_ogloszony_nienowelizowany": 0,
        "tekst_ogloszony_nowelizowany": 0,
        "wylacznie_skan_lub_brak": 0,
        "z_tekstem_biezacym": 0,
        "postac": collections.Counter(),
    }
    rozklad_wad_wg_postaci = collections.defaultdict(collections.Counter)

    # Podzbiór odtwarzający wcześniejszy pomiar: Dziennik Ustaw, akt w mocy,
    # typ ustawa / rozporządzenie / dekret. Tamten pomiar dał 27 329 aktów
    # w rozbiciu 5 520 + 11 238 + 1 793 + 8 778 i to jest jedyna dostępna
    # kontrola zewnętrzna poprawności scalania łańcuchów.
    kontrola = collections.Counter()
    typy_waskie = {"Ustawa", "Rozporządzenie", "Dekret"}

    with open(PLIK_WYKAZU, encoding="utf-8") as plik:
        for wiersz in plik:
            akt = json.loads(wiersz)
            liczniki["aktow"] += 1
            najlepszy = akt.get("najlepszy_tekst")
            postac = najlepszy["postac"] if najlepszy else "brak-tekstu"
            liczniki["postac_najlepszego_tekstu"][postac] += 1
            liczniki["stan_biezacy"][str(akt["tekst_odpowiada_stanowi_biezacemu"])] += 1
            liczniki["wg_publikatora"][akt["publikator"]] += 1
            liczniki["wg_statusu"][akt["status"]] += 1
            liczniki["wg_typu"][akt["typ"]] += 1
            liczniki["w_mocy"][str(akt["w_mocy"])] += 1
            liczniki["dlugosc_lancucha"][len(akt["pozycje_lancucha"])] += 1
            liczniki["zrodel_na_akt"][min(len(akt["zrodla"]), 10)] += 1
            if akt["wady"]:
                liczniki["aktow_z_wada"] += 1
            else:
                liczniki["aktow_bez_wady"] += 1
            for wada in akt["wady"]:
                liczniki["wady_aktow"][wada] += 1
                rozklad_wad_wg_postaci[postac][wada] += 1
            for brak in akt.get("braki_pokrycia") or []:
                liczniki["braki_pokrycia"][brak] += 1

            if (
                akt["publikator"] == "DU"
                and akt["w_mocy"] is True
                and akt["typ"] in typy_waskie
            ):
                kontrola["aktow"] += 1
                postacie_lancucha = {z["postac"] for z in akt["zrodla"]}
                deklarowane = set(akt.get("postacie_w_rejestrze") or [])
                if deklarowane & {"T", "U"}:
                    kontrola["ma_tekst_jednolity"] += 1
                elif "H" in deklarowane and not akt["czy_nowelizowany"]:
                    kontrola["ogloszony_nienowelizowany"] += 1
                elif "H" in deklarowane:
                    kontrola["ogloszony_nowelizowany"] += 1
                else:
                    kontrola["wylacznie_skan"] += 1
                if akt["tekst_odpowiada_stanowi_biezacemu"] is True:
                    kontrola["z_tekstem_biezacym"] += 1

            if (
                akt["publikator"] == "DU"
                and akt["w_mocy"] is True
                and akt["typ"] in TYPY_NORMATYWNE
            ):
                normatywne_du["aktow"] += 1
                normatywne_du["postac"][postac] += 1
                if len(akt["pozycje_lancucha"]) > 1:
                    normatywne_du["z_tekstem_jednolitym"] += 1
                elif postac in ("H", "O", "MD-CC0", "PRZEPISANY", "T-TXT", "JEDNOSTKI"):
                    if akt["czy_nowelizowany"]:
                        normatywne_du["tekst_ogloszony_nowelizowany"] += 1
                    else:
                        normatywne_du["tekst_ogloszony_nienowelizowany"] += 1
                else:
                    normatywne_du["wylacznie_skan_lub_brak"] += 1
                if akt["tekst_odpowiada_stanowi_biezacemu"] is True:
                    normatywne_du["z_tekstem_biezacym"] += 1

    wady_plikow, plikow_ogolem = policz_pliki_z_wada()
    korpusy = policz_pliki()
    for korpus in korpusy:
        korpusy[korpus]["plikow_z_wada"] = wady_plikow.get(korpus, 0)

    sciezka_duplikatow = os.path.join(KATALOG_WYNIKU, "duplikaty.json")
    duplikaty = {}
    if os.path.exists(sciezka_duplikatow):
        with open(sciezka_duplikatow, encoding="utf-8") as plik:
            duplikaty = json.load(plik)

    metryka = {
        "sporzadzono": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "plik_wykazu": PLIK_WYKAZU,
        "aktow_w_wykazie": liczniki["aktow"],
        "aktow_bez_zadnej_wady": liczniki["aktow_bez_wady"],
        "aktow_z_co_najmniej_jedna_wada": liczniki["aktow_z_wada"],
        "postac_najlepszego_tekstu": dict(
            liczniki["postac_najlepszego_tekstu"].most_common()
        ),
        "tekst_odpowiada_stanowi_biezacemu": dict(liczniki["stan_biezacy"].most_common()),
        "wady_aktow": dict(liczniki["wady_aktow"].most_common()),
        "braki_pokrycia": dict(liczniki["braki_pokrycia"].most_common()),
        "wady_wg_postaci_najlepszego_tekstu": {
            postac: dict(licznik.most_common(10))
            for postac, licznik in sorted(rozklad_wad_wg_postaci.items())
        },
        "wg_publikatora": dict(liczniki["wg_publikatora"].most_common()),
        "w_mocy": dict(liczniki["w_mocy"].most_common()),
        "wg_statusu": dict(liczniki["wg_statusu"].most_common()),
        "wg_typu": dict(liczniki["wg_typu"].most_common(20)),
        "dlugosc_lancucha_tekstow_jednolitych": dict(
            sorted(liczniki["dlugosc_lancucha"].items())
        ),
        "zgodnosc_z_wczesniejszymi_pomiarami": {
            "podzbior": "Dz.U., akt w mocy, typ ustawa/rozporządzenie/dekret",
            "zmierzone_teraz": dict(kontrola),
            "zmierzone_wczesniej": {
                "aktow": 27329,
                "ma_tekst_jednolity": 5520,
                "ogloszony_nienowelizowany": 11238,
                "ogloszony_nowelizowany": 1793,
                "wylacznie_skan": 8778,
            },
        },
        "akty_normatywne_dzu_w_mocy": {
            k: (dict(v.most_common()) if isinstance(v, collections.Counter) else v)
            for k, v in normatywne_du.items()
        },
        "pliki_wg_korpusu": korpusy,
        "duplikaty": duplikaty,
    }
    with open(PLIK_METRYKI, "w", encoding="utf-8") as plik:
        json.dump(metryka, plik, ensure_ascii=False, indent=2)
    print(f"metryka zapisana w {PLIK_METRYKI} ({time.time()-start:.0f} s)")
    print(json.dumps({k: v for k, v in metryka.items() if k not in
                      ("pliki_wg_korpusu", "wady_wg_postaci_najlepszego_tekstu",
                       "wg_statusu", "wg_typu")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
