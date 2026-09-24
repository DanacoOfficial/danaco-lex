#!/usr/bin/env python3
"""Naprawa n153: orzeczenie stoi pod sygnaturą innej sprawy — sygnatura z nagłówka treści (24.09.2026).

Wada. Plik orzeczenia nosi w nazwie i w polu „Sygnatura:” sygnaturę innej sprawy niż ta, której
treść niesie — zwykle sprawy sądu niższego (apelacja IV Ka 1343/16 zapisana jako II K 661/13)
albo sprawy wyższej instancji (wyrok sądu rejonowego I C 802/16 zapisany jako IV Ca 449/17).
Baza zastana przypisała orzeczeniu sygnaturę sprawy powiązanej.

Dowód, który musi być jednoznaczny (wszystkie warunki łącznie):
  (a) w pierwszych 300 znakach treści stoi „Sygn. akt X” / „Sygn. X” / „Sygnatura akt X” na
      początku wiersza (przed nim wolno stać tylko słowu „Sentencja” portalu sądów
      administracyjnych), albo X stoi sam w pierwszym wierszu treści po etykiecie rodzaju
      („Wyrok+Uzasadnienie”); „w sprawie o sygn. akt X” w zdaniu to cytat, nie nagłówek;
  (b) X jest poprawnie zbudowana: wydział poprawną liczbą rzymską, kod repertorium ze znanego
      wykazu, rok sygnatury nie późniejszy niż rok orzeczenia; kod właściwy dla katalogu
      instancji — albo jednoznacznie wskazujący inną instancję, wtedy plik przechodzi do niej;
      sąd wymieniony w sentencji (sąd, który orzekał) musi być dokładnie tej instancji, którą
      wskazuje kod — sąd okręgowy pisze „X CZ 269/13”, a „CZ” to kod Sądu Najwyższego;
  (c) żadna sygnatura z nazwy pliku nie stoi w tych 300 znakach (porównanie składnikami:
      wydział, kod, numer, rok dwucyfrowo — „4257/2012” to „4257/12”; nagłówek bez wydziału
      „Sygn. akt ACa 422/14” przy nazwie I ACa 422/14 to ta sama sprawa);
  (d) sygnatura z nazwy i z nagłówka są różnych szczebli (pierwsza instancja wobec odwoławczej,
      sąd apelacyjny, Sąd Najwyższy). Przy tym samym szczeblu (I C 3548/20 wobec I C 332/21)
      nagłówek myli się tak samo często jak nazwa („II C 2669/13” przy pozwie z 28.08.2014 r.),
      więc potrzebny drugi świadek: sygnatura z nazwy cytowana w zdaniu treści jako inna sprawa
      („nakaz zapłaty … w sprawie o sygn. akt I Nc 106/16”).

Pomijane z powodem (wykaz POMINIETE.tsv), bo zmiana byłaby zgadywaniem:
  * nagłówek niesie dwie sygnatury albo nazwa niesie sprawy połączone (KIO 1119/23 i 1120/23),
  * ten sam numer i rok przy innym wydziale albo kodzie (VII C wobec VII Cupr, VIII Pa wobec
    VII Pa) i różnica nie większa niż dwa znaki (218/17 wobec 218/19, 1383/21 wobec 1338/21):
    to literówka po jednej ze stron — nazwa pochodzi z metryki wydawcy, nagłówek z pisma sądu,
    żadna nie jest nadrzędna,
  * ten sam szczebel bez drugiego świadka (patrz (d)),
  * sygnatura z nazwy stoi dalej w treści jako nagłówek (nad uzasadnieniem: „Sygn. akt III K
    326/14 UZASADNIENIE” po sentencji III K 302/12) albo stoi tam trzecia sygnatura — dokument
    sam niesie dwie sygnatury,
  * sprawa przesygnowana („Sygn. akt XXVIII C 1802/21 (poprzednia sygn. akt XXV C 1250/21)”),
  * kod repertorium z nagłówka nieznany, wydział nie jest liczbą rzymską („Il”, „IIII”), rok
    sygnatury z nagłówka późniejszy niż data orzeczenia,
  * sąd w sentencji innej instancji niż kod,
  * kod niejednoznaczny (C, K, P, U …) w katalogu, w którym nie ma prawa stać (sąd apelacyjny,
    Sąd Najwyższy), a sentencja nie wymienia sądu, który by instancję rozstrzygnął,
  * plik zmieniony w ostatnich 10 minutach (cudzy bieg).

Zbieg z plikiem, który już stoi pod sygnaturą z nagłówka i tą samą datą (z dowolnym przyrostkiem)
i ma tę samą treść: plik zmieniany jest kopią — schodzi do zdjętych, jego Teza/Autoteza
przechodzą do pliku, który zostaje. Przy przyrostkach DanacoLex dokładny zbieg nazw prawie się
nie zdarza, a kopia pod inną numeracją jest tą samą wadą.

Zmiana: „Sygnatura:” := X, nazwa pliku z X (data i przyrostek — numer DanacoLex albo odcisk —
zostają), katalog instancji wedle kodu repertorium, gdy jednoznaczny; przy kodzie wspólnym
sądom rejonowym i okręgowym — wedle sądu w sentencji (WYROK / POSTANOWIENIE … Sąd Okręgowy w …),
a gdy sentencji nie ma, plik zostaje w katalogu. Przy przeniesieniu do innej instancji „Sąd:”
bierze nazwę sądu z sentencji, a gdy jej nie ma — nazwę instancji (jak n143).

Zbieg nazw. Plik o nowej nazwie już jest: ta sama treść (po zdjęciu białych znaków) — plik
zmieniany jest kopią i schodzi do zdjętych, a jego Teza i Autoteza przechodzą do pliku, który
zostaje, gdy tam ich nie ma; inna treść — do nazwy dochodzi odcisk treści (blake2b 4 bajty,
„odc-” przed samymi cyframi), o ile nazwa nie niesie już przyrostka (wtedy pominięcie).

Pliku nie nadpisuje się w miejscu. Przemianowanie/przeniesienie: oryginał os.rename do katalogu
zdjętych, nowa postać przez plik tymczasowy (ten sam dysk, poza biblioteką) i os.link pod nową
ścieżkę — link nie nadpisze pliku, który w międzyczasie powstał. Zmiana w miejscu (dopisanie
tezy): kopia oryginału do zdjętych, os.replace. Uprawnienia i grupa jak u sąsiedniego pliku.
Każdy ruch ma wiersz w MANIFEST.tsv (rodzaj, ścieżka, ścieżka w zdjętych, nowa ścieżka, powód);
cofnięcie = zdjęcie pliku z nowej ścieżki i powrót oryginału ze zdjętych. Plik zmieniony
w ostatnich 10 minutach pomija się (ktoś inny nad nim pracuje).

Użycie:
    python-lex baza/naprawy/n153_sygnatura_z_naglowka.py            # próba na sucho
    python-lex baza/naprawy/n153_sygnatura_z_naglowka.py --wykonaj
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import random
import re
import shutil
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]


def _modul(nazwa: str, sciezka: Path):
    spec = importlib.util.spec_from_file_location(nazwa, sciezka)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tz = _modul("tozsamosc", KORZEN / "kontrola" / "tozsamosc_plikow.py")
umowa = _modul("umowa", KORZEN / "kontrola" / "umowa_biblioteki.py")
n141 = _modul("n141", KORZEN / "baza" / "naprawy" / "n141_powtorzenia.py")

BIBL = KORZEN / "zrodla_biblioteka"
ORZ = BIBL / "orzeczenia"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-sygnatura-z-naglowka")
TMP = ZDJETE / ".tmp"
MANIFEST = ZDJETE / "MANIFEST.tsv"
PROCESY = 8
OKNO = 300
SWIEZOSC = 600  # sekund: plik młodszy należy do cudzego biegu

ZAKRES = ("sady-apelacyjne", "sady-okregowe", "sady-rejonowe", "sady-powszechne-szczebel-nieustalony",
          "naczelny-sad-administracyjny", "wojewodzkie-sady-administracyjne", "sad-najwyzszy",
          "krajowa-izba-odwolawcza", "trybunal-konstytucyjny", "inne-organy")
POWSZECHNE = ["sady-rejonowe", "sady-okregowe", "sady-apelacyjne", "sad-najwyzszy"]
NIEUSTALONE = {"sady-powszechne-szczebel-nieustalony", "inne-organy"}

ZNACZNIK = "\nTreść:"
BRAK = "Treści nie ma u źródła"

# Kody repertoriów pierwszej instancji wspólne sądom rejonowym i okręgowym (albo tylko jednemu
# z nich, lecz niewskazane w tz.KODY_SR/KODY_SO) — kod znany, instancja z kodu nieustalona.
KODY_WSPOLNE = {"C", "K", "P", "U", "GC", "Ns", "Nc", "Co", "Ko", "Kp", "Kop", "Kow", "Ks", "Cupr",
                "Pupr", "GCupr", "GNc", "GCo", "GNs", "GU", "GUp", "GR", "RCo", "RNsm", "Nkd", "Nsm",
                "Wo", "Pm", "Ppm", "Po", "Cps", "AmA", "AmC", "AmE", "AmT", "AmK", "S", "Gz", "Kzw"}
# Kody sądów administracyjnych sprzed 2004 r. bez ośrodka („IV SA 4046/03”).
KODY_ADM_STARE = {"SA", "SAB"}
KODY_ZNANE = (tz.KODY_SN | tz.KODY_NSA | tz.KODY_SA | tz.KODY_SO | tz.KODY_SR | KODY_WSPOLNE
              | KODY_ADM_STARE | {"KIO", "KIO/UZP", "UZP/KIO", "SK", "Kp", "Ts", "Tw", "Kpt", "Pp", "Tp"})
KODY_TK = {"K", "P", "SK", "U", "Kp", "Ts", "Tw", "Kpt", "Pp", "Tp", "W"}

NAZWA_INSTANCJI = {
    "sady-rejonowe": "Sąd Rejonowy", "sady-okregowe": "Sąd Okręgowy",
    "sady-apelacyjne": "Sąd Apelacyjny", "sad-najwyzszy": "Sąd Najwyższy",
    "naczelny-sad-administracyjny": "Naczelny Sąd Administracyjny",
    "wojewodzkie-sady-administracyjne": "Wojewódzki Sąd Administracyjny",
    "trybunal-konstytucyjny": "Trybunał Konstytucyjny",
    "krajowa-izba-odwolawcza": "Krajowa Izba Odwoławcza",
}
DUZA = r"[A-ZĄĆĘŁŃÓŚŹŻ][\w\-]*"
W_SAD = re.compile(
    rf"(Sąd (?:Rejonowy|Okręgowy|Apelacyjny)(?: (?:dla )?{DUZA}(?:[ \-–]+{DUZA})*)? (?:w|we) {DUZA}(?: (?![IVXL]+\b|Wydzia){DUZA})?"
    rf"|Wojewódzki Sąd Administracyjny (?:w|we) {DUZA}|Naczelny Sąd Administracyjny|Sąd Najwyższy"
    rf"|Trybunał Konstytucyjny|Krajowa Izba Odwoławcza)")
# Sentencja: nagłówek rodzaju orzeczenia wersalikami, po nim (w 400 znakach) sąd, który orzekał.
W_SENTENCJA = re.compile(r"\b(?:W\s*Y\s*R\s*O\s*K|POSTANOWIENIE|NAKAZ ZAPŁATY|ZARZĄDZENIE|UCHWAŁA"
                         r"|W IMIENIU RZECZYPOSPOLITEJ)\b")

SYG = (r"(?:(?P<rz>[IVXLl]{1,6})\s+)?(?P<kod>KIO(?:/UZP)?|UZP/KIO|[A-Z][A-Za-z]{0,6}(?:/[A-Za-z]{1,4})?)"
       r"\.?\s*(?P<nr>\d{1,5})\s*/\s*(?P<rok>\d{2,4})")
W_TOKEN = re.compile(rf"(?<![\w/]){SYG}(?![\w/])")
W_KOTWICA = re.compile(rf"(?:Sygn|SYGN)(?:atura|\.)?\s*(?:[Aa]kt(?:u|\.)?|AKT)?\s*[:.]?\s*{SYG}(?![\w/])")
W_PRZED_KOTWICA = re.compile(r"^[\s|,\-]*(?:Sentencja(?:[\s|,\-]*(?:Wyciąg z protokołu rozprawy|-?wypis z protokołu-?))?"
                             r"[\s|,\-]*)?$")
W_ETYKIETA = re.compile(r"^(?:Wyrok|Postanowienie|Uzasadnienie|Zarządzenie|Uchwała|Nakaz|Sentencja|Wyciąg)"
                        r"(?:\s*\+\s*\w+)*\s*$", re.IGNORECASE)
W_SAMA = re.compile(rf"^\s*{SYG}\s*[.,;]?\s*$")
# Druga sygnatura tuż za pierwszą: „I C 12/14, I C 13/14”, „… i I C 13/14”, „… oraz …”.
W_DRUGA = re.compile(rf"^\s*(?:[,;]|\bi\b|\boraz\b|\n)?\s*(?:\(?\s*)?{SYG}")
W_NAZWA_SKLADNIK = re.compile(r"(?:(?P<rz>[IVXL]{1,6})_)?(?P<kod>[A-Za-z]+(?:_[A-Za-z]+)?)_(?P<nr>\d{1,5})_(?P<rok>\d{2,4})")
W_RZYM = re.compile(r"^(?=[IVXL])(?:L?X{0,3})(?:IX|IV|V?I{0,3})$")
W_ROK_DZIEN = re.compile(r"\b(?:[Dd]nia|z dnia)\s+(\d{1,2})[\s.]+([a-ząćęłńóśźż]+|\d{1,2})[\s.]+(\d{4})")


def an(s: str) -> str:
    return re.sub(r"[^0-9a-z]", "", s.lower())


def rok2(r: str) -> str:
    return r[-2:] if len(r) == 4 else r.zfill(2)[-2:]


def klucz(rz: str | None, kod: str, nr: str, rok: str) -> tuple[str, str, str, str]:
    return ((rz or "").upper(), an(kod), nr.lstrip("0") or "0", rok2(rok))


def z_dopasowania(m: re.Match) -> tuple[str, str, str, str]:
    return klucz(m.group("rz"), m.group("kod"), m.group("nr"), m.group("rok"))


def tekst_sygnatury(m: re.Match) -> str:
    rz = m.group("rz")
    return (f"{rz} " if rz else "") + f"{m.group('kod')} {m.group('nr')}/{m.group('rok')}"


def lev(a: str, b: str) -> int:
    """Odległość Damerau-Levenshteina (z przestawieniem sąsiednich znaków)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def instancja_sadu(nazwa: str | None) -> str | None:
    if not nazwa:
        return None
    for kat, n in NAZWA_INSTANCJI.items():
        if nazwa.startswith(n):
            return kat
    return None


def sad_z_sentencji(tresc: str) -> str | None:
    """Sąd wymieniony w sentencji (po WYROK/POSTANOWIENIE …, w 400 znakach), w pierwszych 900 znakach."""
    glowa = tresc[:900]
    m = W_SENTENCJA.search(glowa)
    if not m:
        return None
    s = W_SAD.search(glowa, m.end(), m.end() + 400)
    return s.group(1) if s else None


def naglowek(okno: str) -> tuple[re.Match | None, str]:
    """Sygnatura z nagłówka: (dopasowanie, rodzaj) albo (None, powód braku)."""
    cytat = False
    for m in W_KOTWICA.finditer(okno):
        przed = okno[:m.start()].rsplit("\n", 1)[-1]
        if W_PRZED_KOTWICA.match(przed):
            return m, "kotwica"
        cytat = True
    wiersze = [w for w in okno.split("\n") if w.strip()]
    if wiersze and W_ETYKIETA.match(wiersze[0].strip()):
        wiersze = wiersze[1:]
    if wiersze:
        m = W_SAMA.match(wiersze[0])
        if m:
            # przesunięcie do pozycji w oknie, żeby dało się sprawdzić, co stoi dalej
            poz = okno.find(wiersze[0])
            m2 = W_TOKEN.search(okno, poz)
            if m2:
                return m2, "pierwszy-wiersz"
    return None, ("sygn-tylko-w-zdaniu" if cytat else "")


def skladniki_nazwy(sygn_nazwy: str) -> list[tuple[str, str, str, str]] | None:
    """Sygnatury zapisane w nazwie pliku; None, gdy nazwy nie da się rozłożyć na składniki."""
    wynik, poz = [], 0
    for m in W_NAZWA_SKLADNIK.finditer(sygn_nazwy):
        if sygn_nazwy[poz:m.start()].strip("_"):
            return None
        wynik.append(klucz(m.group("rz"), m.group("kod").replace("_", "/"), m.group("nr"), m.group("rok")))
        poz = m.end()
    if sygn_nazwy[poz:].strip("_") or not wynik:
        return None
    return wynik


def rok_pelny(rok: str, data_rok: int) -> int:
    if len(rok) == 4:
        return int(rok)
    r = int(rok2(rok))
    stulecie = (data_rok // 100) * 100
    pelny = stulecie + r
    return pelny - 100 if pelny > data_rok + 1 else pelny


def poziom(kod: str, z_wydzialem: bool) -> str:
    """Szczebel, który kod repertorium oznacza — do porównania sygnatury z nazwy i z nagłówka."""
    if kod.startswith(("KIO", "UZP")):
        return "kio"
    if not z_wydzialem and kod in KODY_TK:
        return "tk"
    if kod.startswith(("SA/", "SAB/")) or kod in KODY_ADM_STARE:
        return "wsa"
    if kod in tz.KODY_NSA:
        return "nsa"
    if kod in tz.KODY_SN:
        return "sn"
    if kod in tz.KODY_SA:
        return "apelacja"
    if kod in tz.KODY_SO or kod in {"Gz", "Kzw"}:
        return "odwolanie-so"
    if kod == "S":
        return "przewleklosc"
    if kod in KODY_WSPOLNE or kod in tz.KODY_SR:
        return "pierwsza-instancja"
    return "nieznany:" + kod


def poziom_nazwy(kod: str, z_wydzialem: bool) -> str:
    """Jak poziom(), ale kod z nazwy bywa sklejony z wydziałem („IC”, „VIIIK”) albo w innej wielkości liter."""
    p = poziom(kod, z_wydzialem)
    if not p.startswith("nieznany"):
        return p
    kod2 = re.sub(r"^[IVXL]+(?=[A-Z])", "", kod)
    p = poziom(kod2, True)
    if not p.startswith("nieznany"):
        return p
    znane = {k.lower(): k for k in KODY_ZNANE if k not in tz.KODY_SN or k.lower() not in {x.lower() for x in tz.KODY_SO}}
    if kod2.lower() in znane:
        return poziom(znane[kod2.lower()], True)
    return p


W_PO_NAGLOWKU = re.compile(r"\s*(?:UZASADNIENIE|Uzasadnienie|WYROK|POSTANOWIENIE|ZARZĄDZENIE)\b")
# „Sygn. akt” wielką literą tuż przed sygnaturą to nagłówek także w środku wiersza (tekst ze
# spłaszczonego PDF-u); w zdaniu stoi „sygn. akt” małą literą.
W_SYGN_PRZED = re.compile(r"(?:Sygn|SYGN)(?:atura|\.)?\s*(?:[Aa]kt(?:u|\.)?|AKT)?\s*[:.]?\s*$")
W_POPRZEDNIA = re.compile(r"poprzedn", re.IGNORECASE)
W_PRZED_NAGLOWKIEM = re.compile(r"^[\s|]*(?:(?:Sygn|SYGN)(?:atura|\.)?\s*(?:[Aa]kt(?:u|\.)?|AKT)?\s*[:.]?\s*)?$")


def sygnatury_w_tresci(tresc: str, od: int) -> tuple[list[tuple], list[tuple]]:
    """Sygnatury w treści za nagłówkiem: (w pozycji nagłówka, w zdaniu).

    Nagłówek: stoi na początku wiersza (sama albo po „Sygn. akt”) albo tuż przed UZASADNIENIE/WYROK.
    """
    naglowkowe, cytowane = [], []
    for t in W_TOKEN.finditer(tresc, od):
        przed = tresc[max(0, t.start() - 200):t.start()].rsplit("\n", 1)[-1]
        if (W_PRZED_NAGLOWKIEM.match(przed) or W_SYGN_PRZED.search(przed)
                or W_PO_NAGLOWKU.match(tresc, t.end())):
            naglowkowe.append(z_dopasowania(t))
        else:
            cytowane.append(z_dopasowania(t))
    return naglowkowe, cytowane


def zgodna(a: tuple, b: tuple) -> bool:
    """Ta sama sygnatura; brak wydziału po jednej stronie nie przeczy zgodności."""
    return a[1:] == b[1:] and (a[0] == b[0] or not a[0] or not b[0])


def rozloz(tekst: str) -> tuple[str, str] | None:
    p = tekst.find(ZNACZNIK)
    if p < 0:
        return None
    k = p + len(ZNACZNIK)
    return tekst[:k], tekst[k:]


def podmien_pole(glowa: str, klucz_pola: str, wartosc: str) -> tuple[str, bool]:
    w = re.compile(rf"^{re.escape(klucz_pola)}:[ \t]?.*$", re.MULTILINE)
    if w.search(glowa):
        return w.sub(lambda _: f"{klucz_pola}: {wartosc}", glowa, count=1), True
    return glowa, False


def odcisk_tresci(tresc: str) -> str:
    b = tresc.encode("utf-8", "surrogateescape").translate(None, b" \t\r\n\x0b\x0c")
    h = hashlib.blake2b(b, digest_size=4).hexdigest()
    return "odc-" + h if h.isdigit() else h


def bez_bialych(tresc: str) -> str:
    return "".join(tresc.split())


def zbadaj(rel: str, teraz: float) -> dict | None:
    """Plan dla jednego pliku. None — plik nie jest przypadkiem tej wady."""
    sc = BIBL / rel
    try:
        st = sc.stat()
        with open(sc, "rb") as fh:
            tekst = fh.read().decode("utf-8", "surrogateescape")
    except OSError as e:
        return {"rel": rel, "pomin": f"nieczytelny-{type(e).__name__}"}
    r = rozloz(tekst)
    if r is None:
        return {"rel": rel, "licz": "bez-znacznika-tresci"}
    glowa, tresc = r
    tresc_l = tresc.lstrip()
    if tresc_l.startswith(BRAK):
        return None
    okno = tresc_l[:OKNO]
    czesci = Path(rel).parts
    kat, rok_kat, nazwa = czesci[1], czesci[-2], czesci[-1]
    mn = tz.W_NAZWA_SYGN.match(nazwa[:-4])
    if not mn or mn.group(1) == "bez-sygnatury":
        return None
    sygn_nazwy, data, przyrostek = mn.group(1), mn.group(2), mn.group(3)
    m, rodzaj = naglowek(okno)
    if m is None:
        return None
    X = tekst_sygnatury(m)
    kx = z_dopasowania(m)
    skl = skladniki_nazwy(sygn_nazwy)
    # (c) sygnatura z nazwy stoi w nagłówku — plik jest tym, czym się nazywa
    w_oknie = {z_dopasowania(t) for t in W_TOKEN.finditer(okno)}
    if an(sygn_nazwy) in an(okno) or (skl and any(s in w_oknie for s in skl)):
        return None
    # nagłówek bez numeru wydziału („Sygn. akt ACa 422/14”) przy tej samej sprawie — to nie rozbieżność
    if skl and not m.group("rz") and any(s[1:] == kx[1:] for s in skl):
        return None
    wynik = {"rel": rel, "N": sygn_nazwy.replace("_", " "), "X": X, "rodzaj": rodzaj, "okno": okno,
             "mtime": st.st_mtime}
    if teraz - st.st_mtime < SWIEZOSC:
        wynik["pomin"] = "plik-zmieniony-w-ostatnich-10-minutach"
        return wynik
    if skl is None:
        wynik["pomin"] = "nazwa-nie-do-rozlozenia-na-sygnature"
        return wynik
    if len(skl) > 1:
        wynik["pomin"] = "nazwa-niesie-sprawy-polaczone"
        return wynik
    # dwie sygnatury w nagłówku: tuż za X albo druga kotwica „Sygn.” z inną sygnaturą
    if W_DRUGA.match(okno, m.end()):
        wynik["pomin"] = "naglowek-dwie-sygnatury"
        return wynik
    for k2 in W_KOTWICA.finditer(okno):
        if z_dopasowania(k2) != kx:
            wynik["pomin"] = "naglowek-dwie-sygnatury"
            return wynik
    rz, kod = m.group("rz"), m.group("kod")
    if rz and not W_RZYM.match(rz):
        wynik["pomin"] = "wydzial-w-naglowku-nie-jest-liczba-rzymska"
        return wynik
    if kod not in KODY_ZNANE and not re.match(r"^SAB?/[A-Z][a-z]{1,3}$", kod):
        wynik["pomin"] = "kod-repertorium-z-naglowka-nieznany"
        return wynik
    bez_rzymskiej = kod.startswith(("KIO", "UZP")) or kod in KODY_TK or kod.startswith(("SA/", "SAB/"))
    if not rz and not bez_rzymskiej:
        wynik["pomin"] = "sygnatura-z-naglowka-bez-wydzialu"
        return wynik
    n0 = skl[0]
    if (kx[2], kx[3]) == (n0[2], n0[3]):
        wynik["pomin"] = "ten-sam-numer-i-rok-inny-wydzial-albo-kod"
        return wynik
    if lev(an(wynik["N"]), an(X)) <= 2:
        wynik["pomin"] = "literowka-roznica-do-2-znakow"
        return wynik
    if data != "bez-daty":
        drok = int(data[:4])
        if rok_pelny(m.group("rok"), drok) > drok:
            wynik["pomin"] = "rok-sygnatury-z-naglowka-po-dacie-orzeczenia"
            return wynik
    # Ten sam szczebel (np. dwa kody pierwszej instancji): nagłówek bywa błędny tak samo jak nazwa,
    # więc potrzebny drugi świadek — sygnatura z nazwy cytowana w zdaniu treści jako inna sprawa
    # („nakaz zapłaty w sprawie o sygn. akt I Nc 106/16”).
    # Dalej w treści (np. nad uzasadnieniem) stoi jako nagłówek sygnatura z nazwy albo trzecia:
    # dokument sam niesie dwie sygnatury — nie wiadomo, która jest jego.
    naglowkowe, cytowane = sygnatury_w_tresci(tresc_l, m.end())
    if any(zgodna(k, n0) for k in naglowkowe):
        wynik["pomin"] = "sygnatura-z-nazwy-jako-naglowek-dalej-w-tresci"
        return wynik
    if any(not zgodna(k, kx) and lev("".join(k), "".join(kx)) > 2 for k in naglowkowe):
        wynik["pomin"] = "inna-sygnatura-naglowkowa-dalej-w-tresci"
        return wynik
    # sprawa przesygnowana („poprzednia sygn. akt …”, „poprzednio …”): obie sygnatury są tej sprawy
    for t in W_TOKEN.finditer(tresc_l):
        if z_dopasowania(t) in (n0, kx) and W_POPRZEDNIA.search(tresc_l, max(0, t.start() - 80), t.end() + 80):
            wynik["pomin"] = "sprawa-przesygnowana-poprzednia-sygnatura"
            return wynik
    kod_n = W_NAZWA_SKLADNIK.fullmatch(sygn_nazwy).group("kod").replace("_", "/")
    pn, px = poziom_nazwy(kod_n, bool(n0[0])), poziom(kod, bool(rz))
    wynik["szczebel"] = f"{pn}->{px}"
    if pn.startswith("nieznany") and px in ("sn", "nsa", "apelacja", "kio", "tk") and not re.match(r"^A[A-Z]", kod_n):
        pn = "inny-niz-" + px
    if pn == px or pn.startswith("nieznany"):
        cytowana = any(zgodna(k, n0) for k in cytowane)
        if cytowana:
            wynik["dowod"] = "sygnatura-z-nazwy-cytowana-w-tresci"
        else:
            wynik["pomin"] = "ten-sam-szczebel-bez-drugiego-dowodu"
            return wynik
    else:
        wynik["dowod"] = "inny-szczebel"
    # (b) instancja
    sad_sent = sad_z_sentencji(tresc_l)
    inst_sent = instancja_sadu(sad_sent)
    try:
        inst_x = tz.instancja_z_sygnatury(X, data if data != "bez-daty" else "")
    except Exception:
        inst_x = None
    if data == "bez-daty" and kod.startswith(("SA/", "SAB/")):
        inst_x = None
    if inst_x is not None:
        cel = inst_x
        # Sąd w sentencji to sąd, który orzekał — musi być tej instancji, którą wskazuje kod
        # (sąd okręgowy pisze „X CZ 269/13” wersalikami, a „CZ” to kod Sądu Najwyższego).
        if inst_sent and inst_sent != inst_x:
            wynik["pomin"] = "sad-w-sentencji-innej-instancji-niz-kod"
            return wynik
    else:
        wspolny = kod in KODY_WSPOLNE or kod in KODY_TK
        adm_stary = kod in KODY_ADM_STARE
        if adm_stary and kat in ("wojewodzkie-sady-administracyjne", "naczelny-sad-administracyjny"):
            cel = kat
        elif wspolny and inst_sent in ("sady-rejonowe", "sady-okregowe"):
            cel = inst_sent
        elif wspolny and kat in {"sady-rejonowe", "sady-okregowe"} | NIEUSTALONE and inst_sent is None:
            cel = kat
        elif wspolny and inst_sent is not None:
            wynik["pomin"] = "sad-w-sentencji-niezgodny-z-kodem"
            return wynik
        else:
            wynik["pomin"] = "kod-niewlasciwy-dla-katalogu-instancja-nieustalona"
            return wynik
    if cel not in ZAKRES:
        wynik["pomin"] = f"instancja-poza-zakresem:{cel}"
        return wynik
    nowa_nazwa = re.sub(r"[\s/]+", "_", X) + nazwa[len(sygn_nazwy):]
    if not umowa.W_NAZWA_SYGNATURY.match(nowa_nazwa):
        wynik["pomin"] = "nowa-nazwa-poza-wzorem"
        return wynik
    nowa_glowa, jest = podmien_pole(glowa, "Sygnatura", X)
    if not jest:
        wynik["pomin"] = "metryczka-bez-pola-sygnatura"
        return wynik
    if cel != kat:
        nowy_sad = sad_sent if inst_sent == cel else NAZWA_INSTANCJI.get(cel)
        if nowy_sad:
            nowa_glowa, _ = podmien_pole(nowa_glowa, "Sąd", nowy_sad)
    dm = W_ROK_DZIEN.search(tresc_l[:600])
    wynik.update(
        nowy_rel=str(Path(czesci[0], cel, rok_kat, nowa_nazwa)),
        akcja="przeniesienie" if cel != kat else "przemianowanie",
        nowy_tekst=nowa_glowa + tresc,
        przyrostek=przyrostek,
        data_w_naglowku="jest" if dm else "brak",
        sad_sentencji=sad_sent or "",
        powod=f"sygnatura-z-naglowka: {wynik['N']} -> {X}; {wynik['dowod']}" + (f"; instancja {kat} -> {cel}" if cel != kat else ""),
    )
    return wynik


def praca(zadanie: tuple[str, float]) -> list[dict]:
    katalog, teraz = zadanie
    out = []
    for e in os.scandir(katalog):
        if not e.name.endswith(".txt") or not e.is_file(follow_symlinks=False):
            continue
        w = zbadaj(os.path.relpath(e.path, BIBL), teraz)
        if w is not None:
            out.append(w)
    return out


def katalogi() -> list[str]:
    wynik = []
    for inst in ZAKRES:
        for korzen, _, pliki in os.walk(ORZ / inst):
            if pliki:
                wynik.append(korzen)
    return wynik


def wzor_uprawnien(katalog: Path, zapas: Path) -> os.stat_result:
    try:
        with os.scandir(katalog) as it:
            for e in it:
                if e.name.endswith(".txt") and e.is_file(follow_symlinks=False):
                    return e.stat()
    except FileNotFoundError:
        pass
    return zapas.stat()


def zapisz_tmp(tekst: str, wzor: os.stat_result, nr: int) -> Path:
    tmp = TMP / f"{nr}-{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
        fh.write(tekst)
    os.chmod(tmp, wzor.st_mode & 0o7777)
    try:
        os.chown(tmp, -1, wzor.st_gid)
    except PermissionError:
        pass
    return tmp


def czytaj(p: Path) -> str:
    with open(p, "rb") as fh:
        return fh.read().decode("utf-8", "surrogateescape")


def dopisz_teze(ocalaly: Path, kopia_tekst: str, nr: int, man: list[str], powod: str) -> str:
    """Przenosi Tezę/Autotezę z kopii do pliku, który zostaje, gdy ich tam nie ma. Zwraca stan."""
    dod = n141.sekcje(kopia_tekst)
    if not dod:
        return "kopia-bez-tezy"
    tekst = czytaj(ocalaly)
    brak = n141.brakujace(n141.sekcje(tekst), dod, {})
    if not brak:
        return "teza-juz-jest"
    nowy = n141.dopisz(tekst, brak)
    rel = str(ocalaly.relative_to(BIBL))
    zd = ZDJETE / rel
    if zd.exists():
        zd = ZDJETE / "przed-dopisaniem-tezy" / rel
    if zd.exists():
        return "teza-niedopisana-kopia-zapasowa-juz-jest"
    zd.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ocalaly, zd)
    tmp = zapisz_tmp(nowy, ocalaly.stat(), nr)
    os.replace(tmp, ocalaly)
    man.append("\t".join(("zmiana", rel, str(zd), rel, powod)))
    return "teza-dopisana"


def blizniak(cel: Path, tresc: str) -> Path | None:
    """Plik w katalogu docelowym o tej samej sygnaturze i dacie (dowolny przyrostek) i tej samej treści."""
    m = tz.W_NAZWA_SYGN.match(cel.name[:-4])
    if not m or not cel.parent.is_dir():
        return None
    wzor = bez_bialych(tresc)
    for kand in sorted(cel.parent.glob(f"{glob_escape(m.group(1))}_{m.group(2)}*.txt")):
        mk = tz.W_NAZWA_SYGN.match(kand.name[:-4])
        if not mk or mk.group(1) != m.group(1) or mk.group(2) != m.group(2):
            continue
        r = rozloz(czytaj(kand))
        if r and bez_bialych(r[1]) == wzor:
            return kand
    return None


def glob_escape(s: str) -> str:
    return re.sub(r"([*?\[\]])", r"[\1]", s)


def wykonaj(w: dict, nr: int, man: list[str], teraz_fn=time.time) -> str:
    rel = w["rel"]
    sc = BIBL / rel
    zd = ZDJETE / rel
    try:
        st = sc.stat()
    except FileNotFoundError:
        return "zrodlo-zniknelo"
    if teraz_fn() - st.st_mtime < SWIEZOSC or st.st_mtime != w["mtime"]:
        return "plik-zmieniony-od-planu"
    if zd.exists():
        return "zdjety-juz-jest"
    cel = BIBL / w["nowy_rel"]
    rodzaj = w["akcja"]
    powod = w["powod"]
    tekst_nowy = w["nowy_tekst"]
    bl = blizniak(cel, rozloz(tekst_nowy)[1])
    if bl is not None and bl != cel:
        zd.parent.mkdir(parents=True, exist_ok=True)
        stan = dopisz_teze(bl, czytaj(sc), nr, man, f"teza-przeniesiona-z-kopii: {rel}")
        os.rename(sc, zd)
        man.append("\t".join(("zdjecie-kopii", rel, str(zd), str(bl.relative_to(BIBL)),
                              f"{powod}; ta sama treść stoi już pod sygnaturą z nagłówka; {stan}")))
        return "zdjecie-kopii"
    if cel.exists():
        inna = czytaj(cel)
        ri = rozloz(inna)
        moja = rozloz(tekst_nowy)[1]
        if ri and bez_bialych(ri[1]) == bez_bialych(moja):
            zd.parent.mkdir(parents=True, exist_ok=True)
            stan = dopisz_teze(cel, czytaj(sc), nr, man, f"teza-przeniesiona-z-kopii: {rel}")
            os.rename(sc, zd)
            man.append("\t".join(("zdjecie-kopii", rel, str(zd), w["nowy_rel"], f"{powod}; kopia pliku pod nazwą z nagłówka; {stan}")))
            return "zdjecie-kopii"
        if w["przyrostek"]:
            return "zbieg-nazw-inna-tresc-nazwa-ma-przyrostek"
        stem = cel.name[:-4]
        cel = cel.with_name(f"{stem}_{odcisk_tresci(moja)}.txt")
        if not umowa.W_NAZWA_SYGNATURY.match(cel.name):
            return "nazwa-z-odciskiem-poza-wzorem"
        if cel.exists():
            inna = czytaj(cel)
            ri = rozloz(inna)
            if ri and bez_bialych(ri[1]) == bez_bialych(moja):
                zd.parent.mkdir(parents=True, exist_ok=True)
                stan = dopisz_teze(cel, czytaj(sc), nr, man, f"teza-przeniesiona-z-kopii: {rel}")
                os.rename(sc, zd)
                man.append("\t".join(("zdjecie-kopii", rel, str(zd), str(cel.relative_to(BIBL)),
                                      f"{powod}; kopia pliku z odciskiem; {stan}")))
                return "zdjecie-kopii"
            return "zbieg-nazw-z-odciskiem-inna-tresc"
        rodzaj += "-z-odciskiem"
        powod += "; zbieg nazw z inną treścią — odcisk treści w nazwie"
    cel.parent.mkdir(parents=True, exist_ok=True)
    zd.parent.mkdir(parents=True, exist_ok=True)
    tmp = zapisz_tmp(tekst_nowy, wzor_uprawnien(cel.parent, sc), nr)
    os.rename(sc, zd)
    try:
        os.link(tmp, cel)
    except FileExistsError:
        os.rename(zd, sc)
        tmp.unlink()
        return "zbieg-nazw-w-biegu"
    tmp.unlink()
    man.append("\t".join((rodzaj, rel, str(zd), str(cel.relative_to(BIBL)), powod)))
    return rodzaj


def main() -> int:
    na_serio = "--wykonaj" in sys.argv
    teraz = time.time()
    ZDJETE.mkdir(parents=True, exist_ok=True)
    lista = katalogi()
    plany: list[dict] = []
    licz = Counter()
    with Pool(PROCESY) as pula:
        for wyn in pula.imap_unordered(praca, [(k, teraz) for k in lista], chunksize=8):
            for w in wyn:
                if "licz" in w:
                    licz[w["licz"]] += 1
                    continue
                plany.append(w)
    plany.sort(key=lambda w: w["rel"])
    do_zmiany = [w for w in plany if not w.get("pomin")]
    pominiete = [w for w in plany if w.get("pomin")]
    # dwa pliki na tę samą nową ścieżkę — rozstrzyga wykonanie (drugi zobaczy zbieg nazw)
    cele = Counter(w["nowy_rel"] for w in do_zmiany)
    print(("WYKONANIE" if na_serio else "PRÓBA NA SUCHO"), f"— katalogów {len(lista)}")
    print(f"sygnatura z nagłówka różna od nazwy (a)+(c): {len(plany)}")
    print(f"  spełnia (a)-(c) i reguły ostrożności: {len(do_zmiany)}")
    tab = Counter((w["rel"].split("/")[1], w["akcja"]) for w in do_zmiany)
    for (inst, akcja), v in sorted(tab.items()):
        print(f"    {inst}\t{akcja}\t{v}")
    print(f"  wspólna nowa ścieżka dla kilku plików: {sum(v for v in cele.values() if v > 1)}")
    print(f"  nowa ścieżka już zajęta przed biegiem: {sum(1 for w in do_zmiany if (BIBL / w['nowy_rel']).exists())}")
    bliz = [w for w in do_zmiany if blizniak(BIBL / w["nowy_rel"], rozloz(w["nowy_tekst"])[1])]
    print(f"  ta sama treść już stoi pod sygnaturą z nagłówka (zdjęcie kopii): {len(bliz)}")
    for w in bliz[:10]:
        print(f"    {w['rel']} ~ {blizniak(BIBL / w['nowy_rel'], rozloz(w['nowy_tekst'])[1]).relative_to(BIBL)}")
    print("  data w nagłówku:", dict(Counter(w["data_w_naglowku"] for w in do_zmiany)))
    print("  dowód:", dict(Counter(w["dowod"] for w in do_zmiany)))
    print("  szczeble (nazwa->nagłówek):", dict(Counter(w["szczebel"] for w in do_zmiany).most_common()))
    print(f"  pominięte: {len(pominiete)}")
    for k, v in Counter(w["pomin"] for w in pominiete).most_common():
        print(f"    {k}\t{v}")
    for k, v in licz.items():
        print(f"  {k}: {v}")
    with open(ZDJETE / ("PLAN.tsv" if not na_serio else "PLAN-wykonany.tsv"), "w", encoding="utf-8") as fh:
        for w in do_zmiany:
            fh.write("\t".join((w["rel"], w["nowy_rel"], w["akcja"], w["powod"], w["sad_sentencji"])) + "\n")
    with open(ZDJETE / "POMINIETE.tsv", "w", encoding="utf-8") as fh:
        for w in pominiete:
            fh.write("\t".join((w["rel"], w["pomin"], w.get("N", ""), w.get("X", ""))) + "\n")
    if not na_serio:
        los = random.Random(153)
        for w in los.sample(do_zmiany, min(30, len(do_zmiany))):
            print("\n===", w["rel"], "\n ->", w["nowy_rel"], "|", w["powod"], "| sąd w sentencji:", w["sad_sentencji"])
            print("   ", " ".join(w["okno"].split())[:300])
        return 0
    TMP.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        MANIFEST.write_text("rodzaj\tścieżka\tścieżka_w_zdjętych\tnowa_ścieżka\tpowód\n", encoding="utf-8")
    wyniki = Counter()
    man: list[str] = []
    bledy: list[str] = []
    for i, w in enumerate(do_zmiany):
        st = wykonaj(w, i, man)
        wyniki[st] += 1
        if st not in ("przemianowanie", "przeniesienie", "zdjecie-kopii", "przemianowanie-z-odciskiem",
                      "przeniesienie-z-odciskiem"):
            bledy.append(f"{w['rel']}\t{st}")
        if len(man) >= 200:
            with open(MANIFEST, "a", encoding="utf-8") as fh:
                fh.write("\n".join(man) + "\n")
            man.clear()
    if man:
        with open(MANIFEST, "a", encoding="utf-8") as fh:
            fh.write("\n".join(man) + "\n")
    if bledy:
        with open(ZDJETE / "POMINIETE.tsv", "a", encoding="utf-8") as fh:
            fh.write("\n".join(bledy) + "\n")
    try:
        TMP.rmdir()
    except OSError:
        pass
    print("wykonane:", dict(wyniki))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
