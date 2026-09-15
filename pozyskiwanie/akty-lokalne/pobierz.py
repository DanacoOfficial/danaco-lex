#!/usr/bin/env python3
"""Pobieranie aktów prawa miejscowego z wojewódzkich dzienników urzędowych (system Legislator, API ELI).
Wznawialne: pomija istniejące pliki, nie nadpisuje. Najnowsze roczniki najpierw, 2 wątki na domenę."""
import json, os, shutil, sys, threading, time, urllib.request, ssl
from concurrent.futures import ThreadPoolExecutor

CEL = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne"
MIN_WOLNE = 250 * 2**30
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
DOMENY = {
    "dolnoslaskie": "edzienniki.duw.pl", "kujawsko-pomorskie": "edzienniki.bydgoszcz.uw.gov.pl",
    "lubelskie": "edziennik.lublin.uw.gov.pl", "lubuskie": "dzienniki.luw.pl", "lodzkie": "dziennik.lodzkie.eu",
    "malopolskie": "edziennik.malopolska.uw.gov.pl", "mazowieckie": "edziennik.mazowieckie.pl",
    "opolskie": "duwo.opole.uw.gov.pl", "podkarpackie": "edziennik.rzeszow.uw.gov.pl",
    "podlaskie": "edziennik.bialystok.uw.gov.pl", "pomorskie": "edziennik.gdansk.uw.gov.pl",
    "slaskie": "dzienniki.slask.eu", "swietokrzyskie": "edziennik.kielce.uw.gov.pl",
    "warminsko-mazurskie": "edzienniki.olsztyn.uw.gov.pl", "wielkopolskie": "edziennik.poznan.uw.gov.pl",
    "zachodniopomorskie": "e-dziennik.szczecin.uw.gov.pl",
}
STOP = threading.Event()
LOCK = threading.Lock()
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE

def log(*a):
    with LOCK: print(time.strftime("%F %T"), *a, flush=True)

def norm(o):
    if isinstance(o, dict): return {(k[:1].lower() + k[1:]): norm(v) for k, v in o.items()}
    if isinstance(o, list): return [norm(x) for x in o]
    return o

def get(url, proby=4):
    for i in range(proby):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120, context=CTX) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except Exception as e:
            if getattr(e, "code", None) == 404: raise
            if i == proby - 1: raise
            time.sleep(5 * (i + 1))

def zapisz(sciezka, dane):
    if os.path.exists(sciezka): return False
    with open(sciezka + ".part", "wb") as f: f.write(dane)
    os.replace(sciezka + ".part", sciezka)
    return True

def wolne_ok():
    if shutil.disk_usage(CEL).free < MIN_WOLNE:
        if not STOP.is_set(): log("STOP: wolne miejsce ponizej", MIN_WOLNE // 2**30, "GiB")
        STOP.set()
    return not STOP.is_set()

def wojewodztwo(woj, dom):
    base = f"https://{dom}/"
    try:
        wyd = norm(json.loads(get(base + "api/eli/acts")[0]))
    except Exception as e:
        log(woj, "BLAD wykazu wydawcow", type(e).__name__, str(e)[:150]); return
    os.makedirs(f"{CEL}/{woj}", exist_ok=True)
    zapisz(f"{CEL}/{woj}/_wydawcy.json", json.dumps(wyd, ensure_ascii=False, indent=1).encode())
    code, lata = wyd[0]["code"], sorted(wyd[0]["years"], reverse=True)
    log(woj, code, "aktow wg serwisu:", wyd[0].get("deedsCount"), "lata:", lata[-1], "-", lata[0])
    with ThreadPoolExecutor(2) as ex:
        for rok in lata:
            if STOP.is_set(): return
            kat = f"{CEL}/{woj}/{rok}"; os.makedirs(kat, exist_ok=True)
            wykaz = f"{kat}/_wykaz.json"
            try:
                if os.path.exists(wykaz):
                    items = json.load(open(wykaz))["items"]
                else:
                    d = norm(json.loads(get(f"{base}api/eli/acts/{code}/{rok}")[0]))
                    items = d["items"]
                    if d.get("totalCount") and d["totalCount"] > len(items):
                        log(woj, rok, "UWAGA niepelny wykaz", len(items), "/", d["totalCount"])
                    if rok != lata[0]: zapisz(wykaz, json.dumps(d, ensure_ascii=False).encode())
                    else: zapisz(f"{kat}/_wykaz-{time.strftime('%Y%m%d')}.json", json.dumps(d, ensure_ascii=False).encode())
            except Exception as e:
                log(woj, rok, "BLAD wykazu", type(e).__name__, str(e)[:150]); continue
            log(woj, rok, "pozycji:", len(items))
            def jeden(it):
                if not wolne_ok(): return
                vol, pos = it.get("volume") or 0, it["pos"]
                nazwa = f"{kat}/{pos:05d}.pdf" if not vol else f"{kat}/{vol}-{pos:05d}.pdf"
                if os.path.exists(nazwa): return
                try:
                    dane, ct = get(f"{base}api/eli/acts/{code}/{rok}/{pos}/text.pdf")
                    if not dane.startswith(b"%PDF"):
                        dane, ct = get(f"{base}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
                    if dane.startswith(b"%PDF"): zapisz(nazwa, dane)
                    else: log(woj, rok, pos, "nie PDF", ct, len(dane))
                except Exception as e:
                    log(woj, rok, pos, "BLAD pdf", type(e).__name__, str(e)[:120])
            list(ex.map(jeden, items))
            log(woj, rok, "rocznik zakonczony")
    log(woj, "KONIEC")

if __name__ == "__main__":
    wybrane = sys.argv[1:] or list(DOMENY)
    os.makedirs(CEL, exist_ok=True)
    wolne_ok()
    ts = [threading.Thread(target=wojewodztwo, args=(w, DOMENY[w])) for w in wybrane]
    for t in ts: t.start()
    for t in ts: t.join()
    log("BIEG-ZAKONCZONY", "stop" if STOP.is_set() else "")
