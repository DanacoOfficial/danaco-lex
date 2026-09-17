#!/usr/bin/env python3
"""Pobieranie informacji z Eureki wykonywane na VPS-ie danaco-data.

Punkt /api/public/v1 milczy spod adresu danaco-server (odczyt bez odpowiedzi),
a spod danaco-data odpowiada 200 w 0,8 s. Skrypt biegnie zdalnie, zapisuje
dokumenty do katalogu na VPS-ie, skad zbiera je rsync po stronie serwera.

Bieg jest wznawialny: gotowy plik jest pomijany. Zapis atomowy (.tmp + rename).
"""
import gzip, json, os, queue, ssl, sys, threading, time, urllib.request

ZADANIA = sys.argv[1]
CEL = sys.argv[2]
WATKI = int(os.environ.get("WATKI", "8"))
ODSTEP = float(os.environ.get("ODSTEP", "0.15"))
URL = "https://eureka.mf.gov.pl/api/public/v1/informacje/"
NAGLOWKI = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "pl-PL,pl;q=0.9",
    "Referer": "https://eureka.mf.gov.pl/",
}
KTX = ssl.create_default_context()
licz = {"ok": 0, "pomin": 0, "blad": 0}
zamek = threading.Lock()
bledy = open(os.path.join(CEL, "bledy-vps.tsv"), "a", buffering=1)


def zapisz(sciezka, dane):
    tmp = sciezka + ".tmp"
    with gzip.open(tmp, "wb") as f:
        f.write(dane)
    os.replace(tmp, sciezka)


def robotnik(q):
    while True:
        z = q.get()
        if z is None:
            return
        ident, rok, mies = z
        kat = os.path.join(CEL, rok, mies)
        plik = os.path.join(kat, ident + ".json.gz")
        if os.path.exists(plik):
            with zamek:
                licz["pomin"] += 1
            q.task_done()
            continue
        os.makedirs(kat, exist_ok=True)
        for proba in range(4):
            try:
                r = urllib.request.Request(URL + ident, headers=NAGLOWKI)
                with urllib.request.urlopen(r, timeout=40, context=KTX) as o:
                    dane = o.read()
                json.loads(dane)
                zapisz(plik, dane)
                with zamek:
                    licz["ok"] += 1
                break
            except Exception as e:
                if proba == 3:
                    with zamek:
                        licz["blad"] += 1
                    bledy.write("%s\t%s\t%s-%s\t%s\n" % (
                        time.strftime("%Y-%m-%d %H:%M:%S"), ident, rok, mies, e))
                else:
                    time.sleep(2 + 4 * proba)
        time.sleep(ODSTEP)
        q.task_done()


def main():
    zad = []
    for l in open(ZADANIA):
        cz = l.strip().split("\t")
        if len(cz) == 3:
            zad.append(tuple(cz))
    print("zadan %d, watkow %d" % (len(zad), WATKI), flush=True)
    q = queue.Queue(maxsize=4000)
    w = [threading.Thread(target=robotnik, args=(q,), daemon=True) for _ in range(WATKI)]
    for t in w:
        t.start()
    t0 = time.time()

    def raport():
        while True:
            time.sleep(60)
            d = time.time() - t0
            print("%s ok=%d pomin=%d blad=%d tempo=%.1f/s" % (
                time.strftime("%H:%M:%S"), licz["ok"], licz["pomin"],
                licz["blad"], licz["ok"] / max(d, 1)), flush=True)
    threading.Thread(target=raport, daemon=True).start()
    for z in zad:
        q.put(z)
    q.join()
    for _ in w:
        q.put(None)
    print("KONIEC ok=%d pomin=%d blad=%d" % (licz["ok"], licz["pomin"], licz["blad"]), flush=True)


main()
