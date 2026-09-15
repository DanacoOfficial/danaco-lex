#!/usr/bin/env python3
"""Rozstrzygniecie organu dla resztek luki N15 — paczki poprawek N15a, N15b, N15c.

Wejsciem sa zbiory wydzielone przez n15_skan_resztek.py. Nic nie jest tu nadpisywane:
powstaja wylacznie pliki poprawek w konwencji paczek W*, ktore Operator naklada osobno.

Rozstrzygniecia opieraja sie na trzech przeslankach, w tej kolejnosci wagi:
1. komparycja wlasnej tresci (pole `organ_z_tresci`) — organ nazywa sam siebie;
2. sygnatura odczytana z naglowka dokumentu — pochodzi z dokumentu, nie z indeksu dostawcy;
3. rocznik — wojewodzkie sady administracyjne zaczely orzekac 1 stycznia 2004 r., wiec
   orzeczenie z data wczesniejsza nie moze byc orzeczeniem WSA, choćby metryka tak mowila.

Sygnatura z metryki jest tu przeslanka najslabsza, bo wlasnie ona jest przedmiotem
podejrzenia: 1 078 rekordow ma w metryce sygnature kasacyjna NSA („II FZ 486/07"),
a w naglowku wlasnej tresci sygnature wojewodzka („I SA/Wr 3144/03") — metryka niesie
numer zwiazanej sprawy odwolawczej, nie numer tego orzeczenia.
"""
import collections
import json
import os
import re
import sys

ROBOCZE = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/N15-v1/robocze"
WYNIK = sys.argv[1] if len(sys.argv) > 1 else "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/N15-v1"
PRODUKT = "orzeczenia-wyzsze.jsonl"
POCZATEK_WSA = "2004-01-01"
KODY_KASACYJNE = {"OSK", "FSK", "GSK", "OZ", "FZ", "GZ", "OW", "FW", "GW",
                  "OPS", "FPS", "GPS", "FPK", "OPK"}
WZORZEC_SYGN_WOJEWODZKA = re.compile(r"\bSA\w*\s*/\s*[A-Za-zĄĆĘŁŃÓŚŹŻ]", re.I)


def korekta(rek, pole, nowa, regula, dowod, pewnosc):
    return {"danaco_id": rek["danaco_id"], "plik_produktu": PRODUKT, "pole": pole,
            "stara": rek.get(pole), "nowa": nowa, "regula": regula,
            "dowod": dowod, "pewnosc": pewnosc}


def dowod_bazowy(rek):
    return {"sygnatura_metryki": rek.get("sygnatura_norm"), "kod": rek.get("kod"),
            "sygnatura_z_naglowka": rek.get("sygnatura_z_naglowka_norm"),
            "data_wyroku": rek.get("data_wyroku"), "organ_z_tresci": rek.get("organ_z_tresci"),
            "organ_z_pola": rek.get("organ_z_pola"), "organ_katalogu": rek.get("organ_katalogu"),
            "sad": rek.get("sad")}


def bez_naglowka(rek):
    return (rek.get("sygnatura_z_naglowka_norm") is None
            or rek.get("sposob_odczytu_sygnatury") == "nie-znaleziono")


def dopisz_wade(rek, wada):
    stare = list(rek.get("wady") or [])
    return stare, sorted(set(stare) | {wada})


def zdejmij_wade(rek, wada):
    stare = list(rek.get("wady") or [])
    return stare, [w for w in stare if w != wada]


def wczytaj(nazwa):
    sciezka = os.path.join(ROBOCZE, nazwa)
    if not os.path.exists(sciezka):
        return []
    return [json.loads(w) for w in open(sciezka, encoding="utf-8") if w.strip()]


def paczka_wsa(licz):
    """WSA z sygnatura w formacie NSA — potwierdzenie albo przekwalifikowanie organu."""
    out = []
    for rek in wczytaj("wsa-format-nsa.jsonl"):
        data = rek.get("data_wyroku") or ""
        tresc = rek.get("organ_z_tresci")
        naglowek = rek.get("sygnatura_z_naglowka_norm")
        kod = (rek.get("kod") or "").upper()
        d = dowod_bazowy(rek)
        if not bez_naglowka(rek) and naglowek and WZORZEC_SYGN_WOJEWODZKA.search(str(naglowek)) \
                and tresc == "WSA" and data >= POCZATEK_WSA:
            regula = "N15a-naglowek-wojewodzki-metryka-kasacyjna"
            out.append(korekta(rek, "podstawa_organu", "naglowek-sygnatury-i-komparycja",
                               regula, d, "wysoka"))
            stare, nowe = dopisz_wade(rek, "sygnatura-metryki-w-formacie-NSA")
            if "organ-sporny" in nowe:
                nowe = [w for w in nowe if w != "organ-sporny"]
            if nowe != stare:
                out.append({"danaco_id": rek["danaco_id"], "plik_produktu": PRODUKT, "pole": "wady",
                            "stara": stare, "nowa": nowe, "regula": regula, "dowod": d,
                            "pewnosc": "wysoka"})
            licz["A-naglowek-wojewodzki-potwierdza-WSA"] += 1
            continue
        if data and data < POCZATEK_WSA:
            regula = "N15a-data-sprzed-reformy-wyklucza-WSA"
            d2 = dict(d, uzasadnienie="wojewodzkie sady administracyjne orzekaja od 2004-01-01")
            out.append(korekta(rek, "organ_ustalony", "NSA", regula, d2, "wysoka"))
            out.append(korekta(rek, "podstawa_organu", "rocznik-wyklucza-WSA", regula, d2, "wysoka"))
            licz["A-data-sprzed-2004-organ-na-NSA"] += 1
            continue
        if tresc == "WSA" and data >= POCZATEK_WSA:
            regula = "N15a-komparycja-i-rocznik-potwierdzaja-WSA"
            out.append(korekta(rek, "podstawa_organu", "rocznik-po-reformie-i-komparycja",
                               regula, d, "wysoka"))
            stare, nowe = dopisz_wade(rek, "sygnatura-metryki-w-formacie-NSA")
            if nowe != stare:
                out.append({"danaco_id": rek["danaco_id"], "plik_produktu": PRODUKT, "pole": "wady",
                            "stara": stare, "nowa": nowe, "regula": regula, "dowod": d,
                            "pewnosc": "wysoka"})
            licz["A-komparycja-potwierdza-WSA"] += 1
            continue
        regula = "N15a-brak-rozstrzygniecia-organ-pozostaje-niepewny"
        stare, nowe = dopisz_wade(rek, "organ-niepewny-sygnatura-w-formacie-NSA")
        out.append({"danaco_id": rek["danaco_id"], "plik_produktu": PRODUKT, "pole": "wady",
                    "stara": stare, "nowa": nowe, "regula": regula,
                    "dowod": dict(d, kod_kasacyjny=kod in KODY_KASACYJNE), "pewnosc": "niska"})
        licz["A-nierozstrzygniete"] += 1
    return out


def paczka_sn(licz):
    """Rekordy SN w formacie administracyjnym i rekordy NSA ze znamionami SN."""
    out = []
    for rek in wczytaj("sn-format-nsa.jsonl"):
        d = dowod_bazowy(rek)
        regula = "N15b-SN-z-sygnatura-sadu-administracyjnego"
        stare, nowe = dopisz_wade(rek, "sygnatura-w-formacie-sadu-administracyjnego")
        out.append({"danaco_id": rek["danaco_id"], "plik_produktu": PRODUKT, "pole": "wady",
                    "stara": stare, "nowa": nowe, "regula": regula, "dowod": d,
                    "pewnosc": "wysoka" if rek.get("organ_z_tresci") == "SN" else "srednia"})
        if rek.get("organ_z_tresci") == "SN":
            out.append(korekta(rek, "podstawa_organu", "komparycja-wbrew-sygnaturze", regula, d, "wysoka"))
            licz["B-SN-potwierdzony-komparycja"] += 1
        else:
            licz["B-SN-oznaczony-bez-potwierdzenia"] += 1
    for rek in wczytaj("nsa-jako-sn.jsonl"):
        d = dowod_bazowy(rek)
        if rek.get("organ_z_tresci") != "SN":
            licz["B-NSA-bez-znamion-SN-w-tresci"] += 1
            continue
        regula = "N15b-NSA-z-komparycja-SN-organ-sporny"
        stare, nowe = dopisz_wade(rek, "organ-sporny-komparycja-wskazuje-SN")
        out.append({"danaco_id": rek["danaco_id"], "plik_produktu": PRODUKT, "pole": "wady",
                    "stara": stare, "nowa": nowe, "regula": regula,
                    "dowod": dict(d, uzasadnienie="katalog i pole `sad` wskazuja NSA, komparycja SN; "
                                                  "organ nieprzestawiony, bo dowod nie jest rozstrzygajacy"),
                    "pewnosc": "niska"})
        licz["B-NSA-oznaczony-jako-sporny"] += 1
    return out


def paczka_kolegium(licz):
    """Kolegium Kompetencyjne przy Sadzie Najwyzszym — osobna kategoria organu."""
    out = []
    for rek in wczytaj("kko.jsonl"):
        d = dowod_bazowy(rek)
        d["uzasadnienie"] = ("repertorium KKO prowadzilo wylacznie Kolegium Kompetencyjne "
                             "przy Sadzie Najwyzszym, rozstrzygajace spory o wlasciwosc "
                             "miedzy sadem a organem administracji")
        regula = "N15c-repertorium-KKO-kolegium-kompetencyjne"
        out.append(korekta(rek, "organ_ustalony", "kolegium-kompetencyjne", regula, d, "wysoka"))
        out.append(korekta(rek, "podstawa_organu", "repertorium-KKO", regula, d, "wysoka"))
        licz["C-kolegium-kompetencyjne"] += 1
    return out


def main():
    os.makedirs(WYNIK, exist_ok=True)
    licz = collections.Counter()
    for nazwa, paczka in (("N15a-wsa-sygnatura-nsa", paczka_wsa(licz)),
                          ("N15b-sn-format-nsa", paczka_sn(licz)),
                          ("N15c-kolegium-kompetencyjne", paczka_kolegium(licz))):
        with open(os.path.join(WYNIK, nazwa + ".jsonl"), "w", encoding="utf-8") as f:
            for k in paczka:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
        licz["korekt-w-" + nazwa] = len(paczka)
    json.dump(dict(licz), open(os.path.join(ROBOCZE, "organy.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(dict(licz))


if __name__ == "__main__":
    main()
