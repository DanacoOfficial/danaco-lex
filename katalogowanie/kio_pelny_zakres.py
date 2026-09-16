#!/usr/bin/env python3
"""Pelny skan zakresu KIO/UZP ponizej dotychczas skatalogowanego minimum (10232).

Wykaz-scalony.jsonl pokrywa identyfikatory 10232-36020 niemal bez dziur (luki
uzupelnione przez kio_uzupelnij_luki.py). Ponizej 10232 zakres nie byl nigdy
systematycznie sprawdzony - sonda pokazala, ze identyfikatory tam istnieja i
maja metryke ("Organ wydajacy"). Ten skrypt skanuje ten zakres identyfikatorow,
odrzuca lata < 2019 (poza zakresem bazy danaco-lex dla KIO, zgodnie z
kio_uzupelnij_luki.py), i dopisuje realnie nowe pozycje do osobnego wykazu.

Log zadania: dzienniki/AGENT-orzeczenia-pozyskanie-kio.log (dopisywany).
Nic nie nadpisuje: PDF zapisywany wylacznie pod nieistniejaca sciezka.
"""
import concurrent.futures as cf
import datetime
import glob
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

KATALOG = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/kio-uzp"
WYKAZ = os.path.join(KATALOG, "wykaz-pelny-niski.jsonl")
AGENT_LOG = "/danaco/projekty/danaco-lex/dzienniki/AGENT-orzeczenia-pozyskanie-kio.log"
POSTEP = os.path.join(KATALOG, "postep-pelny-niski.json")
NAGLOWEK = {"User-Agent": "Danaco-LEX/1.0 (archiwizacja orzecznictwa; kontakt: dnaharnowicz@danacogroup.com.pl)"}
ROWNOLEGLE = 6
PRZERWA = 1.0
blokada_pliku = threading.Lock()
liczniki = {}


def dziennik(tekst):
    with blokada_pliku:
        with open(AGENT_LOG, "a", encoding="utf-8") as f:
            f.write("%sZ %s\n" % (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds"), tekst))


def pobierz(adres, przerwa_po_odmowie=1200):
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(adres, headers=NAGLOWEK), timeout=60) as o:
                return o.status, o.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                dziennik("serwis odmawia (%d) - przerwa %d s: %s" % (e.code, przerwa_po_odmowie, adres))
                time.sleep(przerwa_po_odmowie)
                continue
            return e.code, b""
        except Exception as e:
            dziennik("blad polaczenia (%s) - przerwa 60 s: %s" % (type(e).__name__, adres))
            time.sleep(60)


def pole(tekst, etykieta, nastepna):
    m = re.search(re.escape(etykieta) + r"\s+(.*?)\s+" + re.escape(nastepna), tekst)
    return m.group(1).strip() if m else ""


def metryka(surowe):
    t = re.sub(r"<script.*?</script>", " ", surowe.decode("utf-8", "replace"), flags=re.S)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    if "Organ wydający" not in t:
        return None
    d = re.search(r"Data wydania rozstrzygnięcia\s+(\d{2}-\d{2}-\d{4})", t)
    return {
        "organ": pole(t, "Organ wydający", "Rodzaj dokumentu"),
        "rodzaj": pole(t, "Rodzaj dokumentu", "Data wydania"),
        "data": d.group(1) if d else "",
        "przewodniczacy": pole(t, "Przewodniczący", "Zamawiający"),
        "zamawiajacy": pole(t, "Zamawiający", "Miejscowość"),
        "miejscowosc": pole(t, "Miejscowość", "Sygnatura akt"),
        "sygnatury_rozstrzygniecie": [c.strip() for c in
                                      pole(t, "Sygnatura akt / Sposób rozstrzygnięcia", "Tryb postępowania").split(";")
                                      if c.strip()],
        "tryb": pole(t, "Tryb postępowania", "Rodzaj zamówienia"),
        "rodzaj_zamowienia": pole(t, "Rodzaj zamówienia", "Kluczowe przepisy"),
        "przepisy": pole(t, "Kluczowe przepisy ustawy Pzp", "Zagadnienia merytoryczne"),
        "indeks_tematyczny": pole(t, "z Indeksu tematycznego", "Treść dokumentu"),
    }


def rok_z_sygnatury(sygnatura, data):
    if re.match(r"^\d{2}-\d{2}-(19|20)\d{2}$", data or ""):
        rok = int(data[-4:])
        if 2000 <= rok <= datetime.date.today().year:
            return rok, False
    m = re.search(r"/(\d{2})\b", sygnatura or "")
    return (2000 + int(m.group(1)) if m else 0), True


def zadanie(ident):
    kod, tresc = pobierz("https://orzeczenia.uzp.gov.pl/Home/Details/%d" % ident)
    if kod != 200:
        return {"id": ident, "stan": "nie-istnieje", "kod": kod}
    m = metryka(tresc)
    if not m:
        return {"id": ident, "stan": "strona-bez-metryki", "kod": kod}
    czesci = [re.sub(r"\s*/\s*[^/]*$", "", c).strip() for c in m["sygnatury_rozstrzygniecie"]]
    sygn = "|".join([c for c in czesci if c]) or ""
    rok, data_wadliwa = rok_z_sygnatury(sygn, m["data"])
    if not rok:
        return {"id": ident, "stan": "bez-roku", "sygnatura": sygn}
    if rok < 2019:
        return {"id": ident, "stan": "poza-zakresem", "rok": rok, "sygnatura": sygn, "data": m["data"]}
    trzon = re.sub(r"[^A-Za-z0-9]+", "_", czesci[0] if czesci else str(ident)).strip("_")[:80]
    nazwa = "%s__id%d.pdf" % (trzon, ident)
    wzgledna = "%d/%s" % (rok, nazwa)
    bezwzgledna = os.path.join(KATALOG, wzgledna)
    time.sleep(PRZERWA)
    if os.path.exists(bezwzgledna):
        return {"id": ident, "stan": "plik-juz-jest", "plik": wzgledna}
    kod2, pdf = pobierz("https://orzeczenia.uzp.gov.pl/Home/PdfContent/%d?Kind=KIO" % ident)
    if kod2 != 200 or not pdf.startswith(b"%PDF"):
        return {"id": ident, "stan": "pdf-niedostepny", "kod": kod2, "sygnatura": sygn}
    os.makedirs(os.path.dirname(bezwzgledna), exist_ok=True)
    tymczasowy = bezwzgledna + ".part"
    with open(tymczasowy, "wb") as f:
        f.write(pdf)
    if os.path.exists(bezwzgledna):
        os.remove(tymczasowy)
        return {"id": ident, "stan": "plik-juz-jest", "plik": wzgledna}
    os.rename(tymczasowy, bezwzgledna)
    rekord = {"id": ident, "sygnatura": sygn, "data": m["data"], "rodzaj": m["rodzaj"], "rok": rok,
              "adres_zrodla": "https://orzeczenia.uzp.gov.pl/Home/PdfContent/%d?Kind=KIO" % ident,
              "adres_szczegolow": "https://orzeczenia.uzp.gov.pl/Home/Details/%d" % ident,
              "plik": wzgledna, "bajty": len(pdf),
              "czas_pobrania": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "przewodniczacy": m["przewodniczacy"], "zamawiajacy": m["zamawiajacy"], "miejscowosc": m["miejscowosc"],
              "tryb": m["tryb"], "rodzaj_zamowienia": m["rodzaj_zamowienia"] or None,
              "sygnatury_rozstrzygniecie": m["sygnatury_rozstrzygniecie"], "przepisy": m["przepisy"],
              "indeks_tematyczny": m["indeks_tematyczny"], "zakres_niski_id": True}
    if data_wadliwa:
        rekord["_data_zrodlowa_wadliwa"] = m["data"] or "pusta"
    with blokada_pliku:
        with open(WYKAZ, "a", encoding="utf-8") as f:
            f.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    return {"id": ident, "stan": "pobrany", "plik": wzgledna, "sygnatura": sygn}


def main():
    dolny = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    gorny = int(sys.argv[2]) if len(sys.argv) > 2 else 10231
    juz = set()
    if os.path.exists(WYKAZ):
        for l in open(WYKAZ, encoding="utf-8"):
            if l.strip():
                juz.add(json.loads(l)["id"])
    zakres = [i for i in range(dolny, gorny + 1) if i not in juz]
    dziennik("start pelnego skanu niskiego zakresu: %d-%d, do sprawdzenia %d, rownolegle %d" %
             (dolny, gorny, len(zakres), ROWNOLEGLE))
    podsumowanie = {}
    wykonane = 0
    ostatni_zapis = time.time()
    with cf.ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        for w in pula.map(zadanie, zakres):
            wykonane += 1
            podsumowanie[w["stan"]] = podsumowanie.get(w["stan"], 0) + 1
            if time.time() - ostatni_zapis > 120:
                with open(POSTEP + ".part", "w", encoding="utf-8") as f:
                    json.dump({"wykonane": wykonane, "z": dolny, "do": gorny,
                               "podsumowanie": podsumowanie,
                               "czas": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")},
                              f, ensure_ascii=False)
                os.replace(POSTEP + ".part", POSTEP)
                dziennik("postep: %d/%d, %s" % (wykonane, len(zakres), json.dumps(podsumowanie, ensure_ascii=False)))
                ostatni_zapis = time.time()
    dziennik("koniec pelnego skanu niskiego zakresu: " + json.dumps(podsumowanie, ensure_ascii=False))
    print(json.dumps(podsumowanie, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
