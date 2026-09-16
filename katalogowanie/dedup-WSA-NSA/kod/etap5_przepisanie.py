#!/usr/bin/env python3
"""Etap 5 — fizyczne usunięcie duplikatów: przepisanie plików treści i wykazu.

Użycie:
  etap5_przepisanie.py <katalog_przebiegu> <katalog_wyniku> przygotuj
  etap5_przepisanie.py <katalog_przebiegu> <katalog_wyniku> zamien

„przygotuj" pisze obok każdego pliku plik nowy (`*.nowy-dup`) bez usuniętych rekordów,
z rekordami ocalałymi po scaleniu, i sprawdza go ponownym odczytem (liczba wierszy,
brak żadnego usuniętego identyfikatora, obecność każdego scalenia). Nic jeszcze nie
jest podmienione.
„zamien" składa kosz, zakłada w koszu twarde dowiązanie do każdego pliku pierwotnego
(pełna kopia stanu sprzed zmiany, bez kopiowania bajtów) i dopiero wtedy podmienia
nazwę pliku nowego na pierwotną — `os.replace` jest atomowe, więc czytelnik widzi
albo plik stary, albo nowy, nigdy połowę.

Dlaczego tak ostrożnie: orzeczeń NSA i WSA nie da się pobrać ponownie. Kosz zawiera
(1) usunięte rekordy w całości — bajt w bajt, (2) wersje ocalałych sprzed scalenia,
(3) dowiązania do plików sprzed zmiany. Każdy krok da się cofnąć.
Oryginalnych paczek źródłowych (zrodla/orzeczenia/*, stara-baza/) ten etap nie dotyka.
"""

import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_dup import KATALOG_ORZ, ORGANY, WYKAZ, json_dumps, wiersze_pliku, wiersze_zst  # noqa: E402

import pyarrow as pa  # noqa: E402

PRZEBIEG = sys.argv[1]
WYNIK = sys.argv[2]
TRYB = sys.argv[3]

KOSZ = "/danaco/kosz/danaco-lex"
KOSZ_USUNIETE = f"{KOSZ}/duplikaty-WSA-NSA-20260914.jsonl.zst"
KOSZ_OCALALE = f"{KOSZ}/duplikaty-WSA-NSA-20260914-ocalale-przed-scaleniem.jsonl.zst"
KOSZ_PLIKI = f"{KOSZ}/duplikaty-WSA-NSA-20260914-pliki-przed-zmiana"
CZESCI = f"{PRZEBIEG}/kosz-czesci"
PRZYROSTEK = ".nowy-dup"
PROCESOW = 3  # każdy proces roboczy ma obok siebie kompresor zstd: 3 + 3 = 6

RE_DID_TRESC = re.compile(rb'"danaco_id": (\d+)')
RE_DUP_TRESC = re.compile(rb'"duplikat_danaco_id": (\d+)')
RE_DID_WYKAZ = re.compile(rb'^\{"danaco_id": (\d+|null),')
RE_DUP_WYKAZ = re.compile(rb'"duplikat_do": (\d+)')

USUNIETE = {}   # danaco_id usuniętego → danaco_id ocalałego
PLAN = {}       # danaco_id ocalałego → zmiany
PLIK_USUNIETEGO = {}


def wczytaj():
    for w in open(f"{WYNIK}/mapa-przepiec.jsonl", "rb"):
        m = json.loads(w)
        USUNIETE[m["danaco_id_usuniety"]] = m["danaco_id_ocalaly"]
        PLIK_USUNIETEGO[m["danaco_id_usuniety"]] = m["plik_usuniety"]
    for w in open(f"{PRZEBIEG}/plan-scalenia.jsonl", "rb"):
        p = json.loads(w)
        PLAN[p["danaco_id"]] = p


def stan_plikow():
    wynik = {}
    for w in open(f"{PRZEBIEG}/../stan-plikow-przed.txt"):
        sciezka, rozmiar, mtime = w.rstrip("\n").split("|")
        wynik[sciezka] = (int(rozmiar), int(mtime))
    return wynik


def sprawdz_niezmienione():
    zle = []
    for sciezka, (rozmiar, mtime) in stan_plikow().items():
        st = os.stat(sciezka)
        if (st.st_size, int(st.st_mtime)) != (rozmiar, mtime):
            zle.append(sciezka)
    if zle:
        raise SystemExit(f"PRZERWANE: pliki zmienione od chwili pomiaru (ktoś inny pisze?): {zle}")


def remap(did, wlasny):
    """Odsyłacz do usuniętego rekordu przepinamy na ocalałego; odsyłacz do samego siebie
    znika (rekord był oznaczony jako duplikat rekordu, który właśnie scalił)."""
    nowy = USUNIETE.get(did, did)
    return None if nowy == wlasny else nowy


def przepisz_plik(zadanie):
    organ, nazwa = zadanie
    wzgledna = f"{organ}/{nazwa}"
    sciezka = f"{KATALOG_ORZ}/{wzgledna}"
    nowy = sciezka + PRZYROSTEK
    rdzen = wzgledna.replace("/", "-").replace(".jsonl.zst", "")
    licz = Counter()
    kompresor = subprocess.Popen(["zstd", "-q", "-3", "--check", "-T1", "-f", "-o", nowy],
                                 stdin=subprocess.PIPE, bufsize=4 << 20)
    f_us = pa.OSFile(f"{CZESCI}/usuniete-{rdzen}.zst", "wb")
    k_us = pa.CompressedOutputStream(f_us, "zstd")
    f_oc = pa.OSFile(f"{CZESCI}/ocalale-{rdzen}.zst", "wb")
    k_oc = pa.CompressedOutputStream(f_oc, "zstd")
    usuniete_tu = set()
    scalone_tu = set()
    for nr, w in enumerate(wiersze_zst(sciezka)):
        licz["wierszy_przed"] += 1
        if not w.strip():
            kompresor.stdin.write(w + b"\n")
            licz["wierszy_po"] += 1
            continue
        idy = RE_DID_TRESC.findall(w)
        if len(idy) != 1:
            raise RuntimeError(f"{wzgledna}:{nr}: oczekiwano jednego danaco_id, jest {len(idy)}")
        did = int(idy[0])
        if did in USUNIETE:
            if PLIK_USUNIETEGO[did] != wzgledna:
                raise RuntimeError(f"{did} usuwany z {PLIK_USUNIETEGO[did]}, a leży w {wzgledna}")
            naglowek = json_dumps({"typ": "rekord_tresci", "plik": wzgledna, "nr": nr,
                                   "danaco_id": did, "danaco_id_ocalaly": USUNIETE[did]})
            k_us.write(naglowek[:-1].encode("utf-8") + b', "rekord": ' + w + b"}\n")
            usuniete_tu.add(did)
            licz["usunietych"] += 1
            continue
        m_dup = RE_DUP_TRESC.search(w)
        dup_do_usunietego = bool(m_dup) and int(m_dup.group(1)) in USUNIETE
        if did in PLAN or dup_do_usunietego:
            d = json.loads(w)
            if d.get("danaco_id") != did:
                raise RuntimeError(f"{wzgledna}:{nr}: danaco_id z wyrażenia ≠ z JSON")
            if did in PLAN:
                for k, v in PLAN[did]["tresc"].items():
                    d[k] = v
                scalone_tu.add(did)
                licz["scalonych"] += 1
            if dup_do_usunietego:
                d["duplikat_danaco_id"] = remap(d["duplikat_danaco_id"], did)
                licz["przepietych_odsylaczy_duplikat_danaco_id"] += 1
            naglowek = json_dumps({"typ": "rekord_tresci_przed_scaleniem", "plik": wzgledna, "nr": nr,
                                   "danaco_id": did})
            k_oc.write(naglowek[:-1].encode("utf-8") + b', "rekord": ' + w + b"}\n")
            w = json_dumps(d).encode("utf-8")
        kompresor.stdin.write(w + b"\n")
        licz["wierszy_po"] += 1
    kompresor.stdin.close()
    if kompresor.wait() != 0:
        raise RuntimeError(f"zstd zakończył się błędem dla {nowy}")
    k_us.close(); f_us.close(); k_oc.close(); f_oc.close()

    # kontrola pliku nowego ponownym odczytem
    oczekiwane_usuniete = {r for r, p in PLIK_USUNIETEGO.items() if p == wzgledna}
    if usuniete_tu != oczekiwane_usuniete:
        raise RuntimeError(f"{wzgledna}: usunięto {len(usuniete_tu)}, oczekiwano {len(oczekiwane_usuniete)}")
    oczekiwane_scalone = {s for s, p in PLAN.items() if p["plik"] == wzgledna}
    if scalone_tu != oczekiwane_scalone:
        raise RuntimeError(f"{wzgledna}: scalono {len(scalone_tu)}, oczekiwano {len(oczekiwane_scalone)}")
    kontrola = Counter()
    for w in wiersze_zst(nowy):
        kontrola["wierszy"] += 1
        if not w.strip():
            continue
        m = RE_DID_TRESC.search(w)
        did = int(m.group(1))
        if did in USUNIETE:
            raise RuntimeError(f"{nowy}: usunięty {did} nadal obecny")
        if did in PLAN:
            kontrola["scalonych"] += 1
            if b'"duplikaty_scalone"' not in w:
                raise RuntimeError(f"{nowy}: {did} bez pola duplikaty_scalone")
    if kontrola["wierszy"] != licz["wierszy_przed"] - licz["usunietych"]:
        raise RuntimeError(f"{nowy}: wierszy {kontrola['wierszy']}, oczekiwano {licz['wierszy_przed'] - licz['usunietych']}")
    if kontrola["scalonych"] != len(oczekiwane_scalone):
        raise RuntimeError(f"{nowy}: scalonych w odczycie {kontrola['scalonych']}")
    licz["wierszy_po_kontrola_odczytem"] = kontrola["wierszy"]
    return wzgledna, dict(licz)


def przepisz_wykaz():
    nowy = WYKAZ + PRZYROSTEK
    licz = Counter()
    f_us = pa.OSFile(f"{CZESCI}/usuniete-wykaz.zst", "wb")
    k_us = pa.CompressedOutputStream(f_us, "zstd")
    f_oc = pa.OSFile(f"{CZESCI}/ocalale-wykaz.zst", "wb")
    k_oc = pa.CompressedOutputStream(f_oc, "zstd")
    usuniete = set()
    scalone = set()
    with open(nowy, "wb", buffering=16 << 20) as wy:
        for nr, w in enumerate(wiersze_pliku(WYKAZ)):
            licz["wierszy_przed"] += 1
            if not w.strip():
                wy.write(w + b"\n")
                licz["wierszy_po"] += 1
                continue
            m = RE_DID_WYKAZ.match(w)
            if not m:
                raise RuntimeError(f"wykaz:{nr}: wiersz bez danaco_id na początku")
            did = None if m.group(1) == b"null" else int(m.group(1))
            if did is not None and did in USUNIETE:
                r = json.loads(w)
                if r.get("organ") not in ORGANY or r.get("danaco_id") != did:
                    raise RuntimeError(f"wykaz:{nr}: usuwany {did} nie jest pozycją WSA/NSA ({r.get('organ')})")
                naglowek = json_dumps({"typ": "wiersz_wykazu", "nr_wiersza": nr, "danaco_id": did,
                                       "danaco_id_ocalaly": USUNIETE[did]})
                k_us.write(naglowek[:-1].encode("utf-8") + b', "rekord": ' + w + b"}\n")
                usuniete.add(did)
                licz["usunietych"] += 1
                licz[f"usunietych|{r['organ']}|{(r.get('plik') or '').split('/')[-1][:4]}"] += 1
                continue
            m_dup = RE_DUP_WYKAZ.search(w)
            dup_do_usunietego = bool(m_dup) and int(m_dup.group(1)) in USUNIETE
            if (did is not None and did in PLAN) or dup_do_usunietego:
                r = json.loads(w)
                if r.get("organ") not in ORGANY:
                    licz["odsylacz_innego_organu_do_usunietego_niezmieniony"] += 1
                else:
                    if did in PLAN:
                        for k, v in PLAN[did]["wykaz"].items():
                            r[k] = v
                        scalone.add(did)
                        licz["scalonych"] += 1
                    if dup_do_usunietego:
                        nowy_dup = remap(r["duplikat_do"], did)
                        r["duplikat_do"] = nowy_dup
                        if nowy_dup is None:
                            r["rodzaj_duplikatu"] = None
                            licz["odsylaczy_duplikat_do_wyzerowanych"] += 1
                        else:
                            licz["odsylaczy_duplikat_do_przepietych"] += 1
                    naglowek = json_dumps({"typ": "wiersz_wykazu_przed_scaleniem", "nr_wiersza": nr, "danaco_id": did})
                    k_oc.write(naglowek[:-1].encode("utf-8") + b', "rekord": ' + w + b"}\n")
                    w = json_dumps(r).encode("utf-8")
            wy.write(w + b"\n")
            licz["wierszy_po"] += 1
    k_us.close(); f_us.close(); k_oc.close(); f_oc.close()
    if usuniete != set(USUNIETE):
        raise RuntimeError(f"wykaz: usunięto {len(usuniete)}, oczekiwano {len(USUNIETE)}")
    if scalone != set(PLAN):
        raise RuntimeError(f"wykaz: scalono {len(scalone)}, oczekiwano {len(PLAN)}")
    n = 0
    for _ in wiersze_pliku(nowy):
        n += 1
    if n != licz["wierszy_przed"] - licz["usunietych"]:
        raise RuntimeError(f"wykaz nowy: wierszy {n}, oczekiwano {licz['wierszy_przed'] - licz['usunietych']}")
    licz["wierszy_po_kontrola_odczytem"] = n
    return dict(licz)


def przygotuj():
    t0 = time.time()
    sprawdz_niezmienione()
    os.makedirs(CZESCI, exist_ok=True)
    wczytaj()
    print(f"usuwanych: {len(USUNIETE)}, scalanych: {len(PLAN)} ({time.time() - t0:.0f} s)", flush=True)
    zadania = []
    for organ in ORGANY:
        for n in sorted(os.listdir(f"{KATALOG_ORZ}/{organ}")):
            if n.endswith(".jsonl.zst"):
                zadania.append((organ, n))
    zadania.sort(key=lambda z: -os.path.getsize(f"{KATALOG_ORZ}/{z[0]}/{z[1]}"))
    manifest = {"pliki": {}, "wykaz": None}
    with mp.Pool(PROCESOW) as pula:  # fork: słowniki USUNIETE i PLAN dziedziczone, nie kopiowane w zadaniu
        for wzgledna, licz in pula.imap_unordered(przepisz_plik, zadania):
            manifest["pliki"][wzgledna] = licz
            print(f"{wzgledna}: {licz} ({time.time() - t0:.0f} s)", flush=True)
    razem_us = sum(v.get("usunietych", 0) for v in manifest["pliki"].values())
    if razem_us != len(USUNIETE):
        raise SystemExit(f"PRZERWANE: z plików treści usunięto {razem_us}, oczekiwano {len(USUNIETE)}")
    manifest["wykaz"] = przepisz_wykaz()
    print(f"wykaz: {manifest['wykaz']} ({time.time() - t0:.0f} s)", flush=True)
    sprawdz_niezmienione()
    with open(f"{PRZEBIEG}/przepisanie-manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("przygotowane — nic jeszcze nie podmieniono", flush=True)


def zloz_kosz(przedrostek, cel):
    """Kosz to sklejone ramki zstd z części — sklejenie ramek jest poprawnym strumieniem zstd."""
    czesci = sorted(n for n in os.listdir(CZESCI) if n.startswith(przedrostek))
    tymczasowy = cel + ".skladany"
    with open(tymczasowy, "wb") as wy:
        for n in czesci:
            with open(f"{CZESCI}/{n}", "rb") as we:
                while True:
                    b = we.read(16 << 20)
                    if not b:
                        break
                    wy.write(b)
    typy = Counter()
    for w in wiersze_zst(tymczasowy):
        if w.strip():
            typy[json.loads(w)["typ"]] += 1
    os.replace(tymczasowy, cel)
    return dict(typy)


def zamien():
    t0 = time.time()
    sprawdz_niezmienione()
    wczytaj()
    manifest = json.load(open(f"{PRZEBIEG}/przepisanie-manifest.json", encoding="utf-8"))
    kosz_us = zloz_kosz("usuniete-", KOSZ_USUNIETE)
    kosz_oc = zloz_kosz("ocalale-", KOSZ_OCALALE)
    print(f"kosz usuniętych: {kosz_us}; kosz ocalałych przed scaleniem: {kosz_oc}", flush=True)
    if kosz_us.get("rekord_tresci") != len(USUNIETE) or kosz_us.get("wiersz_wykazu") != len(USUNIETE):
        raise SystemExit("PRZERWANE: kosz niepełny — nic nie podmieniono")
    for organ in ORGANY:
        os.makedirs(f"{KOSZ_PLIKI}/{organ}", exist_ok=True)
    podmienione = []
    for wzgledna in sorted(manifest["pliki"]):
        stary = f"{KATALOG_ORZ}/{wzgledna}"
        nowy = stary + PRZYROSTEK
        st = os.stat(stary)
        os.chmod(nowy, st.st_mode & 0o7777)
        try:
            os.chown(nowy, -1, st.st_gid)
        except PermissionError:
            pass
        os.link(stary, f"{KOSZ_PLIKI}/{wzgledna}")
        os.replace(nowy, stary)
        podmienione.append(wzgledna)
    st = os.stat(WYKAZ)
    os.chmod(WYKAZ + PRZYROSTEK, st.st_mode & 0o7777)
    try:
        os.chown(WYKAZ + PRZYROSTEK, -1, st.st_gid)
    except PermissionError:
        pass
    os.link(WYKAZ, f"{KOSZ_PLIKI}/orzeczenia-wykaz.jsonl")
    os.replace(WYKAZ + PRZYROSTEK, WYKAZ)
    with open(f"{PRZEBIEG}/zamiana-dziennik.json", "w", encoding="utf-8") as f:
        json.dump({"podmienione_pliki": podmienione, "wykaz": WYKAZ, "kosz_usuniete": KOSZ_USUNIETE,
                   "kosz_ocalale": KOSZ_OCALALE, "kosz_pliki_przed_zmiana": KOSZ_PLIKI,
                   "kosz_typy_usuniete": kosz_us, "kosz_typy_ocalale": kosz_oc,
                   "czas": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f, ensure_ascii=False, indent=1)
    print(f"podmieniono {len(podmienione)} plików treści i wykaz ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    {"przygotuj": przygotuj, "zamien": zamien}[TRYB]()
