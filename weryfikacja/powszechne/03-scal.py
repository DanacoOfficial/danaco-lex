#!/usr/bin/env python3
"""Etap 3 — scalenie starego materialu ze swiezym indeksem Portalu Orzeczen.

Robi cztery rzeczy naraz, bo wszystkie potrzebuja tego samego dopasowania pozycji:
  1) czesc wspolna — ile pozycji Portalu mamy juz w bazie zastanej, ile jest nowych;
  2) daty — trzy niezalezne glosy o dacie wydania i rozstrzygniecie miedzy nimi;
  3) sady — przypiecie kazdej pozycji do jednostki z taksonomii;
  4) wydzialy — wlasciwosc rzeczowa wydzialu wobec galezi z kodu repertorium.

Dopasowanie idzie warstwami, od najostrzejszej do najluzniejszej, i kazda pozycja
zapamietuje, KTORA warstwa ja zlapala. Bez tego nie da sie odroznic dopasowania
pewnego od dopasowania, ktore samo w sobie jest dowodem bledu daty.
"""

import os
import sys
import json
import glob
import time
import collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly

WYNIK = reguly.KATALOG_WYNIKU
NAPRAWA = reguly.KATALOG_NAPRAWY
TAKSONOMIA = reguly.KATALOG_ZRODEL + "/wyciag/taksonomia"

# Nazwa wydzialu wyluskana z wyciagu -> kod wlasciwosci rzeczowej ze slownika
# `wlasciwosc-rzeczowa.json`. Slownik opisuje wydzialy nazwa urzedowa, a Portal
# podaje tylko numer wydzialu, wiec przejscie musi isc przez nazwe z tresci.
NAZWA_WYDZIALU_NA_WLASCIWOSC = {
    "cywilny": "cywilny",
    "cywilny odwolawczy": "odwolawczy_cywilny",
    "cywilny rodzinny": "rodzinny",
    "karny": "karny",
    "karny odwolawczy": "odwolawczy_karny",
    "karny zamiejscowy": "karny",
    "pracy": "pracy",
    "ubezpieczen": "ubezpieczen",
    "pracy i ubezpieczen": "pracy_ubezpieczen",
    "gospodarczy": "gospodarczy",
    "gospodarczy odwolawczy": "gospodarczy",
    "rodzinny i nieletnich": "rodzinny",
    "penitencjarny": "penitencjarny",
    "penitencjarny i nadzoru": "penitencjarny",
    "wlasnosci": "wlasnosci_intelektualnej",
    "ochrony": "gospodarczy",          # Wydzial Ochrony Konkurencji i Konsumentow
    "egzekucyjny": "wykonawczy",
    "zamiejscowy": "inny",
}

# Kod repertorium wlasciwy dla szczebla. Sad apelacyjny prowadzi repertoria na "A"
# (ACa, AKa, AUa, APa) oraz AKo; kod bez "A" w sadzie apelacyjnym oznacza, ze
# sygnatura nie nalezy do tego sadu — najczesciej jest to sygnatura pierwszej
# instancji przepisana do metryki. Tak sprawdzamy twierdzenie z dokumentacji
# starego systemu, zamiast je powtarzac.
KODY_APELACYJNE = {
    "ACA", "ACZ", "ACT", "AKA", "AKZ", "AKO", "AUA", "AUZ", "APA", "APZ",
    "AGA", "AGZ", "AM", "AMC", "AMA", "AME", "AMT", "AMR", "AMK", "AMG", "AMZ",
    "S", "SA",
}


def wczytaj_jsonl(sciezka):
    with open(sciezka, "r", encoding="utf-8") as f:
        for wiersz in f.read().split("\n"):
            if wiersz.strip():
                yield json.loads(wiersz)


def wczytaj_taksonomie():
    sady = {}
    klucz_na_id = {}
    for o in wczytaj_jsonl(TAKSONOMIA + "/sady.jsonl"):
        sady[o["id"]] = o
        klucz_na_id.setdefault(reguly.klucz_sadu(o["nazwa"]), o["id"])
    wydzialy = collections.defaultdict(list)
    for o in wczytaj_jsonl(TAKSONOMIA + "/wydzialy.jsonl"):
        wydzialy[o["jednostka_id"]].append(o)
    wlasciwosci = {w["kod"]: w for w in json.load(
        open(TAKSONOMIA + "/wlasciwosc-rzeczowa.json", encoding="utf-8"))}
    return sady, klucz_na_id, wydzialy, wlasciwosci


def rozwiaz_sady_portalu(klucz_na_id):
    """Kod sadu Portalu -> jednostka z taksonomii.

    Bierzemy pierwszy wariant nazwy, ktory laczy sie z taksonomia, a nie wariant
    najczestszy. Wariant najczestszy bywa okrojony przez anonimizacje ("dla W. M.
    w W."), rzadszy niesie nazwe pelna. Gdy zaden wariant nie pasuje, zostaje jawny
    powod — nigdy cicha pustka.
    """
    surowe = json.load(open(os.path.join(WYNIK, "sady-portalu.json"), encoding="utf-8"))
    mapa = {}
    for kod, d in surowe.items():
        wybrany = None
        for nazwa, ile in (d.get("warianty") or []):
            if nazwa in klucz_na_id:
                wybrany = (nazwa, ile)
                break
        mapa[kod] = {
            "jednostka_id": klucz_na_id[wybrany[0]] if wybrany else None,
            "nazwa_klucz": wybrany[0] if wybrany else None,
            "glosow": wybrany[1] if wybrany else 0,
            "glosow_razem": d.get("glosow_razem", 0),
            "szczebel_z_kodu": d.get("szczebel_z_kodu"),
            "metoda": "nazwa-z-wyciagow" if wybrany else None,
            "powod": None if wybrany else (
                "zaden wariant nazwy z wyciagow nie laczy sie z taksonomia"
                if d.get("warianty") else
                "zaden wyciag tresci tego sadu nie zawieral nazwy sadu"),
        }
    return mapa


def dopelnij_reszta_okregu(mapa, sady):
    """Domkniecie przez reszte okregu — dla kodow, ktorych nazwa nie dala sie odczytac.

    Kod Portalu niesie numer apelacji i numer okregu, wiec wiadomo, KTOREMU sadowi
    okregowemu podlega nierozpoznany sad rejonowy. Taksonomia zna komplet rejonow
    tego okregu. Jesli po odjeciu rejonow juz przypisanych innym kodom zostaje
    dokladnie jeden nieprzypisany, przypisanie jest jednoznaczne — to nie jest
    zgadywanie, tylko wyczerpanie zbioru. Przy dwoch i wiecej kandydatach
    zostawiamy brak z powodem.
    """
    zajete = {v["jednostka_id"] for v in mapa.values() if v["jednostka_id"]}
    dzieci = collections.defaultdict(list)
    for o in sady.values():
        if o["szczebel"] == "rejonowy" and o.get("jednostka_nadrzedna_id"):
            dzieci[o["jednostka_nadrzedna_id"]].append(o["id"])

    for kod, d in mapa.items():
        if d["jednostka_id"] or d["szczebel_z_kodu"] != "rejonowy":
            continue
        kod_okregu = kod[:6] + "00"
        okreg = mapa.get(kod_okregu)
        if not okreg or not okreg["jednostka_id"]:
            d["powod"] = (d["powod"] or "") + "; sad okregowy tego kodu tez nierozpoznany"
            continue
        wolne = [i for i in dzieci.get(okreg["jednostka_id"], []) if i not in zajete]
        if len(wolne) == 1:
            d["jednostka_id"] = wolne[0]
            d["metoda"] = "reszta-okregu"
            d["powod"] = None
            zajete.add(wolne[0])
        else:
            d["powod"] = (d["powod"] or "") + f"; w okregu pozostaje {len(wolne)} nieprzypisanych rejonow"
    return mapa


def sad_z_urwanej_nazwy(nazwa, klucz_na_id):
    """Nazwa jednostki wyluskana z pola `sad` bazy zastanej, ktore zamiast nazwy
    niesie urwany fragment tresci.

    W czesci materialu SR i SO pole `sad` zawiera poczatek zdania z uzasadnienia
    ("Sad Rejonowy w Elku prowadzi KW nr ..."), bo stara ekstrakcja brala tekst
    za nazwa sadu bez ograniczenia. Nazwa jednostki stoi w takim fragmencie na
    poczatku i da sie ja odciac tym samym wzorcem, ktorym czytamy nazwe z wyciagu:
    granica nazwy jest oznaczenie wydzialu, "w skladzie" albo przecinek. Gdy po
    nazwie stoi czasownik ("zasadzil", "prowadzi", "z dnia"), wzorzec nie dopasuje
    niczego i pozycja zostaje bez sadu — to wlasciwe zachowanie, bo taki fragment
    bywa cytatem cudzego orzeczenia, a nie oznaczeniem sadu orzekajacego.
    """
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
    klucz = reguly.klucz_sadu(f"Sąd {rdzen} {reguly.oczysc_miejsce_sadu(m.group('gdzie'))}")
    return klucz_na_id.get(klucz)


def wlasciwosc_wydzialu(nazwa):
    if not nazwa:
        return None
    return NAZWA_WYDZIALU_NA_WLASCIWOSC.get(nazwa)


def rozstrzygnij_date(kolumna, tresc, portal):
    """Trzy glosy o dacie wydania i rozstrzygniecie.

    Glosy sa niezalezne: kolumna pochodzi z metryki bazy zastanej, tresc z sentencji
    samego orzeczenia, indeks Portalu z systemu sadowego. Zgodnosc dwoch glosow
    niezaleznych uznajemy za rozstrzygniecie. Przy rozbieznosci trojstronnej bierzemy
    Portal, bo to rejestr urzedowy sadu, a nie wtorne opracowanie.
    """
    if tresc and portal and tresc == portal:
        return tresc, "tresc-i-portal", "pewna"
    if kolumna and portal and kolumna == portal:
        return kolumna, "kolumna-i-portal", "pewna"
    if kolumna and tresc and kolumna == tresc:
        return kolumna, "kolumna-i-tresc", "pewna"
    if portal and tresc:
        return portal, "portal-wobec-tresci", "sporna"
    if portal:
        return portal, "portal", "prawdopodobna"
    if tresc and kolumna:
        return tresc, "tresc-wobec-kolumny", "sporna"
    if tresc:
        return tresc, "tresc", "prawdopodobna"
    if kolumna:
        return kolumna, "tylko-kolumna", "niepewna"
    return None, "brak-glosow", "brak"


def main():
    t0 = time.time()
    os.makedirs(NAPRAWA, exist_ok=True)
    sa_okna = {os.path.basename(x)[:-6] for x in glob.glob(
        reguly.KATALOG_ZRODEL + "/orzeczenia/portal-ms-indeks/*.jsonl")}
    brak_okien = sorted(f"{r}-{m:02d}" for r in range(1994, 2027) for m in range(1, 13)
                        if f"{r}-{m:02d}" not in sa_okna)
    sady, klucz_na_id, wydzialy_taks, wlasciwosci = wczytaj_taksonomie()
    mapa_sadow = dopelnij_reszta_okregu(rozwiaz_sady_portalu(klucz_na_id), sady)
    wydzialy_portalu = json.load(
        open(os.path.join(WYNIK, "wydzialy-portalu.json"), encoding="utf-8"))
    print(f"taksonomia: {len(sady)} jednostek, {sum(len(v) for v in wydzialy_taks.values())} wydzialow; "
          f"kodow sadu Portalu rozwiazanych: "
          f"{sum(1 for v in mapa_sadow.values() if v['jednostka_id'])}/{len(mapa_sadow)}", flush=True)

    # ---- indeks Portalu do pamieci -------------------------------------------------
    portal = {}
    po_syg_data = collections.defaultdict(list)
    po_syg_jedn = collections.defaultdict(list)
    po_rdzen_data = collections.defaultdict(list)
    po_rdzen_jedn = collections.defaultdict(list)
    licz = collections.Counter()
    pozycji_kodu = collections.Counter()

    for o in wczytaj_jsonl(os.path.join(WYNIK, "portal-indeks.jsonl")):
        pid = o["pid"]
        kod_sadu = o["kod_sadu"]
        pozycji_kodu[kod_sadu] += 1
        jedn = (mapa_sadow.get(kod_sadu) or {}).get("jednostka_id")
        syg, data = o["syg"], o["data"]
        rdzen = reguly.rdzen_sygnatury(syg)
        portal[pid] = (syg, data, kod_sadu, o["kod_wydzialu"], jedn, o["teza"],
                       o["typ"], o["wydz_nr"], o["wydz_nazwa"], o["syg_sur"])
        if syg and data:
            po_syg_data[(syg, data)].append(pid)
            po_rdzen_data[(rdzen, data)].append(pid)
        if syg and jedn:
            po_syg_jedn[(syg, jedn)].append(pid)
            po_rdzen_jedn[(rdzen, jedn)].append(pid)
        licz["portal_pozycji"] += 1
    print(f"indeks Portalu w pamieci: {licz['portal_pozycji']} pozycji, "
          f"{time.time()-t0:.0f}s", flush=True)

    # ---- przebieg po bazie zastanej ------------------------------------------------
    uzyte_pid = set()
    widziane = {}                     # klucz tozsamosci -> pierwszy danaco_id
    warstwy = collections.Counter()
    daty = collections.Counter()
    pewnosc_daty = collections.Counter()
    sady_zrodlo = collections.Counter()
    wlasciwosc_zgodnosc = collections.Counter()
    proba_dat = collections.Counter()
    kod_wobec_szczebla = collections.Counter()
    rocznik_wobec_daty = collections.Counter()
    po_galeziach = collections.Counter()
    # Galaz pliku bazy zastanej wobec szczebla jednostki ustalonej z taksonomii.
    # Tu widac, czy stare przypisanie do SA/SO/SR bylo trafne — a przy okazji,
    # czy sygnatura nalezy do sadu, ktoremu ja przypisano.
    szczebel_wobec_galezi = collections.Counter()
    tezy = collections.Counter()
    tezy_portalu = set()

    wy = open(os.path.join(NAPRAWA, "orzeczenia-powszechne.jsonl"), "w", encoding="utf-8")

    for sciezka in sorted(glob.glob(os.path.join(WYNIK, "odlamki-stara", "*.jsonl"))):
        for o in wczytaj_jsonl(sciezka):
            licz["stare_pozycji"] += 1
            po_galeziach[o["galaz_pliku"]] += 1
            syg = o["syg"]
            rdzen = o["syg_rdzen"]
            kolumna = o["data_wyroku"]
            tresc = o["data_tresc"]

            # Sad z bazy zastanej: nazwa rodzajowa nie jest przypieciem do jednostki.
            nazwa_stara = o.get("sad_norm") or o.get("sad") or ""
            klucz_stary = reguly.klucz_sadu(nazwa_stara)
            jedn_stary = klucz_na_id.get(klucz_stary)
            rodzajowy = klucz_stary in reguly.NAZWY_RODZAJOWE
            nazwa_urwana = False
            if jedn_stary is None and not rodzajowy:
                jedn_stary = sad_z_urwanej_nazwy(nazwa_stara, klucz_na_id)
                if jedn_stary:
                    nazwa_urwana = True
                    licz["sad_odzyskany_z_urwanej_nazwy"] += 1

            # --- dopasowanie warstwami ---
            pid, warstwa = None, None
            kandydaci = []
            if syg and kolumna and jedn_stary:
                kandydaci = [p for p in po_syg_data.get((syg, kolumna), [])
                             if portal[p][4] == jedn_stary]
                if kandydaci:
                    warstwa = "1-sygnatura-data-sad"
            if not kandydaci and syg and kolumna:
                kandydaci = po_syg_data.get((syg, kolumna), [])
                if kandydaci:
                    warstwa = "2-sygnatura-data"
            if not kandydaci and syg and jedn_stary:
                kandydaci = po_syg_jedn.get((syg, jedn_stary), [])
                if kandydaci:
                    warstwa = "3-sygnatura-sad-bez-daty"
            if not kandydaci and syg and tresc:
                kandydaci = po_syg_data.get((syg, tresc), [])
                if kandydaci:
                    warstwa = "4-sygnatura-data-z-tresci"
            if not kandydaci and rdzen and kolumna:
                kandydaci = po_rdzen_data.get((rdzen, kolumna), [])
                if kandydaci:
                    warstwa = "5-rdzen-sygnatury-data"
            if not kandydaci and rdzen and jedn_stary:
                kandydaci = po_rdzen_jedn.get((rdzen, jedn_stary), [])
                if kandydaci:
                    warstwa = "6-rdzen-sygnatury-sad"
            if kandydaci:
                # Przy kilku kandydatach bierzemy pierwszy jeszcze niezuzyty, zeby
                # wielokrotnosc po stronie Portalu (sentencja i uzasadnienie jako
                # osobne pozycje) nie zlepila sie w jedno dopasowanie.
                wolne = [p for p in kandydaci if p not in uzyte_pid]
                pid = wolne[0] if wolne else kandydaci[0]
                uzyte_pid.add(pid)
            warstwy[warstwa or "0-brak-dopasowania"] += 1

            p = portal.get(pid) if pid else None
            data_portalu = p[1] if p else None

            data, zrodlo_daty, pewnosc = rozstrzygnij_date(kolumna, tresc, data_portalu)
            daty[zrodlo_daty] += 1
            pewnosc_daty[pewnosc] += 1

            # Proba porownawcza dat liczona tylko tam, gdzie glos jest faktycznie
            # niezalezny — inaczej mierzylibysmy zgodnosc kolumny z nia sama.
            if kolumna and tresc:
                proba_dat["kolumna_vs_tresc_" + ("zgodne" if kolumna == tresc else "rozne")] += 1
            if kolumna and data_portalu:
                proba_dat["kolumna_vs_portal_" + ("zgodne" if kolumna == data_portalu else "rozne")] += 1
            if tresc and data_portalu:
                proba_dat["tresc_vs_portal_" + ("zgodne" if tresc == data_portalu else "rozne")] += 1
            if kolumna and tresc and data_portalu:
                proba_dat["trzy_glosy"] += 1
                if kolumna == tresc == data_portalu:
                    proba_dat["trzy_glosy_zgodne"] += 1
                elif tresc == data_portalu:
                    proba_dat["trzy_glosy_kolumna_odosobniona"] += 1
                elif kolumna == data_portalu:
                    proba_dat["trzy_glosy_tresc_odosobniona"] += 1
                elif kolumna == tresc:
                    proba_dat["trzy_glosy_portal_odosobniony"] += 1
                else:
                    proba_dat["trzy_glosy_wszystkie_rozne"] += 1

            # --- sad ---
            jedn = None
            zrodlo_sadu = None
            if p and p[4]:
                jedn, zrodlo_sadu = p[4], "portal"
            elif jedn_stary:
                jedn = jedn_stary
                zrodlo_sadu = "baza-zastana-nazwa-urwana" if nazwa_urwana else "baza-zastana"
            powod_sadu = None
            if not jedn:
                powod_sadu = ("nazwa rodzajowa w bazie zastanej i brak dopasowania do Portalu"
                              if rodzajowy else
                              "nazwa sadu z bazy zastanej nie laczy sie z taksonomia")
            sady_zrodlo[zrodlo_sadu or "nierozstrzygniety"] += 1
            if jedn:
                szczebel_wobec_galezi[
                    f"{o['galaz_pliku']}->{sady[jedn]['szczebel']}"] += 1
            if o["ma_teze"]:
                tezy["z_bazy_zastanej"] += 1
            if p and p[5]:
                # Liczymy pozycje Portalu, nie dopasowania: jedna pozycja Portalu
                # bywa dopasowana do kilku powtorzonych rekordow bazy zastanej.
                tezy_portalu.add(pid)
            if o["ma_teze"] or (p and p[5]):
                tezy["lacznie_pozycji_z_teza"] += 1
            if rodzajowy and zrodlo_sadu == "portal":
                sady_zrodlo["rodzajowy_zastapiony_konkretnym"] += 1

            # --- wydzial i wlasciwosc rzeczowa ---
            kod_wydzialu = p[3] if p else None
            wydz = wydzialy_portalu.get(f"{p[2]}|{p[3]}") if p else None
            nazwa_wydzialu = wydz["nazwa_z_wyciagow"] if wydz else None
            wl_wydzialu = wlasciwosc_wydzialu(nazwa_wydzialu)
            wl_kodu = reguly.KOD_NA_WLASCIWOSC.get(o["kod_rep"] or "")
            galaz_wydzialu = reguly.WLASCIWOSC_NA_GALAZ.get(wl_wydzialu or "")
            galaz_kodu = reguly.WLASCIWOSC_NA_GALAZ.get(wl_kodu or "")
            if wl_wydzialu and wl_kodu:
                wlasciwosc_zgodnosc["obie_" + ("zgodne" if galaz_wydzialu == galaz_kodu
                                               else "rozne")] += 1
            elif wl_wydzialu:
                wlasciwosc_zgodnosc["tylko_wydzial"] += 1
            elif wl_kodu:
                wlasciwosc_zgodnosc["tylko_kod"] += 1
            else:
                wlasciwosc_zgodnosc["zadne"] += 1

            # --- kontrola twierdzen dokumentacji starego systemu ---
            kod = o["kod_rep"]
            if o["sad_typ"] == "SA" and kod:
                kod_wobec_szczebla["SA_" + ("wlasny" if kod in KODY_APELACYJNE
                                            else "nie-apelacyjny")] += 1
            if o["rocznik_syg"] and data:
                rok = int(data[:4])
                r = o["rocznik_syg"]
                if r > rok:
                    rocznik_wobec_daty["sygnatura_z_pozniejszego_rocznika"] += 1
                elif rok - r > 5:
                    rocznik_wobec_daty["data_o_ponad_5_lat_pozniejsza"] += 1
                else:
                    rocznik_wobec_daty["spojne"] += 1

            # --- powtorzenie w obrebie materialu zastanego ---
            klucz_tozsamosci = (syg, data, jedn)
            pierwszy = widziane.get(klucz_tozsamosci)
            if pierwszy is None:
                widziane[klucz_tozsamosci] = o["danaco_id"]
                powtorzenie = None
            else:
                powtorzenie = pierwszy
                licz["powtorzenie_w_zastanej"] += 1

            wy.write(json.dumps({
                "danaco_id": o["danaco_id"],
                "pid_portalu": pid,
                "status": "zastana+portal" if pid else "tylko-zastana",
                "warstwa_dopasowania": warstwa or "0-brak-dopasowania",
                "galaz_pliku": o["galaz_pliku"],
                "sygnatura": o["sygnatura"],
                "sygnatura_norm": syg,
                "sygnatura_portalu": p[9] if p else None,
                "kod_repertorium": kod,
                "rocznik_sygnatury": o["rocznik_syg"],
                "data": data,
                "data_zrodlo": zrodlo_daty,
                "data_pewnosc": pewnosc,
                "data_kolumna": kolumna,
                "data_tresc": tresc,
                "data_portal": data_portalu,
                "data_sposob_odczytu": o["sposob_daty"],
                "jednostka_id": jedn,
                "sad": sady[jedn]["nazwa"] if jedn else None,
                "szczebel": sady[jedn]["szczebel"] if jedn else None,
                "sad_zrodlo": zrodlo_sadu,
                "sad_zastana": o.get("sad_norm") or o.get("sad"),
                "sad_rodzajowy_w_zastanej": rodzajowy,
                "sad_nazwa_urwana_w_zastanej": nazwa_urwana,
                "sad_powod": powod_sadu,
                "kod_sadu_portalu": p[2] if p else None,
                "kod_wydzialu_portalu": kod_wydzialu,
                "wydzial_numer": p[7] if p else None,
                "wydzial_nazwa": nazwa_wydzialu,
                "wlasciwosc_rzeczowa": wl_wydzialu,
                "galaz_z_wydzialu": galaz_wydzialu,
                "wlasciwosc_z_kodu": wl_kodu,
                "galaz_z_kodu": galaz_kodu,
                "dziedzina_zastana": o["dziedzina"],
                "rodzaj": o["rodzaj"],
                "ma_teze_zastana": o["ma_teze"],
                "teza_portalu": p[5] if p else 0,
                "tekst_znakow": o["tekst_znakow"],
                "zrodlo_zastane": o["zrodlo"],
                "hash": o["hash"],
                "powtorzenie_danaco_id": powtorzenie,
            }, ensure_ascii=False) + "\n")

    # ---- pozycje Portalu bez odpowiednika w bazie zastanej --------------------------
    for pid, p in portal.items():
        if pid in uzyte_pid:
            continue
        licz["tylko_portal"] += 1
        if p[5]:
            tezy_portalu.add(pid)
            tezy["lacznie_pozycji_z_teza"] += 1
        syg, data, kod_sadu, kod_wydz, jedn, teza, typ, wydz_nr, wydz_nazwa, syg_sur = p
        wydz = wydzialy_portalu.get(f"{kod_sadu}|{kod_wydz}")
        nazwa_wydzialu = wydz["nazwa_z_wyciagow"] if wydz else None
        wl_wydzialu = wlasciwosc_wydzialu(nazwa_wydzialu)
        kod = reguly.kod_repertorium(syg)
        wl_kodu = reguly.KOD_NA_WLASCIWOSC.get(kod or "")
        wy.write(json.dumps({
            "danaco_id": None,
            "pid_portalu": pid,
            "status": "tylko-portal",
            "warstwa_dopasowania": None,
            "galaz_pliku": None,
            "sygnatura": syg_sur,
            "sygnatura_norm": syg,
            "sygnatura_portalu": syg_sur,
            "kod_repertorium": kod,
            "rocznik_sygnatury": reguly.rocznik_sygnatury(syg),
            "data": data,
            "data_zrodlo": "portal",
            "data_pewnosc": "prawdopodobna",
            "data_kolumna": None,
            "data_tresc": None,
            "data_portal": data,
            "data_sposob_odczytu": None,
            "jednostka_id": jedn,
            "sad": sady[jedn]["nazwa"] if jedn else None,
            "szczebel": sady[jedn]["szczebel"] if jedn else
                        (mapa_sadow.get(kod_sadu) or {}).get("szczebel_z_kodu"),
            "sad_zrodlo": "portal" if jedn else None,
            "sad_zastana": None,
            "sad_rodzajowy_w_zastanej": None,
            "sad_nazwa_urwana_w_zastanej": None,
            "sad_powod": None if jedn else (mapa_sadow.get(kod_sadu) or {}).get("powod"),
            "kod_sadu_portalu": kod_sadu,
            "kod_wydzialu_portalu": kod_wydz,
            "wydzial_numer": wydz_nr,
            "wydzial_nazwa": nazwa_wydzialu,
            "wlasciwosc_rzeczowa": wl_wydzialu,
            "galaz_z_wydzialu": reguly.WLASCIWOSC_NA_GALAZ.get(wl_wydzialu or ""),
            "wlasciwosc_z_kodu": wl_kodu,
            "galaz_z_kodu": reguly.WLASCIWOSC_NA_GALAZ.get(wl_kodu or ""),
            "dziedzina_zastana": None,
            "rodzaj": {"REASON": "uzasadnienie", "SENTENCE": "sentencja"}.get(typ, typ),
            "ma_teze_zastana": 0,
            "teza_portalu": teza,
            "tekst_znakow": None,
            "zrodlo_zastane": None,
            "hash": None,
            "powtorzenie_danaco_id": None,
        }, ensure_ascii=False) + "\n")
    wy.close()

    # ---- metryka -------------------------------------------------------------------
    nierozwiazane_kody = {
        kod: {"pozycji_w_indeksie": pozycji_kodu.get(kod, 0),
              "szczebel_z_kodu": d["szczebel_z_kodu"], "powod": d["powod"]}
        for kod, d in mapa_sadow.items() if not d["jednostka_id"]
    }
    produkt = collections.Counter()
    for sciezka_p in [os.path.join(NAPRAWA, "orzeczenia-powszechne.jsonl")]:
        with open(sciezka_p, "r", encoding="utf-8") as f:
            for wiersz in f:
                o = json.loads(wiersz)
                produkt["wierszy"] += 1
                produkt["status_" + o["status"]] += 1
                produkt["data_" + o["data_pewnosc"]] += 1
                produkt["sad_" + ("przypiety" if o["jednostka_id"] else "bez_jednostki")] += 1
                if not o["jednostka_id"]:
                    produkt["powod_" + (o["sad_powod"] or "brak-powodu")] += 1

    metryka = {
        "wykonano": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "material": {
            "baza_zastana_pozycji": licz["stare_pozycji"],
            "baza_zastana_po_galeziach": dict(po_galeziach),
            "indeks_portalu_pozycji": licz["portal_pozycji"],
            "indeks_portalu_okien_miesiecznych_na_dysku": len(sa_okna),
            # Okno miesieczne bez pliku to albo miesiac, w ktorym Portal nie ma
            # zadnego orzeczenia (lata 1994-2005 sa w Portalu szczatkowe), albo
            # luka w pobraniu. Luke po roku 2006 wskazujemy osobno, bo tam brak
            # pliku oznacza brak kilku tysiecy orzeczen, a nie pusty miesiac.
            "indeks_portalu_okien_brakujacych": len(brak_okien),
            "indeks_portalu_luki_po_2006": [x for x in brak_okien if x >= "2006"],
        },
        "czesc_wspolna": {
            "pozycji_portalu_dopasowanych": len(uzyte_pid),
            "pozycji_portalu_nowych": licz["tylko_portal"],
            "pozycji_zastanych_dopasowanych": sum(
                v for k, v in warstwy.items() if k != "0-brak-dopasowania"),
            "pozycji_zastanych_bez_odpowiednika": warstwy["0-brak-dopasowania"],
            "warstwy_dopasowania": dict(warstwy),
            "razem_po_scaleniu": licz["stare_pozycji"] + licz["tylko_portal"],
            "powtorzenia_w_materiale_zastanym": licz["powtorzenie_w_zastanej"],
        },
        "daty": {
            "rozstrzygniecie_zrodlo": dict(daty),
            "rozstrzygniecie_pewnosc": dict(pewnosc_daty),
            "proba_porownawcza": dict(proba_dat),
        },
        "sady": {
            "zrodlo_przypisania": dict(sady_zrodlo),
            "kodow_sadu_portalu": len(mapa_sadow),
            "kodow_sadu_rozwiazanych": sum(1 for v in mapa_sadow.values() if v["jednostka_id"]),
            "kodow_sadu_metoda": dict(collections.Counter(
                v.get("metoda") or "nierozwiazany" for v in mapa_sadow.values())),
            "sad_odzyskany_z_urwanej_nazwy": licz["sad_odzyskany_z_urwanej_nazwy"],
            "kody_nierozwiazane": nierozwiazane_kody,
        },
        "przypisanie_szczebla": {
            "galaz_pliku_wobec_szczebla_taksonomii": dict(szczebel_wobec_galezi),
        },
        "tezy": dict(tezy, z_indeksu_portalu=len(tezy_portalu)),
        "wydzialy": {
            "zgodnosc_galezi": dict(wlasciwosc_zgodnosc),
            "kodow_wydzialu_w_indeksie": len(wydzialy_portalu),
        },
        "kontrola_twierdzen_starej_dokumentacji": {
            "kod_repertorium_wobec_szczebla": dict(kod_wobec_szczebla),
            "rocznik_sygnatury_wobec_daty": dict(rocznik_wobec_daty),
        },
        "produkt": dict(produkt),
        "sekund": round(time.time() - t0, 1),
    }
    with open(os.path.join(NAPRAWA, "METRYKA-orz-powszechne.json"), "w",
              encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print(json.dumps(metryka, ensure_ascii=False, indent=1)[:6000], flush=True)


if __name__ == "__main__":
    main()
