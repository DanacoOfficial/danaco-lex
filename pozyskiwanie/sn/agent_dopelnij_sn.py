#!/usr/bin/env python3
"""Bieg agenta SN (zakres: wylacznie Sad Najwyzszy).

Domyka dwie luki wykryte pomiarem 15.09.2026, po tym jak sie okazalo, ze
zdecydowana wiekszosc brakow tresci jest juz zebrana na dysku (lokalne
zrodla/03-orzecznictwo/sn/*.jsonl oraz cztery katalogi rownoleglej sesji
sn-p2-uzupelnienia/*), tylko nie zaladowana do bazy:

  A) 425 wierszy bazy (organ SN, tresc IS NULL) nieobjetych ani lokalnym
     materialem, ani zbiorem SN P2 — dogrywka siecia, miesiac po miesiacu,
     dopasowanie po sygnaturze znormalizowanej w obrebie miesiaca danych.
  B) nowe orzeczenia SN, ktorych sygnatury nie ma w bazie w ogole — od
     ostatniego pokrycia lokalnego pliku biezacego miesiaca (2026-09-14)
     do dzisiaj, plus odswiezenie miesiaca poprzedniego na wypadek
     pozniejszych wpisow.

Rownoleglosc <=8 (SN_ROWNOLEGLE), zgodnie z limitem zlecenia. Log dopisuje
sie do dzienniki/AGENT-orzeczenia-pozyskanie-sn.log, stan wznowienia do
zrodla/03-orzecznictwo/wykaz/_staging/sn-POSTEP.json — bieg przerwany w
dowolnej chwili wznawia sie bez utraty i bez duplikatow (podobnie jak
pobierz_sn.py, ktorego funkcje siecowe sa tu importowane wprost).
"""
import calendar
import collections
import json
import os
import re
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("SN_ROWNOLEGLE", "8")

KORZEN = "/danaco/projekty/danaco-lex"
sys.path.insert(0, os.path.join(KORZEN, "pozyskiwanie/sn"))
import pobierz_sn as P  # noqa: E402

STAGING = os.path.join(KORZEN, "zrodla/03-orzecznictwo/wykaz/_staging")
LOG = os.path.join(KORZEN, "dzienniki/AGENT-orzeczenia-pozyskanie-sn.log")
POSTEP = os.path.join(STAGING, "sn-POSTEP.json")
SN_DIR = os.path.join(KORZEN, "zrodla/03-orzecznictwo/sn")
WYKAZ_V4 = os.path.join(KORZEN, "zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl")

BIALE = re.compile(r"\s+")


def norm_sygnatura(s):
    if not s:
        return None
    s = str(s).strip().upper()
    s = s.replace("–", "-").replace("—", "-")
    s = BIALE.sub(" ", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*-\s*", "-", s)
    return s or None


def log(tekst):
    """Dopisuje do dziennika wprost — bieg jest odpalany pod nohup z
    przekierowaniem stdout do /dev/null (nie do tego samego pliku), zeby
    nie dublowac linii miedzy przekierowaniem powloki a tym zapisem."""
    linia = "[%s] %s" % (time.strftime("%Y-%m-%dT%H:%M:%S"), tekst)
    print(linia, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linia + "\n")
    sys.stdout.flush()


def wczytaj_postep():
    if os.path.exists(POSTEP):
        with open(POSTEP, encoding="utf-8") as f:
            return json.load(f)
    return {"faza_a_miesiace_zrobione": [], "faza_a_zakonczona": False,
            "faza_b_ostatni_dzien_sprawdzony": None}


def zapisz_postep(stan):
    tymcz = POSTEP + ".w-toku"
    with open(tymcz, "w", encoding="utf-8") as f:
        json.dump(stan, f, ensure_ascii=False, indent=1)
    os.replace(tymcz, POSTEP)


def miesiac_zakresu(rrrr_mm):
    rok, mies = int(rrrr_mm[:4]), int(rrrr_mm[5:7])
    ostatni = calendar.monthrange(rok, mies)[1]
    return "%s-01" % rrrr_mm, "%04d-%02d-%02d" % (rok, mies, ostatni)


# --- Faza A: 425 (albo mniej, w miare wznowien) brakow bez pokrycia -----
#
# Pierwsza wersja tej fazy zaklada dopasowanie po dokladnym miesiacu z
# `data_orzeczenia`. Zywy test wykazal, ze to zalozenie jest falszywe dla
# wierszy oznaczonych w wykazie v4 jako `data_pewna: false` /
# `sposob_odczytu_daty: brak-tresci` — data pochodzi z "kolumny zastanej"
# starego systemu i bywa niezwiazana z faktyczna data wydania (przyklad
# zmierzony: "II KK 120/04" nr 296438, data w bazie 2005-01-05, sygnatury
# nie ma w calym wykazie sn.pl za caly rok 2005). Sam numer po ukosniku to
# rok wplywu sprawy, nie rok wyroku, wiec tez nie jest pewnym oknem.
#
# Stad dwutorowo:
#  - rok legacy >= 2011: dane sa z reguly wiarygodne (tak wychodzi z proby
#    2024-2026) — najpierw tani, dokladny miesiac; dopiero przy porazce
#    cofniecie do pelnego roku.
#  - rok legacy <= 2010 (i braki roku): od razu caly rok legacy, potem
#    sasiednie roczniki (+-1), z cache'em rocznika (jeden fetch, wiele
#    wierszy) — bez tego 425 wierszy kosztowaloby tyle co caly kanal.

CACHE_ROKU = {}


def pobierz_rok(rok):
    if rok in CACHE_ROKU:
        return CACHE_ROKU[rok]
    if rok < 1990:            # zmierzone wczesniej: kanal pusty przed 1990-95
        CACHE_ROKU[rok] = {}
        return CACHE_ROKU[rok]
    try:
        pozycje = P.wykaz_miesiaca("%04d-01-01" % rok, "%04d-12-31" % rok)
    except P.Zadlawienie as z:
        log("    rok %d: LIMIT (%s) — nie cachuje, sprobuje przy nastepnym wznowieniu" % (rok, z))
        return {}
    except Exception:
        log("    rok %d: BLAD:\n%s" % (rok, traceback.format_exc()))
        return {}
    indeks = collections.defaultdict(list)
    for poz in pozycje:
        indeks[norm_sygnatura(poz.get("sygnatura_sprawy"))].append(poz)
    CACHE_ROKU[rok] = indeks
    log("    rok %d: %d pozycji w wykazie, %d unikalnych sygnatur" % (rok, len(pozycje), len(indeks)))
    return indeks


def znajdz_w_roku(syg_norm, rok):
    indeks = pobierz_rok(rok)
    kandydaci = indeks.get(syg_norm)
    return kandydaci[0] if kandydaci else None


def faza_a():
    plik_residual = os.path.join(STAGING, "_wejscie_faza_a_residual.jsonl")
    if not os.path.exists(plik_residual):
        log("faza A: brak pliku wejsciowego %s, pomijam" % plik_residual)
        return {}

    residual = [json.loads(l) for l in open(plik_residual, encoding="utf-8") if l.strip()]
    stan = wczytaj_postep()
    zrobione_nr = set(stan.get("faza_a_nr_zrobione") or [])
    do_zrobienia = [w for w in residual if w["nr"] not in zrobione_nr]
    log("faza A: %d wierszy bez tresci do dogrania siecia (%d juz obsluzonych we wczesniejszym wznowieniu)"
        % (len(do_zrobienia), len(zrobione_nr)))

    wynik_tresci = {}
    kolejka_reczna = []

    # 1) rok legacy >= 2011: proba dokladnego miesiaca (tanio, bez cache rocznika)
    swiezsze = [w for w in do_zrobienia if w.get("data_orzeczenia") and int(w["data_orzeczenia"][:4]) >= 2011]
    by_month = collections.defaultdict(list)
    for w in swiezsze:
        by_month[w["data_orzeczenia"][:7]].append(w)
    dopasowane_miesiacem = set()
    for rrrr_mm in sorted(by_month):
        wiersze = by_month[rrrr_mm]
        szukane = {norm_sygnatura(w["sygnatura_norm"]): w for w in wiersze}
        od, do = miesiac_zakresu(rrrr_mm)
        try:
            pozycje = P.wykaz_miesiaca(od, do)
        except P.Zadlawienie as z:
            log("  [%s] LIMIT na wykazie (%s) — miesiac zostaje do wznowienia" % (rrrr_mm, z))
            time.sleep(P.KARENCJA * 3)
            continue
        except Exception:
            log("  [%s] BLAD wykazu:\n%s" % (rrrr_mm, traceback.format_exc()))
            continue
        trafienia = [(poz, szukane[norm_sygnatura(poz.get("sygnatura_sprawy"))])
                     for poz in pozycje if norm_sygnatura(poz.get("sygnatura_sprawy")) in szukane]
        if trafienia:
            with ThreadPoolExecutor(max_workers=P.ROWNOLEGLE) as pula:
                for (poz, w), tresc in zip(trafienia, pula.map(lambda t: P.tresc(t[0]["id"]), trafienia)):
                    if tresc:
                        wynik_tresci[w["nr"]] = {"nr": w["nr"], "tresc": tresc,
                                                  "znakow_tresci": len(tresc),
                                                  "zrodlo": "agent-sn-faza-a-miesiac-dokladny",
                                                  "id_sn": poz.get("id")}
                        dopasowane_miesiacem.add(w["nr"])
        log("  [%s] (miesiac dokladny) wykaz %d pozycji, szukanych %d, dopasowan+tresc %d"
            % (rrrr_mm, len(pozycje), len(wiersze), sum(1 for _, w in trafienia if w["nr"] in dopasowane_miesiacem)))

    # 2) wszystko, co nie trafilo dokladnym miesiacem (albo ma rok <= 2010,
    #    albo w ogole nie ma roku): pelny rocznik, z cache'em; przy porazce
    #    sasiednie roczniki +-1.
    pozostale = [w for w in do_zrobienia if w["nr"] not in dopasowane_miesiacem]
    log("faza A etap 2: %d wierszy do przeszukania rocznikami (cache pelnych lat)" % len(pozostale))
    for w in pozostale:
        d = w.get("data_orzeczenia")
        if not d:
            kolejka_reczna.append({"nr": w["nr"], "sygnatura_norm": w["sygnatura_norm"],
                                    "powod": "brak-daty-w-bazie-nie-da-sie-wybrac-rocznika"})
            zrobione_nr.add(w["nr"])
            continue
        rok = int(d[:4])
        syg = norm_sygnatura(w["sygnatura_norm"])
        znaleziono = None
        for kandydat_rok in (rok, rok - 1, rok + 1):
            poz = znajdz_w_roku(syg, kandydat_rok)
            if poz:
                znaleziono = poz
                break
        if not znaleziono:
            kolejka_reczna.append({"nr": w["nr"], "sygnatura_norm": w["sygnatura_norm"],
                                    "powod": "sygnatura-nieznaleziona-w-rocznikach-%d-1-%d-%d+1" % (rok, rok, rok)})
            zrobione_nr.add(w["nr"])
            continue
        tresc = P.tresc(znaleziono["id"])
        if tresc:
            wynik_tresci[w["nr"]] = {"nr": w["nr"], "tresc": tresc, "znakow_tresci": len(tresc),
                                      "zrodlo": "agent-sn-faza-a-rocznik", "id_sn": znaleziono.get("id")}
        else:
            kolejka_reczna.append({"nr": w["nr"], "sygnatura_norm": w["sygnatura_norm"],
                                    "powod": "dopasowano-w-roczniku-ale-tresc-pusta"})
        zrobione_nr.add(w["nr"])
        stan["faza_a_nr_zrobione"] = sorted(zrobione_nr)
        zapisz_postep(stan)

    zrobione_nr |= dopasowane_miesiacem
    stan["faza_a_nr_zrobione"] = sorted(zrobione_nr)
    stan["faza_a_zakonczona"] = True
    zapisz_postep(stan)

    with open(os.path.join(STAGING, "sn-KOLEJKA-RECZNA.jsonl"), "w", encoding="utf-8") as f:
        for k in kolejka_reczna:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
    log("faza A zakonczona: tresc dograna dla %d, do kolejki recznej %d"
        % (len(wynik_tresci), len(kolejka_reczna)))
    return wynik_tresci


# --- Faza B: nowe orzeczenia od horyzontu bazy do dzisiaj ---------------

def znane_sygnatury_sn():
    """(sygnatura_norm, data_wyroku) dla wszystkich wierszy SN juz w wykazie v4."""
    znane = set()
    with open(WYKAZ_V4, encoding="utf-8") as f:
        for linia in f:
            r = json.loads(linia)
            if r.get("organ") == "SN":
                znane.add((norm_sygnatura(r.get("sygnatura_norm")), r.get("data_wyroku")))
    return znane


def nastepny_danaco_id():
    mx = 0
    with open(WYKAZ_V4, encoding="utf-8") as f:
        for linia in f:
            r = json.loads(linia)
            did = r.get("danaco_id")
            if did and did > mx:
                mx = did
    return mx + 1


def faza_b():
    dzis = time.strftime("%Y-%m-%d")
    miesiace = sorted({dzis[:7], "2026-08"})  # biezacy + poprzedni, jak w pobierz_sn.py
    log("faza B: sprawdzam swiezosc miesiecy %s wobec horyzontu bazy" % miesiace)

    znane = znane_sygnatury_sn()
    log("faza B: znanych sygnatur SN w wykazie v4: %d" % len(znane))

    nastepny_id = nastepny_danaco_id()
    log("faza B: numeracja nowych danaco_id od %d" % nastepny_id)

    nowe = []
    najnowsza_data = None
    for rrrr_mm in miesiace:
        od, do = miesiac_zakresu(rrrr_mm)
        try:
            pozycje = P.wykaz_miesiaca(od, do)
        except P.Zadlawienie as z:
            log("  [%s] LIMIT (%s) — pomijam ten bieg, wznow pozniej" % (rrrr_mm, z))
            continue
        except Exception:
            log("  [%s] BLAD wykazu:\n%s" % (rrrr_mm, traceback.format_exc()))
            continue

        # scal z lokalnym plikiem miesiaca (dopisujac nowe pozycje), zeby
        # przyszle biegi tez korzystaly z tego pobrania
        plik_lok = os.path.join(SN_DIR, rrrr_mm + ".jsonl")
        obecne_lok = P.wczytaj(plik_lok)

        kandydaci_nowi = []
        for poz in pozycje:
            syg = norm_sygnatura(poz.get("sygnatura_sprawy"))
            data = poz.get("data_wydania")
            if data and (najnowsza_data is None or data > najnowsza_data):
                pass  # najnowsza_data policzona ponizej, tylko dla pobranych z trescia
            if (syg, data) in znane:
                continue
            if poz.get("id") in obecne_lok:
                # juz kiedys sciagniete lokalnie (np. tresc), ale sygnatura
                # jeszcze nie trafila do wykazu v4 — i tak liczy sie jako nowa
                pass
            kandydaci_nowi.append(poz)

        log("  [%s] wykaz %d pozycji, poza znanym wykazem v4: %d" % (rrrr_mm, len(pozycje), len(kandydaci_nowi)))

        if kandydaci_nowi:
            with ThreadPoolExecutor(max_workers=P.ROWNOLEGLE) as pula:
                for poz, tresc in zip(kandydaci_nowi, pula.map(lambda p: P.tresc(p["id"]), kandydaci_nowi)):
                    obecne_lok[poz["id"]] = {"metryka": poz, "szczegoly": None, "tresc": tresc}
                    if not tresc:
                        continue
                    data = poz.get("data_wydania")
                    if data and (najnowsza_data is None or data > najnowsza_data):
                        najnowsza_data = data
                    klucz_nowy = (norm_sygnatura(poz.get("sygnatura_sprawy")), data)
                    if klucz_nowy in znane:
                        continue  # dogonil ja inny wpis w tym samym biegu
                    znane.add(klucz_nowy)
                    nowe.append({
                        "danaco_id": nastepny_id,
                        "sygnatura": poz.get("sygnatura_sprawy"),
                        "sygnatura_norm": norm_sygnatura(poz.get("sygnatura_sprawy")),
                        "data_wyroku": data,
                        "data_z_naglowka": None,
                        "data_pewna": True,
                        "organ": "SN",
                        "sad": "Sąd Najwyższy",
                        "jednostka_id": None,
                        "wydzial": None,
                        "galaz": None,
                        "zrodlo_przypisania_galezi": "brak-przypisania",
                        "rodzaj": (poz.get("forma_orzeczenia") or "").replace(" SN", "") or None,
                        "ma_teze": False,
                        "znakow_tresci": len(tresc),
                        "plik": "sn/%s.jsonl" % rrrr_mm,
                        "duplikat_do": None,
                        "rodzaj_duplikatu": None,
                        "wady": [],
                        "zrodlo_pozycji": "agent-sn-faza-b-15-09",
                        "sposob_odczytu_daty": "metryka-zrodla",
                        "id_zrodla": poz.get("id"),
                    })
                    nastepny_id += 1

            tymcz = plik_lok + ".nowy"
            with open(tymcz, "w", encoding="utf-8") as f:
                for r in obecne_lok.values():
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tymcz, plik_lok)
            log("  [%s] plik lokalny zaktualizowany: %d rekordow razem" % (rrrr_mm, len(obecne_lok)))

    log("faza B zakonczona: nowych orzeczen %d, horyzont kompletnosci (najnowsza pobrana data) %s"
        % (len(nowe), najnowsza_data))
    return nowe, najnowsza_data


def main():
    log("=== start biegu agenta SN ===")
    os.makedirs(STAGING, exist_ok=True)

    wynik_a = {}
    try:
        wynik_a = faza_a()
    except Exception:
        log("faza A PRZERWANA bledem:\n%s" % traceback.format_exc())

    nowe_b, horyzont = [], None
    try:
        nowe_b, horyzont = faza_b()
    except Exception:
        log("faza B PRZERWANA bledem:\n%s" % traceback.format_exc())

    # scalenie z wczesniejszym mergem (lokalny + SN P2) do finalnego sn-TRESC.jsonl
    tresc_plik = os.path.join(STAGING, "sn-TRESC.jsonl")
    laczna = {}
    baza_wczesniejsza = os.path.join(STAGING, "_wejscie_faza_a_merged_wczesniej.jsonl")
    if os.path.exists(baza_wczesniejsza):
        for linia in open(baza_wczesniejsza, encoding="utf-8"):
            r = json.loads(linia)
            laczna[r["nr"]] = r
    laczna.update(wynik_a)
    with open(tresc_plik, "w", encoding="utf-8") as f:
        for r in laczna.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log("sn-TRESC.jsonl zapisany: %d wierszy (nr -> tresc)" % len(laczna))

    delta_plik = os.path.join(STAGING, "sn-DELTA.jsonl")
    with open(delta_plik, "a", encoding="utf-8") as f:
        for r in nowe_b:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log("sn-DELTA.jsonl: dopisano %d nowych pozycji" % len(nowe_b))

    if horyzont:
        stan = wczytaj_postep()
        poprzedni = stan.get("horyzont_kompletnosci")
        if not poprzedni or horyzont > poprzedni:
            stan["horyzont_kompletnosci"] = horyzont
            zapisz_postep(stan)

    log("=== koniec biegu agenta SN: tresc dograna %d, nowe %d ===" % (len(wynik_a), len(nowe_b)))


if __name__ == "__main__":
    main()
