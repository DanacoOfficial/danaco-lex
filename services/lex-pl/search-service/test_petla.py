#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testy warunków stopu i rejestru trafień — bez wywołania modelu.

Karmimy pętlę sztucznym strumieniem zdarzeń `stream-json` w takiej postaci,
w jakiej oddaje go `claude -p --output-format stream-json`, i sprawdzamy,
że każdy z pięciu warunków stopu zapada z właściwego powodu.

Uruchomienie: python3 test_petla.py

Danaco Core CRS v1.0.0 / © Danaco Holding Group
"""

import json
import sys
import time

import petla

BUDZET = dict(petla.BUDZET_DOMYSLNY)
MAPA = {"kodeks cywiln": "KC", "kodeks prac": "KP"}

WYNIKI = []


def cicho(*_a, **_k):
    pass


def sesja(fraza="przedawnienie roszczenia", wymiary=None, budzet=None):
    s = petla.Sesja(fraza, dict(budzet or BUDZET), cicho)
    s.wymiary = wymiary if wymiary is not None else [
        {"id": "w1", "nazwa": "przedawnienie roszczenia", "rodzaj": "instytucja",
         "wartosc_rozpoznana": None, "_pokryty": False}]
    return s


def orzeczenie(idn, sygnatura, teza="Teza o przedawnieniu roszczenia."):
    return {"id": idn, "sygnatura": sygnatura, "sad": "Sąd Najwyższy",
            "sad_typ": "SN", "rodzaj": "wyrok", "data_wyroku": "2024-01-01",
            "tytul": "Wyrok", "teza": teza}


def artykul(akt, numer, tekst="Treść przepisu o przedawnieniu roszczenia."):
    return {"akt": akt, "numer": numer, "numer_kanon": numer,
            "jednostka": "art. %s" % numer, "cytat": "art. %s %s" % (numer, akt),
            "tytul": "Terminy", "tekst": tekst, "publikator": "Dz.U."}


def runda(s, ladunek, narzedzie="lex_szukaj", argumenty=None):
    """Jedno pełne wywołanie narzędzia: tool_use + tool_result."""
    uid = "tu_%d" % (s.rundy + 1)
    petla._obsluz_zdarzenie(s, {
        "type": "assistant",
        "message": {"content": [
            {"type": "tool_use", "id": uid,
             "name": "mcp__lex-baza-prawa__" + narzedzie,
             "input": argumenty or {"fraza": "przedawnienie", "limit": 5}}]}},
        CZEKAJACE, MAPA)
    petla._obsluz_zdarzenie(s, {
        "type": "user",
        "message": {"content": [
            {"type": "tool_result", "tool_use_id": uid,
             "content": [{"type": "text",
                          "text": json.dumps(ladunek, ensure_ascii=False)}]}]}},
        CZEKAJACE, MAPA)


CZEKAJACE = {}


def sprawdz(nazwa, warunek, szczegol=""):
    WYNIKI.append((nazwa, bool(warunek), szczegol))
    print("%-6s %-50s %s" % ("ZDANY" if warunek else "OBLANY",
                             nazwa[:50], szczegol))


# ── 1. Rejestr i identyfikatory ─────────────────────────────────────────────

def test_rejestr():
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja()
    runda(s, {"tekstowo": [orzeczenie(2530071, "III CZP 29/16")],
              "scalone": [artykul("Kodeks cywilny", "118")]})
    ident = set(s.rejestr.rekordy)
    sprawdz("rejestr: identyfikatory z kontraktu",
            ident == {"orzeczenie:2530071", "przepis:KC:118"},
            str(sorted(ident)))
    sprawdz("rejestr: rundy policzone", s.rundy == 1, "rundy=%d" % s.rundy)
    sprawdz("rejestr: wywolan szukaj policzone",
            s.zuzycie["wywolan_szukaj"] == 1)

    # Ten sam rekord drugi raz nie jest nowym trafieniem.
    runda(s, {"tekstowo": [orzeczenie(2530071, "III CZP 29/16")]})
    sprawdz("rejestr: duplikat nie dolicza trafienia",
            len(s.rejestr) == 2, "trafien=%d" % len(s.rejestr))

    # Indeks górny: numer_kanon przed numer (kontrakt § 4.1).
    CZEKAJACE = {}
    s2 = sesja()
    runda(s2, {"x": [{"akt": "Kodeks cywilny", "numer": "10291",
                      "numer_kanon": "1029^1", "tekst": "Treść.",
                      "jednostka": "art. 1029(1)"}]})
    sprawdz("rejestr: numer_kanon przed numer",
            "przepis:KC:1029^1" in s2.rejestr.rekordy,
            str(list(s2.rejestr.rekordy)))


# ── 2. Warunki stopu ────────────────────────────────────────────────────────

def test_stop_limit_rund():
    global CZEKAJACE
    CZEKAJACE = {}
    budzet = dict(BUDZET, rundy_maks=6, brak_postepu_rund=99)
    s = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                        "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                        "_pokryty": False}], budzet=budzet)
    powod = None
    for i in range(8):
        runda(s, {"x": [orzeczenie(1000 + i, "I ACa %d/20" % i,
                                   "Teza o czymś innym.")]})
        powod = s.sprawdz_stop()
        if powod:
            break
    sprawdz("stop: limit_rund po 6 rundach",
            powod == "limit_rund" and s.rundy == 6,
            "powod=%s rundy=%d" % (powod, s.rundy))
    sprawdz("stop: limit_rund ma tekst dla uzytkownika",
            "6 rundach" in s.powod_tekst("limit_rund"),
            s.powod_tekst("limit_rund"))


def test_stop_zlozone_10_rund():
    global CZEKAJACE
    CZEKAJACE = {}
    budzet = dict(BUDZET, brak_postepu_rund=99)
    s = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                        "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                        "_pokryty": False}], budzet=budzet)
    s.zlozone = True
    s.rund_maks = budzet["rundy_maks_zlozone"]
    powod = None
    for i in range(12):
        runda(s, {"x": [orzeczenie(2000 + i, "II ACa %d/20" % i,
                                   "Teza o czymś innym.")]})
        powod = s.sprawdz_stop()
        if powod:
            break
    sprawdz("stop: zapytanie zlozone dostaje 10 rund",
            powod == "limit_rund" and s.rundy == 10,
            "powod=%s rundy=%d" % (powod, s.rundy))


def test_stop_brak_postepu():
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                        "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                        "_pokryty": False}])
    runda(s, {"x": [orzeczenie(3001, "I ACa 1/20", "Teza o czymś innym.")]})
    sprawdz("stop: po rundzie z nowym trafieniem brak stopu",
            s.sprawdz_stop() is None, "powod=%s" % s.sprawdz_stop())
    runda(s, {"x": []})
    sprawdz("stop: jedna runda bez postepu jeszcze nie konczy",
            s.sprawdz_stop() is None, "bez_postepu=%d" % s.rundy_bez_postepu)
    runda(s, {"x": []})
    sprawdz("stop: brak_postepu po dwoch rundach bez nowych trafien",
            s.sprawdz_stop() == "brak_postepu",
            "powod=%s bez_postepu=%d" % (s.sprawdz_stop(),
                                         s.rundy_bez_postepu))


def test_stop_pokrycie():
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja(wymiary=[
        {"id": "w1", "nazwa": "przedawnienie roszczenia", "rodzaj":
         "instytucja", "wartosc_rozpoznana": None, "_pokryty": False},
        {"id": "w2", "nazwa": "wypowiedzenie umowy o pracę", "rodzaj":
         "czynnosc", "wartosc_rozpoznana": None, "_pokryty": False}])
    runda(s, {"x": [orzeczenie(4001, "I ACa 5/20",
                               "Teza o przedawnieniu roszczenia majątkowego.")]})
    sprawdz("stop: jeden watek pokryty to jeszcze nie komplet",
            s.sprawdz_stop() is None,
            "pokryte=%s" % [w["id"] for w in s.wymiary if w.get("_pokryty")])
    runda(s, {"x": [artykul("Kodeks pracy", "30",
                            "Wypowiedzenie umowy o pracę następuje...")]})
    sprawdz("stop: pokrycie wszystkich watkow konczy biegu",
            s.sprawdz_stop() == "pokrycie",
            "powod=%s" % s.sprawdz_stop())
    sprawdz("stop: pokrycie ma tekst o komplecie",
            "każdy rozpoznany wątek" in s.powod_tekst("pokrycie"),
            s.powod_tekst("pokrycie"))


def test_stop_budzet():
    global CZEKAJACE
    CZEKAJACE = {}
    budzet = dict(BUDZET, wywolan_szukaj_maks=3, rundy_maks=99,
                  brak_postepu_rund=99)
    s = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                        "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                        "_pokryty": False}], budzet=budzet)
    powod = None
    for i in range(5):
        runda(s, {"x": [orzeczenie(5000 + i, "III ACa %d/20" % i,
                                   "Teza o czymś innym.")]})
        powod = s.sprawdz_stop()
        if powod:
            break
    sprawdz("stop: budzet po wyczerpaniu wywolan szukaj",
            powod == "budzet" and s.zuzycie["wywolan_szukaj"] == 3,
            "powod=%s wywolan=%d" % (powod, s.zuzycie["wywolan_szukaj"]))

    # Druga droga do tego samego powodu: koszt z pola total_cost_usd.
    CZEKAJACE = {}
    s2 = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                         "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                         "_pokryty": False}],
               budzet=dict(BUDZET, max_budget_usd=0.10, brak_postepu_rund=99))
    runda(s2, {"x": [orzeczenie(6001, "I ACa 9/20", "Teza o czymś innym.")]})
    petla._obsluz_zdarzenie(s2, {"type": "result", "total_cost_usd": 0.42,
                                 "usage": {"input_tokens": 100,
                                           "output_tokens": 20}},
                            CZEKAJACE, MAPA)
    sprawdz("stop: budzet po przekroczeniu kosztu",
            s2.sprawdz_stop() == "budzet",
            "koszt=%.2f powod=%s" % (s2.zuzycie["koszt_usd"],
                                     s2.sprawdz_stop()))


def test_stop_limit_czasu():
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                        "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                        "_pokryty": False}],
              budzet=dict(BUDZET, czas_calkowity_s=1, brak_postepu_rund=99))
    runda(s, {"x": [orzeczenie(7001, "I ACa 3/20", "Teza o czymś innym.")]})
    sprawdz("stop: przed uplywem czasu brak stopu",
            s.sprawdz_stop() is None)
    time.sleep(1.2)
    sprawdz("stop: limit_czasu po przekroczeniu",
            s.sprawdz_stop() == "limit_czasu", "powod=%s" % s.sprawdz_stop())
    sprawdz("stop: limit_czasu ma tekst z sekundami",
            " s (limit 1 s)" in s.powod_tekst("limit_czasu"),
            s.powod_tekst("limit_czasu"))


def test_podstawa_czasu():
    """Budżet czasu liczy się od startu PRZESZUKIWANIA, nie od utworzenia
    sesji. Inaczej rozbiór zjada całą pętlę rund — zmierzone 05.09:
    rozbiór 94 s przy limicie 90 s dawał `rund_wykonanych: 0`."""
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja(wymiary=[{"id": "w1", "nazwa": "zupełnie inne zagadnienie",
                        "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                        "_pokryty": False}],
              budzet=dict(BUDZET, czas_calkowity_s=30, brak_postepu_rund=99))
    # Sesja stoi od 40 s (dlugi rozbior), przeszukiwanie dopiero rusza.
    s.start = time.time() - 40
    sprawdz("czas: przed startem przeszukiwania stop juz by zapadl",
            s.sprawdz_stop() == "limit_czasu",
            "bez podstawy przeszukiwania: %s" % s.sprawdz_stop())
    s.start_przeszukiwania = time.time()
    runda(s, {"x": [orzeczenie(9001, "I ACa 8/20", "Teza o czymś innym.")]})
    sprawdz("czas: po starcie przeszukiwania rundy maja swoj budzet",
            s.sprawdz_stop() is None,
            "sesja=%.0fs przeszukiwanie=%.0fs powod=%s"
            % (s.uplynelo_sesji(), s.uplynelo(), s.sprawdz_stop()))
    s.zakoncz("pokrycie")
    koniec = s.ramki[-1]
    sprawdz("czas: zakonczono rozdziela czas tury i czas przeszukiwania",
            koniec["czas_calkowity_ms"] > 39000 and
            koniec["czas_przeszukiwania_ms"] < 5000,
            "tura=%dms przeszukiwanie=%dms"
            % (koniec["czas_calkowity_ms"], koniec["czas_przeszukiwania_ms"]))


# ── 3. Ramki strumienia ─────────────────────────────────────────────────────

def test_ramki():
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja()
    runda(s, {"tekstowo": [orzeczenie(8001, "I ACa 4/20")],
              "scalone": [artykul("Kodeks cywilny", "118")]})
    typy = [r["typ"] for r in s.ramki]
    sprawdz("ramki: postep_wyszukiwania wyemitowany",
            "lex.postep_wyszukiwania" in typy, str(typy))
    sprawdz("ramki: trafienia_czastkowe osobno na repozytorium",
            typy.count("lex.trafienia_czastkowe") == 2, str(typy))
    numery = [r["nr"] for r in s.ramki]
    sprawdz("ramki: numeracja ciagla i rosnaca",
            numery == list(range(1, len(numery) + 1)), str(numery))
    czastkowe = [r for r in s.ramki if r["typ"] == "lex.trafienia_czastkowe"]
    sprawdz("ramki: liczba_wszystkich nie podstawia dlugosci tablicy",
            all(r["liczba_wszystkich_w_repozytorium"] is None
                for r in czastkowe),
            str([r["liczba_wszystkich_w_repozytorium"] for r in czastkowe]))
    sprawdz("ramki: zakres_liczby oznaczony jako okno",
            all(r["zakres_liczby"] == "okno" for r in czastkowe))
    postep = [r for r in s.ramki if r["typ"] == "lex.postep_wyszukiwania"][0]
    sprawdz("ramki: opis rundy w postaci 'runda N/M'",
            postep["opis"].startswith("runda 1/6"), postep["opis"])

    s.zakoncz("pokrycie")
    koniec = s.ramki[-1]
    sprawdz("ramki: zakonczono niesie powod i tekst",
            koniec["typ"] == "lex.zakonczono" and
            koniec["powod"] == "pokrycie" and koniec["powod_tekst"],
            koniec.get("powod_tekst", ""))
    sprawdz("ramki: zakonczono niesie zuzycie i wykaz zapytan",
            "zuzycie" in koniec and len(koniec["zapytania_wykonane"]) == 1)
    sprawdz("ramki: rejestr zamrozony po zakonczeniu",
            s.rejestr.zamrozony and
            not s.rejestr.dodaj({"identyfikator_stabilny": "orzeczenie:1",
                                 "repozytorium": "orzecznictwo"}))


# ── 4. Bramka progowa dopytania ─────────────────────────────────────────────

def test_bramka_pytania():
    s = sesja()
    dobre = {"tresc": "Czy chodzi o umowę o dzieło, czy zlecenia?",
             "opcje": [{"wartosc": "dzielo", "etykieta": "o dzieło",
                        "skutek": "zawęzi do przepisu o terminie dwuletnim"},
                       {"wartosc": "zlecenie", "etykieta": "zlecenia",
                        "skutek": "zawęzi do przepisu o usługach"}],
             "czym_zmienia": "rozdziela dwa różne przepisy i dwa zbiory"}
    sprawdz("pytanie: poprawne przechodzi",
            petla._pytanie_dopuszczalne(s, dobre))

    sprawdz("pytanie: jedna opcja odrzucona",
            not petla._pytanie_dopuszczalne(
                s, dict(dobre, opcje=dobre["opcje"][:1])))
    sprawdz("pytanie: piec opcji odrzucone",
            not petla._pytanie_dopuszczalne(
                s, dict(dobre, opcje=dobre["opcje"] * 3)))
    sprawdz("pytanie: bez czym_zmienia odrzucone",
            not petla._pytanie_dopuszczalne(s, dict(dobre, czym_zmienia="")))
    sprawdz("pytanie: opcja bez skutku odrzucona",
            not petla._pytanie_dopuszczalne(
                s, dict(dobre, opcje=[dict(dobre["opcje"][0], skutek=""),
                                      dobre["opcje"][1]])))
    s.pytan_sesja = 2
    sprawdz("pytanie: trzecie w sesji odrzucone (limit 2)",
            not petla._pytanie_dopuszczalne(s, dobre))


# ── 5. Materiał dla modelu ──────────────────────────────────────────────────

def test_material():
    global CZEKAJACE
    CZEKAJACE = {}
    s = sesja()
    dlugi = "A" * 5000
    runda(s, {"x": [artykul("Kodeks cywilny", "118", dlugi)]})
    material, niepelny = petla._material_dla_modelu(s)
    sprawdz("material: przepis idzie w calosci, bez ucinania",
            dlugi in material and not niepelny,
            "znakow=%d" % len(material))
    sprawdz("material: identyfikator stoi przy tresci",
            "[przepis:KC:118]" in material)

    # Budżet zbyt mały: pomijamy CAŁE jednostki i mówimy o tym — nigdy
    # nie ucinamy pojedynczej jednostki w połowie.
    CZEKAJACE = {}
    s2 = sesja(budzet=dict(BUDZET, tokeny_material_maks=2000))
    runda(s2, {"x": [artykul("Kodeks cywilny", "118", dlugi),
                     artykul("Kodeks cywilny", "119", dlugi)]})
    material2, niepelny2 = petla._material_dla_modelu(s2)
    sprawdz("material: przy braku budzetu material_niepelny=true",
            niepelny2, "niepelny=%s" % niepelny2)
    sprawdz("material: zadna jednostka nie jest ucieta w polowie",
            material2.count("A" * 5000) == material2.count("[przepis:KC:1"),
            "pelnych=%d blokow=%d" % (material2.count("A" * 5000),
                                      material2.count("[przepis:KC:1")))


def main():
    for test in (test_rejestr, test_stop_limit_rund, test_stop_zlozone_10_rund,
                 test_stop_brak_postepu, test_stop_pokrycie, test_stop_budzet,
                 test_stop_limit_czasu, test_podstawa_czasu,
                 test_ramki, test_bramka_pytania,
                 test_material):
        print("\n== %s" % test.__name__)
        test()
    zdane = sum(1 for _, ok, _ in WYNIKI if ok)
    print("\n" + "-" * 72)
    print("ZDANE %d / %d" % (zdane, len(WYNIKI)))
    oblane = [n for n, ok, _ in WYNIKI if not ok]
    if oblane:
        print("OBLANE: %s" % "; ".join(oblane))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
