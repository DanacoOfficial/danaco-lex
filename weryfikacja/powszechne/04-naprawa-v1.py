#!/usr/bin/env python3
"""Etap 4 — naprawa czterech wad scalenia sadow powszechnych (luka N4).

Wejscie: gotowy produkt `naprawa/orzeczenia-powszechne.jsonl` (tylko do odczytu).
Wyjscie: `naprawa/N4-v1/orzeczenia-powszechne-v1.jsonl`, wykaz korekt i METRYKA.json.

Naprawiane wady, kazda z jawnym sladem w rekordzie:
  1) data „pewna" sprzeczna z rocznikiem sygnatury — rocznik wchodzi jako czwarty glos
     rozjemczy, a dwa glosy wtorne (kolumna i tresc) nie przeglosowuja juz rejestru
     Portalu w milczeniu: takie rozstrzygniecie dostaje etykiete „sporna";
  2) dopasowanie warstwa 5 i 6 (rdzen sygnatury) do pozycji o innej sygnaturze —
     odpiete, bo rekord dziedziczyl z cudzej sprawy date, sad, wydzial i teze;
  3) sad z Portalu inny niz konkretna nazwa z bazy zastanej — pole `sad_konflikt`
     z obiema nazwami zamiast cichej podmiany;
  4) kilka rekordow na jednej pozycji Portalu bez oznaczenia — pole
     `powtorzenie_pid_danaco_id` wskazujace rekord wiodacy.

Zasada jak w `wykaz_korekty_dat.py`: glosowanie zrodel, zadnego zgadywania,
nierozstrzygalne zostaje z flaga i powodem. Zaden wiersz nie jest usuwany.
"""

import collections
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly

WEJSCIE = reguly.KATALOG_NAPRAWY + "/orzeczenia-powszechne.jsonl"
KATALOG_V1 = reguly.KATALOG_NAPRAWY + "/N4-v1"
WYJSCIE = KATALOG_V1 + "/orzeczenia-powszechne-v1.jsonl"
KOREKTY = KATALOG_V1 + "/wykaz-korekt.jsonl"
METRYKA = KATALOG_V1 + "/METRYKA.json"
TAKSONOMIA = reguly.KATALOG_ZRODEL + "/wyciag/taksonomia/sady.jsonl"

WARSTWY_RDZENIA = {"5-rdzen-sygnatury-data", "6-rdzen-sygnatury-sad"}


def wczytaj_jsonl(sciezka):
    with open(sciezka, "r", encoding="utf-8") as f:
        for wiersz in f:
            if wiersz.strip():
                yield json.loads(wiersz)


def wczytaj_taksonomie():
    sady, klucz_na_id = {}, {}
    for o in wczytaj_jsonl(TAKSONOMIA):
        sady[o["id"]] = o
        klucz_na_id.setdefault(reguly.klucz_sadu(o["nazwa"]), o["id"])
    return sady, klucz_na_id


def sad_z_urwanej_nazwy(nazwa, klucz_na_id):
    """Jednostka wyluskana z pola `sad` bazy zastanej niosacego urwany fragment tresci."""
    if not nazwa:
        return None
    m = reguly.RE_SAD_W_TRESCI.search(nazwa)
    if not m:
        return None
    szczebel = reguly.bez_ogonkow(m.group("szczebel")).lower()
    rdzen = ("apelacyjny" if szczebel.startswith("apelacyjn")
             else "okregowy" if szczebel.startswith("okr")
             else "rejonowy" if szczebel.startswith("rejonow") else None)
    if not rdzen:
        return None
    klucz = reguly.klucz_sadu("Sad %s %s" % (rdzen, reguly.oczysc_miejsce_sadu(m.group("gdzie"))))
    return klucz_na_id.get(klucz)


def rocznik_zgodny(data, rocznik):
    """Zwraca True/False/None. Orzeczenie nie moze zapasc przed rokiem rejestracji sprawy;
    gorna granica nie jest sprawdzana, bo sprawa potrafi biec latami."""
    if not data or not rocznik:
        return None
    try:
        return int(data[:4]) >= int(rocznik)
    except (TypeError, ValueError):
        return None


def rozstrzygnij_date(kolumna, tresc, portal, rocznik):
    """Trzy glosy o dacie i rocznik sygnatury jako rozjemca.

    Glos sprzeczny z rocznikiem sygnatury odpada przed liczeniem zgodnosci — data
    wczesniejsza od rejestracji sprawy nie jest faktem, tylko bledem zapisu. Gdy oba
    glosy wtorne zgadzaja sie ze soba, ale przecza rejestrowi Portalu, bierzemy Portal
    i nazywamy to spornym; poprzednia wersja oznaczala taki przypadek jako „pewna".
    """
    odrzucone = {}
    for nazwa, d in (("kolumna", kolumna), ("tresc", tresc), ("portal", portal)):
        if rocznik_zgodny(d, rocznik) is False:
            odrzucone[nazwa] = d
    k = None if "kolumna" in odrzucone else kolumna
    t = None if "tresc" in odrzucone else tresc
    p = None if "portal" in odrzucone else portal

    if t and p and t == p:
        wynik = (t, "tresc-i-portal", "pewna", None)
    elif k and p and k == p:
        wynik = (k, "kolumna-i-portal", "pewna", None)
    elif k and t and k == t and not p:
        wynik = (k, "kolumna-i-tresc", "pewna", None)
    elif k and t and k == t and p:
        wynik = (p, "portal-wobec-kolumny-i-tresci", "sporna",
                 "kolumna i tresc zgodne, ale przecza rejestrowi Portalu; rejestr urzedowy ma pierwszenstwo")
    elif p and t:
        wynik = (p, "portal-wobec-tresci", "sporna", None)
    elif p and k:
        wynik = (p, "portal-wobec-kolumny", "sporna", None)
    elif p:
        wynik = (p, "portal", "prawdopodobna", None)
    elif t and k:
        wynik = (t, "tresc-wobec-kolumny", "sporna", None)
    elif t:
        wynik = (t, "tresc", "prawdopodobna", None)
    elif k:
        wynik = (k, "tylko-kolumna", "niepewna", None)
    else:
        # Zaden glos nie przeszedl kontroli rocznika. Nie zgadujemy daty: zostaje
        # najlepszy dostepny zapis z flaga, zeby rekord nie zniknal z osi czasu.
        zapas = portal or tresc or kolumna
        wynik = (zapas, "brak-glosu-zgodnego-z-rocznikiem" if zapas else "brak-glosow",
                 "nierozstrzygnieta" if zapas else "brak",
                 "kazdy glos o dacie jest wczesniejszy niz rocznik sygnatury" if zapas else None)
    return wynik + (odrzucone,)


def zestawienie_z_dokumentacja(grupy_v2, licz):
    """Liczby z wiersza N4 dokumentacji luk wobec tego, co wyszlo z materialu.

    Wiersz „4 023 nieoznaczone powtorzenia" liczy rekordy ponad jeden wiodacy na pozycji
    Portalu, ktore nie mialy zadnego znacznika powtorzenia — zestawienie odtwarza ten
    sposob liczenia, zeby bylo widac, ze mowa o tej samej wadzie.
    """
    wielokrotne = [(n, m) for n, m in grupy_v2.values() if n > 1]
    return {
        "dat_pewna_dowodliwie_blednych": {
            "dokumentacja": 599, "zmierzone_w_wejsciu": licz["dat_pewna_dowodliwie_blednych"]},
        "przypiec_do_cudzej_sygnatury": {
            "dokumentacja": 959, "zmierzone_w_wejsciu": licz["odpietych_cudza_sygnatura"]},
        "cichych_zmian_sadu": {
            "dokumentacja": 3480, "zmierzone_w_wejsciu": licz["sadow_spornych"]},
        "nieoznaczonych_powtorzen": {
            "dokumentacja": 4023,
            "zmierzone_w_wejsciu": sum(n - m for n, m in wielokrotne) - len(wielokrotne),
            "pozycji_portalu_z_kilkoma_rekordami_w_wejsciu": len(wielokrotne),
            "rekordow_na_tych_pozycjach_w_wejsciu": sum(n for n, _ in wielokrotne)},
    }


def main():
    t0 = time.time()
    os.makedirs(KATALOG_V1, exist_ok=True)
    sady, klucz_na_id = wczytaj_taksonomie()

    # Przebieg 1: kto zostaje odpiety od Portalu i ile rekordow dzieli jedna pozycje.
    # Grupy liczymy po odpieciu, inaczej cudza sygnatura zawyzalaby powtorzenia.
    odpiete = set()
    na_pid = collections.defaultdict(list)
    # Stan zastany pozycji Portalu liczymy przed odpieciem, zeby dalo sie zestawic
    # wynik z liczbami z dokumentacji luki N4.
    grupy_v2 = collections.defaultdict(lambda: [0, 0])
    licz = collections.Counter()
    for o in wczytaj_jsonl(WEJSCIE):
        licz["wierszy"] += 1
        pid = o.get("pid_portalu")
        if not pid:
            continue
        grupy_v2[pid][0] += 1
        grupy_v2[pid][1] += 1 if o.get("powtorzenie_danaco_id") else 0
        syg_portalu = reguly.normalizuj_sygnature(o.get("sygnatura_portalu") or "")
        if o.get("warstwa_dopasowania") in WARSTWY_RDZENIA and syg_portalu != (o.get("sygnatura_norm") or ""):
            odpiete.add(o["danaco_id"])
            licz["odpietych_cudza_sygnatura"] += 1
            licz["odpietych_" + o["warstwa_dopasowania"]] += 1
            continue
        na_pid[pid].append((o["warstwa_dopasowania"] or "9", o["danaco_id"]))
    print("przebieg 1: %d wierszy, %d odpiec, %d pozycji Portalu, %.0fs"
          % (licz["wierszy"], len(odpiete), len(na_pid), time.time() - t0), flush=True)

    wiodacy = {}
    for pid, lista in na_pid.items():
        if len(lista) > 1:
            lista.sort()
            wiodacy[pid] = lista[0][1]
            licz["pozycji_portalu_z_kilkoma_rekordami"] += 1
            licz["rekordow_na_wspolnej_pozycji"] += len(lista)

    # Przebieg 2: korekty i zapis produktu.
    zrodlo_daty = collections.Counter()
    pewnosc = collections.Counter()
    pewnosc_przed = collections.Counter()
    sad_zrodlo = collections.Counter()
    konflikt_warstwa = collections.Counter()
    kontrola_rocznika = collections.Counter()
    wy = open(WYJSCIE + ".czesc", "w", encoding="utf-8")
    wk = open(KOREKTY + ".czesc", "w", encoding="utf-8")
    for o in wczytaj_jsonl(WEJSCIE):
        korekta = {"danaco_id": o["danaco_id"], "zmiany": []}
        pewnosc_przed[o.get("data_pewnosc")] += 1

        # --- wada 2: dopasowanie do cudzej sygnatury ---
        if o["danaco_id"] in odpiete:
            o["pid_portalu_odrzucony"] = o.pop("pid_portalu")
            o["dopasowanie_odrzucone"] = (
                "warstwa rdzenia sygnatury wskazala pozycje Portalu o innej sygnaturze (%s); "
                "data, sad, wydzial i teza nie moga byc z niej dziedziczone"
                % (o.get("sygnatura_portalu") or "brak"))
            o["warstwa_dopasowania_przed_korekta"] = o["warstwa_dopasowania"]
            o["warstwa_dopasowania"] = "0-brak-dopasowania-po-kontroli-sygnatury"
            o["status"] = "tylko-zastana"
            for pole in ("data_portal", "sygnatura_portalu", "kod_sadu_portalu",
                         "kod_wydzialu_portalu", "wydzial_numer", "wydzial_nazwa", "teza_portalu"):
                if o.get(pole) is not None:
                    o[pole + "_odrzucony"] = o[pole]
                    o[pole] = None
            korekta["zmiany"].append("odpiecie-cudzej-sygnatury")

        # --- wada 1: data wobec rocznika sygnatury ---
        data_v1, zrodlo, pew, powod, odrzucone = rozstrzygnij_date(
            o.get("data_kolumna"), o.get("data_tresc"), o.get("data_portal"),
            o.get("rocznik_sygnatury"))
        zgodnosc = rocznik_zgodny(data_v1, o.get("rocznik_sygnatury"))
        kontrola_rocznika["zgodna" if zgodnosc else ("sprzeczna" if zgodnosc is False else "nieoceniona")] += 1
        if odrzucone:
            o["data_glosy_sprzeczne_z_rocznikiem"] = odrzucone
            licz["rekordow_z_glosem_sprzecznym_z_rocznikiem"] += 1
        if (o.get("data_pewnosc") == "pewna"
                and rocznik_zgodny(o.get("data"), o.get("rocznik_sygnatury")) is False
                and rocznik_zgodny(o.get("data_portal"), o.get("rocznik_sygnatury")) is True):
            licz["dat_pewna_dowodliwie_blednych"] += 1
        if data_v1 != o.get("data"):
            o["data_przed_korekta"] = o.get("data")
            licz["dat_poprawionych"] += 1
            korekta["zmiany"].append("data")
            korekta["data_przed"] = o.get("data")
            korekta["data_po"] = data_v1
        if pew != o.get("data_pewnosc"):
            o["data_pewnosc_przed_korekta"] = o.get("data_pewnosc")
            if o.get("data_pewnosc") == "pewna":
                licz["zdjeta_etykieta_pewna"] += 1
            korekta["zmiany"].append("pewnosc-daty")
        o["data"], o["data_zrodlo"], o["data_pewnosc"] = data_v1, zrodlo, pew
        o["data_kontrola_rocznika"] = ("zgodna" if zgodnosc else
                                       "sprzeczna" if zgodnosc is False else "nieoceniona")
        if powod:
            o["data_powod"] = powod
        zrodlo_daty[zrodlo] += 1
        pewnosc[pew] += 1

        # --- wada 3: cicha podmiana sadu ---
        nazwa_stara = o.get("sad_zastana") or ""
        klucz_stary = reguly.klucz_sadu(nazwa_stara)
        jedn_stary = klucz_na_id.get(klucz_stary)
        if jedn_stary is None and klucz_stary not in reguly.NAZWY_RODZAJOWE:
            jedn_stary = sad_z_urwanej_nazwy(nazwa_stara, klucz_na_id)
        if o["danaco_id"] in odpiete and jedn_stary:
            # Sad z odrzuconej pozycji Portalu nie moze zostac; wraca nazwa z bazy zastanej.
            if o.get("jednostka_id") != jedn_stary:
                o["jednostka_id_odrzucony"] = o.get("jednostka_id")
                o["jednostka_id"] = jedn_stary
                o["sad"] = sady[jedn_stary]["nazwa"]
                o["szczebel"] = sady[jedn_stary]["szczebel"]
                licz["sadow_przywroconych_z_bazy_zastanej"] += 1
            o["sad_zrodlo"] = "baza-zastana"
        if (jedn_stary and o.get("jednostka_id") and jedn_stary != o["jednostka_id"]
                and o.get("sad_zrodlo") == "portal"):
            o["sad_konflikt"] = {
                "zastana": sady[jedn_stary]["nazwa"],
                "jednostka_id_zastana": jedn_stary,
                "portal": o.get("sad"),
                "jednostka_id_portal": o.get("jednostka_id"),
                "warstwa_dopasowania": o.get("warstwa_dopasowania"),
            }
            o["sad_pewnosc"] = "sporna"
            licz["sadow_spornych"] += 1
            konflikt_warstwa[o.get("warstwa_dopasowania")] += 1
            korekta["zmiany"].append("konflikt-sadu")
        else:
            o["sad_pewnosc"] = "pewna" if o.get("jednostka_id") else "brak"
        sad_zrodlo[o.get("sad_zrodlo") or "nierozstrzygniety"] += 1

        # --- wada 4: nieoznaczone powtorzenie na jednej pozycji Portalu ---
        pid = o.get("pid_portalu")
        if pid and pid in wiodacy:
            o["powtorzen_na_pozycji_portalu"] = len(na_pid[pid])
            if wiodacy[pid] != o["danaco_id"]:
                o["powtorzenie_pid_danaco_id"] = wiodacy[pid]
                licz["powtorzen_oznaczonych"] += 1
                if not o.get("powtorzenie_danaco_id"):
                    licz["powtorzen_wczesniej_nieoznaczonych"] += 1
                korekta["zmiany"].append("powtorzenie-pozycji-portalu")
            else:
                licz["rekordow_wiodacych_na_pozycji"] += 1

        wy.write(json.dumps(o, ensure_ascii=False) + "\n")
        if korekta["zmiany"]:
            licz["rekordow_z_korekta"] += 1
            wk.write(json.dumps(korekta, ensure_ascii=False) + "\n")
    wy.close()
    wk.close()
    os.replace(WYJSCIE + ".czesc", WYJSCIE)
    os.replace(KOREKTY + ".czesc", KOREKTY)

    metryka = {
        "wykonano": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wejscie": WEJSCIE,
        "wyjscie": WYJSCIE,
        "wierszy": licz["wierszy"],
        "rekordow_z_korekta": licz["rekordow_z_korekta"],
        "wada_1_daty": {
            "mianownik": licz["wierszy"],
            "dat_poprawionych": licz["dat_poprawionych"],
            "zdjeta_etykieta_pewna": licz["zdjeta_etykieta_pewna"],
            "rekordow_z_glosem_sprzecznym_z_rocznikiem": licz["rekordow_z_glosem_sprzecznym_z_rocznikiem"],
            "kontrola_rocznika_po_korekcie": dict(kontrola_rocznika),
            "pewnosc_przed": dict(pewnosc_przed),
            "pewnosc_po": dict(pewnosc),
            "zrodlo_daty_po": dict(zrodlo_daty),
        },
        "wada_2_cudza_sygnatura": {
            "mianownik": licz["wierszy"],
            "odpietych": licz["odpietych_cudza_sygnatura"],
            "wg_warstwy": {k[len("odpietych_"):]: v for k, v in licz.items()
                           if k.startswith("odpietych_") and k != "odpietych_cudza_sygnatura"},
            "sadow_przywroconych_z_bazy_zastanej": licz["sadow_przywroconych_z_bazy_zastanej"],
        },
        "wada_3_konflikt_sadu": {
            "mianownik": licz["wierszy"],
            "sadow_spornych": licz["sadow_spornych"],
            "wg_warstwy": dict(konflikt_warstwa),
            "zrodlo_przypisania_po": dict(sad_zrodlo),
        },
        "wada_4_powtorzenia": {
            "pozycji_portalu_z_kilkoma_rekordami": licz["pozycji_portalu_z_kilkoma_rekordami"],
            "rekordow_na_wspolnej_pozycji": licz["rekordow_na_wspolnej_pozycji"],
            "rekordow_wiodacych": licz["rekordow_wiodacych_na_pozycji"],
            "oznaczonych_jako_powtorzenie": licz["powtorzen_oznaczonych"],
            "w_tym_wczesniej_nieoznaczonych": licz["powtorzen_wczesniej_nieoznaczonych"],
        },
        "zgodnosc_z_dokumentacja": zestawienie_z_dokumentacja(grupy_v2, licz),
        "sekund": round(time.time() - t0, 1),
    }
    with open(METRYKA + ".czesc", "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    os.replace(METRYKA + ".czesc", METRYKA)
    print(json.dumps(metryka, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
