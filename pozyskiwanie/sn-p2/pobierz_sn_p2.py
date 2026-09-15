#!/usr/bin/env python3
"""P2: pelne tresci SN dla kadlubkow i pozycji bez tresci — wyszukanie po sygnaturze w sn.pl.

Wejscie: wykaz JSONL (danaco_id, sygnatura, data_wyroku). Wyjscie: wyniki.jsonl (dopisywanie)
i stan.tsv (danaco_id, status). Wznawialny: pomija pozycje ze statusem ok lub brak-w-sn.
Pozycje z pusta trescia albo bledem wracaja przy kolejnym starcie.
"""
import base64, http.client, json, os, ssl, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor

WYKAZ, KAT = sys.argv[1], sys.argv[2]
P = int(os.environ.get("P", "4"))
HOST = "www.sn.pl"; SCIEZKA = "/pl/wyszukiwarka-orzeczen"
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/2.0 (kontakt: dnaharnowicz@danacogroup.com.pl)"
os.makedirs(KAT, exist_ok=True)
lok = threading.local(); zamek = threading.Lock(); ctx = ssl.create_default_context()
licz = {"ok": 0, "brak-w-sn": 0, "pusta-tresc": 0, "blad": 0, "429": 0}
wyn = open(os.path.join(KAT, "wyniki.jsonl"), "a", encoding="utf-8")
stan = open(os.path.join(KAT, "stan.tsv"), "a", encoding="utf-8")

class Limit(Exception): pass

ODSTEP = float(os.environ.get("ODSTEP", "0.3")); _tz = threading.Lock(); _ost = [0.0]
def tempo():
    """Rozsuwa zadania rowno: limiter sn.pl karze serie, znosi rowne tempo."""
    with _tz:
        t = _ost[0] + ODSTEP - time.monotonic()
        if t > 0: time.sleep(t)
        _ost[0] = time.monotonic()

def log(*a): print(time.strftime("%F %T"), *a, flush=True)

def zapytaj(par, prob=6):
    q = {"option": "com_ajax", "plugin": "snproxy", "format": "json"}; q.update(par)
    adr = SCIEZKA + "?" + urllib.parse.urlencode(q)
    for i in range(prob):
        try:
            tempo()
            c = getattr(lok, "c", None)
            if c is None:
                c = lok.c = http.client.HTTPSConnection(HOST, timeout=90, context=ctx)
            c.request("GET", adr, headers={"User-Agent": UA, "Accept": "application/json", "Connection": "keep-alive"})
            o = c.getresponse(); b = o.read()
            if o.status == 429: raise Limit()
            if o.status != 200: raise OSError(o.status)
            d = json.loads(b)["data"][0]["data"]
            if isinstance(d, dict) and d.get("error"):
                if (d.get("debug") or {}).get("json_status") == 429 or "token" in str(d["error"]).lower():
                    raise Limit()
                return None
            return d
        except Limit:
            lok.c = None
            with zamek: licz["429"] += 1
            time.sleep(20 * (i + 1))
        except Exception:
            try: lok.c.close()
            except Exception: pass
            lok.c = None; time.sleep(1 + i)
    raise OSError("proby wyczerpane")

def norm(s): return " ".join((s or "").replace("\\/", "/").split()).upper()

def jedno(w):
    try:
        d = zapytaj({"task": "searchOrzeczenia", "strona": 1, "rozmiar_strony": 50, "sygnatura": w["sygnatura"]})
        traf = [x for x in (d or []) if isinstance(x, dict) and norm(x.get("sygnatura_sprawy")) == norm(w["sygnatura"])]
        if not traf:
            status, rek = "brak-w-sn", []
        else:
            zdata = [x for x in traf if x.get("data_wydania") == w.get("data_wyroku")]
            rek = []
            for x in (zdata or traf):
                sz = zapytaj({"task": "detailsOrzeczenie", "id": x["id"]})
                h = zapytaj({"task": "OrzeczeniePlikHtml", "id": x["id"]})
                raw = h.get("raw") if isinstance(h, dict) else None
                html = base64.b64decode(raw).decode("utf-8", "replace") if raw else None
                rek.append({"metryka": x, "szczegoly": sz, "tresc": html})
            status = "ok" if any(r["tresc"] for r in rek) else "pusta-tresc"
            if status == "pusta-tresc": time.sleep(2)
        dopas = "data" if rek and any(r["metryka"].get("data_wydania") == w.get("data_wyroku") for r in rek) else ("sygnatura" if rek else None)
    except Exception as e:
        status, rek, dopas = "blad", [], None
    with zamek:
        licz[status] += 1
        if status in ("ok", "pusta-tresc"):
            wyn.write(json.dumps({"pozycja": w, "dopasowanie": dopas, "status": status, "pobrano": time.strftime("%FT%T"), "orzeczenia_sn": rek}, ensure_ascii=False) + "\n"); wyn.flush()
        stan.write(f"{w['danaco_id']}\t{status}\n"); stan.flush()

def main():
    gotowe = set()
    p = os.path.join(KAT, "stan.tsv")
    for l in open(p, encoding="utf-8"):
        a = l.rstrip("\n").split("\t")
        if len(a) == 2 and a[1] in ("ok", "brak-w-sn"): gotowe.add(a[0])
    zad = [json.loads(l) for l in open(WYKAZ, encoding="utf-8")]
    zad = [w for w in zad if str(w["danaco_id"]) not in gotowe]
    log("START", len(zad), "do zrobienia, gotowych", len(gotowe), "P=", P)
    t0 = time.time()
    def raport():
        while True:
            time.sleep(60); log("POSTEP", json.dumps(licz), "%.2f poz/s" % (sum(licz[k] for k in ("ok","brak-w-sn","pusta-tresc","blad")) / (time.time() - t0)))
    threading.Thread(target=raport, daemon=True).start()
    with ThreadPoolExecutor(P) as ex: list(ex.map(jedno, zad))
    log("KONIEC", json.dumps(licz))

main()
