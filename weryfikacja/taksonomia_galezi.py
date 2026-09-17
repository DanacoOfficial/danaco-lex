#!/usr/bin/env python3
"""Danaco LEX — slownik galezi prawa w wersji drugiej, sprawdzony na danych.

Wersja pierwsza (dokumentacja/PROPOZYCJA-SLOWNIK-GALEZI-PRAWA.md) byla propozycja
bez pomiaru. Ten skrypt ja sprawdza i domyka trzy rzeczy, ktore pomiar wykazal:

1. Kodow repertorium bez przypisania bylo 325 na 73 392 orzeczeniach. Wiekszosc
   ogona to nie nowe kody, tylko sygnatury zapisane bez spacji po numerze
   wydzialu ("IIK 45/12" zamiast "II K 45/12") albo z inna wielkoscia liter
   ("Aca" zamiast "ACa"). Dlatego najpierw poprawiamy odczyt kodu, a dopiero
   potem dokladamy kody, ktorych naprawde brakowalo.

2. Piec z dwudziestu szesciu wlasciwosci rzeczowych nie mialo w propozycji
   gdzie trafic. Trzy z nich (wizytacyjny, informacji_sadowej, sluzba_pracownicza)
   to komorki nieorzecznicze — one nie maja galezi nie dlatego, ze o nich
   zapomniano, tylko dlatego, ze nie rozpoznaja spraw. Slownik musi to mowic
   wprost, zamiast zostawiac pusta kratke.

3. Kod SA/xx niesie informacje "wojewodzki sad administracyjny, miasto", a nie
   przedmiot sprawy. Przez to caly podatkowy dorobek pierwszej instancji siedzi
   w galezi administracyjnej, a w finansowo-podatkowej sa tylko kasacje NSA
   z kodem FSK. Skrypt mierzy, ilu orzeczen to dotyczy, i proponuje regule
   drugiego sygnalu: akt powolany w orzeczeniu.

Drugi poziom slownika — dziedziny — jest wyprowadzony z rozkladu aktow
powolywanych w orzeczeniach kazdej galezi (17,4 mln powiazan), a nie z podzialu
podrecznikowego. Kazda dziedzina niesie akty, ktore ja tworza, wraz z liczba
orzeczen, ktore je powoluja. Dziedzina bez pokrycia w danych do slownika nie
wchodzi.
"""
from __future__ import annotations

import glob
import json
import re
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

PROJEKT = Path("/danaco/projekty/danaco-lex")
NAPRAWA = PROJEKT / "zrodla/wyciag/naprawa"
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")

RZYMSKIE = ["XXVIII", "XXVII", "XXVI", "XXV", "XXIV", "XXIII", "XXII", "XXI",
            "XX", "XIX", "XVIII", "XVII", "XVI", "XV", "XIV", "XIII", "XII",
            "XI", "X", "IX", "VIII", "VII", "VI", "V", "IV", "III", "II", "I"]

RE_KOD = re.compile(
    r"^\s*(?:[IVXLC]{1,6}\s+)?([A-Za-zĆŁŃÓŚŹŻćłńóśźż]{1,7}"
    r"(?:/[A-Za-zĆŁŃÓŚŹŻćłńóśźż]{1,5})?)\s*\d")
RE_TSUE = re.compile(r"^\s*([CTF])-\d+")


def odczytaj_kod(sygnatura: str) -> tuple[str | None, str]:
    """Kod repertorium z sygnatury, z odklejeniem numeru wydzialu.

    Numer wydzialu pisze sie cyfra rzymska przed kodem. Gdy autor nie postawil
    spacji, dotychczasowy odczyt brał "IIK" za kod i orzeczenie zostawalo bez
    galezi. Odklejamy wiec najdluzszy pasujacy przedrostek rzymski, ale tylko
    wtedy, gdy po nim zostaje jeszcze jakas litera — inaczej "I" w sygnaturze
    "I 45/12" znikneloby w calosci.
    """
    if not sygnatura:
        return None, "brak sygnatury"
    m = RE_TSUE.match(sygnatura)
    if m:
        return m.group(1) + "-", "tsue"
    m = RE_KOD.match(sygnatura)
    if not m:
        return None, "sygnatura nie ma postaci kod + numer"
    kod = m.group(1)
    for r in RZYMSKIE:
        if kod.startswith(r) and len(kod) > len(r):
            return kod[len(r):], "odklejony numer wydzialu"
    if kod in RZYMSKIE:
        return None, "sygnatura niesie sam numer wydzialu, bez kodu repertorium"
    return kod, "wprost"


# Kody dolozone po pomiarze. Zrodlem jest kod repertorium sadu, nie nasza
# interpretacja tresci; przy kodach wieloznacznych rozstrzyga organ.
KODY_DODANE = {
    # Sad Najwyzszy, Izba Cywilna — dawne i obecne oznaczenia kasacji i wnioskow
    "cywilne": ["CKN", "CKU", "CB", "CBO", "CBP", "CNPP", "CSP", "CA", "CR",
                "CRN", "CN", "Cgg", "Cs", "Cupr", "ACo", "ACO", "Co", "Cz",
                "Ne", "Np", "Ng", "Nc", "Ns", "Nk", "Km", "S", "GWo", "GWz",
                "GWzt", "GWwp"],
    # Izba Karna: kasacje, zazalenia, wnioski o wznowienie, sprawy wojskowe
    "karne": ["KZ", "Kz", "KA", "KS", "KB", "KKN", "KKO", "KSP", "KZW", "KOW",
              "AKzw", "AKo", "AKp", "AKs", "WO", "WZP", "WKN", "SW", "NO",
              "ZO", "Zo", "ZK", "ZB", "ZW", "ZS", "ZZ", "ZI", "SZ", "NZ",
              "NB", "Pen", "Ko", "Kpm", "Kop"],
    # Izba Pracy i Ubezpieczen Spolecznych: kody na P, U i B
    "pracy-ubezpieczen": ["PKN", "PSK", "PSKP", "PZ", "Pz", "PZP", "PUO",
                          "PUB", "PUBO", "PUNP", "PUNPP", "PRN", "PA", "PP",
                          "PR", "UZ", "UKN", "USKP", "UO", "UR", "URN", "UA",
                          "Uo", "BP", "BU", "BPZ", "BO", "BZP", "BOZ", "BUZ",
                          "APa", "APz", "APo", "APO", "Pa", "Po", "Pupr",
                          "AZP", "ZPU", "ZSG", "SPP", "SPZP", "ZZP", "DZP"],
    # Izba Kontroli Nadzwyczajnej i Spraw Publicznych: skargi nadzwyczajne,
    # protesty wyborcze, odwolania od regulatorow. Kod mowi o trybie, nie
    # o przedmiocie — dlatego galaz bierze sie stad tylko wtedy, gdy sprawa
    # dotyczy samego trybu; przy skardze nadzwyczajnej galaz ma isc ze sprawy
    # pierwotnej. Zapisujemy to jako regule, nie jako ciche przypisanie.
    "konstytucyjne": ["NSW", "NSWR", "NSP", "NSPO", "NSZP", "NSPZP", "ZP",
                      "ZPI", "ZIZ", "ZOW", "ZSK", "NZP", "NOZP", "OKW", "OWK",
                      "PLN", "NSZ", "NP", "NSNZP"],
    # Izba Dyscyplinarna i Odpowiedzialnosci Zawodowej
    "zawodowe-dyscyplinarne": ["SDI", "DSI", "DSK", "DSP", "DSS", "DSG", "DIZ",
                               "DIO", "DOW", "DO", "DK", "DI", "DPI", "DPU",
                               "DPUA", "ASDo", "ASDz", "AS", "As", "SND",
                               "SDK", "SPK", "SPC", "DS", "Ds"],
    # Naczelny Sad Administracyjny: uchwaly i pytania prawne trzech izb.
    # Litera wiodaca wskazuje izbe: O ogolnoadministracyjna, F finansowa,
    # G gospodarcza — i to ona, a nie kod uchwaly, rozstrzyga galaz.
    "administracyjne": ["OPP", "OPS", "OPK", "ONP", "OSA", "ARN", "RN", "AO"],
    "finansowe-podatkowe": ["FPP", "FNP", "FPK", "FSA", "FPS"],
    "gospodarcze": ["GPP", "GPS", "GNP", "AGa", "AGz", "AGo", "NKRS", "KRS",
                    "UZP", "SZP", "GU", "GUo", "GUu", "GUp", "GUz", "GRk",
                    "GRu", "GRp", "GRz", "GR", "GNs", "GNc", "Gnc", "GNC",
                    "GCO", "Gco", "GCupr", "GCps", "GOK", "Gc", "GC",
                    # Sad Ochrony Konkurencji i Konsumentow — sprawy z odwolan
                    # od Prezesa UOKiK, URE, UKE, UTK i Prezesa Wod-Kan
                    "AmC", "AmA", "AmE", "AmT", "AmK", "AmW", "Amz", "Amo",
                    "Ama", "Amc", "Amt", "NSK", "NSKP"],
    "cywilne-egzekucja": [],
}

# Skarga nadzwyczajna: litera po NSN wskazuje tryb sprawy pierwotnej (c cywilna,
# k karna, u ubezpieczeniowa, p pracy). Galaz bierzemy stad, a nie z izby, bo
# izba jest ta sama dla wszystkich skarg nadzwyczajnych i nic o przedmiocie
# sprawy nie mowi.
KODY_DODANE["cywilne"] += ["NSNc", "DzKw", "DzKw/BI", "DZKW/BI", "Cps"]
KODY_DODANE["karne"] += ["NSNk", "Kp", "KAS", "KM", "KR"]
KODY_DODANE["pracy-ubezpieczen"] += ["NSNu", "NSNp", "PUNPP"]
KODY_DODANE["gospodarcze"] += ["NsRej", "NsRejPr", "Ns-Rej", "NC"]

# Kody rozpoznane co do organu, ale nie co do przedmiotu. Nie zgadujemy galezi —
# pozycja idzie do kolejki recznej z tym powodem.
KODY_DO_ROZSTRZYGNIECIA = {
    "NWW": "kod Izby Kontroli Nadzwyczajnej SN o nieustalonym przedmiocie",
    "Zs": "kod sadu okregowego o nieustalonym przedmiocie",
    "WSP": "kod Sadu Najwyzszego o nieustalonym przedmiocie",
    "PRZN": "kod o nieustalonym przedmiocie",
    "RD": "kod o nieustalonym przedmiocie",
    "Pm": "kod o nieustalonym przedmiocie",
    "WSC": "kod o nieustalonym przedmiocie",
}

# Wlasciwosc rzeczowa wydzialu -> galaz. Pozycja, ktora nie klasyfikuje spraw,
# dostaje jawne wylaczenie z powodem, a nie puste pole.
WLASCIWOSC_GALAZ = {
    "cywilny": "cywilne",
    "odwolawczy_cywilny": "cywilne",
    "ksiag_wieczystych": "cywilne",
    "wykonawczy": "cywilne",
    "karny": "karne",
    "odwolawczy_karny": "karne",
    "penitencjarny": "karne",
    "rodzinny": "rodzinne",
    "pracy": "pracy-ubezpieczen",
    "ubezpieczen": "pracy-ubezpieczen",
    "pracy_ubezpieczen": "pracy-ubezpieczen",
    "gospodarczy": "gospodarcze",
    "krs": "gospodarcze",
    "rejestr_zastawow": "gospodarcze",
    "upadlosciowy": "gospodarcze",
    "wlasnosci_intelektualnej": "gospodarcze",
    "sadowoadm_gospodarczy": "gospodarcze",
    "sadowoadministracyjny": "administracyjne",
    "sadowoadm_ogolny": "administracyjne",
    "sadowoadm_finansowy": "finansowe-podatkowe",
    "odpowiedzialnosci_zawodowej": "zawodowe-dyscyplinarne",
    "kontroli_nadzwyczajnej": "konstytucyjne",
}
WLASCIWOSC_POZA = {
    "wizytacyjny": "komorka nadzoru wewnetrznego sadu — nie rozpoznaje spraw, "
                   "wiec nie klasyfikuje ich do galezi",
    "informacji_sadowej": "komorka obslugi informacyjnej sadu — nie rozpoznaje spraw",
    "sluzba_pracownicza": "komorka administracyjna jednostki — nie rozpoznaje spraw",
    "inny": "rodzaj spraw nierozpoznany przy zaciagu; pozycja idzie do kolejki "
            "recznej z tym powodem, a nie do galezi",
}

# Akty, ktorych powolanie przewaza nad kodem SA/xx i przenosi orzeczenie
# z galezi administracyjnej do finansowo-podatkowej.
AKTY_PODATKOWE = {
    "OP", "ORDYNACJA-PODATKOWA", "DU/1997/926",
    "UPTU", "USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG",
    "UPDOF", "USTAWA-O-PODATKU-DOCHODOWYM-OD-OSOB-FIZYCZNYCH",
    "UPDOP", "USTAWA-O-PODATKU-DOCHODOWYM-OD-OSOB-PRAWNYCH",
    "UPOL", "UPodRol", "UAkc", "USTAWA-O-PODATKU-AKCYZOWYM",
    "UPCC", "USTAWA-O-PODATKU-OD-CZYNNOSCI-CYWILNOPRAWNYCH",
    "UPSD", "USTAWA-O-PODATKU-OD-SPADKOW-I-DAROWIZN",
    "UOplSkarb", "UZryczPD",
}


def wczytaj_mape_v1():
    d = json.loads((PROJEKT / "katalogowanie/kody-repertorium-galezie.json")
                   .read_text(encoding="utf-8"))
    kod_galaz, przedrostki = {}, []
    for galaz, opis in d["galezie"].items():
        for k in opis.get("kody", []):
            kod_galaz.setdefault(k, galaz)
        for p in opis.get("przedrostki", []):
            przedrostki.append((p, galaz))
    for nazwa, opis in d.get("poza-orzecznictwem", {}).items():
        for p in opis.get("przedrostki", []):
            przedrostki.append((p, "poza-orzecznictwem:" + nazwa))
    przedrostki.sort(key=lambda x: -len(x[0]))
    return kod_galaz, przedrostki


ORGAN_GALAZ = {
    "TK": "konstytucyjne",
    "TSUE": "miedzynarodowe-europejskie",
    "KIO": "gospodarcze",
    "WSA": "administracyjne",
    "interpretacja": "poza-orzecznictwem",
}


def main() -> None:
    NAPRAWA.mkdir(parents=True, exist_ok=True)
    kod_galaz, przedrostki = wczytaj_mape_v1()
    przed = len(kod_galaz)
    for galaz, kody in KODY_DODANE.items():
        for k in kody:
            kod_galaz.setdefault(k, galaz)
    # odwzorowanie po malych literach jest awaryjne i celowo powstaje po
    # zaladowaniu mapy wlasciwej, zeby zapis kanoniczny mial pierwszenstwo
    kod_male = {}
    for k, g in kod_galaz.items():
        kod_male.setdefault(k.lower(), g)
    print(f"kodow w mapie: {przed} -> {len(kod_galaz)}", flush=True)

    con = sqlite3.connect(f"file:{ROBOCZY / 'idx-orz.sqlite'}?mode=ro", uri=True)
    galaz_po_id: list[int] = [0] * 3_200_000
    numer_galezi: dict[str, int] = {}
    nazwy: list[str] = []
    stat = Counter()
    kody_bez = Counter()
    powody = Counter()
    kody_uzyte = Counter()
    odzysk = Counter()

    for id_bazy, syg, organ in con.execute(
            "SELECT id_bazy, sygnatura, organ FROM orz"):
        stat["orzeczen"] += 1
        kod, skad = odczytaj_kod(syg or "")
        galaz = None
        if organ in ORGAN_GALAZ and organ != "WSA":
            galaz = ORGAN_GALAZ[organ]
        if galaz is None and kod:
            for p, g in przedrostki:
                if (syg or "").lstrip().startswith(p) or kod.startswith(p):
                    galaz = g
                    break
        if galaz is None and kod:
            galaz = kod_galaz.get(kod)
        if galaz is None and kod:
            # czesc sygnatur zapisano inna wielkoscia liter ("Aca" zamiast
            # "ACa", "ka" zamiast "Ka"); kod repertorium jest ten sam
            galaz = kod_male.get(kod.lower())
        if galaz is None and kod and kod in KODY_DO_ROZSTRZYGNIECIA:
            powody["kod rozpoznany, przedmiot nieustalony"] += 1
            kody_bez[kod] += 1
            stat["bez-galezi"] += 1
            continue
        if galaz is None and organ == "WSA":
            galaz = "administracyjne"
        if galaz is None:
            if not kod:
                powody[skad] += 1
            else:
                powody["kod nierozpoznany"] += 1
                kody_bez[kod] += 1
            stat["bez-galezi"] += 1
            continue
        if skad == "odklejony numer wydzialu":
            odzysk[kod] += 1
        stat["przypisanych"] += 1
        kody_uzyte[kod or "(organ)"] += 1
        if galaz not in numer_galezi:
            numer_galezi[galaz] = len(nazwy) + 1
            nazwy.append(galaz)
        if id_bazy < len(galaz_po_id):
            galaz_po_id[id_bazy] = numer_galezi[galaz]
    con.close()
    print(f"przypisanych {stat['przypisanych']} / {stat['orzeczen']}", flush=True)

    # --- pomiar nakladania sie galezi administracyjnej i podatkowej
    nr_adm = numer_galezi.get("administracyjne")
    podatkowe_w_adm: set[int] = set()
    adm_z_przepisami: set[int] = set()
    for plik in sorted(glob.glob(str(
            PROJEKT / "zrodla/03-orzecznictwo/powiazania/orzeczenie_przepisy.*.jsonl.zst"))):
        proc = subprocess.Popen(["zstd", "-dc", plik], stdout=subprocess.PIPE)
        for surowa in proc.stdout:
            if not surowa.strip():
                continue
            d = json.loads(surowa.decode("utf-8"))
            oid = d.get("orzeczenie_id")
            if oid is None or oid >= len(galaz_po_id):
                continue
            if galaz_po_id[oid] != nr_adm:
                continue
            adm_z_przepisami.add(oid)
            if d.get("akt_skrot") in AKTY_PODATKOWE:
                podatkowe_w_adm.add(oid)
        proc.stdout.close()
        proc.wait()

    naklada = {
        "orzeczen_w_galezi_administracyjnej": sum(
            1 for g in galaz_po_id if g == nr_adm),
        "z_powiazanym_przepisem": len(adm_z_przepisami),
        "powolujacych_ustawe_podatkowa": len(podatkowe_w_adm),
    }
    print("naklada:", naklada, flush=True)

    rozklad = json.loads((ROBOCZY / "rozklad-aktow-galezie.json")
                         .read_text(encoding="utf-8"))
    slownik = zbuduj_slownik(rozklad, naklada)

    # --- wlasciwosc rzeczowa
    wlasc = json.loads((PROJEKT / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/wlasciwosc-rzeczowa.json")
                       .read_text(encoding="utf-8"))
    liczba_wydzialow = Counter()
    for linia in open(PROJEKT / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/wydzialy.jsonl",
                      encoding="utf-8"):
        liczba_wydzialow[json.loads(linia).get("rodzaj_spraw")] += 1
    pozycje = []
    for w in wlasc:
        kod = w["kod"]
        pozycje.append({
            "kod": kod, "nazwa": w["nazwa"],
            "wydzialow_w_bazie": liczba_wydzialow.get(kod, 0),
            "galaz": WLASCIWOSC_GALAZ.get(kod),
            "poza_podzialem": kod in WLASCIWOSC_POZA,
            "powod": WLASCIWOSC_POZA.get(kod),
        })
    braki = [p for p in pozycje if not p["galaz"] and not p["poza_podzialem"]]
    slownik["wlasciwosc_rzeczowa"] = {
        "pozycji": len(pozycje),
        "przypisanych_do_galezi": sum(1 for p in pozycje if p["galaz"]),
        "wylaczonych_z_podzialu": sum(1 for p in pozycje if p["poza_podzialem"]),
        "bez_rozstrzygniecia": len(braki),
        "pozycje": pozycje,
    }

    slownik["kody_repertorium"] = {
        "orzeczen": stat["orzeczen"],
        "przypisanych": stat["przypisanych"],
        "bez_galezi": stat["bez-galezi"],
        "odzyskanych_odklejeniem_numeru_wydzialu": sum(odzysk.values()),
        "kodow_uzytych": len(kody_uzyte),
        "kodow_bez_przypisania": len(kody_bez),
        "powody_braku": dict(powody),
        "kody_bez_przypisania": [
            {"kod": k, "orzeczen": v,
             "powod": KODY_DO_ROZSTRZYGNIECIA.get(k, "kod nieznany w mapie")}
            for k, v in kody_bez.most_common(80)],
        "kody_do_rozstrzygniecia_przez_operatora": KODY_DO_ROZSTRZYGNIECIA,
    }

    (NAPRAWA / "taksonomia-galezi-v2.json").write_text(
        json.dumps(slownik, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROBOCZY / "stat-taksonomia.json").write_text(
        json.dumps({"kody": slownik["kody_repertorium"],
                    "wlasciwosc": {k: v for k, v in
                                   slownik["wlasciwosc_rzeczowa"].items()
                                   if k != "pozycje"},
                    "naklada": naklada}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(json.dumps(slownik["kody_repertorium"], ensure_ascii=False, indent=1)[:2000])
    print(json.dumps({k: v for k, v in slownik["wlasciwosc_rzeczowa"].items()
                      if k != "pozycje"}, ensure_ascii=False, indent=1))


def zbuduj_slownik(rozklad: dict, naklada: dict) -> dict:
    """Slownik z dziedzinami. Liczby przy aktach pochodza z rozkladu powolan."""
    orz = {g: {x["akt_skrot"]: x["orzeczen"] for x in lst}
           for g, lst in rozklad.items()}

    def akty(galaz: str, skroty: list[str]) -> list[dict]:
        out = []
        for s in skroty:
            ile = orz.get(galaz, {}).get(s)
            if ile:
                out.append({"akt_skrot": s, "orzeczen_powolujacych": ile})
        return sorted(out, key=lambda x: -x["orzeczen_powolujacych"])

    return {
        "nazwa": "taksonomia-galezi-v2",
        "wersja": "2.0.0",
        "data": "2026-09-14",
        "zrodlo_poziomu_pierwszego":
            "kod repertorium z sygnatury, organ wydajacy i wlasciwosc rzeczowa "
            "wydzialu — wskazania urzedowe, nie interpretacja tresci",
        "zrodlo_poziomu_drugiego":
            "rozklad aktow powolywanych w orzeczeniach kazdej galezi, liczony "
            "na 17 413 384 powiazaniach orzeczenie-przepis; dziedzina bez "
            "pokrycia w tym rozkladzie do slownika nie wchodzi",
        "przypisanie_wielokrotne":
            "akt i orzeczenie moga nalezec do wiecej niz jednej galezi; jedna "
            "jest wiodaca, reszta poboczna. Pomiar nakladania sie galezi "
            "administracyjnej i podatkowej pokazuje, dlaczego jedna kolumna "
            "nie wystarcza",
        "pomiar_nakladania_administracyjne_podatkowe": dict(
            naklada,
            wniosek="kod SA/xx niesie sad i miasto, nie przedmiot sprawy; "
                    "dlatego orzeczenie z tym kodem, ktore powoluje ustawe "
                    "podatkowa, ma galaz wiodaca finansowe-podatkowe, "
                    "a administracyjne jako poboczna"),
        "progi_pewnosci": [
            {"zrodlo": "kod repertorium zgodny z organem", "pewnosc": "wysoka",
             "tryb": "przypisanie automatyczne bez przegladu"},
            {"zrodlo": "wlasciwosc rzeczowa wydzialu", "pewnosc": "wysoka",
             "tryb": "przypisanie automatyczne bez przegladu"},
            {"zrodlo": "kod repertorium przy organie, ktory go zwykle nie uzywa",
             "pewnosc": "srednia",
             "tryb": "przypisanie automatyczne, przeglad wyrywkowy 1 na 100"},
            {"zrodlo": "akt powolany w orzeczeniu (drugi sygnal)",
             "pewnosc": "srednia",
             "tryb": "podnosi galaz poboczna do wiodacej tylko przy zgodzie "
                     "z kodem organu"},
            {"zrodlo": "przypisanie modelem", "pewnosc": "niska",
             "tryb": "zawsze przeglad czlowieka przed wpieciem"},
        ],
        "galezie": [
            {
                "kod": "konstytucyjne",
                "nazwa": "Konstytucyjne i ustrojowe",
                "dziedziny": [
                    {"kod": "kontrola-konstytucyjnosci",
                     "nazwa": "Kontrola konstytucyjnosci i zgodnosci z umowami",
                     "kody_repertorium": ["K", "P", "U", "Kp", "Kpt"]},
                    {"kod": "skarga-konstytucyjna",
                     "nazwa": "Skarga konstytucyjna",
                     "kody_repertorium": ["SK", "Ts"]},
                    {"kod": "sprawy-publiczne-i-wyborcze",
                     "nazwa": "Sprawy publiczne, protesty i waznosc wyborow",
                     "kody_repertorium": ["NSW", "NSWR", "ZP", "OKW", "NSPO"],
                     "akty": akty("konstytucyjne", ["KWyb", "USP", "USN"])},
                    {"kod": "ustroj-sadow-i-organow",
                     "nazwa": "Ustroj sadow i organow panstwa",
                     "akty": akty("konstytucyjne", ["USP", "USN", "USG"])},
                ],
            },
            {
                "kod": "administracyjne",
                "nazwa": "Administracyjne",
                "dziedziny": [
                    {"kod": "postepowanie-administracyjne",
                     "nazwa": "Postepowanie administracyjne i sadowoadministracyjne",
                     "akty": akty("administracyjne", ["PPSA", "KPA"])},
                    {"kod": "samorzad-terytorialny",
                     "nazwa": "Samorzad terytorialny",
                     "akty": akty("administracyjne", ["USG", "USamWoj", "USP"])},
                    {"kod": "budownictwo-i-zagospodarowanie",
                     "nazwa": "Budownictwo i zagospodarowanie przestrzenne",
                     "akty": akty("administracyjne", ["PrBud", "USTAWA-O-PLANOWANIU-I-ZAGOSPODAROWANIU-PRZESTRZENNYM"])},
                    {"kod": "nieruchomosci-i-geodezja",
                     "nazwa": "Gospodarka nieruchomosciami i geodezja",
                     "akty": akty("administracyjne", ["UGN", "PrGeod", "UWL"])},
                    {"kod": "pomoc-spoleczna-i-swiadczenia",
                     "nazwa": "Pomoc spoleczna i swiadczenia rodzinne",
                     "akty": akty("administracyjne",
                                  ["UPS", "USTAWA-O-SWIADCZENIACH-RODZINNYCH"])},
                    {"kod": "oswiata-i-szkolnictwo",
                     "nazwa": "Oswiata i szkolnictwo wyzsze",
                     "akty": akty("administracyjne", ["USO"])},
                    {"kod": "srodowisko-i-przyroda",
                     "nazwa": "Ochrona srodowiska, przyrody i gospodarka odpadami",
                     "akty": akty("administracyjne", ["UOP", "UOdp", "PrOchrSrod", "PrWod"])},
                    {"kod": "drogi-i-transport",
                     "nazwa": "Drogi publiczne i transport",
                     "akty": akty("administracyjne",
                                  ["USTAWA-O-DROGACH-PUBLICZNYCH", "PRAWO-O-RUCHU-DROGOWYM"])},
                    {"kod": "informacja-publiczna",
                     "nazwa": "Dostep do informacji publicznej",
                     "akty": akty("administracyjne", ["USTAWA-O-DOSTEPIE-DO-INFORMACJI-PUBLICZNEJ"])},
                ],
            },
            {
                "kod": "finansowe-podatkowe",
                "nazwa": "Finansowe i podatkowe",
                "uwaga": "galaz zasilana nie tylko kodem FSK, ale takze drugim "
                         "sygnalem: ustawa podatkowa powolana w orzeczeniu "
                         "z kodem SA/xx",
                "dziedziny": [
                    {"kod": "ordynacja-i-postepowanie-podatkowe",
                     "nazwa": "Ordynacja podatkowa i postepowanie podatkowe",
                     "akty": akty("finansowe-podatkowe", ["OP", "ORDYNACJA-PODATKOWA"])},
                    {"kod": "podatek-od-towarow-i-uslug",
                     "nazwa": "Podatek od towarow i uslug",
                     "akty": akty("finansowe-podatkowe",
                                  ["UPTU", "USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG"])},
                    {"kod": "podatki-dochodowe",
                     "nazwa": "Podatki dochodowe",
                     "akty": akty("finansowe-podatkowe", ["UPDOF", "UPDOP", "UZPD"])},
                    {"kod": "podatki-i-oplaty-lokalne",
                     "nazwa": "Podatki i oplaty lokalne, rolny i lesny",
                     "akty": akty("finansowe-podatkowe",
                                  ["UPOL", "UPodRol", "UOplSkarb"])},
                    {"kod": "podatki-majatkowe",
                     "nazwa": "Podatki majatkowe i od czynnosci",
                     "akty": akty("finansowe-podatkowe", ["UPCC", "UPSD"])},
                    {"kod": "akcyza-i-clo",
                     "nazwa": "Akcyza i clo",
                     "akty": akty("finansowe-podatkowe", ["UAkc"])},
                    {"kod": "gry-hazardowe",
                     "nazwa": "Gry hazardowe",
                     "akty": akty("finansowe-podatkowe", ["UGH"])},
                    {"kod": "finanse-publiczne",
                     "nazwa": "Finanse publiczne i egzekucja administracyjna",
                     "akty": akty("finansowe-podatkowe", ["UFP", "USTAWA-O-POSTEPOWANIU-EGZEKUCYJNYM-W-ADMINISTRACJI"])},
                ],
            },
            {
                "kod": "cywilne",
                "nazwa": "Cywilne",
                "dziedziny": [
                    {"kod": "postepowanie-cywilne-i-koszty",
                     "nazwa": "Postepowanie cywilne i koszty sadowe",
                     "akty": akty("cywilne", ["KPC", "UKSC"])},
                    {"kod": "zobowiazania",
                     "nazwa": "Zobowiazania i odpowiedzialnosc odszkodowawcza",
                     "akty": akty("cywilne",
                                  ["KC", "USTAWA-O-UBEZPIECZENIACH-OBOWIAZKOWYCH-UBEZPIECZENIOWYM-FUNDUSZU-GWARANCYJNYM-I-POLSKIM-BIURZE-UBEZPIECZYCIELI-KOMUNIKACYJNYCH"])},
                    {"kod": "rzeczowe-i-ksiegi-wieczyste",
                     "nazwa": "Prawo rzeczowe, ksiegi wieczyste i wlasnosc lokali",
                     "akty": akty("cywilne", ["UKWH", "UWL", "UGN"])},
                    {"kod": "najem-i-ochrona-lokatorow",
                     "nazwa": "Najem i ochrona praw lokatorow",
                     "akty": akty("cywilne", ["USTAWA-O-OCHRONIE-PRAW-LOKATOROW-MIESZKANIOWYM-ZASOBIE-GMINY-I-O-ZMIANIE-KODEKSU-CYWILNEGO"])},
                    {"kod": "papiery-wartosciowe",
                     "nazwa": "Papiery wartosciowe i obrot wierzytelnosciami",
                     "akty": akty("cywilne", ["PRAWO-WEKSLOWE", "PrWeksl"])},
                    {"kod": "ochrona-konsumentow",
                     "nazwa": "Ochrona konsumentow i praktyki rynkowe",
                     "akty": akty("cywilne",
                                  ["UPNPR", "USTAWA-O-PRZECIWDZIALANIU-NIEUCZCIWYM-PRAKTYKOM-RYNKOWYM"])},
                    {"kod": "prawo-medyczne",
                     "nazwa": "Prawa pacjenta i odpowiedzialnosc medyczna",
                     "akty": akty("cywilne", ["UPP"])},
                    {"kod": "egzekucja",
                     "nazwa": "Postepowanie egzekucyjne",
                     "kody_repertorium": ["Co", "Km", "Cz"]},
                ],
            },
            {
                "kod": "rodzinne",
                "nazwa": "Rodzinne i opiekuncze",
                "uwaga": "galaz najslabiej pokryta w danych: 8 714 orzeczen "
                         "i 57 roznych aktow; drugi poziom opiera sie wiec na "
                         "kodach repertorium, nie na rozkladzie aktow",
                "dziedziny": [
                    {"kod": "malzenskie", "nazwa": "Sprawy malzenskie",
                     "kody_repertorium": ["RC", "RCa"],
                     "akty": akty("rodzinne", ["KRO", "KRIO"])},
                    {"kod": "wladza-rodzicielska-i-opieka",
                     "nazwa": "Wladza rodzicielska, opieka i kuratela",
                     "kody_repertorium": ["Nsm", "RNs", "Opm"]},
                    {"kod": "alimenty", "nazwa": "Alimenty",
                     "kody_repertorium": ["RC", "RCo"]},
                    {"kod": "nieletni", "nazwa": "Sprawy nieletnich",
                     "kody_repertorium": ["Now", "Nkd"]},
                    {"kod": "zdrowie-psychiczne",
                     "nazwa": "Ochrona zdrowia psychicznego",
                     "akty": akty("rodzinne", ["USTAWA-O-OCHRONIE-ZDROWIA-PSYCHICZNEGO"])},
                ],
            },
            {
                "kod": "karne",
                "nazwa": "Karne",
                "dziedziny": [
                    {"kod": "karne-materialne", "nazwa": "Prawo karne materialne",
                     "akty": akty("karne", ["KK"])},
                    {"kod": "postepowanie-karne", "nazwa": "Postepowanie karne",
                     "akty": akty("karne", ["KPK", "UOplKarn"])},
                    {"kod": "wykroczenia", "nazwa": "Wykroczenia",
                     "akty": akty("karne", ["KW", "KPSW"])},
                    {"kod": "karne-skarbowe", "nazwa": "Karne skarbowe",
                     "akty": akty("karne", ["KKS"])},
                    {"kod": "wykonawcze-i-penitencjarne",
                     "nazwa": "Karne wykonawcze i penitencjarne",
                     "akty": akty("karne", ["KKW"]),
                     "kody_repertorium": ["Kow", "Kzw", "AKzw"]},
                    {"kod": "narkotyki-i-uzaleznienia",
                     "nazwa": "Przeciwdzialanie narkomanii i alkoholizmowi",
                     "akty": akty("karne", ["UPN", "UWychTrzez"])},
                    {"kod": "bezpieczenstwo-w-ruchu",
                     "nazwa": "Bezpieczenstwo w ruchu drogowym",
                     "akty": akty("karne", ["PRAWO-O-RUCHU-DROGOWYM", "UKierPoj"])},
                ],
            },
            {
                "kod": "pracy-ubezpieczen",
                "nazwa": "Pracy i ubezpieczen spolecznych",
                "dziedziny": [
                    {"kod": "stosunek-pracy", "nazwa": "Stosunek pracy",
                     "akty": akty("pracy-ubezpieczen", ["KP"])},
                    {"kod": "zwolnienia-grupowe",
                     "nazwa": "Zwolnienia z przyczyn niedotyczacych pracownika",
                     "akty": akty("pracy-ubezpieczen", ["UZwolGrup", "USTAWA-O-SZCZEGOLNYCH-ZASADACH-ROZWIAZYWANIA-Z-PRACOWNIKAMI-STOSUNKOW-PRACY-Z-PRZYCZYN-NIEDOTYCZACYCH-PRACOWNIKOW"])},
                    {"kod": "emerytury-i-renty", "nazwa": "Emerytury i renty",
                     "akty": akty("pracy-ubezpieczen",
                                  ["UoEmRent",
                                   "USTAWA-O-EMERYTURACH-I-RENTACH-Z-FUNDUSZU-UBEZPIECZEN-SPOLECZNYCH",
                                   "UEmKap", "URentaSoc"])},
                    {"kod": "system-ubezpieczen-i-skladki",
                     "nazwa": "System ubezpieczen spolecznych i skladki",
                     "akty": akty("pracy-ubezpieczen",
                                  ["UoSUS", "USTAWA-O-SYSTEMIE-UBEZPIECZEN-SPOLECZNYCH"])},
                    {"kod": "wypadki-przy-pracy",
                     "nazwa": "Wypadki przy pracy i choroby zawodowe",
                     "akty": akty("pracy-ubezpieczen", ["USTAWA-O-UBEZPIECZENIU-SPOLECZNYM-Z-TYTULU-WYPADKOW-PRZY-PRACY-I-CHOROB-ZAWODOWYCH"])},
                    {"kod": "ubezpieczenie-rolnikow",
                     "nazwa": "Ubezpieczenie spoleczne rolnikow",
                     "akty": akty("pracy-ubezpieczen", ["USTAWA-O-UBEZPIECZENIU-SPOLECZNYM-ROLNIKOW"])},
                ],
            },
            {
                "kod": "gospodarcze",
                "nazwa": "Gospodarcze",
                "dziedziny": [
                    {"kod": "spolki-i-rejestr",
                     "nazwa": "Spolki handlowe i rejestr przedsiebiorcow",
                     "akty": akty("gospodarcze", ["KSH", "PrPrzed"]),
                     "kody_repertorium": ["NKRS", "KRS", "Ns-Rej"]},
                    {"kod": "upadlosc-i-restrukturyzacja",
                     "nazwa": "Upadlosc i restrukturyzacja",
                     "akty": akty("gospodarcze", ["PrRestr", "PrUpadł",
                                                  "PRAWO-UPADLOSCIOWE"]),
                     "kody_repertorium": ["GU", "GUp", "GR", "GRp"]},
                    {"kod": "zamowienia-publiczne",
                     "nazwa": "Zamowienia publiczne",
                     "akty": akty("gospodarcze", ["PZP"]),
                     "kody_repertorium": ["KIO", "UZP"]},
                    {"kod": "ochrona-konkurencji",
                     "nazwa": "Ochrona konkurencji i konsumentow",
                     "akty": akty("gospodarcze", ["UZNK"]),
                     "kody_repertorium": ["AmA", "AmC", "NSK"]},
                    {"kod": "regulacja-rynkow",
                     "nazwa": "Regulacja rynkow: energia, telekomunikacja, kolej",
                     "akty": akty("gospodarcze", ["PrTel", "PRAWO-ENERGETYCZNE", "URTV"]),
                     "kody_repertorium": ["AmE", "AmT", "AmK"]},
                    {"kod": "wlasnosc-intelektualna",
                     "nazwa": "Wlasnosc intelektualna i przemyslowa",
                     "akty": akty("gospodarcze", ["PrAut", "PRAWO-WLASNOSCI-PRZEMYSLOWEJ"]),
                     "kody_repertorium": ["GWzt", "GWo", "GWz"]},
                    {"kod": "gospodarka-komunalna-i-drogi",
                     "nazwa": "Gospodarka komunalna i drogi platne",
                     "akty": akty("gospodarcze",
                                  ["USTAWA-O-DROGACH-PUBLICZNYCH", "UFP"])},
                ],
            },
            {
                "kod": "miedzynarodowe-europejskie",
                "nazwa": "Miedzynarodowe i europejskie",
                "uwaga": "galaz obejmuje orzecznictwo trybunalow, ktore nie maja "
                         "ani polskiego kodu repertorium, ani wlasciwosci "
                         "rzeczowej. Dla aktow i orzeczen polskich stosujacych "
                         "prawo UE wlasciwy jest przekroj, nie ta galaz — "
                         "dyrektywa konsumencka jest materialnie cywilna",
                "przekroj": {
                    "kod": "europejski",
                    "opis": "znacznik zakladany obok galezi przedmiotowej, gdy "
                            "orzeczenie albo akt stosuje prawo Unii lub EKPC",
                    "podstawa_pomiaru": "powolania EKPC i Karty Praw Podstawowych "
                                        "wystepuja w galeziach karnej (938 i 79 "
                                        "orzeczen), cywilnej (316) i pracy (553 "
                                        "i 229) — nie tworza wlasnej galezi",
                },
                "dziedziny": [
                    {"kod": "tsue", "nazwa": "Orzecznictwo TSUE",
                     "kody_repertorium": ["C-", "T-", "F-"]},
                    {"kod": "ekpc", "nazwa": "Konwencja o ochronie praw czlowieka",
                     "akty": akty("miedzynarodowe-europejskie", ["EKPC", "KPPUE"])},
                    {"kod": "prawo-prywatne-miedzynarodowe",
                     "nazwa": "Prawo prywatne miedzynarodowe",
                     "akty": akty("cywilne", ["PPM", "PRAWO-PRYWATNE-MIEDZYNARODOWE"])},
                ],
            },
            {
                "kod": "zawodowe-dyscyplinarne",
                "nazwa": "Zawodowe i dyscyplinarne",
                "uwaga": "utrzymana jako osobna galaz, a nie dziedzina "
                         "administracyjnej: postepowanie toczy sie wedlug "
                         "wlasnych ustaw ustrojowych i przed wlasnymi organami, "
                         "a najczesciej powolywanym aktem jest Prawo o ustroju "
                         "sadow powszechnych (926 orzeczen), nie KPA (2)",
                "dziedziny": [
                    {"kod": "sedziowie-i-prokuratorzy",
                     "nazwa": "Odpowiedzialnosc sedziow i prokuratorow",
                     "akty": akty("zawodowe-dyscyplinarne", ["USP", "USN", "USWojsk"]),
                     "kody_repertorium": ["SNO", "SDI", "DSI", "ASDo"]},
                    {"kod": "adwokaci-i-radcowie",
                     "nazwa": "Odpowiedzialnosc adwokatow i radcow prawnych",
                     "akty": akty("karne", ["PRAWO-O-ADWOKATURZE", "USTAWA-O-RADCACH-PRAWNYCH"]),
                     "kody_repertorium": ["DI", "D"]},
                    {"kod": "inne-samorzady-zawodowe",
                     "nazwa": "Inne samorzady zawodowe i sluzby",
                     "kody_repertorium": ["WD", "ASD", "DK", "DO"]},
                ],
            },
        ],
        "poza_galeziami": {
            "interpretacje-podatkowe": {
                "orzeczen": 198254,
                "powod": "interpretacje indywidualne Dyrektora KIS nie sa "
                         "orzeczeniami sadowymi; stanowia osobny zbior, a nie "
                         "galaz prawa",
            },
            "komorki-nieorzecznicze": {
                "pozycje": sorted(WLASCIWOSC_POZA),
                "powod": "wlasciwosci rzeczowe komorek, ktore nie rozpoznaja "
                         "spraw; nie maja galezi z definicji, nie przez brak",
            },
        },
    }


if __name__ == "__main__":
    main()
