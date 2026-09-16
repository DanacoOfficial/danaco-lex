#!/usr/bin/env python3
"""Wykaz sygnatur CELEX majacych polska wersje jezykowa — z punktu SPARQL CELLAR.

Pytamy rocznikami po dacie dokumentu (cdm:work_date_document), nie po przedrostku
napisu CELEX: filtr napisowy zmusza punkt koncowy do przejrzenia calego zbioru
i jeden rocznik liczy sie minutami, filtr po dacie — sekundami.

Rocznik zwraca wszystko, co wydawca ma po polsku; podzial na sektory
(1 traktaty, 2 umowy, 3 prawodawstwo wtorne, 0 wersje skonsolidowane,
6 orzecznictwo) robimy juz na dysku, bo sektor stoi na pierwszym znaku CELEX-u.

Wynik: wykaz/<rok>.tsv z kolumnami celex i data. Wznawialny — rok juz zapisany
jest pomijany.
"""
import os
import time
import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
KAT = "/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzUE/wykaz"

ZAP = """
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX lang: <http://publications.europa.eu/resource/authority/language/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?celex ?d WHERE {
  ?w cdm:resource_legal_id_celex ?celex ;
     cdm:work_date_document ?d .
  FILTER(?d >= "%d-01-01"^^xsd:date && ?d < "%d-01-01"^^xsd:date)
  ?e cdm:expression_belongs_to_work ?w ;
     cdm:expression_uses_language lang:POL .
}
"""


def pytaj(rok, prob=4):
    dane = urllib.parse.urlencode({"query": ZAP % (rok, rok + 1),
                                   "format": "application/sparql-results+json"})
    for i in range(prob):
        try:
            r = urllib.request.Request(
                SPARQL, data=dane.encode(),
                headers={"User-Agent": UA,
                         "Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(r, timeout=900) as o:
                w = json.loads(o.read())
            return [(b["celex"]["value"], b["d"]["value"])
                    for b in w["results"]["bindings"]]
        except Exception as e:
            if i == prob - 1:
                print(f"  BLAD {rok}: {e}", flush=True)
                return None
            time.sleep(10 * (i + 1))
    return None


def jeden(rok):
    plik = os.path.join(KAT, f"{rok}.tsv")
    if os.path.exists(plik):
        return rok, sum(1 for _ in open(plik))
    w = pytaj(rok)
    if w is None:
        return rok, -1
    tmp = f"{plik}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        for c, d in sorted(set(w)):
            f.write(f"{c}\t{d}\n")
    os.replace(tmp, plik)
    return rok, len(set(w))


def main():
    os.makedirs(KAT, exist_ok=True)
    lacznie = 0
    with ThreadPoolExecutor(max_workers=4) as pula:
        for rok, ile in pula.map(jeden, range(1951, 2027)):
            if ile > 0:
                lacznie += ile
                print(f"  {rok}: {ile:>7}   narastajaco {lacznie}", flush=True)
            elif ile < 0:
                print(f"  {rok}: NIEUDANE", flush=True)
    print(f"RAZEM: {lacznie}")


if __name__ == "__main__":
    main()
