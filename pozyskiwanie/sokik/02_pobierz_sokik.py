#!/usr/bin/env python3
"""Etap 2/3: pobranie wyrokow SOKiK z Portalu Orzeczen po sygnaturze.

Metoda ta sama, co pozyskiwanie/portal-ms/: ncourt-api, wlasny User-Agent z kontaktem,
timeouty, ponowienia z narastajacym odczekaniem. Roznica: tu szukamy po sygnaturze
(parametr signature=), a nie po oknie dat.

Wejscie:  katalogowanie/pobieranie-sokik/do-pobrania.jsonl  (sygnatury spoza korpusu)
Wyjscie:  zrodla/03-orzecznictwo/sokik-klauzule/metadane/<klucz>.json   (metryka + wykaz dokumentow)
          zrodla/03-orzecznictwo/sokik-klauzule/tresc/<klucz>__<n>.txt  (tresc wydobyta do tekstu)
          katalogowanie/pobieranie-sokik/stan-pobierania.json           (licznik na zywo)
          katalogowanie/pobieranie-sokik/bez-portalu.jsonl              (0 trafien -> kandydaci UOKiK)

Zasady operacyjne (z polecenia):
  - najwyzej 4 rownolegle, odstep miedzy zadaniami; niski priorytet CPU (uruchamiac przez nice);
  - wznawialne: sygnatura z gotowym plikiem metadane pomijana;
  - blokada adresu (403/429/odmowa polaczenia serią) => pauza 20 min i ponowienie RESZTY,
    bez obchodzenia z innych serwerow;
  - nic nie kasuje, pisze wylacznie do nowych katalogow.
"""
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from xml.etree import ElementTree as ET

BAZA = "https://apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
ROOT = "/danaco/projekty/danaco-lex"
IN = f"{ROOT}/katalogowanie/pobieranie-sokik/do-pobrania.jsonl"
META = f"{ROOT}/zrodla/03-orzecznictwo/sokik-klauzule/metadane"
TRESC = f"{ROOT}/zrodla/03-orzecznictwo/sokik-klauzule/tresc"
STAN = f"{ROOT}/katalogowanie/pobieranie-sokik/stan-pobierania.json"
BEZP = f"{ROOT}/katalogowanie/pobieranie-sokik/bez-portalu.jsonl"

WORKERS = 4
ODSTEP = 0.6          # sekundy pauzy po kazdym zadaniu (per watek)
PAUZA_BLOKADY = 1200  # 20 min

BLOCK_TAGS = {"xText", "xName", "xTitle", "xUnit", "xRows", "xRow", "xClmn"}

_licz_lock = threading.Lock()
LICZ = {"przetworzone": 0, "z_wyrokiem": 0, "bez_wyroku": 0,
        "dokumentow": 0, "bledy": 0, "start": time.time()}
_blok_lock = threading.Lock()
BLOK = {"seria": 0, "zablokowany": False}


def norm(s):
    return re.sub(r"\s+", " ", (s or "").upper()).strip()


def tight(s):
    return norm(s).replace(" ", "")


def klucz_pliku(sygn_norm):
    return re.sub(r"[^A-Za-z0-9]+", "_", sygn_norm).strip("_")


def status_pliku(plik):
    """Zwraca status z gotowego pliku metadane albo None, gdy pliku nie ma."""
    if not (os.path.exists(plik) and os.path.getsize(plik) > 0):
        return None
    try:
        with open(plik, encoding="utf-8") as f:
            return json.load(f).get("status")
    except Exception:
        return None


def warianty_zapytania(raw_list, sygn_norm):
    """Kandydaci zapytania do Portalu: postac surowa + oczyszczona (bez 'sygn.',
    ze spacja przed numerem)."""
    baza = list(raw_list) + [sygn_norm]
    war = []
    for s in baza:
        if not s:
            continue
        s0 = re.sub(r"^\s*SYGN?\.?\s*(AKT\s*)?", "", s, flags=re.IGNORECASE).strip()
        # wstaw spacje miedzy litera oznaczenia a numerem: 'AmC1049/16' -> 'AmC 1049/16'
        s1 = re.sub(r"([A-Za-z])(\d)", r"\1 \2", s0)
        for cand in (s0, s1):
            cand = re.sub(r"\s+", " ", cand).strip()
            if cand and cand not in war:
                war.append(cand)
    return war


def zapytaj(url):
    """(status, dane|None). status: 200/404/BLOK/ERR."""
    for i in range(3):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=90) as o:
                with _blok_lock:
                    BLOK["seria"] = 0
                return o.status, o.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, None
            if e.code in (403, 429, 503):
                with _blok_lock:
                    BLOK["seria"] += 1
                    if BLOK["seria"] >= 8:
                        BLOK["zablokowany"] = True
                if i == 2:
                    return "BLOK", None
            elif i == 2:
                return "ERR", None
        except Exception:
            with _blok_lock:
                BLOK["seria"] += 1
                if BLOK["seria"] >= 12:
                    BLOK["zablokowany"] = True
            if i == 2:
                return "ERR", None
        time.sleep(1.5 * (i + 1))
    return "ERR", None


def xml_na_tekst(s):
    try:
        root = ET.fromstring(s)
    except ET.ParseError:
        import html
        return html.unescape(re.sub(r"<[^>]+>", " ", s)).strip()
    out = []

    def walk(el):
        tag = el.tag.split("}")[-1]
        if el.text:
            out.append(el.text)
        for ch in el:
            walk(ch)
        if tag in BLOCK_TAGS:
            out.append("\n")
        if el.tail:
            out.append(el.tail)

    walk(root)
    txt = "".join(out)
    txt = re.sub(r"[ \t]+", " ", txt)
    txt = re.sub(r" *\n *", "\n", txt)
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()


def parse_details(s):
    try:
        root = ET.fromstring(s)
    except Exception:
        return {}
    d = {}
    for pole in ("signature", "date", "publicationDate", "courtId",
                 "departmentId", "type", "chairman"):
        el = root.find(pole)
        if el is not None and el.text:
            d[pole] = el.text.strip()
    d["judges"] = [j.text.strip() for j in root.findall(".//judge") if j.text]
    d["themePhrases"] = [t.text.strip() for t in root.findall(".//themePhrase") if t.text]
    d["references"] = [r.text.strip() for r in root.findall(".//reference") if r.text]
    d["legalBases"] = [r.text.strip() for r in root.findall(".//legalBasis") if r.text]
    d["relatedCases"] = [r.text.strip() for r in root.findall(".//relatedCourtCase") if r.text]
    return d


def szukaj_sygnatury(sygn):
    url = f"{BAZA}/judgements?limit=50&signature={urllib.parse.quote(sygn)}"
    st, dane = zapytaj(url)
    if st != 200 or not dane:
        return st, []
    try:
        root = ET.fromstring(dane)
    except ET.ParseError:
        return "ERR", []
    poz = []
    for j in root.findall(".//judgement"):
        jid = j.findtext("id")
        jsig = j.findtext("signature") or ""
        if not jid:
            continue
        poz.append({
            "id": jid.strip(),
            "signature": jsig.strip(),
            "date": (j.findtext("date") or "").strip(),
            "courtId": (j.findtext("courtId") or "").strip(),
            "departmentId": (j.findtext("departmentId") or "").strip(),
            "type": (j.findtext("type") or "").strip(),
        })
    return 200, poz


def przetworz(rek):
    sygn_norm = rek["sygn_sokik_norm"]
    klucz = klucz_pliku(sygn_norm)
    plik_meta = f"{META}/{klucz}.json"
    if status_pliku(plik_meta) == "ok":
        return ("pominiety", klucz, 0)

    raw_list = rek.get("sygn_sokik_raw") or [sygn_norm]
    # najpierw postac surowa (Portal ja rozpoznaje), potem oczyszczona/znormalizowana
    proby = warianty_zapytania(raw_list, sygn_norm)
    poz = []
    ostatni_st = "ERR"
    for s in proby:
        st, p = szukaj_sygnatury(s)
        time.sleep(ODSTEP)
        ostatni_st = st
        if st == "BLOK":
            return ("blok", klucz, 0)
        if p:
            # filtr: sygnatura dokumentu musi byc scisle rowna docelowej (po tight)
            docelowy = tight(sygn_norm)
            poz = [x for x in p if tight(x["signature"]) == docelowy]
            if poz:
                break
    if not poz:
        if ostatni_st not in (200, 404):
            # blad przejsciowy -> nie utrwalaj, pozwol ponowic w kolejnej rundzie
            with _licz_lock:
                LICZ["bledy"] += 1
            return ("blok", klucz, 0)
        rekord = {
            "sygn_sokik_norm": sygn_norm,
            "sygn_sokik_raw": raw_list,
            "data_wyroku_klauzula": rek.get("data_wyroku"),
            "sad_klauzula": rek.get("sad"),
            "details_id": rek.get("details_id"),
            "n_klauzul": rek.get("n_klauzul"),
            "zrodlo_dopasowania": "brak",
            "status": "brak-w-portalu",
            "dokumenty": [],
        }
        with open(plik_meta, "w", encoding="utf-8") as f:
            json.dump(rekord, f, ensure_ascii=False, indent=1)
        with _licz_lock:
            LICZ["bez_wyroku"] += 1
        with open(BEZP, "a", encoding="utf-8") as f:
            f.write(json.dumps({"sygn_sokik_norm": sygn_norm,
                                "details_id": rek.get("details_id"),
                                "n_klauzul": rek.get("n_klauzul")},
                               ensure_ascii=False) + "\n")
        return ("brak", klucz, 0)

    dokumenty = []
    for i, j in enumerate(poz):
        jid = j["id"]
        st_d, dd = zapytaj(f"{BAZA}/judgement/details?id={urllib.parse.quote(jid)}")
        time.sleep(ODSTEP)
        st_c, cc = zapytaj(f"{BAZA}/judgement/content?id={urllib.parse.quote(jid)}")
        time.sleep(ODSTEP)
        det = parse_details(dd.decode("utf-8", "replace")) if (st_d == 200 and dd) else {}
        ma_tresc = st_c == 200 and cc
        plik_tresc = None
        znakow = 0
        if ma_tresc:
            txt = xml_na_tekst(cc.decode("utf-8", "replace"))
            znakow = len(txt)
            plik_tresc = f"{klucz}__{i}.txt"
            with open(f"{TRESC}/{plik_tresc}", "w", encoding="utf-8") as f:
                f.write(txt)
        dokumenty.append({
            "portal_id": jid,
            "signature": j["signature"],
            "date": det.get("date") or j["date"],
            "courtId": j["courtId"],
            "departmentId": j["departmentId"],
            "type": det.get("type") or j["type"],
            "chairman": det.get("chairman"),
            "judges": det.get("judges"),
            "themePhrases": det.get("themePhrases"),
            "references": det.get("references"),
            "relatedCases": det.get("relatedCases"),
            "ma_tresc": bool(ma_tresc),
            "plik_tresc": plik_tresc,
            "znakow_tresci": znakow,
        })

    rekord = {
        "sygn_sokik_norm": sygn_norm,
        "sygn_sokik_raw": raw_list,
        "data_wyroku_klauzula": rek.get("data_wyroku"),
        "sad_klauzula": rek.get("sad"),
        "details_id": rek.get("details_id"),
        "n_klauzul": rek.get("n_klauzul"),
        "zrodlo_dopasowania": "pobrane-portal",
        "status": "ok",
        "dokumenty": dokumenty,
    }
    with open(plik_meta, "w", encoding="utf-8") as f:
        json.dump(rekord, f, ensure_ascii=False, indent=1)
    with _licz_lock:
        LICZ["z_wyrokiem"] += 1
        LICZ["dokumentow"] += len(dokumenty)
    return ("ok", klucz, len(dokumenty))


def zapisz_stan(pozostalo):
    with _licz_lock:
        czas = time.time() - LICZ["start"]
        st = dict(LICZ)
    st["czas_s"] = round(czas, 0)
    st["tempo_syg_na_min"] = round(60 * st["przetworzone"] / max(czas, 1), 1)
    st["pozostalo"] = pozostalo
    st["zablokowany"] = BLOK["zablokowany"]
    st["czas_iso"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with open(STAN, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def main():
    os.makedirs(META, exist_ok=True)
    os.makedirs(TRESC, exist_ok=True)
    limit = None
    if len(sys.argv) > 1 and sys.argv[1].startswith("--limit"):
        limit = int(sys.argv[1].split("=")[1])

    rekordy = []
    with open(IN, encoding="utf-8") as f:
        for l in f:
            l = l.strip()
            if l:
                rekordy.append(json.loads(l))
    # pomin juz zrobione (status ok); status brak/blad zostanie ponowiony
    do_zrobienia = [r for r in rekordy
                    if status_pliku(f"{META}/{klucz_pliku(r['sygn_sokik_norm'])}.json") != "ok"]
    if limit:
        do_zrobienia = do_zrobienia[:limit]
    print(f"sygnatur wejsciowych: {len(rekordy)}  do zrobienia (po wznowieniu): {len(do_zrobienia)}",
          flush=True)

    kolejka = list(do_zrobienia)
    runda = 0
    while kolejka:
        runda += 1
        with _blok_lock:
            BLOK["zablokowany"] = False
            BLOK["seria"] = 0
        nieudane = []
        with ThreadPoolExecutor(max_workers=WORKERS) as pula:
            fut = {pula.submit(przetworz, r): r for r in kolejka}
            done = 0
            for f in as_completed(fut):
                r = fut[f]
                done += 1
                try:
                    wynik, klucz, nd = f.result()
                except Exception:
                    wynik = "wyjatek"
                    with _licz_lock:
                        LICZ["bledy"] += 1
                if wynik in ("ok", "brak", "pominiety"):
                    with _licz_lock:
                        if wynik != "pominiety":
                            LICZ["przetworzone"] += 1
                elif wynik == "blok":
                    nieudane.append(r)
                if done % 25 == 0:
                    with _licz_lock:
                        c = time.time() - LICZ["start"]
                        print(f"  runda {runda}  {done}/{len(kolejka)}  "
                              f"z_wyrokiem={LICZ['z_wyrokiem']} bez={LICZ['bez_wyroku']} "
                              f"dok={LICZ['dokumentow']} bledy={LICZ['bledy']}  "
                              f"{60*LICZ['przetworzone']/max(c,1):.1f} syg/min", flush=True)
                    zapisz_stan(len(kolejka) - done + len(nieudane))
                if BLOK["zablokowany"]:
                    # dokoncz biezace, ale przerwij kolejkowanie reszty
                    pass
        # zbierz sygnatury bez pliku (blok/wyjatek) do ponowienia
        kolejka = [r for r in kolejka
                   if not os.path.exists(f"{META}/{klucz_pliku(r['sygn_sokik_norm'])}.json")]
        zapisz_stan(len(kolejka))
        if kolejka:
            print(f"pozostalo {len(kolejka)} sygnatur (blokada/blad). Pauza {PAUZA_BLOKADY//60} min, "
                  f"ponowienie bez obchodzenia z innych serwerow.", flush=True)
            time.sleep(PAUZA_BLOKADY)

    zapisz_stan(0)
    with _licz_lock:
        print(f"\nKONIEC. z_wyrokiem={LICZ['z_wyrokiem']} bez_wyroku={LICZ['bez_wyroku']} "
              f"dokumentow={LICZ['dokumentow']} bledy={LICZ['bledy']} "
              f"czas={time.time()-LICZ['start']:.0f}s", flush=True)


if __name__ == "__main__":
    main()
