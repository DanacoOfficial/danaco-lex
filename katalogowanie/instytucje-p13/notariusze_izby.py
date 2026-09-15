"""Wykazy notariuszy izb notarialnych poza Krakowem: adres kancelarii, telefon i e-mail służbowy."""
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from wspolne import UA, dziennik, tekst, wczytaj_klucze, zapisz

PLIK = "notariusze-izby.jsonl"
KONTEKST = ssl.create_default_context()
KONTEKST.check_hostname = False
KONTEKST.verify_mode = ssl.CERT_NONE
WATKI = 2


def pobierz_url(url, proby=3, timeout=45, kodowanie="utf-8"):
    for i in range(proby):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout, context=KONTEKST) as r:
                return r.read().decode(kodowanie, "replace")
        except Exception as e:
            ostatni = e
            time.sleep(2 * (i + 1))
    raise ostatni


def rownolegle(elementy, funkcja):
    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        for wynik in pula.map(funkcja, elementy):
            if wynik:
                yield from wynik


def linie(fragment):
    plaski = re.sub(r"<script.*?</script>|<style.*?</style>", " ", fragment, flags=re.S | re.I)
    plaski = re.sub(r"<(/?(p|div|li|h[1-6]|tr|td|br))\b[^>]*>", "\n", re.sub(r"\s+", " ", plaski), flags=re.I)
    return tekst(plaski).splitlines()


def rozdziel_nazwisko(nazwa):
    czesci = [c for c in re.split(r"\s+", (nazwa or "").strip()) if c]
    if len(czesci) < 2:
        return nazwa or None, None
    return " ".join(czesci[:-1]), czesci[-1]


def emituj(izba, nazwa, adres, telefon, email, zrodlo, faks=None, odwrocone=False):
    nazwa = re.sub(r"\s+", " ", (nazwa or "").strip())
    if not nazwa:
        return None
    if odwrocone:
        czesci = nazwa.split()
        nazwisko, imie = " ".join(czesci[:-1]), czesci[-1]
    else:
        imie, nazwisko = rozdziel_nazwisko(nazwa)
    adres = re.sub(r"\s+", " ", adres).strip(" ,") if adres else None
    telefon = re.sub(r"\s*,\s*", ", ", re.sub(r",\s*(?=,)", "", telefon)).strip(" ,") if telefon else None
    return {"klucz": f"{izba}:{imie} {nazwisko}|{adres}", "izba": izba, "imie": imie, "nazwisko": nazwisko,
            "imie_nazwisko": f"{imie} {nazwisko}".strip(), "adres_kancelarii": adres,
            "telefon": telefon or None, "faks": faks, "email": email or None, "zrodlo": zrodlo}


IZBA_GDANSK = "Izba Notarialna w Gdańsku"
SILNIK_GDANSK = "https://www.gdin.pl/_mapadataengine/"


def gdansk_miasto(miasto):
    dane = json.loads(pobierz_url(f"{SILNIK_GDANSK}?{urllib.parse.urlencode({'city': miasto})}"))
    wynik = []
    for w in dane:
        adres = ", ".join(x for x in [w.get("address"), f"{w.get('code', '')} {w.get('city', '')}".strip()] if x)
        tel = re.sub(r"\s*Tel\.?(/Fax)?\s*", " / ", w.get("telefon") or "").strip(" /") or None
        maile = [m for m in (w.get("emails") or {}).values() if m]
        wynik.append(emituj(IZBA_GDANSK, w.get("name"), adres, tel, ", ".join(maile), SILNIK_GDANSK, odwrocone=True))
    return [w for w in wynik if w]


def gdansk():
    miasta = sorted({m["name"] for m in json.loads(pobierz_url(SILNIK_GDANSK))})
    return rownolegle(miasta, gdansk_miasto)


IZBA_POZNAN = "Izba Notarialna w Poznaniu"


def poznan_karta(url):
    h = pobierz_url(url)
    m = re.search(r'data-elementor-type="single-post".*?(?=<footer)', h, re.S)
    if not m:
        return []
    wiersze = linie(m.group(0))
    nazwa = next((l[10:] for l in wiersze if l.startswith("Notariusz ")), None)
    pola, biezace = {"Adres kancelarii:": [], "Telefon:": [], "E-mail:": []}, None
    for l in wiersze:
        etykieta = next((e for e in pola if l.startswith(e)), None)
        if etykieta:
            biezace = etykieta
            l = l[len(etykieta):].strip()
        elif l.startswith("Znajdź notariusza"):
            biezace = None
        if biezace and l:
            pola[biezace].append(l)
    adres = " ".join(pola["Adres kancelarii:"])
    tel = ", ".join(pola["Telefon:"]).strip(" ,")
    mail = ", ".join(pola["E-mail:"]).strip(" ,")
    return [w for w in [emituj(IZBA_POZNAN, nazwa, adres, tel, mail, url)] if w]


def poznan():
    mapa = pobierz_url("https://rejent.poznan.pl/notariusz-sitemap.xml")
    return rownolegle(re.findall(r"<loc>([^<]+/notariusz/[^<]+)</loc>", mapa), poznan_karta)


IZBA_WARSZAWA = "Izba Notarialna w Warszawie"
SZUKAJ_WARSZAWA = "https://notariusze.waw.pl/znajdz/znajdz-notariusza.php"


def warszawa_wyniki(zapytanie):
    h = pobierz_url(f"{SZUKAJ_WARSZAWA}?{urllib.parse.urlencode(zapytanie)}")
    wynik = []
    for blok in re.findall(r'<li class="notary-result">(.*?)</li>\s*</ul>', h, re.S):
        nazwa = re.search(r"<h3>\s*<a[^>]*>(.*?)</a>", blok, re.S)
        adres = re.search(r'<li class="address">(.*?)</li>', blok, re.S)
        tel = re.findall(r'<li class="phones">(.*?)</li>', blok, re.S)
        maile = re.findall(r'href="mailto:([^"]+)"', blok)
        wynik.append(emituj(IZBA_WARSZAWA, tekst(nazwa.group(1)) if nazwa else None,
                            " ".join(tekst(adres.group(1)).splitlines()) if adres else None,
                            ", ".join(tekst(t).replace("\n", " ") for t in tel),
                            ", ".join(dict.fromkeys(maile)), SZUKAJ_WARSZAWA))
    return [w for w in wynik if w]


def warszawa():
    h = pobierz_url(SZUKAJ_WARSZAWA)
    pola = {p: re.findall(r'<option value="(\d+)"', s.group(1))
            for p in ("search_city", "search_district")
            if (s := re.search(rf'name="{p}"[^>]*>(.*?)</select>', h, re.S))}
    zapytania = [{"search_city": c} for c in dict.fromkeys(pola.get("search_city", []))]
    zapytania += [{"search_city": "2", "search_district": d} for d in dict.fromkeys(pola.get("search_district", []))]
    return rownolegle(zapytania, warszawa_wyniki)


IZBA_LODZ = "Izba Notarialna w Łodzi"
BAZA_LODZ = "https://www.notariusze.lodz.pl"


def lodz_miasto(url):
    h = pobierz_url(url, kodowanie="windows-1250")
    tresc = re.split(r"Wykaz kancelarii notarialnych", h, maxsplit=1)
    if len(tresc) < 2:
        return []
    wynik, oczekujace = [], []
    for blok in re.split(r'<font[^>]*color="#800000"[^>]*size="5"[^>]*>|<font[^>]*size="5"[^>]*color="#800000"[^>]*>',
                         tresc[1])[1:]:
        wiersze = linie(blok)
        if not wiersze:
            continue
        nazwy = []
        for l in wiersze:
            if re.match(r"^\d{2}-\s?\d{3}\b|^(ul\.|al\.|pl\.|os\.)|^tel\.|^fax|^email", l, re.I) or "@" in l:
                break
            nazwy.append(l)
        reszta = wiersze[len(nazwy):]
        nazwy = oczekujace + [n for n in nazwy if re.match(r"^[A-ZĄĆĘŁŃÓŚŹŻ][\w.-]*( [\w.-]+){1,3}$", n)]
        adres = next((l for l in reszta if re.match(r"^\d{2}-\s?\d{3}\b|^(ul\.|al\.|pl\.|os\.)", l, re.I)), None)
        if not adres:
            oczekujace = nazwy
            continue
        oczekujace = []
        tel = next((l for l in reszta if re.match(r"^tel\.", l, re.I)), None)
        maile = re.findall(r'href="mailto:([^"]+)"', blok)
        for i, nazwa in enumerate(nazwy):
            wynik.append(emituj(IZBA_LODZ, nazwa, adres, tel,
                                maile[i] if i < len(maile) else ", ".join(maile), url))
    return [w for w in wynik if w]


def lodz():
    h = pobierz_url(f"{BAZA_LODZ}/index.htm", kodowanie="windows-1250")
    strony = dict.fromkeys(re.findall(rf'href="({re.escape(BAZA_LODZ)}/kancelarie/[a-z0-9_-]+\.htm)"', h, re.I))
    strony = [s for s in strony if not re.search(r"/(aplikanci|emerytowani)\.htm$", s)]
    return rownolegle(strony, lodz_miasto)


IZBA_RZESZOW = "Izba Notarialna w Rzeszowie"


def rzeszow_karta(url):
    h = pobierz_url(url)
    wiersze = linie(h)
    pola, biezace = {"Adres Kancelarii": [], "Numer telefonu": [], "E-mail": []}, None
    for l in wiersze:
        if l in pola:
            biezace = l
        elif l in ("Godziny otwarcia", "O Kancelarii"):
            biezace = None
        elif biezace:
            pola[biezace].append(l)
    i = next((k for k, l in enumerate(wiersze) if l == "Notariusze >"), None)
    nazwa = wiersze[i + 1] if i is not None and i + 1 < len(wiersze) else None
    miasto = urllib.parse.unquote(url.rsplit("/", 1)[-1]).replace("-", " ")
    adres = " ".join(pola["Adres Kancelarii"])
    if adres and not re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3,}\s*$", adres):
        adres = f"{adres} {miasto.split()[-1].capitalize()}"
    return [w for w in [emituj(IZBA_RZESZOW, nazwa, adres, ", ".join(dict.fromkeys(pola["Numer telefonu"])),
                               ", ".join(dict.fromkeys(pola["E-mail"])), url)] if w]


def rzeszow():
    mapa = pobierz_url("https://notariatrzeszow.pl/sitemap.xml")
    return rownolegle(re.findall(r"<loc>([^<]+/notariusze/[^<]+)</loc>", mapa), rzeszow_karta)


IZBY = {"gdansk": gdansk, "poznan": poznan, "warszawa": warszawa, "lodz": lodz, "rzeszow": rzeszow}


def przebieg(nazwa):
    znane = wczytaj_klucze(PLIK, "klucz")
    n = 0
    try:
        for rekord in IZBY[nazwa]():
            if rekord["klucz"] not in znane:
                znane.add(rekord["klucz"])
                zapisz(PLIK, rekord)
                n += 1
    except Exception as e:
        dziennik(f"{nazwa}: przerwane po {n} rekordach — {type(e).__name__}: {e}")
        return
    dziennik(f"{nazwa}: nowych {n}")


def main():
    wybrane = sys.argv[1:] or list(IZBY)
    with ThreadPoolExecutor(max_workers=len(wybrane)) as pula:
        list(pula.map(przebieg, wybrane))


if __name__ == "__main__":
    os.makedirs(os.path.dirname(__file__), exist_ok=True)
    main()
