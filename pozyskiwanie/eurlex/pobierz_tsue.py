#!/usr/bin/env python3
"""Orzecznictwo TSUE i Sadu UE w polskiej wersji jezykowej z CELLAR.

CELLAR Urzedu Publikacji jest jedynym kanalem, ktory daje pelne teksty po polsku
na licencji CC BY 4.0, czyli nadajacej sie do uzytku komercyjnego. Serwis WWW
EUR-Lex odpowiada automatom pustym ciałem, curia nie ma kanalu maszynowego.

Dwa kroki: SPARQL listuje sygnatury CELEX, REST pobiera tresc z negocjacja jezyka.
Deskryptory: CJ wyroki Trybunalu, TJ wyroki Sadu, CC opinie rzecznikow generalnych,
CO i TO postanowienia, FJ i FO Sad do spraw Sluzby Publicznej.
"""
import os
import sys
import time
import json
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
REST = "http://publications.europa.eu/resource/celex/"
CEL = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/tsue-cellar"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"

ZAPYTANIE = """
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX lang: <http://publications.europa.eu/resource/authority/language/>
SELECT ?celex WHERE {
  ?w cdm:resource_legal_id_celex ?celex .
  FILTER(STRSTARTS(STR(?celex),"6%d"))
  FILTER(REGEX(STR(?celex),"^6[0-9]{4}(CJ|TJ|CC|CO|TO|FJ|FO|CP|CV)[0-9]+$"))
  ?e cdm:expression_belongs_to_work ?w ;
     cdm:expression_uses_language lang:POL .
}
"""


def sparql(rok, prob=3):
    dane = urllib.parse.urlencode({
        "query": ZAPYTANIE % rok,
        "format": "application/sparql-results+json"})
    for i in range(prob):
        try:
            r = urllib.request.Request(f"{SPARQL}?{dane}", headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=300) as o:
                w = json.loads(o.read())
            return [b["celex"]["value"] for b in w["results"]["bindings"]]
        except Exception:
            if i == prob - 1:
                return []
            time.sleep(5 * (i + 1))
    return []


def pobierz(celex):
    plik = os.path.join(CEL, f"{celex}.xhtml")
    if os.path.exists(plik) and os.path.getsize(plik) > 500:
        return 0
    r = urllib.request.Request(REST + celex, headers={
        "User-Agent": UA,
        "Accept": "application/xhtml+xml",
        "Accept-Language": "pol"})
    try:
        with urllib.request.urlopen(r, timeout=120) as o:
            tresc = o.read()
    except Exception:
        return -1
    if len(tresc) < 500:
        return -1
    with open(plik, "wb") as f:
        f.write(tresc)
    return len(tresc)


def main():
    os.makedirs(CEL, exist_ok=True)
    wykaz = os.path.join(CEL, "_celex.txt")
    if os.path.exists(wykaz):
        celexy = [l.strip() for l in open(wykaz) if l.strip()]
    else:
        celexy = []
        with ThreadPoolExecutor(max_workers=4) as pula:
            for rok, partia in zip(range(1954, 2027),
                                   pula.map(sparql, range(1954, 2027))):
                celexy += partia
                if partia:
                    print(f"  {rok}: {len(partia):>5}  narastajaco {len(celexy):,}"
                          .replace(",", " ")); sys.stdout.flush()
        with open(wykaz, "w") as f:
            f.write("\n".join(celexy))
    print(f"sygnatur CELEX po polsku: {len(celexy):,}".replace(",", " "))

    t0 = time.time(); ok = bledy = bajty = 0
    with ThreadPoolExecutor(max_workers=6) as pula:
        for i, wynik in enumerate(pula.map(pobierz, celexy), 1):
            if wynik < 0:
                bledy += 1
            else:
                ok += 1; bajty += wynik
            if i % 2000 == 0:
                print(f"  {i:,}/{len(celexy):,}  {bajty/1073741824:.2f} GB  "
                      f"{i/(time.time()-t0):.1f} dok/s".replace(",", " "))
                sys.stdout.flush()
    print(f"\npobranych: {ok:,}  bledow: {bledy:,}  "
          f"{bajty/1073741824:.2f} GB  czas {time.time()-t0:.0f}s".replace(",", " "))


if __name__ == "__main__":
    main()
