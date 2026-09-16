#!/usr/bin/env python3
"""Krok 6 naprawy N16: wpisanie ocen recznych do zbioru wzorcowego i metryka grafu v3.

Oceny pochodza z odczytania kontekstow cytowania przez czlowieka, nie z reguly, ktora
krawedz rozstrzygnela — dlatego sa tu wpisane wprost. "trafne" znaczy, ze kontekst wskazuje
na wybrane orzeczenie; "nietrafne" — ze wskazuje na inne albo ze wlasciwego nie ma wsrod
kandydatow; "niepewne" — ze kontekst nie pozwala rozstrzygnac (w tym gdy kontekstu brak).
Precyzja liczona jest na ocenach rozstrzygajacych, przedzial ufnosci metoda Wilsona.
"""
import collections
import json
import math
import os

ROBOCZY = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/n16"
WYNIK = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/graf-cytowan-v3"

TRAFNE = {1, 2, 12, 15, 19, 23, 24, 30, 34, 41, 43, 52, 56, 63, 64, 67, 68, 74, 85, 96, 100}
NIETRAFNE = {4, 5, 7, 8, 10, 13, 18, 20, 29, 32, 37, 40, 42, 45, 51, 53, 54, 59, 60, 62, 65, 70, 71,
             73, 75, 76, 78, 81, 82, 84, 87, 89, 92, 95, 98, 103, 104}
OCENIONE_DO = 105

UZASADNIENIA = {
    4: "kontekst wskazuje Sad Rejonowy w Zgierzu, wybrano Sad Rejonowy w Toruniu",
    5: "kontekst podaje date 5 wrzesnia 2014, wybrano kandydata z 13 stycznia 2015",
    45: "data 15 kwietnia 2010 nalezy do sasiedniej sygnatury II GSK 406/09, cytowana jest z 15 grudnia 2012",
    59: "kontekst wskazuje Sad Rejonowy w Kielcach, ktorego nie ma wsrod kandydatow",
    81: "kontekst wskazuje Sad Apelacyjny w Gdansku, wybrano rekord bez nazwy miasta",
    1: "kontekst podaje postanowienie WSA w Gdansku z 10 kwietnia 2017 — zgodne z wybranym",
    96: "kontekst podaje postanowienie WSA w Bialymstoku z 22 maja 2019 — zgodne z wybranym",
}

WADY = [
    "kandydat bez rozpoznanej nazwy miasta nigdy nie wypada z filtru miasta, wiec wygrywa, gdy pozostali odpadna — zawyza przeslanke miasto-sadu",
    "daty z maksymalnie trzech wystapien sa sumowane; jednoznaczne dopasowanie z jednego wystapienia ginie w sumie",
    "data z sasiedniego powolania w tym samym zdaniu bywa brana za date cytowanego orzeczenia",
    "filtry organu i miasta zawezaja liste takze wtedy, gdy wlasciwego sadu w ogole nie ma wsrod kandydatow — zamiast zostawic krawedz nierozstrzygnieta",
]


def wilson(trafien, prob, z=1.96):
    if prob == 0:
        return [None, None]
    p = trafien / prob
    m = z * math.sqrt((p * (1 - p) + z * z / (4 * prob)) / prob)
    return [round(max(0.0, (p + z * z / (2 * prob) - m) / (1 + z * z / prob)), 4),
            round(min(1.0, (p + z * z / (2 * prob) + m) / (1 + z * z / prob)), 4)]


def main():
    sciezka = os.path.join(WYNIK, "zbior-wzorcowy-precyzji-300.jsonl")
    wpisy = [json.loads(w) for w in open(sciezka, encoding="utf-8")]
    for d in wpisy:
        if d["nr"] > OCENIONE_DO:
            d["ocena_reczna"], d["uzasadnienie_oceny"] = None, "nieoceniona — zabraklo czasu w oknie zadania"
        elif d["nr"] in TRAFNE:
            d["ocena_reczna"] = "trafne"
        elif d["nr"] in NIETRAFNE:
            d["ocena_reczna"] = "nietrafne"
        else:
            d["ocena_reczna"] = "niepewne"
        if d["nr"] in UZASADNIENIA:
            d["uzasadnienie_oceny"] = UZASADNIENIA[d["nr"]]
        elif d["ocena_reczna"] == "niepewne" and not d.get("kontekst_cytowania"):
            d["uzasadnienie_oceny"] = "brak kontekstu cytowania — nie ma z czego rozstrzygnac recznie"
    with open(sciezka, "w", encoding="utf-8") as wy:
        for d in wpisy:
            wy.write(json.dumps(d, ensure_ascii=False) + "\n")

    oceny = collections.defaultdict(collections.Counter)
    for d in wpisy:
        if d["ocena_reczna"]:
            oceny[d["warstwa"]][d["ocena_reczna"]] += 1
    per_warstwa = {}
    for w, c in sorted(oceny.items()):
        rozstrzygajace = c["trafne"] + c["nietrafne"]
        per_warstwa[w] = {"ocen": sum(c.values()), "trafne": c["trafne"], "nietrafne": c["nietrafne"],
                          "niepewne": c["niepewne"], "precyzja": round(c["trafne"] / rozstrzygajace, 4) if rozstrzygajace else None,
                          "przedzial_ufnosci_95": wilson(c["trafne"], rozstrzygajace)}
    laczne = collections.Counter()
    for c in oceny.values():
        laczne.update(c)
    rozstrzygajace = laczne["trafne"] + laczne["nietrafne"]

    liczniki = json.load(open(os.path.join(ROBOCZY, "liczniki-krok4.json"), encoding="utf-8"))
    rodziny = collections.Counter()
    for przeslanka, n in liczniki["per_przeslanka"].items():
        skladniki = przeslanka.split("+")
        rodzina = next((x for x in ("data-pelna", "miasto-sadu", "organ", "rodzaj", "rok") if x in skladniki), skladniki[-1])
        rodziny[rodzina] += n
    l = liczniki["liczniki"]
    mocne = l["kontekst-tresci"]
    metryka = {
        "wygenerowano": "2026-09-14",
        "opis": "Rozstrzyganie kontekstem krawedzi grafu cytowan, ktore regula c_niejednoznaczny z grafu v2 "
                "zostawila bez celu. Wejscie: 261 059 krawedzi z sposob_rozwiazania == niejednoznaczny.",
        "luka": "N16",
        "wejscie": {"krawedzi_grafu_v2": 6400764, "niejednoznacznych_na_wejsciu": l["wejscie"],
                    "z_kontekstem_cytowania": l["z_kontekstem"], "bez_kontekstu_cytowania": l["bez_kontekstu"]},
        "rozstrzygniecia": {
            "ogolem": l["rozstrzygniete"],
            "kontekst-tresci_pewnosc_od_0_6": mocne,
            "kontekst-wskazanie-slabe_pewnosc_0_45_0_55": l["kontekst-wskazanie-slabe"],
            "nierozstrzygniete": l["nierozstrzygniete"],
        },
        "pokrycie": {
            "wszystkie_rozstrzygniecia": round(l["rozstrzygniete"] / l["wejscie"], 4),
            "tylko_mocne": round(mocne / l["wejscie"], 4),
            "udzial_w_calym_grafie_v2": round(l["rozstrzygniete"] / 6400764, 5),
        },
        "per_przeslanka_rodzina": dict(rodziny.most_common()),
        "per_przeslanka_pelna": liczniki["per_przeslanka"],
        "zbior_wzorcowy": {
            "plik": "zbior-wzorcowy-precyzji-300.jsonl",
            "wylosowanych": len(wpisy),
            "ocenionych_recznie": sum(1 for d in wpisy if d["ocena_reczna"]),
            "sposob_losowania": "warstwowo po rodzinie przeslanki; slabe rozstrzygacze rozdzielone wedle "
                                "obecnosci kontekstu; kolejnosc naprzemienna, ziarno 20260914",
            "sposob_oceny": "reczne odczytanie kontekstu cytowania i porownanie z metadanymi kandydatow, "
                            "niezaleznie od reguly, ktora krawedz rozstrzygnela",
            "trafne": laczne["trafne"], "nietrafne": laczne["nietrafne"], "niepewne": laczne["niepewne"],
            "precyzja_na_ocenach_rozstrzygajacych": round(laczne["trafne"] / rozstrzygajace, 4),
            "przedzial_ufnosci_95": wilson(laczne["trafne"], rozstrzygajace),
            "uwaga": "precyzja laczna jest srednia po warstwach o rownym nasyceniu probki, nie po wielkosci "
                     "warstw — wazna jest tabela per warstwa, bo warstwy roznia sie skrajnie",
            "per_warstwa": per_warstwa,
        },
        "reguly": {
            "kaskada_filtrow": "na liscie kandydatow naklada sie kolejno: data-pelna, miasto-sadu, organ, "
                               "rodzaj, rok; filtr liczy sie tylko wtedy, gdy zawezil liste i nie wyczyscil jej do zera",
            "zrodlo_przeslanek": "tekst kontekstu cytowania w oknie 170 znakow przed sygnatura i 90 po niej, "
                                 "pola data_przy i sad_przy z kontekstow v2 oraz metadane wykazu v2",
            "pewnosc": "baza najsilniejszej przeslanki (data-pelna 0.9, miasto-sadu 0.8, organ 0.7, rodzaj 0.65, "
                       "rok 0.6) plus 0.05 za kazda kolejna, do 0.95; slabe rozstrzygacze 0.55 i 0.45",
            "slabe_rozstrzygacze": "gdy po filtrach zostaje wiecej niz jeden kandydat: jedyny wyrok lub uchwala "
                                   "(0.55), ten sam sad co cytujacy (0.55), najblizsza wczesniejsza data (0.45)",
            "nierozstrzygniete": "cel_danaco_id null, wagi kandydatow 1/n bez zmian, flaga kontekst-nie-rozstrzygnal",
        },
        "wady_do_naprawy_w_nastepnym_przebiegu": WADY,
        "zalecenie": "do miar wplywu brac wylacznie przeslanki data-pelna, rodzaj i jedyny-wyrok-lub-uchwala; "
                     "przeslanki organ, miasto-sadu, rok, ten-sam-sad-co-cytujacy i najblizsza-wczesniejsza-data "
                     "maja w probce precyzje ponizej polowy i nie nadaja sie do zliczania bez naprawy wad wyzej",
        "pliki": {
            "krawedzie-v3-rozstrzygniecia.jsonl.zst": "wszystkie 261 059 krawedzi wejsciowych z wynikiem: "
                                                      "cel_danaco_id, sposob_rozwiazania, pewnosc, flagi, przeslanka, kandydaci",
            "zbior-wzorcowy-precyzji-300.jsonl": "300 krawedzi warstwowo, z dowodem i ocena reczna",
        },
        "skrypty": ["weryfikacja/graf_v3_wybierz_niejednoznaczne.py", "weryfikacja/graf_v3_wykaz_skrot.py",
                    "weryfikacja/graf_v3_konteksty_wybor.py", "weryfikacja/graf_v3_rozstrzygnij_kontekstem.py",
                    "weryfikacja/graf_v3_zbior_wzorcowy.py", "weryfikacja/graf_v3_metryka.py"],
    }
    json.dump(metryka, open(os.path.join(WYNIK, "METRYKA-graf-v3.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"ocenionych": metryka["zbior_wzorcowy"]["ocenionych_recznie"],
                      "precyzja": metryka["zbior_wzorcowy"]["precyzja_na_ocenach_rozstrzygajacych"],
                      "ci": metryka["zbior_wzorcowy"]["przedzial_ufnosci_95"],
                      "per_warstwa": {k: (v["trafne"], v["nietrafne"], v["niepewne"], v["precyzja"])
                                      for k, v in per_warstwa.items()},
                      "rodziny": dict(rodziny.most_common())}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
