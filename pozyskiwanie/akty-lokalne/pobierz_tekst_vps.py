#!/usr/bin/env python3
"""Pobieranie prawa miejscowego na VPS z natychmiastowym wyciagiem tekstu.

PDF trafia do bufora, pdftotext robi z niego tekst, PDF znika. Na serwer glowny
wraca sam tekst. Tekst idzie wprost do skladu: <SKLAD>/DzUrzWoj/<wojewodztwo>/<rok>/DzUrzWoj-<wojewodztwo>_<rok>_<pozycja>.txt
Wykazy rocznikow i spis pozycji bez warstwy tekstowej: <WYKAZY>/<wojewodztwo>/<rok>/
Bieg wznawialny: pozycja z gotowym plikiem w skladzie albo wpisem w _puste.txt jest pomijana.
"""
import json, os, shutil, ssl, subprocess, sys, tempfile, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

SKLAD = os.environ.get("DANACO_SKLAD", "/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity")
WYKAZY = os.environ.get("DANACO_WYKAZY", "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne")
MIN_WOLNE = int(os.environ.get("DANACO_MIN_WOLNE_GIB", "3")) * 2**30
# Na VPS-ie DANACO_SKLAD wskazuje poczekalnie, a nie sklad glowny, wiec sprawdzenie
# obecnosci widzi tylko wlasny dorobek i akt juz zlozony jest pobierany po raz drugi.
# DANACO_POSIADANE wskazuje wykaz kluczy ze skladu glownego: "<wojewodztwo>/<rok>/<klucz>".
POSIADANE = set()
_wykaz_posiadanych = os.environ.get("DANACO_POSIADANE", "")
if _wykaz_posiadanych and os.path.exists(_wykaz_posiadanych):
    with open(_wykaz_posiadanych, encoding="utf-8") as _f:
        POSIADANE = {w.strip() for w in _f if w.strip()}
STOP = threading.Event()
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
LOCK = threading.Lock()
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE

def log(*a):
    with LOCK: print(time.strftime("%F %T"), *a, flush=True)

def norm(o):
    if isinstance(o, dict): return {(k[:1].lower() + k[1:]): norm(v) for k, v in o.items()}
    if isinstance(o, list): return [norm(x) for x in o]
    return o

# Kody, przy ktorych ponawianie nie ma sensu - odpowiedz jest ostateczna.
# 406 oddaje czesc dziennikow zamiast 404, gdy akt nie ma postaci text.pdf;
# takiego aktu nie ma co dobijac, trzeba siegnac po niego druga droga.
BEZ_PONOWIEN = (404, 406, 410)

def get(url, proby=4):
    for i in range(proby):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120, context=CTX) as r:
                return r.read()
        except Exception as e:
            if getattr(e, "code", None) in BEZ_PONOWIEN: raise
            if i == proby - 1: raise
            time.sleep(5 * (i + 1))


def get_albo_nic(url):
    """Zwraca pusty ciag zamiast wyjatku - do proby, po ktorej jest droga odwrotu."""
    try:
        return get(url)
    except Exception:
        return b""

def na_tekst(dane):
    """pdftotext z bufora; zwraca tekst albo pusty ciag, gdy PDF nie ma warstwy tekstowej."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(dane); tmp = f.name
    try:
        w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", tmp, "-"],
                           capture_output=True, timeout=180)
        return w.stdout.decode("utf-8", "replace")
    except Exception:
        return ""
    finally:
        os.unlink(tmp)

def wojewodztwo(woj, rocz, watki):
    base = f"https://{DOMENY[woj]}/"
    wyd = norm(json.loads(get(base + "api/eli/acts")))
    code, lata = wyd[0]["code"], sorted(wyd[0]["years"], reverse=True)
    if rocz: lata = [r for r in lata if r in rocz]
    log(woj, code, "roczniki:", lata)
    for rok in lata:
        kat = f"{SKLAD}/DzUrzWoj/{woj}/{rok}"; os.makedirs(kat, exist_ok=True)
        katw = f"{WYKAZY}/{woj}/{rok}"; os.makedirs(katw, exist_ok=True)
        puste_p = f"{katw}/_puste.txt"
        puste = set(open(puste_p).read().split()) if os.path.exists(puste_p) else set()
        d = norm(json.loads(get(f"{base}api/eli/acts/{code}/{rok}")))
        items = d["items"]
        json.dump(d, open(f"{katw}/_wykaz.json", "w"), ensure_ascii=False)
        log(woj, rok, "pozycji w wykazie:", len(items))
        licz = [0, 0, 0]
        def jeden(it):
            if STOP.is_set(): return
            if shutil.disk_usage(SKLAD).free < MIN_WOLNE:
                if not STOP.is_set(): log(woj, "STOP: wolne miejsce ponizej", MIN_WOLNE // 2**30, "GiB")
                STOP.set(); return
            vol, pos = it.get("volume") or 0, it["pos"]
            klucz = f"{pos:05d}" if not vol else f"{vol}-{pos:05d}"
            cel = f"{kat}/DzUrzWoj-{woj}_{rok}_{klucz}.txt"
            if os.path.exists(cel) or klucz in puste: return
            try:
                # Pierwsza droga bez wyjatku, zeby 406 nie ubijal odwrotu na GetActPdf:
                # to wlasnie na nim stoi pobranie aktow bez postaci text.pdf.
                dane = get_albo_nic(f"{base}api/eli/acts/{code}/{rok}/{pos}/text.pdf")
                if not dane.startswith(b"%PDF"):
                    dane = get(f"{base}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
                if not dane.startswith(b"%PDF"):
                    licz[2] += 1; return
                txt = na_tekst(dane)
                if txt.strip():
                    open(cel + ".part", "w").write(txt); os.replace(cel + ".part", cel); licz[0] += 1
                else:
                    with LOCK: open(puste_p, "a").write(klucz + "\n")
                    licz[1] += 1
            except Exception as e:
                licz[2] += 1
                log(woj, rok, pos, "BLAD", type(e).__name__, str(e)[:100])
        with ThreadPoolExecutor(watki) as ex:
            list(ex.map(jeden, items))
        log(woj, rok, "ZAKONCZONY tekst:", licz[0], "bez warstwy:", licz[1], "bledy:", licz[2],
            "razem w skladzie:", len([x for x in os.listdir(kat) if x.endswith(".txt")]))
    log(woj, "KONIEC")

if __name__ == "__main__":
    woj = sys.argv[1]
    rocz = [int(r) for r in sys.argv[2].replace(",", " ").split()] if len(sys.argv) > 2 else None
    watki = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    os.makedirs(SKLAD, exist_ok=True); os.makedirs(WYKAZY, exist_ok=True)
    wojewodztwo(woj, rocz, watki)
