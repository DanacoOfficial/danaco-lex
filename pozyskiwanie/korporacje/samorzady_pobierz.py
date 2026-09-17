#!/usr/bin/env python3
"""Akty samorządów zawodów zaufania publicznego — jedna pobieraczka, wiele wydawców.

Wydawcy różnią się serwisem, ale nie tym, co z nich bierzemy: wykaz odnośników
na stronie działu, plik aktu, tekst i oznaczenie odczytane z nagłówka samego
aktu. Stąd jeden bieg i tabela nastaw na samorząd, zamiast siedmiu skryptów,
które trzeba by poprawiać siedem razy.

Nazwa pliku to oznaczenie publikacyjne wydawcy — rodzaj, organ, rok, numer —
czytane z nagłówka dokumentu, nie z nazwy pliku na serwerze. Nazwa serwerowa
bywa przypadkowa i niesie śmieci serwisu.

Bramka jakości jest ta sama, którą posługuje się `ocr_skanow.py`: próg znaków,
udział liter, udział polskich znaków diakrytycznych. Tekst poniżej progu nie
wchodzi do składu — idzie na listę do przeglądu. Lepiej zostawić akt bez tekstu
niż wpisać bełkot.

PDF bez warstwy tekstowej nie jest błędem, tylko skanem: ląduje w
`zrodla/90-poza-baza/samorzady/<samorzad>/skany/` i czeka na `ocr_skanow.py`.
Skan zostaje na dysku na stałe — to jedyny egzemplarz obrazu.

Bieg jest wznawialny: akt, którego tekst już leży w składzie, jest pomijany.

Użycie:
    python3 pozyskiwanie/korporacje/samorzady_pobierz.py --samorzad kif
    python3 pozyskiwanie/korporacje/samorzady_pobierz.py --samorzad nipip --spis
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "SamorzadZaw"
POZA = KORZEN / "zrodla" / "90-poza-baza" / "samorzady"

# Nagłówek własny odbija się od części serwisów odmową 403 (NIPiP, 16.09.2026),
# więc podajemy się za przeglądarkę, którą i tak naśladujemy — pobieramy to samo,
# co człowiek widzi na stronie publicznej.
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
                    " (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"}
ODSTEP = 0.3
PROG_ZNAKOW = 200
PROG_LITER = 0.60
PROG_DIAKRYTYKI = 0.010
POLSKIE = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
BEZ_OGONKOW = str.maketrans("ąćęłńóśźż", "acelnoszz")

R_LINK = re.compile(r'<a[^>]+href="([^"]+)"', re.I)
R_SKRYPT = re.compile(r"<(script|style)\b.*?</\1>", re.I | re.S)
R_BLOK = re.compile(r"</(p|div|tr|li|h[1-6]|table)\s*>|<br\s*/?>", re.I)
R_ZNACZNIK = re.compile(r"<[^>]+>")

# Nagłówek aktu. Rodzaj otwiera tytuł, numer bywa łamany rokiem i kadencją,
# rok pewny jest tylko z daty słownej — dwucyfrowy skrót w numerze myli.
RODZAJE = ("Uchwała", "Stanowisko", "Apel", "Obwieszczenie", "Zarządzenie",
           "Rezolucja", "Oświadczenie", "Deklaracja", "Regulamin", "Kodeks")
# Rodzaj otwiera tytul aktu. Szukanie go gdziekolwiek w naglowku konczy sie tym,
# ze uchwala z zalacznikiem-regulaminem dostaje nazwe „regulamin" — zmierzone
# na zbiorze KIRM 16.09.2026.
R_RODZAJ = re.compile(r"^\s*(" + "|".join(RODZAJE) + r")\b", re.I | re.M)
# Zalacznik nie jest osobnym aktem, tylko czescia uchwaly, ktora go przyjela —
# tak samo jak skan jednego aktu rozbity na kilka plikow (ocr_skanow.py).
# Nosi oznaczenie aktu glownego i trafia do jego pliku.
R_ZALACZNIK = re.compile(r"Za[łl][ąa]cznik[^\n]{0,80}?do\s+uchwa[łl]y", re.I)
R_NUMER = re.compile(r"\bnr\s*([0-9]+[a-zA-Z]?)\s*/\s*([A-Za-zĄ-ż]+)?\s*/?\s*"
                     r"(\d{4}|[IVXL]+)?", re.I)
R_NUMER_PROSTY = re.compile(r"\bNr\s*([0-9]+[a-zA-Z]?)\s*(?:/\s*([IVXL]+))?", re.I)
R_ROK = re.compile(r"z\s+dnia\s+\d{1,2}\s+\S+\s+(\d{4})\s*r", re.I)
# Wydawca, ktorego oznaczenia wspolny wzor nie czyta, dostaje wlasny. IARP
# numeruje „O-119-VI-2023": numer, kadencja rzymska i rok w samym oznaczeniu,
# bez slowa „nr" i czasem bez daty slownej.
# Kreski u IARP bywaja lacznikiem, polpauza i myslnikiem, ze spacjami i bez:
# „O-119-VI-2023" obok „O – 10 – II - 2009". Wzor musi brac wszystkie postacie.
KRESKA = r"\s*[-\u2010-\u2015]\s*"
R_NUMER_IARP = re.compile(r"\bO" + KRESKA + r"0*(\d+)[A-Za-z]?" + KRESKA
                          + r"([IVXL]+)" + KRESKA + r"(\d{4})\b", re.I)
# KILW numeruje „Nr 28/2010/V": rok stoi w samym oznaczeniu. Brac go z daty
# slownej nie wolno — u tego wydawcy tekst powstaje z OCR, a rozpoznana data
# bywa uszkodzona („z dnia 9 grudnia 20160 r."), przez co wzor wspolny siegal
# po rok z powolanej ustawy i akt z 2010 r. ladowal w skladzie jako akt z 1990 r.
# KIDL zapisuje „nr 179/V/2022" w uchwale, a w załączniku samo „10-P/III/2011",
# gdzie „P" znaczy Prezydium. Rok i kadencja stoją w oznaczeniu, więc stamtąd je
# bierzemy, nie z daty.
R_NUMER_KIDL = re.compile(
    r"\b(?:nr\s*)?(\d+[a-zA-Z]?)\s*(-?P)?\s*/\s*([IVXL]+)\s*/\s*(\d{4})", re.I)
# Zjazdy KIDL ogłaszają uchwały w innym układzie niż Rada: nagłówek to sama
# nazwa zjazdu z miastem i datą obrad, a oznaczenie ma postać „Uchwała nr N",
# bez kadencji i bez roku przy numerze. Rok bierzemy z linii zjazdu (to
# oznaczenie wydawcy, nie data rozpoznana z obrazu), kadencję z liczby rzymskiej
# przed nazwą zjazdu. Bez tej reguły 1 740 uchwał zjazdowych odpadało
# z powodem „nagłówek nieczytelny" (KIDL, 17.09.2026).
R_ZJAZD_KIDL = re.compile(
    r"\b([IVXL]+)\s+Krajowy\s+Zjazd\s+Diagnost[oó]w\s+Laboratoryjnych(.{0,200}?)(\d{4})\s*rok",
    re.I | re.S)
R_UCHWALA_NR = re.compile(r"\bUchwa[łl][ay]?\s*(?:nr|Nr)?\s*(\d+[a-zA-Z]?)", re.I)

R_NUMER_KILW = re.compile(r"\bNr\s*(\d+[a-zA-Z]?)\s*/\s*(\d{4})\s*/\s*([IVXL]+)", re.I)

# Nastawy wydawców. `organy` to etykieta z nagłówka aktu -> człon nazwy pliku;
# kolejność ma znaczenie, bo nazwa prezydium zawiera nazwę rady.
WYDAWCY: dict[str, dict] = {
    "kif": {
        "nazwa": "Krajowa Izba Fizjoterapeutów",
        "baza": "https://kif.info.pl",
        "dzialy": [f"https://kif.info.pl/dokumenty-kategorie/{k}/" for k in (
            "uchwaly-krf-i", "uchwaly-ii-krf", "uchwaly-iii-krf",
            "uchwaly-i-kzf", "uchwaly-ii-kzf", "uchwaly-kzf-iii",
            "uchwaly-nkzf-2025")] + ["https://kif.info.pl/zasady-etyki-zawodowej/"],
        "stron": 60,
        "organy": (("Krajowej Rady Fizjoterapeutów", "krf"),
                   ("Krajowego Zjazdu Fizjoterapeutów", "kzf"),
                   ("Prezydium", "pkrf")),
    },
    "kirm": {
        "nazwa": "Krajowa Izba Ratowników Medycznych",
        "baza": "https://kirm.org.pl",
        "dzialy": ["https://kirm.org.pl/dokumenty/kadencja-i/uchwaly-z-posiedzen-krrm/",
                   "https://kirm.org.pl/dokumenty/kadencja-i/uchwaly-i-krajowy-zjazd/",
                   "https://kirm.org.pl/dokumenty/dokumenty-rozne/"],
        "stron": 1,
        "organy": (("Krajowej Rady Ratowników Medycznych", "krrm"),
                   ("Krajowego Zjazdu Ratowników Medycznych", "kzrm")),
    },
    "kilw": {
        "nazwa": "Krajowa Izba Lekarsko-Weterynaryjna",
        "baza": "https://www.vetpol.org.pl",
        "dzialy": ["https://www.vetpol.org.pl/uchwaly-krlw/",
                   "https://www.vetpol.org.pl/uchwaly-prezydium-krlw/",
                   "https://www.vetpol.org.pl/uchwaly-i-stanowiska-kzlw/",
                   "https://www.vetpol.org.pl/kodeks-etyki/"],
        "stron": 1,
        "organy": (("Prezydium Krajowej Rady Lekarsko-Weterynaryjnej", "pkrlw"),
                   ("Krajowej Rady Lekarsko-Weterynaryjnej", "krlw"),
                   ("Krajowego Zjazdu Lekarzy Weterynarii", "kzlw")),
        "numer": "kilw",
    },
    "iarp": {
        "nazwa": "Izba Architektów Rzeczypospolitej Polskiej",
        "baza": "https://www.izbaarchitektow.pl",
        "dzialy": [f"https://www.izbaarchitektow.pl/kategoria/x,{k}/" for k in
                   (178, 179, 180, 177, 175, 176)],
        "stron": 1,
        "organy": (("Krajowej Rady Izby Architektów", "kria"),
                   ("Uchwały KRIA", "kria"), ("Uchwałą KRIA", "kria"),
                   ("Krajowej Rady Izby Architektów RP", "kria"),
                   ("Krajowego Zjazdu Izby Architektów", "kzia"),
                   ("Krajowego Sądu Dyscyplinarnego", "ksd")),
        "numer": "iarp",
    },
    "pibr": {
        "nazwa": "Polska Izba Biegłych Rewidentów",
        "baza": "https://www.pibr.org.pl",
        "dzialy": [f"https://www.pibr.org.pl/pl/{k}" for k in (
            "uchwaly-krbr", "postanowienia-krbr", "wskazowki-i-stanowiska-KRBR",
            "dokumenty-zjazdowe", "statut-pibr")],
        "stron": 1,
        "organy": (("Krajowej Rady Biegłych Rewidentów", "krbr"),
                   ("Krajowego Zjazdu Biegłych Rewidentów", "kzbr")),
    },
    "kidp": {
        "nazwa": "Krajowa Izba Doradców Podatkowych",
        "baza": "https://kidp.pl",
        "dzialy": ["https://kidp.pl/dla-doradcow/podstawy-prawne/prawo-korporacyjne",
                   "https://kidp.pl/poznaj-kidp/podstawy-prawne/prawo-korporacyjne",
                   "https://kidp.pl/poznaj-kidp/podstawy-prawne"],
        "stron": 1,
        "organy": (("Krajowej Rady Doradców Podatkowych", "krdp"),
                   ("Krajowego Zjazdu Doradców Podatkowych", "kzdp")),
    },
    "kidl": {
        "nazwa": "Krajowa Izba Diagnostów Laboratoryjnych",
        "baza": "https://kidl.org.pl",
        # Zbiór jest podzielony działami wydawcy (`?id=N`: uchwały KRDL kolejnych
        # kadencji, Prezydium, zjazdy, stanowiska, obwieszczenia), a każdy dział
        # stronicuje po swojemu. Wykaz działów odczytany ze strony wykazu.
        "dzialy": [f"https://kidl.org.pl/legislation-act/index?id={i}" for i in
                   (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16,
                    20, 21, 22, 23, 24, 25, 30, 31, 33, 36)],
        # Stronicowanie Yii, nie WordPressa: `&page=N`, nie `/page/N/`.
        "wzor_strony": "{dzial}&page={n}",
        "wzor_pliku": r"\.pdf|/get-file/",
        "numer": "kidl",
        "stron": 60,
        # Wydawca pisze organ raz w dopełniaczu pod oznaczeniem („Uchwała
        # Krajowej Rady…"), raz w mianowniku wersalikami nad nim („KRAJOWA RADA
        # DIAGNOSTÓW LABORATORYJNYCH"). Druga postać nie była rozpoznawana i
        # zabierała 116 aktów Rady (KIDL, 17.09.2026).
        "organy": (("Prezydium Krajowej Rady Diagnostów Laboratoryjnych", "pkrdl"),
                   ("Prezydium Krajowej Rady", "pkrdl"),
                   ("Krajowej Rady Diagnostów Laboratoryjnych", "krdl"),
                   ("Krajowa Rada Diagnostów Laboratoryjnych", "krdl"),
                   ("Krajowego Zjazdu Diagnostów Laboratoryjnych", "kzdl"),
                   ("Krajowy Zjazd Diagnostów Laboratoryjnych", "kzdl")),
    },
    "pirp": {
        "nazwa": "Polska Izba Rzeczników Patentowych",
        "baza": "https://rzecznikpatentowy.org.pl",
        # BIP w sMoDBiP nie ma jednej strony ze zbiorem: każdy akt ustrojowy stoi
        # pod własnym `id`. Statut, kodeks etyki i zasady reklamy — tyle wydawca
        # ogłasza, uchwał Krajowej Rady nie publikuje.
        "dzialy": [f"https://rzecznikpatentowy.org.pl/bip/smodbip/index.php?id={i}"
                   for i in (1205, 1206, 1207)],
        "stron": 1,
        "organy": (("Krajowej Rady Rzeczników Patentowych", "krrp"),
                   ("Krajowego Zjazdu Rzeczników Patentowych", "kzrp")),
    },
}


def miary(tekst: str) -> dict:
    bez_bialych = re.sub(r"\s", "", tekst)
    litery = [z for z in bez_bialych if z.isalpha()]
    diakrytyka = [z for z in litery if z in POLSKIE]
    return {"znakow": len(tekst.strip()),
            "udzial_liter": len(litery) / max(len(bez_bialych), 1),
            "udzial_diakrytyki": len(diakrytyka) / max(len(litery), 1)}


def ocena(tekst: str) -> tuple[bool, str, dict]:
    m = miary(tekst)
    if m["znakow"] < PROG_ZNAKOW:
        return False, f"tekst krótszy niż {PROG_ZNAKOW} znaków", m
    if m["udzial_liter"] < PROG_LITER:
        return False, f"udział liter {m['udzial_liter']:.3f} poniżej {PROG_LITER}", m
    if m["udzial_diakrytyki"] < PROG_DIAKRYTYKI:
        return False, (f"udział znaków diakrytycznych {m['udzial_diakrytyki']:.4f} "
                       "poniżej progu — warstwa tekstowa zgubiła polskie znaki"), m
    return True, "", m


def oznaczenie(samorzad: str, organy: tuple, tekst: str,
               wzor_numeru: str | None = None) -> tuple[str, bool] | None:
    """Oznaczenie wydawcy z nagłówka aktu i znacznik załącznika.

    Zwraca (nazwa pliku, czy załącznik) albo None, gdy nagłówka nie da się
    odczytać. Załącznik dostaje nazwę uchwały, która go przyjęła — do jej pliku
    zostanie dopisany.
    """
    glowa = tekst[:2000]
    m_zal = R_ZALACZNIK.search(glowa)
    zalacznik = m_zal is not None
    # Numer załącznika nie jest numerem aktu. „Załącznik nr 1 do Uchwały 10-P/III/2011"
    # to akt nr 10, nie nr 1 — wzór numeru musi ruszać dopiero od powołania uchwały,
    # inaczej załącznik wchodzi do składu pod cudzym oznaczeniem (KIDL, 16.09.2026).
    glowa_numeru = glowa[m_zal.end():] if m_zal else glowa
    rodzaj = "uchwala" if zalacznik else None
    if rodzaj is None:
        m = R_RODZAJ.search(glowa)
        if m is None:
            # Układ zjazdowy KIDL nie zaczyna wiersza od rodzaju aktu — nad
            # oznaczeniem stoi nazwa zjazdu z datą obrad. Rodzaj jest tu znany
            # z samego układu: zjazd ogłasza uchwały.
            if wzor_numeru == "kidl" and R_ZJAZD_KIDL.search(glowa):
                rodzaj = "uchwala"
            elif wzor_numeru == "kidl" and R_NUMER_KIDL.search(glowa_numeru):
                # Część uchwał KRDL ma nad oznaczeniem samą nazwę organu
                # wersalikami („KRAJOWA RADA DIAGNOSTÓW LABORATORYJNYCH"),
                # a rodzaj stoi w tym samym wierszu co numer, nie na początku
                # wiersza. Bierzemy go sprzed numeru, a gdy go tam nie ma —
                # z rodzaju aktu, który ten organ wydaje.
                przed = glowa_numeru[:R_NUMER_KIDL.search(glowa_numeru).start()]
                m2 = None
                for nazwa_rodzaju in RODZAJE:
                    i = przed.lower().rfind(nazwa_rodzaju.lower())
                    if i >= 0 and (m2 is None or i > m2[0]):
                        m2 = (i, nazwa_rodzaju)
                rodzaj = (m2[1] if m2 else "Uchwała").lower().translate(BEZ_OGONKOW)
            else:
                return None
        else:
            rodzaj = m.group(1).lower().translate(BEZ_OGONKOW)
    if wzor_numeru == "iarp":
        m = R_NUMER_IARP.search(glowa_numeru)
        if m is None:
            return None
        numer_txt, kadencja, rok_txt = m.group(1), m.group(2), m.group(3)
    elif wzor_numeru == "kidl":
        m = R_NUMER_KIDL.search(glowa_numeru)
        if m is None:
            z = R_ZJAZD_KIDL.search(glowa)
            u = R_UCHWALA_NR.search(glowa_numeru)
            if z and u:
                czlony = [samorzad, "kzdl", "uchwala", z.group(1).lower()]
                return (f"SamorzadZaw-{'-'.join(czlony)}"
                        f"_{z.group(3)}_{u.group(1).lower()}.txt", zalacznik)
            return None
        if m is None:
            m = None
        numer_txt, kadencja, rok_txt = m.group(1), m.group(3), m.group(4)
        if m.group(2):
            organy = (("", "pkrdl"),) + organy
    elif wzor_numeru == "kilw":
        m = R_NUMER_KILW.search(glowa_numeru)
        if m is None:
            return None
        numer_txt, rok_txt, kadencja = m.group(1), m.group(2), m.group(3)
    else:
        numer = (R_NUMER.search(glowa_numeru)
                 or R_NUMER_PROSTY.search(glowa_numeru))
        rok = R_ROK.search(glowa_numeru) or R_ROK.search(glowa)
        if not (numer and rok):
            return None
        numer_txt = numer.group(1)
        rok_txt = rok.group(1)
        kadencja = numer.group(2) if numer.re is R_NUMER_PROSTY else None
    # Rok spoza zakresu życia samorządów zawodowych znaczy, że wzór trafił nie
    # w oznaczenie, tylko w powołaną ustawę albo w datę uszkodzoną przez OCR.
    # Taki akt idzie do kolejki z powodem, a nie do składu z cichym błędem —
    # rok wzięty z rozpoznanej daty nie daje komunikatu o błędzie, a akt z 2010 r.
    # ląduje jako akt z 1990 r. i nikt tego nie zauważy, dopóki go nie wyszuka.
    if not (rok_txt.isdigit() and 1989 <= int(rok_txt) <= 2027):
        return None
    # Organ stoi w nagłówku PRZED datą aktu. Szukanie go w całym nagłówku bierze
    # nazwę z przedmiotu uchwały: „w sprawie programu działania Krajowej Izby…"
    # robiło z uchwały Krajowego Zjazdu uchwałę Krajowej Rady (KIDP, 16.09.2026).
    # Okno liczymy od początku nagłówka, nie od oznaczenia — u części wydawców
    # nazwa organu stoi nad oznaczeniem, nie pod nim.
    data = re.search(r"\bz\s+dnia\b", glowa, re.I)
    okno = glowa[:data.start()] if data else glowa[:400]
    # Nagłówek bywa łamany w kolumnie, więc nazwa organu ma w środku nowe wiersze
    # i wielokrotne spacje. Porównujemy na tekście ze scalonymi białymi znakami.
    okno = re.sub(r"\s+", " ", okno)
    for etykieta, kod in organy:
        if etykieta.lower() in okno.lower():
            czlony = [samorzad, kod, rodzaj]
            if kadencja:
                czlony.append(kadencja.lower())
            nazwa = (f"SamorzadZaw-{'-'.join(czlony)}"
                     f"_{rok_txt}_{numer_txt.lower()}.txt")
            return nazwa, zalacznik
    return None


def gospodarz(url: str) -> str:
    """Nazwa serwera bez „www." — wydawcy mieszają obie postacie w odnośnikach."""
    n = urllib.parse.urlsplit(url).netloc.lower()
    return n[4:] if n.startswith("www.") else n


def bezpieczny_adres(url: str) -> str:
    """Znaki spoza ASCII w ścieżce muszą być zakodowane procentowo — inaczej
    biblioteka przerywa na UnicodeEncodeError (60 plików KIRM, 16.09.2026)."""
    cz = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((
        cz.scheme, cz.netloc.encode("idna").decode("ascii"),
        urllib.parse.quote(cz.path, safe="/%"),
        urllib.parse.quote(cz.query, safe="=&%"), ""))


def sciagnij(url: str) -> bytes:
    req = urllib.request.Request(bezpieczny_adres(url), headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def na_tekst(surowe: bytes) -> str:
    t = surowe.decode("utf-8", errors="replace")
    t = R_SKRYPT.sub(" ", t)
    t = R_BLOK.sub("\n", t)
    t = html.unescape(R_ZNACZNIK.sub(" ", t))
    t = "\n".join(re.sub(r"[ \t\xa0]+", " ", w).strip() for w in t.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def z_pdf(plik: Path) -> str:
    w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(plik), "-"],
                       capture_output=True, timeout=240)
    return w.stdout.decode("utf-8", errors="replace")


def zbierz_odnosniki(nastawy: dict) -> dict[str, str]:
    """Odnośniki do plików aktów. Klucz to nazwa u wydawcy — służy tylko do
    odsiania powtórzeń, do składu wchodzi oznaczenie z nagłówka."""
    zebrane: dict[str, str] = {}
    wlasny = gospodarz(nastawy["baza"])
    # Po czym poznać odnośnik do pliku aktu. Domyślnie po rozszerzeniu albo po
    # słowie „download"; KIDL wydaje pliki spod `/get-file/NNN` bez rozszerzenia.
    wzor_pliku = re.compile(nastawy.get("wzor_pliku", r"\.pdf|download"), re.I)
    for dzial in nastawy["dzialy"]:
        for strona in range(1, nastawy["stron"] + 1):
            if strona == 1:
                url = dzial
            elif nastawy.get("wzor_strony"):
                url = nastawy["wzor_strony"].format(dzial=dzial, n=strona)
            else:
                url = f"{dzial.rstrip('/')}/page/{strona}/"
            try:
                kod = sciagnij(url).decode("utf-8", errors="replace")
            except Exception as e:
                if strona == 1:
                    print(f"  dział {url}: {type(e).__name__}: {e}", flush=True)
                break
            nowe = 0
            for m in R_LINK.finditer(kod):
                adres = urllib.parse.urljoin(nastawy["baza"], html.unescape(m.group(1)))
                if not wzor_pliku.search(adres):
                    continue
                # Wydawcy przedrukowują ustawy prosto z ISAP. To nie są ich akty
                # i w gałęzi samorządów nie mają czego szukać — stoją w DzU.
                if gospodarz(adres) != wlasny:
                    continue
                klucz = adres.rsplit("/", 1)[-1] or adres
                if klucz not in zebrane:
                    zebrane[klucz] = adres
                    nowe += 1
            if nowe == 0 and strona > 1:
                break
            time.sleep(ODSTEP)
        print(f"  {dzial}: narastająco {len(zebrane)}", flush=True)
    return zebrane


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samorzad", required=True, choices=sorted(WYDAWCY))
    ap.add_argument("--spis", action="store_true",
                    help="tylko policz, co jest do wzięcia; nic nie pobieraj")
    # Bieg po 2 695 pozycjach z rozpoznaniem obrazu trwa godziny, a pozycje są
    # od siebie niezależne: każda to inny plik o innej nazwie. Podział na paczki
    # pozwala puścić kilka procesów naraz bez ryzyka, że dwa piszą ten sam plik.
    ap.add_argument("--modul", type=int, default=1, help="na ile paczek dzielimy wykaz")
    ap.add_argument("--reszta", type=int, default=0, help="którą paczkę bierze ten proces")
    a = ap.parse_args()

    nastawy = WYDAWCY[a.samorzad]
    cel = SKLAD / a.samorzad
    skany = POZA / a.samorzad / "skany"
    przeglad = POZA / a.samorzad / "do-przegladu.tsv"

    print(f"{nastawy['nazwa']} — {len(nastawy['dzialy'])} działów wydawcy", flush=True)
    zebrane = zbierz_odnosniki(nastawy)
    print(f"plików u wydawcy: {len(zebrane)}", flush=True)
    if a.spis:
        return 0

    cel.mkdir(parents=True, exist_ok=True)
    skany.mkdir(parents=True, exist_ok=True)
    przeglad.parent.mkdir(parents=True, exist_ok=True)
    liczniki = {"tekst": 0, "zalacznik": 0, "zalacznik_bez_uchwaly": 0, "skan": 0,
                "skan_z_dysku": 0,
                "bez_oznaczenia": 0, "ponizej_progu": 0, "byly": 0, "blad": 0}
    zalaczniki: dict[str, list[str]] = {}

    with tempfile.TemporaryDirectory(prefix=f"{a.samorzad}-") as tmp, \
            przeglad.open("a", encoding="utf-8") as odrzuty:
        pozycje = [(k, w) for n, (k, w) in enumerate(sorted(zebrane.items()))
                   if a.modul <= 1 or n % a.modul == a.reszta]
        if a.modul > 1:
            print(f"paczka {a.reszta}/{a.modul}: {len(pozycje)} pozycji", flush=True)
        for i, (klucz, adres) in enumerate(pozycje, 1):
            trwaly = skany / klucz if klucz.lower().endswith(".pdf") else None
            # Skan raz pobrany zostaje na dysku, wiec powtorka biegu czyta go
            # stamtad zamiast obciazac serwer wydawcy drugi raz.
            if trwaly is not None and trwaly.exists() and trwaly.stat().st_size > 0:
                surowe = trwaly.read_bytes()
                liczniki["skan_z_dysku"] += 1
            else:
                try:
                    surowe = sciagnij(adres)
                except Exception as e:
                    liczniki["blad"] += 1
                    odrzuty.write(f"{adres}\tbłąd pobrania\t{type(e).__name__}: {e}\n")
                    continue
            if surowe[:4] == b"%PDF":
                roboczy = Path(tmp) / "akt.pdf"
                roboczy.write_bytes(surowe)
                tekst = z_pdf(roboczy)
                roboczy.unlink()
            else:
                tekst = na_tekst(surowe)
            dobry, powod, m = ocena(tekst)
            if not dobry:
                # Skan zostaje na dysku: to jedyny egzemplarz obrazu, a lepszy
                # model OCR da kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa.
                if trwaly is not None and not trwaly.exists():
                    trwaly.write_bytes(surowe)
                    liczniki["skan"] += 1
                else:
                    liczniki["ponizej_progu"] += 1
                odrzuty.write(f"{adres}\t{powod}\t{json.dumps(m)}\n")
                time.sleep(ODSTEP)
                continue
            rozbior = oznaczenie(a.samorzad, nastawy["organy"], tekst,
                                 nastawy.get("numer"))
            if rozbior is None:
                liczniki["bez_oznaczenia"] += 1
                odrzuty.write(f"{adres}\tnagłówek nieczytelny\t{tekst[:120]!r}\n")
                time.sleep(ODSTEP)
                continue
            nazwa, zalacznik = rozbior
            if zalacznik:
                # Uchwała i jej załącznik to jeden akt, więc i jeden plik —
                # tak jak skan rozbity na kilka części u NIL.
                zalaczniki.setdefault(nazwa, []).append(tekst)
                liczniki["zalacznik"] += 1
                time.sleep(ODSTEP)
                continue
            plik = cel / nazwa
            if plik.exists():
                liczniki["byly"] += 1
                continue
            plik.write_text(tekst, encoding="utf-8")
            liczniki["tekst"] += 1
            if i % 50 == 0:
                print(f"  {i}/{len(pozycje)} · {liczniki}", flush=True)
            time.sleep(ODSTEP)

    # Załączniki dopisujemy po pobraniu wszystkiego: uchwała bywa na liście
    # wydawcy za swoim załącznikiem.
    for nazwa, czesci in sorted(zalaczniki.items()):
        plik = cel / nazwa
        if not plik.exists():
            # Uchwały u wydawcy nie ma — bywa, że ogłasza sam załącznik albo że
            # jej PDF jest skanem. Załącznik niesie oznaczenie tej uchwały, więc
            # staje w składzie pod nim: to jedyna treść tego aktu, jaką wydawca
            # daje. Porzucenie go kosztowało 588 dokumentów PIBR (16.09.2026).
            plik.write_text("\n\n".join(czesci), encoding="utf-8")
            liczniki["zalacznik_bez_uchwaly"] += 1
            with przeglad.open("a", encoding="utf-8") as odrzuty:
                odrzuty.write(f"{nazwa}\tw składzie sam załącznik — uchwały "
                              f"wydawca nie ogłosił albo jej PDF jest skanem\t\n")
            continue
        juz = plik.read_text(encoding="utf-8")
        dopisane = [c for c in czesci if c[:200] not in juz]
        if dopisane:
            plik.write_text(juz + "\n\n" + "\n\n".join(dopisane), encoding="utf-8")

    print(f"koniec · {liczniki}", flush=True)
    print(f"skład {cel} · skany {skany} · odrzuty {przeglad}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
