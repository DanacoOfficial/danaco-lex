#!/usr/bin/env python3
"""Naprawa osi czasu przepisów z porównania brzmień (luka N7).

Wychodzi od `przepisy_daty_z_wersji.py` i zmienia w nim trzy rzeczy:

1. **Pozorne zmiany brzmienia.** Odcisk produkcyjny zdejmuje tylko znaczniki odnośników
   przyklejone do litery i zwija białe znaki. Zostają przez to zmiany, które nie są
   zmianami prawa: inny znak spacji lub myślnika, miękki dywiz, utracone znaki
   diakrytyczne, znacznik odnośnika przyklejony do cyfry. Każde brzmienie dostaje tu
   sześć odcisków — od produkcyjnego po pełny — i oś buduje się na pełnym. Każde scalenie
   jest liczone z nazwą postaci zapisu, która je wywołała.
2. **Możliwe rozszczepienia `305¹`/`3051`.** Para kluczy nigdy niewystępująca w jednej
   wersji jest scalana wtedy, gdy dowód na to jest w materiale: brzmienie na styku obu
   odcinków jest identyczne albo płaski numer przekracza zakres artykułów tej wersji
   (prawdziwy art. 3051 wymagałby trzech tysięcy poprzedników). Bez dowodu zostaje flaga.
3. **Jednostki nierozstrzygalne.** Kolizję stwierdzamy po pełnym odcisku, a nie po liczbie
   wystąpień: dwa identyczne wydruki tego samego przepisu w jednej wersji to powtórzenie
   druku, nie brzmienie obowiązujące obok odroczonego.

Wynik: zrodla/wyciag/naprawa/N7-v1/ — część z porównania brzmień, scalony wykaz
przepisy-daty-v1.jsonl i METRYKA.json. Materiał źródłowy zostaje nietknięty.
"""

import hashlib
import json
import os
import re
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import przepisy_daty_z_wersji as prod
import przepisy_daty_scal as scal

KATALOG_V1 = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/N7-v1"
PLIK_CZESC = os.path.join(KATALOG_V1, "przepisy-daty.czesc-wersje-v1.jsonl")
PLIK_METRYKA_CZESCI = os.path.join(KATALOG_V1, "METRYKA-przepisy-daty-wersje-v1.json")
PLIK_METRYKA = os.path.join(KATALOG_V1, "METRYKA.json")
PLIK_ODNOSNIKI = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/przepisy-daty.czesc-odnosniki.jsonl"

# Znacznik odnośnika przyklejony także do cyfry („Art. 1129)" = art. 11 z odnośnikiem 29).
# Odcisk produkcyjny wymaga przed znacznikiem znaku niebędącego cyfrą, więc znacznik przy
# numerze artykułu zostawał w tekście i przy każdym tekście jednolitym dawał nową „zmianę".
RE_MARKER_SZEROKI = re.compile(r"(?<=\w)\d{1,3}\)")
RE_MARKER_NAWIAS = re.compile(r"(?<=\w)\[\d{1,3}\]")
RE_BIALE = re.compile(r"\s+")
RE_WSZYSTKIE_BIALE = re.compile(r"\s")
# Dywiz przenoszenia wyrazu z łamania kolumny („prze- pis"). Warunek na małą literę po obu
# stronach oddziela go od myślnika wtrąconego, który zawsze stoi w otoczeniu spacji.
RE_PRZENIESIENIE = re.compile(r"(?<=[a-ząćęłńóśżź])-\s+(?=[a-ząćęłńóśżź])")
RE_INTERPUNKCJA = re.compile(r"[^0-9A-Za-zĄĆĘŁŃÓŚŻŹąćęłńóśżź]+")

ZNAKI_GORNE = "⁰¹²³⁴⁵⁶⁷⁸⁹⁽⁾"
SPACJE = {0x00A0: " ", 0x202F: " ", 0x2007: " ", 0x2009: " ", 0x2002: " ", 0x2003: " ",
          0x200A: " ", 0x2060: "", 0x00AD: "", 0x200B: "", 0x200C: "", 0x200D: "",
          0xFEFF: "", 0x0009: " "}
MYSLNIKI = {0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2013: "-", 0x2014: "-", 0x2015: "-",
            0x2212: "-", 0x00B7: ".", 0x2022: "-"}
CUDZYSLOWY = {0x201E: '"', 0x201C: '"', 0x201D: '"', 0x00AB: '"', 0x00BB: '"',
              0x2018: "'", 0x2019: "'", 0x201A: "'", 0x2032: "'", 0x2033: '"'}
MAPA_ZNAKOW = {}
MAPA_ZNAKOW.update(SPACJE)
MAPA_ZNAKOW.update(MYSLNIKI)
MAPA_ZNAKOW.update(CUDZYSLOWY)


def _hash(t):
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]


def _kodowanie(t):
    """Jedna postać zapisu: rozkład zgodności, jeden znak spacji, myślnika i cudzysłowu."""
    return unicodedata.normalize("NFKC", t).translate(MAPA_ZNAKOW)


def _markery(t):
    return RE_MARKER_NAWIAS.sub("", RE_MARKER_SZEROKI.sub("", prod.RE_MARKER_ODNOSNIKA.sub("", t)))


def _bez_diakrytyk(t):
    rozlozony = unicodedata.normalize("NFKD", t.replace("ł", "l").replace("Ł", "L"))
    return "".join(z for z in rozlozony if not unicodedata.combining(z))


def odciski(tekst):
    """Sześć odcisków tego samego brzmienia, od produkcyjnego po pełny.

    Kolejność jest zamierzona: każdy następny odcisk zdejmuje jedną klasę różnic, więc
    po porównaniu dwóch brzmień wiadomo nie tylko, że zmiana jest pozorna, ale i co ją
    udawało. Odcisk pełny jest kluczem osi.
    """
    if tekst is None:
        return None
    stary_baza = RE_BIALE.sub(" ", prod.RE_MARKER_ODNOSNIKA.sub("", tekst)).strip()
    kod = RE_BIALE.sub(" ", prod.RE_MARKER_ODNOSNIKA.sub("", _kodowanie(tekst))).strip()
    odn = RE_BIALE.sub(" ", _markery(tekst)).strip()
    zlozony = RE_PRZENIESIENIE.sub("", _markery(_kodowanie(tekst)))
    pelny_nodiak = RE_WSZYSTKIE_BIALE.sub("", zlozony)
    pelny = _bez_diakrytyk(pelny_nodiak)
    return (_hash(stary_baza),
            _hash(RE_WSZYSTKIE_BIALE.sub("", stary_baza)),
            _hash(RE_WSZYSTKIE_BIALE.sub("", RE_PRZENIESIENIE.sub("", stary_baza))),
            _hash(odn),
            _hash(kod),
            _hash(pelny_nodiak),
            _hash(pelny),
            _hash(RE_INTERPUNKCJA.sub("", pelny)),
            _hash(pelny.lower()))


STARY, BIALE, PRZENIESIENIE, ODN, KOD, PELNY_NODIAK, PELNY, BEZ_INTERPUNKCJI, MALE_LITERY = range(9)


def rodzaj_pozornej(a, b):
    """Nazwa postaci zapisu, która udawała zmianę brzmienia; None przy zmianie prawdziwej."""
    if a[PELNY] != b[PELNY]:
        return None
    if a[BIALE] == b[BIALE]:
        return "biale-znaki"
    if a[PRZENIESIENIE] == b[PRZENIESIENIE]:
        return "przeniesienie-wyrazu"
    if a[ODN] == b[ODN]:
        return "znaczniki-odnosnikow"
    if a[KOD] == b[KOD]:
        return "postac-znakow"
    if a[PELNY_NODIAK] == b[PELNY_NODIAK]:
        return "kilka-postaci-zapisu-naraz"
    return "znaki-diakrytyczne"


RE_NUMER_KONCOWY = re.compile(r"(\d+)$")


def numer_konca(ozn):
    m = RE_NUMER_KONCOWY.search(ozn or "")
    return int(m.group(1)) if m else None


def main():
    t0 = time.time()
    os.makedirs(KATALOG_V1, exist_ok=True)
    wersje = {}
    for w in prod.czytaj_zst_jsonl(prod.PLIK_AKTY_WERSJE):
        if w.get("wersja_od"):
            wersje[w["id"]] = w
    do_macierzystego, _ = prod.reg.zbuduj_mape_lancuchow(prod.reg.wczytaj_rejestr())
    skrot_do_eli = {}
    for w in prod.czytaj_zst_jsonl(prod.PLIK_AKTY_ZRODLO):
        if w.get("skrot") and w.get("eli"):
            skrot_do_eli.setdefault(w["skrot"], do_macierzystego.get(w["eli"], w["eli"]))
    nowelizacje = {}
    with open(prod.PLIK_WERSJE_AKTOW, "rb") as f:
        for b in f:
            if not b.strip():
                continue
            o = json.loads(b)
            if o.get("podstawa_zmiany") == "nowelizacja" and o.get("obowiazuje_od"):
                nowelizacje.setdefault(o["eli_lancucha"], {})[o["obowiazuje_od"]] = o.get("akt_zmieniajacy") or []
    print("wersje aktow: %d, lancuchy z nowelizacjami: %d, %.0fs"
          % (len(wersje), len(nowelizacje), time.time() - t0), flush=True)

    po_wersji = {}
    rekordow = 0
    for nazwa in sorted(os.listdir(prod.KAT_ART)):
        if not nazwa.startswith("artykuly_historyczne."):
            continue
        for a in prod.czytaj_zst_jsonl(os.path.join(prod.KAT_ART, nazwa)):
            if not wersje.get(a.get("wersja_id")):
                continue
            rekordow += 1
            a["odciski"] = odciski(a.get("tekst"))
            a["tekst"] = None
            po_wersji.setdefault((a.get("akt_skrot"), a["wersja_id"]), []).append(a)
    print("brzmien wczytanych: %d, %.0fs" % (rekordow, time.time() - t0), flush=True)

    licznik = {
        "brzmien_wczytanych": rekordow, "aktow": 0, "jednostek": 0,
        "brzmien_wyroznionych": 0, "brzmien_wyroznionych_odciskiem_produkcyjnym": 0,
        "zmian_wykrytych": 0, "zmian_wykrytych_odciskiem_produkcyjnym": 0,
        "zmian_pozornych_scalonych": 0, "zmian_pozornych_wg_postaci": {},
        "zmian_z_data_dokladna": 0, "zmian_z_przedzialem": 0,
        "zmian_bez_kandydata_nowelizacji": 0, "jednostek_o_jednym_brzmieniu": 0,
        "aktow_bez_eli": 0, "indeksow_gornych_odtworzonych_z_numeracji": 0,
        "jednostek_nierozstrzygalnych": 0, "kolizji_pozornych_scalonych": 0,
        "brzmien_z_luka_materialu": 0, "zmian_roznych_tylko_interpunkcja": 0,
        "zmian_roznych_tylko_wielkosc_liter": 0,
    }

    jednostki = {}
    wystapienia = {}
    bazy_wersji = {}
    numery_wersji = {}
    for (skrot, wersja_id), lista_w in po_wersji.items():
        lista_w.sort(key=lambda a: (a.get("pozycja") is None, a.get("pozycja") or 0))
        licznik["indeksow_gornych_odtworzonych_z_numeracji"] += prod.odtworz_indeksy_gorne(lista_w)
        bazy = set()
        for a in lista_w:
            klucz = (skrot, prod.klucz_jednostki(a))
            jednostki.setdefault(klucz, []).append((wersje[wersja_id]["wersja_od"], wersja_id, a["odciski"]))
            wystapienia.setdefault(klucz + (wersja_id,), []).append(a["odciski"])
            b = prod.baza_numeru(a.get("numer_kanon") or a.get("numer") or "")
            if b:
                bazy.add(int(b))
        bazy_wersji[(skrot, wersja_id)] = max(bazy) if bazy else 0
        numery_wersji[(skrot, wersja_id)] = bazy

    # Kolizja liczona po pełnym odcisku: dwa identyczne wydruki tego samego przepisu
    # w jednej wersji to powtórzenie druku, a nie brzmienie obowiązujące obok odroczonego.
    kolizje = {}
    for (skrot, ozn, wersja_id), lista_odciskow in wystapienia.items():
        if len(lista_odciskow) < 2:
            continue
        if len({o[PELNY] for o in lista_odciskow}) > 1:
            kolizje.setdefault((skrot, ozn), []).append(wersja_id)
        else:
            licznik["kolizji_pozornych_scalonych"] += 1
    licznik["jednostek"] = len(jednostki)

    # Rozszczepienia: klucz z indeksem górnym i klucz płaski, nigdy w jednej wersji.
    pary = []
    for (skrot, ozn), lista in jednostki.items():
        plaski = ozn.replace("^", "")
        if "^" not in ozn or (skrot, plaski) not in jednostki:
            continue
        if {x[1] for x in lista} & {x[1] for x in jednostki[(skrot, plaski)]}:
            continue
        pary.append((skrot, ozn, plaski))
    licznik["par_z_mozliwym_rozszczepieniem"] = len(pary)

    scalone = {}
    rozszczepienia = {}
    for skrot, ozn, plaski in pary:
        gorny_lista = sorted(jednostki[(skrot, ozn)])
        plaski_lista = sorted(jednostki[(skrot, plaski)])
        podstawa = None
        # Dowód pierwszy: brzmienie na styku obu odcinków jest identyczne.
        wczesniejszy, pozniejszy = ((plaski_lista, gorny_lista)
                                    if plaski_lista[0][0] <= gorny_lista[0][0]
                                    else (gorny_lista, plaski_lista))
        if wczesniejszy[-1][0] <= pozniejszy[0][0] and wczesniejszy[-1][2][PELNY] == pozniejszy[0][2][PELNY]:
            podstawa = "tozsamosc brzmienia na styku odcinkow"
        # Dowód drugi: płaski numer przekracza zakres artykułów każdej swojej wersji.
        if not podstawa:
            numer = numer_konca(plaski)
            baza = numer_konca(ozn.split("^")[0])
            if numer and baza:
                poza_zakresem = all(numer > bazy_wersji.get((skrot, w_id), 0)
                                    and baza in numery_wersji.get((skrot, w_id), set())
                                    for _, w_id, _ in plaski_lista)
                if poza_zakresem:
                    podstawa = "numer plaski przekracza zakres artykulow wersji"
        if podstawa and (skrot, ozn) not in kolizje and (skrot, plaski) not in kolizje:
            scalone[(skrot, plaski)] = (ozn, podstawa)
            jednostki[(skrot, ozn)] = sorted(gorny_lista + plaski_lista)
            jednostki.pop((skrot, plaski))
        else:
            rozszczepienia[(skrot, ozn)] = plaski
            rozszczepienia[(skrot, plaski)] = ozn
    licznik["jednostek_rozszczepionych_scalonych"] = len(scalone)
    licznik["jednostek_z_flaga_rozszczepienia"] = len(rozszczepienia)
    licznik["scalen_wg_podstawy"] = {}
    for _, (_, podstawa) in scalone.items():
        licznik["scalen_wg_podstawy"][podstawa] = licznik["scalen_wg_podstawy"].get(podstawa, 0) + 1

    wersji_skrotu = {}
    for w in wersje.values():
        wersji_skrotu[w["skrot"]] = wersji_skrotu.get(w["skrot"], 0) + 1
    skroty_eli = {}
    for skrot in {k[0] for k in jednostki}:
        if skrot_do_eli.get(skrot):
            skroty_eli.setdefault(skrot_do_eli[skrot], []).append(skrot)
    skrot_glowny = {}
    for eli_, skroty in skroty_eli.items():
        glowny = sorted(skroty, key=lambda s_: (-wersji_skrotu.get(s_, 0), s_))[0]
        for s_ in skroty:
            skrot_glowny[s_] = glowny
    licznik["skrotow_zdublowanych_poza_osia"] = sorted(s_ for s_, g in skrot_glowny.items() if s_ != g)
    licznik["brzmien_w_kopiach_skrotu_poza_osia"] = 0

    akty, bez_eli = set(), set()
    plik_nowy = PLIK_CZESC + ".nowy"
    wierszy = 0
    with open(plik_nowy, "w", encoding="utf-8") as wy:
        for (skrot, oznaczenie), lista in jednostki.items():
            akty.add(skrot)
            eli = skrot_do_eli.get(skrot)
            if not eli:
                bez_eli.add(skrot)
            if (skrot, oznaczenie) in kolizje:
                licznik["jednostek_nierozstrzygalnych"] += 1
                wy.write(json.dumps({
                    "rodzaj_rekordu": "jednostka_nierozstrzygalna",
                    "eli_aktu": eli, "skrot": skrot, "jednostka": oznaczenie, "brzmienie_nr": None,
                    "obowiazuje_od": None, "obowiazuje_do": None, "akt_zmieniajacy": [],
                    "zrodlo_daty": "porownanie brzmien: os nie budowana", "pewnosc": "brak",
                    "przedzial_tekstow_jednolitych": None,
                    "wersje_z_dwoma_brzmieniami": sorted(kolizje[(skrot, oznaczenie)]),
                    "powod": "dwa rozne brzmienia tej samej jednostki w jednej wersji aktu (brzmienie obowiazujace i odroczone albo nierozroznialny numer); os nie budowana",
                }, ensure_ascii=False) + "\n")
                wierszy += 1
                continue
            lista.sort()
            grupy = []
            grup_produkcyjnych = 0
            for data_w, wersja_id, odc in lista:
                if grupy and grupy[-1]["odciski"][PELNY] == odc[PELNY]:
                    grupy[-1]["do_wersji"] = (data_w, wersja_id)
                    if grupy[-1]["odciski"][STARY] != odc[STARY]:
                        rodzaj = rodzaj_pozornej(grupy[-1]["odciski"], odc)
                        licznik["zmian_pozornych_scalonych"] += 1
                        licznik["zmian_pozornych_wg_postaci"][rodzaj] = \
                            licznik["zmian_pozornych_wg_postaci"].get(rodzaj, 0) + 1
                        grupy[-1].setdefault("pozorne", {})
                        grupy[-1]["pozorne"][rodzaj] = grupy[-1]["pozorne"].get(rodzaj, 0) + 1
                        grup_produkcyjnych += 1
                else:
                    # Zmiana uznana za prawdziwa. Dwie klasy roznic mierzymy, ale nie
                    # scalamy: przecinek i wielka litera potrafia zmienic tresc normy,
                    # wiec scalenie nalezy do decyzji Operatora, nie do tego biegu.
                    if grupy:
                        poprz = grupy[-1]["odciski"]
                        if poprz[BEZ_INTERPUNKCJI] == odc[BEZ_INTERPUNKCJI]:
                            licznik["zmian_roznych_tylko_interpunkcja"] += 1
                        elif poprz[MALE_LITERY] == odc[MALE_LITERY]:
                            licznik["zmian_roznych_tylko_wielkosc_liter"] += 1
                    grupy.append({"odciski": odc, "od_wersji": (data_w, wersja_id),
                                  "do_wersji": (data_w, wersja_id)})
                    grup_produkcyjnych += 1
            licznik["brzmien_wyroznionych"] += len(grupy)
            licznik["brzmien_wyroznionych_odciskiem_produkcyjnym"] += grup_produkcyjnych
            licznik["zmian_wykrytych_odciskiem_produkcyjnym"] += max(grup_produkcyjnych - 1, 0)
            if len(grupy) == 1:
                licznik["jednostek_o_jednym_brzmieniu"] += 1
            wiersze = []
            for nr, g in enumerate(grupy, start=1):
                data_tj_od = g["od_wersji"][0]
                if nr == 1:
                    poczatek, pewnosc, zrodlo, akt_zm, przedzial = data_tj_od, "srednia", \
                        "porownanie brzmien: pierwszy dostepny tekst jednolity", [], None
                    powod = "brzmienie zastane w najstarszym dostepnym tekscie jednolitym; data zmiany wczesniejsza lub rowna"
                else:
                    poprzednia_tj = grupy[nr - 2]["do_wersji"][0]
                    kandydaci = sorted(d for d in nowelizacje.get(eli, {})
                                       if poprzednia_tj < d <= data_tj_od) if eli else []
                    licznik["zmian_wykrytych"] += 1
                    przedzial = [poprzednia_tj, data_tj_od]
                    powod = None
                    if len(kandydaci) == 1:
                        poczatek = kandydaci[0]
                        akt_zm = nowelizacje[eli][kandydaci[0]]
                        pewnosc = "wysoka"
                        zrodlo = "porownanie brzmien + jedyna nowelizacja w przedziale (ELI)"
                        licznik["zmian_z_data_dokladna"] += 1
                    elif kandydaci:
                        poczatek = data_tj_od
                        akt_zm = sorted({x for d in kandydaci for x in nowelizacje[eli][d]})
                        pewnosc = "srednia"
                        zrodlo = "porownanie brzmien; %d nowelizacji w przedziale" % len(kandydaci)
                        powod = "w przedziale miedzy tekstami jednolitymi jest %d nowelizacji, data dnia zmiany nierozstrzygnieta" % len(kandydaci)
                        licznik["zmian_z_przedzialem"] += 1
                    else:
                        poczatek = data_tj_od
                        akt_zm = []
                        pewnosc = "niska"
                        zrodlo = "porownanie brzmien; brak nowelizacji w przedziale w rejestrze ELI"
                        powod = "tekst przepisu rozni sie miedzy tekstami jednolitymi, a rejestr ELI nie zna nowelizacji w tym przedziale"
                        licznik["zmian_bez_kandydata_nowelizacji"] += 1
                wiersz = {
                    "rodzaj_rekordu": "brzmienie",
                    "eli_aktu": eli,
                    "skrot": skrot,
                    "jednostka": oznaczenie,
                    "brzmienie_nr": nr,
                    "obowiazuje_od": poczatek,
                    "obowiazuje_do": wersje[g["do_wersji"][1]].get("wersja_do"),
                    "akt_zmieniajacy": akt_zm,
                    "zrodlo_daty": zrodlo,
                    "pewnosc": pewnosc,
                    "przedzial_tekstow_jednolitych": przedzial,
                    "odcisk_tresci": g["odciski"][PELNY],
                    "odcisk_produkcyjny": g["odciski"][STARY],
                }
                if g.get("pozorne"):
                    wiersz["zmiany_pozorne_scalone"] = g["pozorne"]
                if powod:
                    wiersz["powod"] = powod
                wiersze.append(wiersz)
            if (skrot, oznaczenie) in rozszczepienia:
                for wiersz in wiersze:
                    wiersz["mozliwe_rozszczepienie_z"] = rozszczepienia[(skrot, oznaczenie)]
            for plaski, (gorny, podstawa) in scalone.items():
                if plaski[0] == skrot and gorny == oznaczenie:
                    for wiersz in wiersze:
                        wiersz["scalono_z"] = plaski[1]
                        wiersz["podstawa_scalenia"] = podstawa
            for poprz, nast in zip(wiersze, wiersze[1:]):
                if poprz["obowiazuje_do"] and poprz["obowiazuje_do"] < nast["obowiazuje_od"]:
                    poprz["luka_materialu"] = [poprz["obowiazuje_do"], nast["obowiazuje_od"]]
                    licznik["brzmien_z_luka_materialu"] += 1
                poprz["obowiazuje_do"] = nast["obowiazuje_od"]
            if skrot_glowny.get(skrot, skrot) != skrot:
                for wiersz in wiersze:
                    wiersz["rodzaj_rekordu"] = "brzmienie_kopia_skrotu"
                    wiersz["skrot_budujacy_os"] = skrot_glowny[skrot]
                licznik["brzmien_w_kopiach_skrotu_poza_osia"] += len(wiersze)
            for wiersz in wiersze:
                wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            wierszy += len(wiersze)

    kontrola = prod.sprawdz_os(plik_nowy)
    licznik["kontrola_osi"] = kontrola
    if kontrola["wierszy"] != wierszy or kontrola["par_z_nakladka"] or kontrola["okresow_pustych_lub_ujemnych"] or kontrola["luk"]:
        raise SystemExit("os niespojna, plik zostaje jako %s: %s" % (plik_nowy, kontrola))
    os.replace(plik_nowy, PLIK_CZESC)
    licznik["aktow"] = len(akty)
    licznik["aktow_bez_eli"] = len(bez_eli)
    licznik["skroty_bez_eli"] = sorted(bez_eli)[:40]
    licznik["sekund"] = round(time.time() - t0, 1)
    with open(PLIK_METRYKA_CZESCI, "w", encoding="utf-8") as f:
        json.dump(licznik, f, ensure_ascii=False, indent=1)
    print(json.dumps(licznik, ensure_ascii=False, indent=1), flush=True)

    # Scalenie obu źródeł dat przepisowych w jeden wykaz — tym samym kodem co produkcja,
    # tylko na nowej części i w katalogu N7-v1.
    scal.KATALOG = KATALOG_V1
    scal.CZESCI = [("eli-U:odnosnik", PLIK_ODNOSNIKI),
                   ("porownanie brzmien tekstow jednolitych", PLIK_CZESC)]
    scal.PLIK_WYNIK = os.path.join(KATALOG_V1, "przepisy-daty-v1.jsonl")
    scal.PLIK_METRYKA = os.path.join(KATALOG_V1, "METRYKA-przepisy-daty-v1.json")
    scal.main()

    poprzednia = json.load(open("/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/"
                                "METRYKA-przepisy-daty-wersje.json", encoding="utf-8"))
    metryka = {
        "wykonano": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "luka": "N7 — os czasu przepisow: pozorne zmiany brzmien, rozszczepienia indeksu gornego, jednostki nierozstrzygalne",
        "wyjscie": {"czesc_wersje": PLIK_CZESC, "wykaz": scal.PLIK_WYNIK},
        "pozorne_zmiany": {
            "zmian_odciskiem_produkcyjnym": licznik["zmian_wykrytych_odciskiem_produkcyjnym"],
            "zmian_po_scaleniu": licznik["zmian_wykrytych"],
            "scalonych": licznik["zmian_pozornych_scalonych"],
            "wg_postaci_zapisu": licznik["zmian_pozornych_wg_postaci"],
            "zmierzone_niescalone_do_decyzji_operatora": {
                "rozne_tylko_interpunkcja": licznik["zmian_roznych_tylko_interpunkcja"],
                "rozne_tylko_wielkosc_liter": licznik["zmian_roznych_tylko_wielkosc_liter"],
            },
            "dokumentacja_luki_N7": 10825,
        },
        "rozszczepienia": {
            "par_wykrytych": licznik["par_z_mozliwym_rozszczepieniem"],
            "scalonych_z_dowodem": licznik["jednostek_rozszczepionych_scalonych"],
            "wg_podstawy": licznik["scalen_wg_podstawy"],
            "jednostek_z_flaga": licznik["jednostek_z_flaga_rozszczepienia"],
        },
        "nierozstrzygalne": {
            "jednostek_po_korekcie": licznik["jednostek_nierozstrzygalnych"],
            "kolizji_pozornych_scalonych": licznik["kolizji_pozornych_scalonych"],
            "przed_korekta": poprzednia.get("jednostek_nierozstrzygalnych"),
        },
        "metryka_czesci_wersje": licznik,
        "metryka_poprzedniej_wersji": poprzednia,
        "sekund": round(time.time() - t0, 1),
    }
    with open(PLIK_METRYKA, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
