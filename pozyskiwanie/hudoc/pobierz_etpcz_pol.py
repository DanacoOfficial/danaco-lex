#!/usr/bin/env python3
"""Sprawy ETPCz przeciwko Polsce z HUDOC (respondent POL).

Etap 1: metadane wszystkich spraw, stronicowane zapytania JSON strony HUDOC.
Etap 2: tresc wyrokow (doctype *JUD) od najnowszych, HTML i tekst.
Wznawialne: istniejace pliki sa pomijane, zapis przez plik tymczasowy.
"""
import html
import html.parser
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KATALOG = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/etpcz-hudoc"
ZAPYTANIE_URL = "https://hudoc.echr.coe.int/app/query/results"
TRESC_URL = "https://hudoc.echr.coe.int/app/conversion/docx/html/body?library=ECHR&id="
UA = "Mozilla/5.0"
ZAPYTANIE = 'contentsitename:ECHR AND respondent:"POL"'
POLA = ("itemid,docname,doctype,appno,extractedappno,ecli,respondent,languageisocode,"
        "judgementdate,decisiondate,publishedby,representedby,article,importance,"
        "typedescription,originatingbody,conclusion,courts,separateopinion,scl,"
        "rulesofcourt,resolutionnumber,application,isplaceholder,keywords,"
        "applicability,sectionid,casename")
STRONA = 500
WATKI = int(os.environ.get("WATKI", "6"))


def pobierz(url, prob=6):
    for p in range(prob):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:
            print(f"blad proba {p + 1}: {url[:120]} {e}", flush=True)
            time.sleep(min(60, 3 * 2 ** p))
    return None


def zapisz(sciezka, dane):
    tmp = sciezka + ".part"
    with open(tmp, "wb") as f:
        f.write(dane)
    os.replace(tmp, sciezka)


def metadane():
    kat = os.path.join(KATALOG, "metadane-strony")
    os.makedirs(kat, exist_ok=True)
    start, razem = 0, None
    while razem is None or start < razem:
        plik = os.path.join(kat, f"strona-{start:05d}.json")
        if os.path.exists(plik):
            dane = json.load(open(plik))
        else:
            q = urllib.parse.urlencode({
                "query": ZAPYTANIE, "select": POLA, "sort": "itemid Ascending",
                "start": start, "length": STRONA,
                "rankingModelId": "11111111-0000-0000-0000-000000000000"})
            surowe = pobierz(ZAPYTANIE_URL + "?" + q)
            dane = json.loads(surowe)
            zapisz(plik, surowe)
        razem = dane["resultcount"]
        print(f"metadane {start + len(dane['results'])}/{razem}", flush=True)
        if not dane["results"]:
            break
        start += STRONA
    rekordy = {}
    for nazwa in sorted(os.listdir(kat)):
        if nazwa.endswith(".json"):
            for r in json.load(open(os.path.join(kat, nazwa)))["results"]:
                c = r["columns"]
                c.pop("rank", None)
                rekordy[c["itemid"]] = c
    zbior = os.path.join(KATALOG, "metadane.jsonl")
    if not os.path.exists(zbior):
        zapisz(zbior, "".join(json.dumps(c, ensure_ascii=False) + "\n"
                              for c in rekordy.values()).encode())
    print(f"metadane unikalne: {len(rekordy)} (deklarowane {razem})", flush=True)
    return list(rekordy.values())


class Tekst(html.parser.HTMLParser):
    BLOKI = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table"}

    def __init__(self):
        super().__init__()
        self.czesci, self.styl = [], False

    def handle_starttag(self, tag, a):
        if tag == "style":
            self.styl = True
        elif tag in self.BLOKI:
            self.czesci.append("\n")

    def handle_endtag(self, tag):
        if tag == "style":
            self.styl = False

    def handle_data(self, d):
        if not self.styl:
            self.czesci.append(d)


def data_sortowania(c):
    d = c.get("judgementdate") or c.get("decisiondate") or ""
    try:
        dd, mm, rr = d.split()[0].split("/")
        return rr + mm + dd
    except Exception:
        return "0"


def tresc(c):
    iid = c["itemid"]
    h = os.path.join(KATALOG, "html", iid + ".html")
    t = os.path.join(KATALOG, "tekst", iid + ".txt")
    if os.path.exists(h) and os.path.exists(t):
        return "pominiete"
    if os.path.exists(h):
        dane = open(h, "rb").read()
    else:
        dane = pobierz(TRESC_URL + urllib.parse.quote(iid))
        if not dane:
            return "blad"
        zapisz(h, dane)
    if not os.path.exists(t):
        p = Tekst()
        p.feed(dane.decode("utf-8", "replace"))
        tekst = html.unescape("".join(p.czesci)).replace("﻿", "").replace("\xa0", " ")
        linie = [l.strip() for l in tekst.split("\n")]
        zapisz(t, "\n".join(l for l in linie if l).encode())
    return "ok"


PDF_URL = "https://hudoc.echr.coe.int/app/conversion/pdf/?library=ECHR&filename=a.pdf&id="


def tresc_pdf(c):
    import subprocess
    iid = c["itemid"]
    f = os.path.join(KATALOG, "pdf", iid + ".pdf")
    t = os.path.join(KATALOG, "tekst", iid + ".txt")
    if os.path.exists(t) or os.path.exists(os.path.join(KATALOG, "html", iid + ".html")):
        return "pominiete"
    if not os.path.exists(f):
        dane = pobierz(PDF_URL + urllib.parse.quote(iid))
        if not dane or not dane.startswith(b"%PDF"):
            return "blad"
        zapisz(f, dane)
    r = subprocess.run(["pdftotext", "-layout", f, t + ".part"])
    if r.returncode != 0:
        return "blad-pdftotext"
    os.replace(t + ".part", t)
    return "ok"


def main():
    rekordy = metadane()
    if "--tylko-metadane" in sys.argv:
        return
    os.makedirs(os.path.join(KATALOG, "html"), exist_ok=True)
    os.makedirs(os.path.join(KATALOG, "tekst"), exist_ok=True)
    os.makedirs(os.path.join(KATALOG, "pdf"), exist_ok=True)
    tryb = "decyzje" if "--decyzje" in sys.argv else "wyroki"
    typy = ("HEDEC", "HFDEC") if tryb == "decyzje" else None
    wyroki = [c for c in rekordy if c.get("isplaceholder") != "True" and (
        c.get("doctype") in typy if typy else "JUD" in (c.get("doctype") or ""))]
    wyroki.sort(key=data_sortowania, reverse=True)
    print(f"wyroki do pobrania: {len(wyroki)}", flush=True)
    licz = {}
    with ThreadPoolExecutor(WATKI) as ex:
        for i, w in enumerate(ex.map(
                lambda c: tresc_pdf(c) if c.get("application") == "ACROBAT" else tresc(c),
                wyroki), 1):
            licz[w] = licz.get(w, 0) + 1
            if i % 50 == 0 or i == len(wyroki):
                print(f"tresc {i}/{len(wyroki)} {licz}", flush=True)
    print("KONIEC", licz, flush=True)


if __name__ == "__main__":
    main()
