import html, json, os, re, sys, threading, time, datetime, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

AGENT = os.path.dirname(os.path.abspath(__file__))
WYNIKI = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/tk-ipo"
POSIADANE = os.path.join(AGENT, "tk-posiadane.tsv")
DZIENNIK = os.path.join(AGENT, "dziennik-pelny.log")
AGENT_LOG = "/danaco/projekty/danaco-lex/dzienniki/AGENT-orzeczenia-pozyskanie-tk.log"
WYKAZ = os.path.join(WYNIKI, "wykaz-pelny.jsonl")
POSTEP = os.path.join(AGENT, "postep-pelny.json")
BAZA = "https://ipo.trybunal.gov.pl/ipo/Sprawa?dokument="
START, KONIEC_ID = int(sys.argv[1]), int(sys.argv[2])
STOP_UTC = datetime.datetime.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else \
    datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=15)
P = 6
MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6, "lipca": 7,
            "sierpnia": 8, "września": 9, "października": 10, "listopada": 11, "grudnia": 12}

os.makedirs(WYNIKI, exist_ok=True)
lock = threading.Lock()
pokryte = set()
zapisane_dok = set()
liczniki = {"ZAPISANO": 0, "POSIADANE": 0, "DUPLIKAT": 0, "BRAK": 0, "BLAD": 0, "ISTNIEJE": 0}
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


def zapisz_agent_log(tekst):
    with lock:
        with open(AGENT_LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')}Z {tekst}\n")


def loguj(n, status, powod=""):
    with lock:
        with open(DZIENNIK, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')}Z\t{n}\t{status}\t{powod}\n")
        if status in liczniki:
            liczniki[status] += 1


class BezPrzekierowan(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "przekierowanie do " + newurl, headers, fp)


opener = urllib.request.build_opener(BezPrzekierowan)


def pobierz(url):
    ostatni = None
    for proba in range(2):
        try:
            r = opener.open(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (danaco-lex; kontakt: dnaharnowicz@danacogroup.com.pl)"}), timeout=40)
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
    """Blokade orzeka dopiero seria nieudanych prob kanarka. Pojedyncze zerwanie
    polaczenia przy rownoleglosci nie moze przerwac calego biegu."""
    for odstep in (3, 10, 30, None):
        try:
            if pobierz(BAZA + "21301")[0] == 200:
                return False
        except Exception:
            pass
        if odstep is None:
            return True
        time.sleep(odstep)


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
    plik_docelowy = os.path.join(WYNIKI, f"ipo-dokument-{n}.html")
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
        pub = None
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
    # Pelny zakres: bez ograniczenia do lat 2016-2023 - szukamy WSZYSTKIEGO,
    # czego nie ma w tk-posiadane.tsv (baza zastana, wszystkie lata).
    nowe = [w for w in wpisy if not w["posiadane"]]
    if not nowe:
        loguj(n, "POSIADANE", f"{syg} wszystkie orzeczenia juz sa")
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
    else:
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


def zapisz_postep(n_biezace):
    with open(POSTEP + ".part", "w", encoding="utf-8") as f:
        json.dump({"n_biezace": n_biezace, "start": START, "koniec": KONIEC_ID,
                   "czas": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "liczniki": liczniki}, f, ensure_ascii=False)
    os.replace(POSTEP + ".part", POSTEP)


zapisz_agent_log(f"START pelny skan TK zakres {START}->{KONIEC_ID} P={P} stop={STOP_UTC.isoformat()}")
loguj("-", "START", f"pelny zakres {START}->{KONIEC_ID} P={P}")
ostatni_zapis = time.time()
with ThreadPoolExecutor(P) as ex:
    for n in range(START, KONIEC_ID - 1, -1):
        if datetime.datetime.now(datetime.timezone.utc) >= STOP_UTC:
            zapisz_agent_log(f"STOP_UTC osiagnieta na n={n}")
            break
        ex.submit(obsluz, n)
        while ex._work_queue.qsize() > P * 2:
            time.sleep(0.05)
        if time.time() - ostatni_zapis > 120:
            zapisz_postep(n)
            zapisz_agent_log(f"postep n={n} liczniki={liczniki}")
            ostatni_zapis = time.time()
loguj("-", "KONIEC", "")
zapisz_agent_log(f"KONIEC pelnego skanu TK liczniki={liczniki}")
