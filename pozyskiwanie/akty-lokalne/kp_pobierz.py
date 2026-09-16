#!/usr/bin/env python3
"""Pobieranie kujawsko-pomorskiego na VPS-ie danaco-system, partiami, z odsylaniem na serwer glowny.
Konwencja zapisu zgodna z pozyskiwanie/akty-lokalne/pobierz.py (klucze camelCase, {poz:05d}.pdf)."""
import json, os, ssl, subprocess, sys, threading, time, shutil, urllib.request
from concurrent.futures import ThreadPoolExecutor
WATKI = int(os.environ.get("WATKI", "3"))

BASE = "https://edzienniki.bydgoszcz.uw.gov.pl/"
KOD = "POL_WOJ_KP"
WOJ = "kujawsko-pomorskie"
ETAP = "/danaco-root/kp-etap"          # bufor na VPS-ie
ZDALNY = "193.70.46.37"
CEL_ZDALNY = f"/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne/{WOJ}"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
MIN_WOLNE_VPS = 1.5 * 2**30                 # nigdy ponizej 1 GB; margines 1,5 GB
PARTIA = int(os.environ.get("PARTIA", "400"))
LOCK = threading.Lock()
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE

def log(*a):
    with LOCK: print(time.strftime("%F %T"), *a, flush=True)

def norm(o):
    if isinstance(o, dict): return {(k[:1].lower() + k[1:]): norm(v) for k, v in o.items()}
    if isinstance(o, list): return [norm(x) for x in o]
    return o

def get(url, proby=4, timeout=120):
    for i in range(proby):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout, context=CTX) as r:
                return r.read()
        except Exception as e:
            if getattr(e, "code", None) == 404: raise
            if i == proby - 1: raise
            time.sleep(5 * (i + 1))

SKLAD_ZDALNY = "/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzWoj/" + WOJ

def juz_na_serwerze(rok):
    """Nazwy PDF-ow uznanych za zrobione: te, ktore leza na serwerze glownym,
    oraz te, ktorych tekst jest juz w skladzie. Operator kasuje PDF-y po przeniesieniu
    tekstu, wiec bez drugiego warunku bieg pobieralby caly rocznik od nowa."""
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", f"danaco-root@{ZDALNY}",
                        f"ls {CEL_ZDALNY}/{rok}/ 2>/dev/null; ls {SKLAD_ZDALNY}/{rok}/ 2>/dev/null"],
                       capture_output=True, text=True)
    gotowe = set()
    przedrostek = f"DzUrzWoj-{WOJ}_{rok}_"
    for n in r.stdout.split():
        if n.endswith(".pdf"):
            gotowe.add(n)
        elif n.startswith(przedrostek) and n.endswith(".txt"):
            gotowe.add(n[len(przedrostek):-4] + ".pdf")
    return gotowe

def przerzut(rok):
    kat = f"{ETAP}/{rok}"
    if not os.path.isdir(kat) or not os.listdir(kat): return 0
    n = len([x for x in os.listdir(kat) if x.endswith(".pdf")])
    subprocess.run(["ssh", "-o", "BatchMode=yes", f"danaco-root@{ZDALNY}",
                    f"mkdir -p {CEL_ZDALNY}/{rok}"], check=True)
    # kod 24 ("some files vanished") jest nieszkodliwy - pliki .part znikaja w trakcie
    # przesylania, bo pobieracz wlasnie je przemianowuje. Tylko inne kody sa bledem.
    w = subprocess.run(["rsync", "-a", "--remove-source-files", "--exclude", "*.part",
                        f"{kat}/", f"danaco-root@{ZDALNY}:{CEL_ZDALNY}/{rok}/"],
                       capture_output=True, text=True)
    if w.returncode not in (0, 24):
        raise RuntimeError(f"rsync kod {w.returncode}: {w.stderr[:200]}")
    log(rok, "przerzucono na serwer glowny:", n, "plikow; wolne na VPS:",
        round(shutil.disk_usage(ETAP).free / 2**30, 1), "GiB")
    return n

def rocznik(rok):
    kat = f"{ETAP}/{rok}"; os.makedirs(kat, exist_ok=True)
    d = norm(json.loads(get(f"{BASE}api/eli/acts/{KOD}/{rok}", timeout=180)))
    items = d["items"]
    if d.get("totalCount") and d["totalCount"] > len(items):
        log(rok, "UWAGA niepelny wykaz", len(items), "/", d["totalCount"])
    with open(f"{kat}/_wykaz.json", "w") as f: json.dump(d, f, ensure_ascii=False)
    maja = juz_na_serwerze(rok)
    log(rok, "pozycji:", len(items), "- na serwerze juz:", len(maja))

    def nazwa(it):
        vol, pos = it.get("volume") or 0, it["pos"]
        return f"{pos:05d}.pdf" if not vol else f"{vol}-{pos:05d}.pdf"

    doroboty = [it for it in items if nazwa(it) not in maja]
    log(rok, "do pobrania:", len(doroboty))
    licznik = [0, 0]

    def jeden(it):
        if shutil.disk_usage(ETAP).free < MIN_WOLNE_VPS:
            log("STOP: wolne miejsce na VPS ponizej progu"); return
        n = nazwa(it); sc = f"{kat}/{n}"
        if os.path.exists(sc): return
        vol, pos = it.get("volume") or 0, it["pos"]
        try:
            dane = get(f"{BASE}api/eli/acts/{KOD}/{rok}/{pos}/text.pdf")
            if not dane.startswith(b"%PDF"):
                dane = get(f"{BASE}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
            if dane.startswith(b"%PDF"):
                with open(sc + ".part", "wb") as f: f.write(dane)
                os.replace(sc + ".part", sc)
                with LOCK: licznik[0] += 1
            else:
                log(rok, pos, "nie PDF", len(dane)); 
                with LOCK: licznik[1] += 1
        except Exception as e:
            log(rok, pos, "BLAD", type(e).__name__, str(e)[:100])
            with LOCK: licznik[1] += 1

    for i in range(0, len(doroboty), PARTIA):
        paczka = doroboty[i:i + PARTIA]
        with ThreadPoolExecutor(WATKI) as ex: list(ex.map(jeden, paczka))
        przerzut(rok)
        log(rok, "postep:", min(i + PARTIA, len(doroboty)), "/", len(doroboty),
            "pobrano:", licznik[0], "bledow:", licznik[1])
    przerzut(rok)
    log(rok, "ROCZNIK-KONIEC pobrano:", licznik[0], "bledow:", licznik[1])

if __name__ == "__main__":
    WATKI = int(os.environ.get("WATKI", "3"))
    lata = [int(x) for x in sys.argv[1:]] or [2026, 2025, 2024, 2023]
    os.makedirs(ETAP, exist_ok=True)
    log("START kujawsko-pomorskie, watki:", WATKI, "roczniki:", lata)
    for r in lata:
        try: rocznik(r)
        except Exception as e: log(r, "BLAD ROCZNIKA", type(e).__name__, str(e)[:200])
    log("BIEG-ZAKONCZONY")
