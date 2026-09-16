#!/usr/bin/env python3
"""Metadane prawodawstwa UE z CELLAR: tytul, rodzaj, deskryptory EuroVoc, powiazania.

Bierzemy je z punktu SPARQL, nie z zawiadomien XML: zawiadomienie jednego aktu
wazy okolo megabajta, a zapytanie rocznikiem oddaje to samo w jednym przebiegu.

Nic nie jest naszym wymyslem. Rodzaj aktu to wykaz `resource-type` wydawcy,
klasyfikacja to EuroVoc, powiazania to orzeczenia wlasnych predykatow CDM
(zmienia, uchyla, przyjmuje, wersja skonsolidowana).

Wynik: jeden plik JSONL na rocznik w zrodla/01-akty-prawne/eurlex-metadane/.
Wznawialny — rocznik juz zapisany jest pomijany.
"""
import json
import os
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
KAT = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eurlex-metadane"

WSPOLNE = """
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX lang: <http://publications.europa.eu/resource/authority/language/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

TRZON = WSPOLNE + """
SELECT DISTINCT ?celex ?d ?typ ?tytul WHERE {
  ?w cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?d .
  FILTER(?d >= "%d-01-01"^^xsd:date && ?d < "%d-01-01"^^xsd:date)
  ?e cdm:expression_belongs_to_work ?w ;
     cdm:expression_uses_language lang:POL ;
     cdm:expression_title ?tytul .
  OPTIONAL { ?w cdm:work_has_resource-type ?typ }
}
"""

EUROVOC = WSPOLNE + """
SELECT DISTINCT ?celex ?ev WHERE {
  ?w cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?d ;
     cdm:work_is_about_concept_eurovoc ?ev .
  FILTER(?d >= "%d-01-01"^^xsd:date && ?d < "%d-01-01"^^xsd:date)
  ?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language lang:POL .
}
"""

POWIAZANIA = WSPOLNE + """
SELECT DISTINCT ?celex ?p ?celex2 WHERE {
  ?w cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?d .
  FILTER(?d >= "%d-01-01"^^xsd:date && ?d < "%d-01-01"^^xsd:date)
  ?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language lang:POL .
  ?w ?p ?w2 .
  ?w2 cdm:resource_legal_id_celex ?celex2 .
  FILTER(REGEX(STR(?p), "resource_legal_|consolidat"))
}
"""


def pytaj(zapytanie, prob=4):
    dane = urllib.parse.urlencode({"query": zapytanie,
                                   "format": "application/sparql-results+json"})
    for i in range(prob):
        try:
            r = urllib.request.Request(
                SPARQL, data=dane.encode(),
                headers={"User-Agent": UA,
                         "Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(r, timeout=1200) as o:
                return json.loads(o.read())["results"]["bindings"]
        except Exception as e:
            if i == prob - 1:
                print(f"  BLAD: {e}", flush=True)
                return None
            time.sleep(15 * (i + 1))
    return None


def rocznik(rok):
    plik = os.path.join(KAT, f"{rok}.jsonl")
    if os.path.exists(plik):
        return rok, sum(1 for _ in open(plik))

    trzon = pytaj(TRZON % (rok, rok + 1))
    if trzon is None:
        return rok, -1
    akty = {}
    for b in trzon:
        c = b["celex"]["value"]
        a = akty.setdefault(c, {"celex": c, "data": b["d"]["value"],
                                "rodzaj": None, "tytul": None,
                                "eurovoc": [], "powiazania": []})
        if "typ" in b:
            a["rodzaj"] = b["typ"]["value"].rsplit("/", 1)[-1]
        if a["tytul"] is None or len(b["tytul"]["value"]) > len(a["tytul"]):
            a["tytul"] = b["tytul"]["value"]

    ev = pytaj(EUROVOC % (rok, rok + 1)) or []
    for b in ev:
        a = akty.get(b["celex"]["value"])
        if a:
            a["eurovoc"].append(b["ev"]["value"].rsplit("/", 1)[-1])

    pw = pytaj(POWIAZANIA % (rok, rok + 1)) or []
    for b in pw:
        a = akty.get(b["celex"]["value"])
        if a:
            a["powiazania"].append([b["p"]["value"].rsplit("#", 1)[-1],
                                    b["celex2"]["value"]])

    tmp = f"{plik}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for c in sorted(akty):
            a = akty[c]
            a["eurovoc"] = sorted(set(a["eurovoc"]))
            a["powiazania"] = sorted({tuple(x) for x in a["powiazania"]})
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    os.replace(tmp, plik)
    return rok, len(akty)


def main():
    os.makedirs(KAT, exist_ok=True)
    lacznie = 0
    with ThreadPoolExecutor(max_workers=3) as pula:
        for rok, ile in pula.map(rocznik, range(1951, 2027)):
            if ile > 0:
                lacznie += ile
                print(f"  {rok}: {ile:>7}   narastajaco {lacznie}", flush=True)
            elif ile < 0:
                print(f"  {rok}: NIEUDANE", flush=True)
    print(f"RAZEM: {lacznie}")


if __name__ == "__main__":
    main()
