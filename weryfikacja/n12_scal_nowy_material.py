#!/usr/bin/env python3
"""Luka N12: scalenie nowego materialu orzeczniczego w wykaz v4.

Wejscie: zrodla/03-orzecznictwo/korpus-wykaz-v3.jsonl (baza), nowy material
(Portal MS, SN 2024-26, TSUE, TK, KIO, ETPCz), uzupelnienia SN P2,
mapa deduplikacji WSA/NSA. Interpretacje Eureka pozostaja poza wykazem
orzeczen (decyzja Operatora: baza ograniczona do 6 komponentow).
Wyjscie: zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl + METRYKA-N12-v4.json.
Skrypt jest powtarzalny: nic nie kasuje i nie nadpisuje w zrodla/,
poza wlasnymi produktami v4. Istniejace danaco_id z v3 zostaja bez zmian.
"""

import gzip
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

KORZEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZRODLA = os.path.join(KORZEN, "zrodla")
WYCIAG = os.path.join(ZRODLA, "wyciag")
ORZ = os.path.join(ZRODLA, "orzeczenia")
WEJSCIE_BAZA = os.path.join(WYCIAG, "orzeczenia-wykaz-v3.jsonl")
WYJSCIE_V4 = os.path.join(WYCIAG, "orzeczenia-wykaz-v4.jsonl")
WYJSCIE_METRYKA = os.path.join(WYCIAG, "METRYKA-N12-v4.json")
MAPA_DEDUP = os.path.join(WYCIAG, "naprawa", "mapa-przepiec-duplikaty-WSA-NSA.jsonl")
INTERPRETACJE_V1 = os.path.join(WYCIAG, "interpretacje-podatkowe-wykaz.jsonl")

licznik = Counter()
problemy = []


def zglos(tekst):
    if len(problemy) < 200:
        problemy.append(tekst)
    licznik["problemy"] += 1


def log(tekst):
    print("[%s] %s" % (datetime.now().strftime("%H:%M:%S"), tekst), flush=True)


# --- normalizacja ------------------------------------------------------

BIALE = re.compile(r"\s+")
ROK_CYFRY = re.compile(r"^\d{4}$")


def norm_sygnatura(s):
    if not s:
        return None
    s = str(s).replace(" ", " ").strip().upper()
    s = s.replace("–", "-").replace("—", "-")
    s = BIALE.sub(" ", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*-\s*", "-", s)
    return s or None


def norm_data(w):
    """Zwraca YYYY-MM-DD albo None dla roznych zapisow spotykanych w zrodlach."""
    if not w:
        return None
    w = str(w).strip()
    if not w:
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", w)
    if m:
        return "%s-%s-%s" % m.groups()
    m = re.match(r"^(\d{2})-(\d{2})-(\d{4})$", w)
    if m:
        return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", w)
    if m:
        return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
    return None


def klucz(sygnatura_norm, organ, data):
    if not sygnatura_norm or not organ:
        return None
    return (sygnatura_norm, organ, data or "")


# --- wczytanie bazy v2 -------------------------------------------------

def wczytaj_baze():
    """Indeksy bazy v2 bez trzymania calych rekordow w pamieci."""
    po_kluczu = {}
    po_kluczu_bez_daty = defaultdict(list)
    po_portal_id = {}
    po_danaco_id_linia = {}
    braki_id_linie = []
    max_id = 0
    linii = 0
    with open(WEJSCIE_BAZA, encoding="utf-8") as f:
        for nr, wiersz in enumerate(f):
            r = json.loads(wiersz)
            linii += 1
            did = r.get("danaco_id")
            if did:
                max_id = max(max_id, did)
                po_danaco_id_linia[did] = nr
            else:
                braki_id_linie.append(nr)
            syg = r.get("sygnatura_norm") or norm_sygnatura(r.get("sygnatura"))
            organ = r.get("organ")
            data = norm_data(r.get("data_wyroku"))
            k = klucz(syg, organ, data)
            if k and k not in po_kluczu:
                po_kluczu[k] = nr
            if syg and organ:
                po_kluczu_bez_daty[(syg, organ)].append(nr)
            pid = r.get("portal_id")
            if pid:
                po_portal_id[pid] = nr
    licznik["baza:wierszy"] = linii
    licznik["baza:bez-danaco-id"] = len(braki_id_linie)
    return {
        "po_kluczu": po_kluczu,
        "po_kluczu_bez_daty": po_kluczu_bez_daty,
        "po_portal_id": po_portal_id,
        "po_danaco_id_linia": po_danaco_id_linia,
        "braki_id_linie": braki_id_linie,
        "max_id": max_id,
        "linii": linii,
    }


def wczytaj_interpretacje_v1():
    """sygnatura_norm -> danaco_id z osobnego wykazu interpretacji podatkowych."""
    indeks = {}
    for r in czytaj_jsonl(INTERPRETACJE_V1):
        syg = norm_sygnatura(r.get("sygnatura_norm") or r.get("sygnatura"))
        if syg and syg not in indeks:
            indeks[syg] = r.get("danaco_id")
    return indeks


def max_id_z_pliku(sciezka, limit_bajtow=None):
    """Najwyzszy danaco_id w pliku jsonl - regexem, bez parsowania calosci."""
    if not os.path.exists(sciezka):
        return 0
    wz = re.compile(rb'"danaco_id":\s*(\d+)')
    najw = 0
    with open(sciezka, "rb") as f:
        while True:
            kawalek = f.read(64 << 20)
            if not kawalek:
                break
            for m in wz.finditer(kawalek):
                v = int(m.group(1))
                if v > najw:
                    najw = v
            if limit_bajtow and f.tell() > limit_bajtow:
                break
    return najw


# --- zrodla nowego materialu ------------------------------------------

def czytaj_jsonl(sciezka):
    try:
        with open(sciezka, encoding="utf-8", errors="replace") as f:
            for wiersz in f:
                wiersz = wiersz.strip()
                if not wiersz:
                    continue
                try:
                    yield json.loads(wiersz)
                except json.JSONDecodeError:
                    licznik["wiersz-nieczytelny"] += 1
    except FileNotFoundError:
        zglos("brak pliku: %s" % sciezka)
    except OSError as e:
        zglos("blad odczytu %s: %s" % (sciezka, e))


def zrodlo_portal():
    katalog = os.path.join(ORZ, "portal-ms-indeks")
    if not os.path.isdir(katalog):
        return
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".jsonl"):
            continue
        for r in czytaj_jsonl(os.path.join(katalog, nazwa)):
            syg = norm_sygnatura(r.get("signature"))
            data = norm_data(r.get("date"))
            yield {
                "sygnatura": r.get("signature"),
                "sygnatura_norm": syg,
                "data_wyroku": data,
                "organ": "powszechny",
                "sad": None,
                "rodzaj": (r.get("type") or "").lower() or None,
                "znakow_tresci": len(r.get("excerpt") or ""),
                "plik": "portal-ms-indeks/" + nazwa,
                "portal_id": r.get("id"),
                "zrodlo_pozycji": "portal-ms-indeks",
                "galaz": None,
            }


def zrodlo_sn():
    katalog = os.path.join(ORZ, "sn")
    if not os.path.isdir(katalog):
        return
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".jsonl"):
            continue
        for r in czytaj_jsonl(os.path.join(katalog, nazwa)):
            m = r.get("metryka") or {}
            forma = (m.get("forma_orzeczenia") or "").replace(" SN", "").strip() or None
            yield {
                "sygnatura": m.get("sygnatura_sprawy"),
                "sygnatura_norm": norm_sygnatura(m.get("sygnatura_sprawy")),
                "data_wyroku": norm_data(m.get("data_wydania")),
                "organ": "SN",
                "sad": "Sąd Najwyższy",
                "rodzaj": forma,
                "znakow_tresci": len(r.get("tresc") or ""),
                "plik": "sn/" + nazwa,
                "zrodlo_pozycji": "sn-2024-2026",
                "galaz": None,
                "id_zrodla": m.get("id"),
            }


CELEX = re.compile(r"^6(\d{4})(C[JOBCDVXTAP]|T[JOACF]|F[JOT])(\d{4})", re.I)
RODZAJ_CELEX = {"J": "wyrok", "O": "postanowienie", "A": "opinia", "C": "opinia rzecznika"}


def zrodlo_tsue():
    katalog = os.path.join(ORZ, "tsue-cellar")
    if not os.path.isdir(katalog):
        return
    widziane = set()
    for nazwa in sorted(os.listdir(katalog)):
        rdzen = nazwa.split(".")[0]
        m = CELEX.match(rdzen)
        if not m:
            licznik["tsue:celex-nierozpoznany"] += 1
            continue
        rok, typ, numer = m.group(1), m.group(2).upper(), int(m.group(3))
        litera = typ[0]
        sygnatura = "%s-%d/%s" % (litera, numer, rok[2:])
        if rdzen in widziane:
            continue
        widziane.add(rdzen)
        yield {
            "sygnatura": sygnatura,
            "sygnatura_norm": norm_sygnatura(sygnatura),
            "data_wyroku": None,
            "organ": "TSUE",
            "sad": "Trybunał Sprawiedliwości Unii Europejskiej",
            "rodzaj": RODZAJ_CELEX.get(typ[1], None),
            "znakow_tresci": 0,
            "plik": "tsue-cellar/" + nazwa,
            "zrodlo_pozycji": "tsue-cellar",
            "galaz": "miedzynarodowe-europejskie",
            "id_zrodla": rdzen,
        }


def zrodlo_tk():
    widziane = set()
    for r in czytaj_jsonl(os.path.join(ORZ, "tk-ipo", "wykaz.jsonl")):
        dok = r.get("dok_id")
        if dok in widziane:
            continue
        widziane.add(dok)
        yield {
            "sygnatura": r.get("sygnatura"),
            "sygnatura_norm": norm_sygnatura(r.get("sygnatura")),
            "data_wyroku": norm_data(r.get("data")),
            "organ": "TK",
            "sad": "Trybunał Konstytucyjny",
            "rodzaj": (r.get("rodzaj") or "").lower() or None,
            "znakow_tresci": r.get("bajtow") or 0,
            "plik": "tk-ipo/" + (r.get("plik") or ""),
            "zrodlo_pozycji": "tk-ipo",
            "galaz": "konstytucyjne",
            "id_zrodla": dok,
        }


def zrodlo_kio():
    katalog = os.path.join(ORZ, "kio-uzp")
    pliki = ["wykaz-scalony.jsonl", "wykaz.jsonl"] + [
        n for n in sorted(os.listdir(katalog)) if re.match(r"^wykaz-K\d+\.jsonl$", n)
    ] if os.path.isdir(katalog) else []
    widziane = set()
    for nazwa in pliki:
        for r in czytaj_jsonl(os.path.join(katalog, nazwa)):
            ident = r.get("id")
            if ident in widziane:
                licznik["kio:powtorka-w-wykazach"] += 1
                continue
            widziane.add(ident)
            yield {
                "sygnatura": r.get("sygnatura"),
                "sygnatura_norm": norm_sygnatura(r.get("sygnatura")),
                "data_wyroku": norm_data(r.get("data")),
                "organ": "KIO",
                "sad": "Krajowa Izba Odwoławcza",
                "rodzaj": (r.get("rodzaj") or "").lower() or None,
                "znakow_tresci": r.get("bajty") or 0,
                "plik": "kio-uzp/" + (r.get("plik") or nazwa),
                "zrodlo_pozycji": "kio-uzp",
                "galaz": "gospodarcze",
                "id_zrodla": ident,
            }


def zrodlo_etpcz():
    for r in czytaj_jsonl(os.path.join(ORZ, "etpcz-hudoc", "metadane.jsonl")):
        appno = (r.get("appno") or r.get("extractedappno") or "").split(";")[0].strip()
        sygnatura = appno or r.get("ecli") or r.get("itemid")
        data = norm_data(r.get("judgementdate")) or norm_data(r.get("decisiondate"))
        doctype = (r.get("doctype") or "").upper()
        rodzaj = "wyrok" if "JUD" in doctype else ("decyzja" if "DEC" in doctype else None)
        yield {
            "sygnatura": sygnatura,
            "sygnatura_norm": norm_sygnatura(sygnatura),
            "data_wyroku": data,
            "organ": "ETPCz",
            "sad": "Europejski Trybunał Praw Człowieka",
            "rodzaj": rodzaj,
            "znakow_tresci": 0,
            "plik": "etpcz-hudoc/tekst/%s.txt" % r.get("itemid"),
            "zrodlo_pozycji": "etpcz-hudoc",
            "galaz": "miedzynarodowe-europejskie",
            "id_zrodla": r.get("itemid"),
            "klucz_duplikatu": ("etpcz", r.get("ecli") or r.get("itemid")),
            "ecli": r.get("ecli"),
            "jezyk": r.get("languageisocode"),
        }


def zrodlo_eureka():
    katalog = os.path.join(ZRODLA, "interpretacje-eureka", "wykaz")
    if not os.path.isdir(katalog):
        return
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".jsonl"):
            continue
        for r in czytaj_jsonl(os.path.join(katalog, nazwa)):
            autor = r.get("AUTOR") or []
            yield {
                "sygnatura": r.get("SYG"),
                "sygnatura_norm": norm_sygnatura(r.get("SYG")),
                "data_wyroku": norm_data(r.get("DT_WYD")) or norm_data(r.get("DATA_PUBLIKACJI")),
                "organ": "interpretacja",
                "sad": autor[0] if autor else None,
                "rodzaj": (r.get("KATEGORIA_INFORMACJI") or [None])[0],
                "znakow_tresci": len(r.get("TEZA") or ""),
                "ma_teze": bool(r.get("TEZA")),
                "plik": "interpretacje-eureka/wykaz/" + nazwa,
                "zrodlo_pozycji": "interpretacje-eureka",
                "galaz": "poza-orzecznictwem",
                "id_zrodla": r.get("ID_INFORMACJI"),
            }


ZRODLA_NOWE = [
    ("portal-ms-indeks", zrodlo_portal),
    ("sn-2024-2026", zrodlo_sn),
    ("tsue-cellar", zrodlo_tsue),
    ("tk-ipo", zrodlo_tk),
    ("kio-uzp", zrodlo_kio),
    ("etpcz-hudoc", zrodlo_etpcz),
    # ("interpretacje-eureka", zrodlo_eureka) - wylaczone decyzja Operatora:
    # baza ograniczona do 6 komponentow, interpretacje poza wykazem orzeczen
]


# --- uzupelnienia SN P2 ------------------------------------------------

def wczytaj_uzupelnienia_sn():
    """danaco_id -> opis lepszej tresci z pobrania SN P2."""
    katalog = os.path.join(ORZ, "sn-p2-uzupelnienia")
    wynik = {}
    if not os.path.isdir(katalog):
        return wynik
    for podkatalog in sorted(os.listdir(katalog)):
        plik = os.path.join(katalog, podkatalog, "wyniki.jsonl")
        if not os.path.exists(plik):
            continue
        for r in czytaj_jsonl(plik):
            poz = r.get("pozycja") or {}
            did = poz.get("danaco_id")
            if not did or r.get("status") != "ok":
                licznik["sn-p2:pominiete"] += 1
                continue
            orzeczenia = r.get("orzeczenia_sn") or []
            if not orzeczenia:
                continue
            najdluzsze = max(orzeczenia, key=lambda o: len(o.get("tresc") or ""))
            znakow = len(najdluzsze.get("tresc") or "")
            poprzednie = wynik.get(did)
            if poprzednie and poprzednie["znakow_tresci_sn_p2"] >= znakow:
                continue
            wynik[did] = {
                "zrodlo": "sn-p2-uzupelnienia/%s" % podkatalog,
                "dopasowanie": r.get("dopasowanie"),
                "znakow_tresci_sn_p2": znakow,
                "id_sn": (najdluzsze.get("metryka") or {}).get("id"),
                "wariantow": len(orzeczenia),
                "pobrano": r.get("pobrano"),
            }
    return wynik


# --- mapa deduplikacji -------------------------------------------------

def wczytaj_mape_dedup():
    mapa = {}
    for r in czytaj_jsonl(MAPA_DEDUP):
        u = r.get("danaco_id_usuniety")
        o = r.get("danaco_id_ocalaly")
        if u and o:
            mapa[u] = o
    return mapa


# --- scalenie ----------------------------------------------------------

def main():
    start = time.time()
    log("wczytywanie bazy v3")
    baza = wczytaj_baze()
    log("baza v3: %d wierszy, max danaco_id=%d, bez id=%d"
        % (baza["linii"], baza["max_id"], licznik["baza:bez-danaco-id"]))

    log("ustalanie progu numeracji")
    # prog = maksimum z bazy v3 oraz (jesli plik istnieje) wykazu interpretacji;
    # brakujacy plik daje 0 i jest pomijany, nie przerywa biegu
    progi = {
        "orzeczenia-wykaz-v3": baza["max_id"],
        "interpretacje-podatkowe-wykaz": max_id_z_pliku(INTERPRETACJE_V1),
    }
    nastepny_id = max(progi.values()) + 1
    poczatek_numeracji = nastepny_id
    log("progi %s -> numeracja od %d" % (progi, nastepny_id))

    log("wczytywanie uzupelnien SN P2 i mapy deduplikacji")
    uzupelnienia = wczytaj_uzupelnienia_sn()
    mapa_dedup = wczytaj_mape_dedup()
    log("uzupelnienia SN P2: %d, mapa deduplikacji: %d" % (len(uzupelnienia), len(mapa_dedup)))

    # poprawki do wierszy bazy oraz nowe rekordy
    poprawki = {}
    nowe = []
    klucze_nowe = {}
    statystyka = defaultdict(Counter)

    # wykaz interpretacji podatkowych czytany tylko, gdy Eureka jest wsrod zrodel
    interpretacje_v1 = {}
    if any(n == "interpretacje-eureka" for n, _ in ZRODLA_NOWE):
        interpretacje_v1 = wczytaj_interpretacje_v1()
        log("wykaz interpretacji podatkowych: %d sygnatur" % len(interpretacje_v1))

    for nazwa_zrodla, generator in ZRODLA_NOWE:
        log("scalanie zrodla %s" % nazwa_zrodla)
        licznik_zrodla = statystyka[nazwa_zrodla]
        for poz in generator():
            licznik_zrodla["wejscie"] += 1
            syg = poz.get("sygnatura_norm")
            if not syg:
                licznik_zrodla["bez-sygnatury"] += 1
            if nazwa_zrodla == "interpretacje-eureka" and syg in interpretacje_v1:
                licznik_zrodla["dopasowane"] += 1
                licznik_zrodla["dopasowane:interpretacje-podatkowe-wykaz"] += 1
                continue
            organ = poz.get("organ")
            data = poz.get("data_wyroku")
            linia = None
            sposob = None
            pid = poz.get("portal_id")
            if pid and pid in baza["po_portal_id"]:
                linia = baza["po_portal_id"][pid]
                sposob = "portal_id"
            if linia is None:
                k = klucz(syg, organ, data)
                if k and k in baza["po_kluczu"]:
                    linia = baza["po_kluczu"][k]
                    sposob = "sygnatura+organ+data"
            if linia is None and syg and organ:
                kandydaci = baza["po_kluczu_bez_daty"].get((syg, organ))
                if kandydaci and len(kandydaci) == 1:
                    linia = kandydaci[0]
                    sposob = "sygnatura+organ"
                elif kandydaci:
                    licznik_zrodla["dopasowanie-niejednoznaczne"] += 1

            if linia is not None:
                licznik_zrodla["dopasowane"] += 1
                licznik_zrodla["dopasowane:" + sposob] += 1
                p = poprawki.setdefault(linia, {"zrodla_nowego_materialu": []})
                wpis = {
                    "zrodlo": nazwa_zrodla,
                    "sposob_dopasowania": sposob,
                    "plik": poz.get("plik"),
                }
                if poz.get("id_zrodla") is not None:
                    wpis["id_zrodla"] = poz["id_zrodla"]
                p["zrodla_nowego_materialu"].append(wpis)
                if poz.get("znakow_tresci"):
                    p["znakow_tresci_nowy_material"] = max(
                        p.get("znakow_tresci_nowy_material", 0), poz["znakow_tresci"])
                if data and nazwa_zrodla != "portal-ms-indeks":
                    p.setdefault("data_z_nowego_materialu", data)
                continue

            # brak dopasowania do bazy: kontrola powtorzen w nowym materiale
            k_nowy = (poz.get("klucz_duplikatu") or klucz(syg, organ, data)
                      or ("brak-klucza", nazwa_zrodla, poz.get("id_zrodla")))
            if k_nowy in klucze_nowe:
                licznik_zrodla["duplikat-w-nowym-materiale"] += 1
                poz["duplikat_do"] = klucze_nowe[k_nowy]
                poz["rodzaj_duplikatu"] = "powtorzenie-w-nowym-materiale"
            else:
                licznik_zrodla["nowe"] += 1
            poz["danaco_id"] = nastepny_id
            klucze_nowe.setdefault(k_nowy, nastepny_id)
            nastepny_id += 1
            nowe.append(poz)

    # pozycje bazy bez danaco_id (Portal MS) dostaja numer z tej samej ciaglosci
    for linia in baza["braki_id_linie"]:
        p = poprawki.setdefault(linia, {"zrodla_nowego_materialu": []})
        p["danaco_id_nadany"] = nastepny_id
        nastepny_id += 1
    licznik["baza:nadane-danaco-id"] = len(baza["braki_id_linie"])

    # uzupelnienia SN P2 podpiete do istniejacych danaco_id
    podpiete = 0
    nieznane = 0
    for did, opis in uzupelnienia.items():
        cel = did
        while cel in mapa_dedup:
            cel = mapa_dedup[cel]
        linia = baza["po_danaco_id_linia"].get(cel)
        if linia is None:
            nieznane += 1
            continue
        p = poprawki.setdefault(linia, {"zrodla_nowego_materialu": []})
        p["uzupelnienie_sn_p2"] = dict(opis, danaco_id_zrodlowy=did)
        podpiete += 1
    licznik["sn-p2:podpiete"] = podpiete
    licznik["sn-p2:bez-pozycji-w-bazie"] = nieznane
    log("uzupelnienia SN P2 podpiete: %d, bez pozycji: %d" % (podpiete, nieznane))

    # zapis v4
    log("zapis %s" % WYJSCIE_V4)
    tymczasowy = WYJSCIE_V4 + ".w-toku"
    zapisanych = 0
    with open(WEJSCIE_BAZA, encoding="utf-8") as we, open(tymczasowy, "w", encoding="utf-8") as wy:
        for nr, wiersz in enumerate(we):
            p = poprawki.get(nr)
            if p is None:
                wy.write(wiersz)
                zapisanych += 1
                continue
            r = json.loads(wiersz)
            if p.get("danaco_id_nadany") and not r.get("danaco_id"):
                r["danaco_id"] = p["danaco_id_nadany"]
                r["zrodlo_danaco_id"] = "n12-nadanie"
            if p.get("zrodla_nowego_materialu"):
                r["zrodla_nowego_materialu"] = p["zrodla_nowego_materialu"]
            if "znakow_tresci_nowy_material" in p:
                r["znakow_tresci_nowy_material"] = p["znakow_tresci_nowy_material"]
            if p.get("data_z_nowego_materialu") and not r.get("data_wyroku"):
                r["data_wyroku"] = p["data_z_nowego_materialu"]
                r["sposob_odczytu_daty"] = "nowy-material"
            if p.get("uzupelnienie_sn_p2"):
                r["uzupelnienie_sn_p2"] = p["uzupelnienie_sn_p2"]
                wady = list(r.get("wady") or [])
                if "brak-tresci" in wady:
                    wady.remove("brak-tresci")
                r["wady"] = wady
                r["lepsza_tresc"] = "sn-p2-uzupelnienia"
            wy.write(json.dumps(r, ensure_ascii=False) + "\n")
            zapisanych += 1

        for poz in nowe:
            r = {
                "danaco_id": poz["danaco_id"],
                "sygnatura": poz.get("sygnatura"),
                "sygnatura_norm": poz.get("sygnatura_norm"),
                "data_wyroku": poz.get("data_wyroku"),
                "data_z_naglowka": None,
                "data_pewna": bool(poz.get("data_wyroku")),
                "organ": poz.get("organ"),
                "sad": poz.get("sad"),
                "jednostka_id": None,
                "wydzial": None,
                "galaz": poz.get("galaz"),
                "zrodlo_przypisania_galezi": "organ" if poz.get("galaz") else "brak-przypisania",
                "rodzaj": poz.get("rodzaj"),
                "ma_teze": bool(poz.get("ma_teze")),
                "znakow_tresci": poz.get("znakow_tresci") or 0,
                "plik": poz.get("plik"),
                "duplikat_do": poz.get("duplikat_do"),
                "rodzaj_duplikatu": poz.get("rodzaj_duplikatu"),
                "wady": [] if poz.get("znakow_tresci") else ["tresc-jeszcze-niepobrana"],
                "zrodlo_pozycji": poz.get("zrodlo_pozycji"),
                "sposob_odczytu_daty": "metryka-zrodla" if poz.get("data_wyroku") else "nie-znaleziono",
                "nowy_material_n12": True,
            }
            for pole in ("portal_id", "id_zrodla", "ecli", "jezyk"):
                if poz.get(pole) is not None:
                    r[pole] = poz[pole]
            wy.write(json.dumps(r, ensure_ascii=False) + "\n")
            zapisanych += 1
    os.replace(tymczasowy, WYJSCIE_V4)
    log("zapisano %d wierszy" % zapisanych)

    metryka = {
        "luka": "N12",
        "skrypt": os.path.relpath(os.path.abspath(__file__), KORZEN),
        "czas_zakonczenia": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "czas_biegu_sekund": round(time.time() - start, 1),
        "wejscie": {
            "wykaz_baza": os.path.relpath(WEJSCIE_BAZA, KORZEN),
            "wierszy_baza": baza["linii"],
            "bez_danaco_id_w_bazie": licznik["baza:bez-danaco-id"],
            "mapa_deduplikacji": os.path.relpath(MAPA_DEDUP, KORZEN),
            "par_deduplikacji": len(mapa_dedup),
        },
        "wyjscie": {
            "wykaz_v4": os.path.relpath(WYJSCIE_V4, KORZEN),
            "wierszy_v4": zapisanych,
            "nowych_pozycji": len(nowe),
        },
        "numeracja": {
            "progi_zrodlowe": progi,
            "pierwszy_nadany_danaco_id": poczatek_numeracji,
            "ostatni_nadany_danaco_id": nastepny_id - 1,
            "nadanych": nastepny_id - poczatek_numeracji,
            "nadane_nowym_pozycjom": len(nowe),
            "nadane_pozycjom_bazy_bez_id": licznik["baza:nadane-danaco-id"],
            "kolizji": sum(1 for i in range(poczatek_numeracji, nastepny_id)
                           if i in baza["po_danaco_id_linia"]),
        },
        "zrodla": {
            nazwa: dict(stat) for nazwa, stat in statystyka.items()
        },
        "uzupelnienia_sn_p2": {
            "pozycji_w_wynikach": len(uzupelnienia),
            "podpietych_do_danaco_id": podpiete,
            "bez_pozycji_w_bazie": nieznane,
        },
        "liczniki_dodatkowe": dict(licznik),
        "problemy": problemy,
    }
    with open(WYJSCIE_METRYKA, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    log("metryka: %s" % WYJSCIE_METRYKA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
