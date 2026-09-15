"""Uzupełnianie e-maili, skrytek ePUAP i adresów ADE ze stron instytucji bez e-maila w wykazie 2026-09-14."""
import csv
import re
import sys
import threading
import urllib.parse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from wspolne import dziennik, pobierz, wczytaj_klucze, zapisz

WYKAZ = "/danaco/projekty/danaco-lex/zrodla/instytucje/wykazy-20260914"
PLIK = "emaile_z_bip.jsonl"
PRIORYTET = ["sad", "prokuratura", "urzad_skarbowy", "urzad_gminy", "urzad_miasta_i_gminy", "urzad_miasta",
             "starostwo_powiatowe", "urzad_stanu_cywilnego", "urzad_pracy"]
POMIN_EMAIL = re.compile(r"(\.(png|jpe?g|gif|webp|svg)$|example\.|sentry|wixpress|domain\.)", re.I)
IOD = re.compile(r"^(iod|abi|rodo|ido|inspektor|webmaster|admin)", re.I)
_semafory = defaultdict(lambda: threading.Semaphore(4))
csv.field_size_limit(sys.maxsize)


def host(url):
    return urllib.parse.urlparse(url).netloc.lower()


def pobierz_limit(url):
    with _semafory[host(url)]:
        return pobierz(url, proby=2, timeout=25)


def emaile(h):
    h = re.sub(r"\s*(\[at\]|\(at\)|\[małpa\]|&#64;|&#x40;)\s*", "@", h, flags=re.I)
    h = re.sub(r"\s*(\[dot\]|\(dot\)|\[kropka\])\s*", ".", h, flags=re.I)
    znalezione = re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}", h)
    wynik = []
    for e in znalezione:
        e = e.strip(".").lower()
        if not POMIN_EMAIL.search(e) and e not in wynik:
            wynik.append(e)
    return wynik


def rdzen(d):
    czesci = d.split(".")
    if d.endswith("gov.pl"):
        return "gov.pl"
    return ".".join(czesci[-3:]) if czesci[-1] == "pl" and czesci[-2] in ("com", "org", "net", "edu", "mil") else ".".join(czesci[-2:])


def przetworz(rek):
    www = rek["www"].strip()
    if not www.startswith("http"):
        www = "https://" + www
    strony, bledy = {}, []
    try:
        strony[www] = pobierz_limit(www)
    except Exception as e:
        bledy.append(f"{www}: {e}")
    kandydaci_url = []
    if strony:
        for href, opis in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', strony[www], re.S | re.I):
            if re.search(r"kontakt|dane.teleadres|adres", href + " " + opis, re.I):
                u = urllib.parse.urljoin(www, href)
                if host(u).endswith(rdzen(host(www))) and u not in kandydaci_url:
                    kandydaci_url.append(u)
    if "www.gov.pl/web/" in www:
        kandydaci_url.insert(0, www.rstrip("/") + "/kontakt")
    for u in kandydaci_url[:3]:
        try:
            strony[u] = pobierz_limit(u)
        except Exception as e:
            bledy.append(f"{u}: {e}")
    wszystkie, zrodla = [], {}
    for u, h in strony.items():
        for e in emaile(h):
            if e not in wszystkie:
                wszystkie.append(e)
                zrodla[e] = u
    domena = rdzen(host(www))
    zgodne = [e for e in wszystkie if e.split("@")[1].endswith(domena) and not IOD.match(e)]
    zgodne.sort(key=lambda e: 0 if re.match(r"(biuro\.podawcze|sekretariat|kancelaria|urzad|ug|um|gmina|poczta|biuro|kontakt|info)", e) else 1)
    epuap = sorted({m for h in strony.values() for m in re.findall(r"/[A-Za-z0-9_\-]+/(?:SkrytkaESP|skrytka)\b", h)})
    ade = sorted({m for h in strony.values() for m in re.findall(r"AE:PL-\d{5}-\d{5}-[A-Z]{5}-\d{2}", h)})
    wybrany = zgodne[0] if zgodne else None
    zapisz(PLIK, {"klucz_rekordu": f"{rek['_plik']}:{rek['id']}", "plik": rek["_plik"], "id": rek["id"],
                  "rodzaj": rek["rodzaj"], "nazwa": rek["nazwa"], "www": www, "email": wybrany,
                  "email_zrodlo": zrodla.get(wybrany), "emaile_kandydaci": wszystkie[:40], "liczba_zgodnych": len(zgodne),
                  "epuap": epuap[:5] or None, "ade": ade[:3] or None,
                  "pewnosc": ("jedyny_zgodny" if len(zgodne) == 1 else "pierwszy_z_wielu") if wybrany else None, "bledy": bledy[:3] or None})


def main():
    gotowe = wczytaj_klucze(PLIK, "klucz_rekordu")
    do = []
    for plik in ("jednostki.tsv", "urzedy.tsv"):
        with open(f"{WYKAZ}/{plik}", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                if not r["email"] and r["www"] and "zus.pl" not in r["www"] and f"{plik}:{r['id']}" not in gotowe:
                    r["_plik"] = plik
                    do.append(r)
    do.sort(key=lambda r: PRIORYTET.index(r["rodzaj"]) if r["rodzaj"] in PRIORYTET else len(PRIORYTET))
    dziennik(f"do sprawdzenia: {len(do)}")

    def bezpiecznie(r):
        try:
            przetworz(r)
        except Exception as e:
            dziennik(f"BLAD {r['id']} {r['www']}: {e}")

    with ThreadPoolExecutor(16) as ex:
        for i, _ in enumerate(ex.map(bezpiecznie, do)):
            if i % 250 == 0:
                dziennik(f"{i}/{len(do)}")
    dziennik("KONIEC bip_email")


if __name__ == "__main__":
    main()
