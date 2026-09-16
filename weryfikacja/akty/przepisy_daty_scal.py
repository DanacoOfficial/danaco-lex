"""Scalenie dwóch źródeł dat na poziomie przepisu w jeden wykaz przepisy-daty.jsonl.

Źródła mierzą co innego i nie wolno ich mieszać bez etykiety: odnośnik w tekście
ujednoliconym podaje dzień wejścia w życie zmiany wprost, porównanie brzmień w kolejnych
tekstach jednolitych podaje przedział, w którym zmiana nastąpiła. Oba trafiają do jednego
pliku, ale każdy wiersz niesie pole „zrodlo" i „pewnosc", żeby czytający wiedział,
co dokładnie trzyma w ręku.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import przypisy_ujednoliconych as prz

KATALOG = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
CZESCI = [
    ("eli-U:odnosnik", os.path.join(KATALOG, "przepisy-daty.czesc-odnosniki.jsonl")),
    ("porownanie brzmien tekstow jednolitych", os.path.join(KATALOG, "przepisy-daty.czesc-wersje.jsonl")),
]
PLIK_WYNIK = os.path.join(KATALOG, "przepisy-daty.jsonl")
PLIK_METRYKA = os.path.join(KATALOG, "METRYKA-przepisy-daty.json")


def main():
    licznik = {"wierszy": 0, "wg_zrodla": {}, "wg_pewnosci": {}, "z_data": 0,
               "bez_daty": 0, "z_jednostka": 0, "bez_jednostki": 0,
               "z_aktem_zmieniajacym": 0, "aktow": 0, "powody": {}}
    akty = set()
    licznik["rekordow_eli_u_zwinietych_do_aktu"] = 0
    licznik["rekordow_eli_u_podejrzanych"] = 0
    licznik["wg_rodzaju_rekordu"] = {}
    with open(PLIK_WYNIK + ".nowy", "w", encoding="utf-8") as wy:
        for zrodlo, sciezka in CZESCI:
            if not os.path.exists(sciezka):
                continue
            with open(sciezka, "rb") as f:
                for b in f:
                    if not b.strip():
                        continue
                    o = json.loads(b)
                    eli_aktu = o.get("eli_aktu")
                    if zrodlo.startswith("eli-U"):
                        # Część odnośników powstała przed zwinięciem obwieszczeń; reguła
                        # jest idempotentna, więc stosujemy ją ponownie przy scaleniu.
                        eli_z_nazwy = o.get("eli_z_nazwy_pliku") or eli_aktu
                        eli_aktu, podejrzane = prz.tozsamosc_aktu(eli_z_nazwy)
                        if eli_aktu != eli_z_nazwy:
                            licznik["rekordow_eli_u_zwinietych_do_aktu"] += 1
                        if podejrzane:
                            licznik["rekordow_eli_u_podejrzanych"] += 1
                    wiersz = {
                        # Zdarzenie z odnośnika ma otwarty koniec i nie jest zakresem
                        # obowiązywania; pole oddziela je od brzmień, które trafiają do
                        # tabeli z ograniczeniem EXCLUDE.
                        "rodzaj_rekordu": "zdarzenie" if zrodlo.startswith("eli-U") else o.get("rodzaj_rekordu"),
                        "zrodlo": zrodlo,
                        "eli_aktu": eli_aktu,
                        "skrot": o.get("skrot"),
                        "jednostka": o.get("jednostka"),
                        "obowiazuje_od": o.get("data_zmiany") if zrodlo.startswith("eli-U") else o.get("obowiazuje_od"),
                        "obowiazuje_do": o.get("obowiazuje_do"),
                        "akt_zmieniajacy": o.get("akt_zmieniajacy") or [],
                        "rodzaj_zmiany": o.get("rodzaj_zmiany"),
                        "zrodlo_daty": o.get("zrodlo_daty"),
                        "pewnosc": o.get("pewnosc") or ("wysoka" if o.get("data_zmiany") else "brak"),
                        "przedzial_tekstow_jednolitych": o.get("przedzial_tekstow_jednolitych"),
                        "brzmienie_nr": o.get("brzmienie_nr"),
                        "odnosnik_nr": o.get("odnosnik_nr"),
                        "tresc_odnosnika": o.get("tresc_odnosnika"),
                    }
                    for pole in ("luka_materialu", "wersje_z_dwoma_brzmieniami", "skrot_budujacy_os", "mozliwe_rozszczepienie_z"):
                        if o.get(pole):
                            wiersz[pole] = o[pole]
                    if zrodlo.startswith("eli-U"):
                        wiersz["eli_z_nazwy_pliku"] = eli_z_nazwy
                        if podejrzane:
                            wiersz["eli_podejrzane"] = podejrzane
                    r = wiersz["rodzaj_rekordu"]
                    licznik["wg_rodzaju_rekordu"][r] = licznik["wg_rodzaju_rekordu"].get(r, 0) + 1
                    if o.get("powod"):
                        wiersz["powod"] = o["powod"]
                    elif wiersz["obowiazuje_od"] is None:
                        wiersz["powod"] = "zrodlo nie podaje daty"
                    if isinstance(wiersz["akt_zmieniajacy"], str):
                        wiersz["akt_zmieniajacy"] = [wiersz["akt_zmieniajacy"]]
                    licznik["wierszy"] += 1
                    licznik["wg_zrodla"][zrodlo] = licznik["wg_zrodla"].get(zrodlo, 0) + 1
                    p = wiersz["pewnosc"]
                    licznik["wg_pewnosci"][p] = licznik["wg_pewnosci"].get(p, 0) + 1
                    if wiersz["obowiazuje_od"]:
                        licznik["z_data"] += 1
                    else:
                        licznik["bez_daty"] += 1
                    if wiersz["jednostka"]:
                        licznik["z_jednostka"] += 1
                    else:
                        licznik["bez_jednostki"] += 1
                    if wiersz["akt_zmieniajacy"]:
                        licznik["z_aktem_zmieniajacym"] += 1
                    if wiersz.get("powod"):
                        # Powody różnią się tylko liczbą nowelizacji w przedziale; gdyby
                        # liczyć je dosłownie, metryka miałaby sto wierszy o tym samym.
                        klucz = re.sub(r"\d+", "N", wiersz["powod"])[:110]
                        licznik["powody"][klucz] = licznik["powody"].get(klucz, 0) + 1
                    if wiersz["eli_aktu"]:
                        akty.add(wiersz["eli_aktu"])
                    wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
    import przepisy_daty_z_wersji as wersje_mod
    kontrola = wersje_mod.sprawdz_os(PLIK_WYNIK + ".nowy")
    licznik["kontrola_osi"] = kontrola
    if kontrola["wierszy"] != licznik["wierszy"] or kontrola["par_z_nakladka"] or kontrola["okresow_pustych_lub_ujemnych"] or kontrola["luk"]:
        raise SystemExit("os niespojna, plik zostaje jako %s.nowy: %s" % (PLIK_WYNIK, kontrola))
    os.replace(PLIK_WYNIK + ".nowy", PLIK_WYNIK)
    licznik["aktow"] = len(akty)
    for nazwa in ("METRYKA-przepisy-daty-odnosniki.json", "METRYKA-przepisy-daty-wersje.json"):
        sciezka = os.path.join(KATALOG, nazwa)
        if os.path.exists(sciezka):
            licznik.setdefault("metryki_czesciowe", {})[nazwa] = json.load(open(sciezka, encoding="utf-8"))
    with open(PLIK_METRYKA + ".nowy", "w", encoding="utf-8") as f:
        json.dump(licznik, f, ensure_ascii=False, indent=1)
    os.replace(PLIK_METRYKA + ".nowy", PLIK_METRYKA)
    print(json.dumps({k: v for k, v in licznik.items() if k != "metryki_czesciowe"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
