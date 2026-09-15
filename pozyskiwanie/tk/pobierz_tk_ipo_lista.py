import html, json, os, re, sys, threading, time, datetime, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

AGENT = os.path.dirname(os.path.abspath(__file__))
WYNIKI = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/tk-ipo"
POSIADANE = os.path.join(AGENT, "tk-posiadane.tsv")
DZIENNIK = os.path.join(AGENT, "dziennik.log")
WYKAZ = os.path.join(WYNIKI, "wykaz.jsonl")
BAZA = "https://ipo.trybunal.gov.pl/ipo/Sprawa?dokument="
IDS = [int(x) for x in open(sys.argv[1]) if x.strip()]
STOP_UTC = datetime.datetime(2026, 9, 30, 0, 0, 0, tzinfo=datetime.timezone.utc)
P = 4
MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6, "lipca": 7,
            "sierpnia": 8, "września": 9, "października": 10, "listopada": 11, "grudnia": 12}

os.makedirs(WYNIKI, exist_ok=True)
lock = threading.Lock()
pokryte = set()
zapisane_dok = set()
if os.path.exists(WYKAZ):
    with open(WYKAZ, encoding="utf-8") as f:
        for w in f:
            zapisane_dok.add(json.loads(w)["dok_id"])


def norm(s):
    return re.sub(r"\s+", "", s or "").upper()


posiadane_pary, posiadane_syg = set(), set()
with open(POSIADANE, encoding="utf-8") as f:
    for w in f:
        k = w.rstrip("\n").split("\t")
        if len(k) >= 3:
            posiadane_syg.add(norm(k[1]))
            posiadane_pary.add((norm(k[1]), k[2]))


def loguj(n, status, powod=""):
    with lock:
        with open(DZIENNIK, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')}Z\t{n}\t{status}\t{powod}\n")


class BezPrzekierowan(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "przekierowanie do " + newurl, headers, fp)


opener = urllib.request.build_opener(BezPrzekierowan)


def pobierz(url):
    ostatni = None
    for proba in range(2):
        try:
            r = opener.open(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (danaco-lex)"}), timeout=40)
            return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307):
                return e.code, str(e.reason).encode()
            ostatni = f"HTTP {e.code}"
            if e.code in (403, 429):
                time.sleep(10)
        except Exception as e:
            ostatni = f"{type(e).__name__}: {e}"
        time.sleep(2)
    raise RuntimeError(ostatni)


def czy_blokada():
    try:
        k, _ = pobierz(BAZA + "21301")
        return k != 200
    except Exception:
        return True


def data_iso(t):
    m = re.match(r"(\d{1,2}) (\S+) (\d{4})", t.strip())
    if not m or m.group(2) not in MIESIACE:
        return None
    return f"{m.group(3)}-{MIESIACE[m.group(2)]:02d}-{int(m.group(1)):02d}"


def tekst(fragment):
    x = re.sub(r"<script.*?</script>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def obsluz(n):
    if datetime.datetime.now(datetime.timezone.utc) >= STOP_UTC:
        return
    with lock:
        if n in pokryte:
            return
    url = BAZA + str(n)
    try:
        kod, tresc = pobierz(url)
    except Exception as e:
        loguj(n, "BLAD", str(e))
        return
    if kod != 200 and czy_blokada():
        loguj(n, "BLOKADA", "serwis znow odmawia - przerwanie")
        os._exit(3)
    if kod != 200:
        loguj(n, "BRAK", f"HTTP {kod} {tresc.decode(errors='replace')[:120]}")
        return
    t = tresc.decode("utf-8", "replace")
    tyt = re.search(r"<title>\s*Sprawa\s+([^<]+?)\s*</title>", t)
    if not tyt or "sprawaForm:tabView:metryka" not in t:
        loguj(n, "BLAD", f"strona bez metryki sprawy ({len(tresc)} B)")
        return
    syg = tyt.group(1)
    zakladki = re.findall(r'href="#sprawaForm:tabView:dok_(\d+)" tabindex="-1">([^<]*?) z dnia ([^<]+)</a>', t)
    if not zakladki:
        loguj(n, "BLAD", f"brak zakladek orzeczen w sprawie {syg}")
        return
    with lock:
        for d, _, _ in zakladki:
            pokryte.add(int(d))
    wpisy = []
    for d, rodzaj, dt in zakladki:
        iso = data_iso(dt)
        rok = int(iso[:4]) if iso else None
        panel = re.search(r'id="sprawaForm:tabView:dok_%s"(.*?)(?=id="sprawaForm:tabView:dok_\d+"|$)' % d, t, flags=re.S)
        sklad = None
        if panel:
            pt = tekst(panel.group(1)[:60000])
            m = re.search(r"Skład Sędzia Funkcja (.*?)(?: Stan na:| Pobierz| Spis treści| Rodzaj orzeczenia|$)", pt)
            sklad = m.group(1).strip() if m else None
            pub = re.search(r"Miejsce publikacji (.*?)(?: Skład|$)", pt)
        wpisy.append({"sygnatura": syg, "dok_id": int(d), "data": iso, "data_tekst": dt.strip(), "rok": rok,
                      "rodzaj": html.unescape(rodzaj.strip()), "sklad": sklad,
                      "publikacja": pub.group(1).strip() if panel and pub else None,
                      "posiadane": (norm(syg), iso) in posiadane_pary,
                      "nowa_sygnatura": norm(syg) not in posiadane_syg})
    wzakresie = [w for w in wpisy if w["rok"] and 2016 <= w["rok"] <= 2023]
    nowe = [w for w in wzakresie if not w["posiadane"]]
    if not wzakresie:
        lata = sorted({w["rok"] for w in wpisy if w["rok"]})
        loguj(n, "POZA_ZAKRESEM", f"{syg} lata {lata}")
        return
    if not nowe:
        loguj(n, "POSIADANE", f"{syg} wszystkie orzeczenia 2016-2023 juz sa")
        return
    with lock:
        nowe = [w for w in nowe if w["dok_id"] not in zapisane_dok]
        for w in nowe:
            zapisane_dok.add(w["dok_id"])
    if not nowe:
        loguj(n, "DUPLIKAT", f"{syg} orzeczenia zapisane z innego dokumentu tej sprawy")
        return
    plik = f"ipo-dokument-{n}.html"
    sciezka = os.path.join(WYNIKI, plik)
    if os.path.exists(sciezka):
        loguj(n, "ISTNIEJE", plik)
        return
    part = sciezka + ".part"
    with open(part, "wb") as f:
        f.write(tresc)
        f.flush()
        os.fsync(f.fileno())
    os.rename(part, sciezka)
    czas = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds") + "Z"
    with lock:
        with open(WYKAZ, "a", encoding="utf-8") as f:
            for w in nowe:
                w.update({"adres_zrodla": BAZA + str(w["dok_id"]), "pobrano_z": url, "plik": plik,
                          "bajtow": len(tresc), "czas_pobrania": czas})
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
    loguj(n, "ZAPISANO", f"{syg} {len(nowe)} orz. {[(w['rodzaj'], w['data']) for w in nowe]}")


loguj("-", "START", f"lista {sys.argv[1]} ({len(IDS)} id) P={P}")
with ThreadPoolExecutor(P) as ex:
    for n in IDS:
        if datetime.datetime.now(datetime.timezone.utc) >= STOP_UTC:
            break
        ex.submit(obsluz, n)
        while ex._work_queue.qsize() > P * 2:
            time.sleep(0.05)
loguj("-", "KONIEC", "")
