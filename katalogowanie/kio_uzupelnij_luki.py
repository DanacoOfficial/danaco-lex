#!/usr/bin/env python3
"""Uzupelnienie luk w zbiorze KIO/UZP: identyfikatory nieobecne w wykazach.

Szesc biegow okresowych wybieralo dokumenty po dacie rozstrzygniecia, wiec rekordy
z data pusta albo bledna (2030, 2929) nie trafily do zadnego okresu. Skrypt bierze
identyfikatory brakujace w ciaglym zakresie, sprawdza je pojedynczo i dopisuje te,
ktore istnieja. Nic nie nadpisuje: pliki PDF zapisuje wylacznie pod nieistniejaca
sciezka, metryke pisze do osobnego wykazu.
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

KATALOG = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/kio-uzp"
WYKAZ = os.path.join(KATALOG, "wykaz-K7-luki.jsonl")
DZIENNIK = os.path.join(KATALOG, "..", "..", "..", "dzienniki", "kio-luki.log")
NAGLOWEK = {"User-Agent": "Danaco-LEX/1.0 (archiwizacja orzecznictwa; kontakt: dnaharnowicz@danacogroup.com.pl)"}
ROWNOLEGLE = 4
PRZERWA = 1.0
blokada_pliku = threading.Lock()


def pobierz(adres, przerwa_po_odmowie=1200):
    """Zwraca (kod, tresc). Przy odmowie serwisu czeka i probuje ponownie, nie omija."""
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(adres, headers=NAGLOWEK), timeout=60) as o:
                return o.status, o.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                dziennik("serwis odmawia (%d) — przerwa %d s: %s" % (e.code, przerwa_po_odmowie, adres))
                time.sleep(przerwa_po_odmowie)
                continue
            return e.code, b""
        except Exception as e:  # zerwane polaczenie, przekroczony czas
            dziennik("blad polaczenia (%s) — przerwa 60 s: %s" % (type(e).__name__, adres))
            time.sleep(60)


def dziennik(tekst):
    with blokada_pliku:
        with open(DZIENNIK, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), tekst))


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
              "indeks_tematyczny": m["indeks_tematyczny"]}
    if data_wadliwa:
        rekord["_data_zrodlowa_wadliwa"] = m["data"] or "pusta"
    with blokada_pliku:
        with open(WYKAZ, "a", encoding="utf-8") as f:
            f.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    return {"id": ident, "stan": "pobrany", "plik": wzgledna, "sygnatura": sygn}


def main():
    posiadane = set()
    for p in [os.path.join(KATALOG, "wykaz.jsonl")] + sorted(glob.glob(os.path.join(KATALOG, "wykaz-K*.jsonl"))):
        if os.path.basename(p) == os.path.basename(WYKAZ):
            continue
        for l in open(p, encoding="utf-8"):
            if l.strip():
                posiadane.add(json.loads(l)["id"])
    juz = set()
    if os.path.exists(WYKAZ):
        for l in open(WYKAZ, encoding="utf-8"):
            if l.strip():
                juz.add(json.loads(l)["id"])
    luki = [i for i in range(min(posiadane), max(posiadane) + 1) if i not in posiadane and i not in juz]
    dziennik("start: luk do sprawdzenia %d, rownolegle %d" % (len(luki), ROWNOLEGLE))
    podsumowanie, wyniki = {}, []
    with cf.ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        for w in pula.map(zadanie, luki):
            wyniki.append(w)
            podsumowanie[w["stan"]] = podsumowanie.get(w["stan"], 0) + 1
    dziennik("koniec: " + json.dumps(podsumowanie, ensure_ascii=False))
    with open(os.path.join(os.path.dirname(DZIENNIK), "kio-luki-wynik.json"), "w", encoding="utf-8") as f:
        json.dump({"podsumowanie": podsumowanie, "wyniki": wyniki}, f, ensure_ascii=False, indent=1)
    print(json.dumps(podsumowanie, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
