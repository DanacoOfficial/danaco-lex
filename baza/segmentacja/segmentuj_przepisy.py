"""Segmentacja tekstu ogłoszonego (postać O) na jednostki redakcyjne: art./§/ust./pkt/lit./tiret.

Obsługuje indeksy górne zapisane znakami ⁰-⁹, znacznikami `^n`, `_n`, `[n]` oraz spłaszczone
w warstwie tekstowej PDF (`Art. 3989.` po `Art. 398⁸.`), rozstrzygane ciągłością numeracji.
Wejście: plik biblioteki (`zrodla_biblioteka/akty/<publikator>/<rok>/`). Wynik idzie na
wyjście standardowe albo do katalogu biegów (`baza/miejsca.py`) — nigdy do biblioteki.
"""
import argparse
import collections
import importlib.util
import json
import re
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)

# Tekst ogłoszony aktu bierze się z biblioteki: akty/dziennik-ustaw/<rok>/DzU_<rok>_<poz>.txt.
BIBLIOTEKA_AKTY = KORZEN / "zrodla_biblioteka" / "akty"
WYJSCIE = str(miejsca.roboczy("przepisy"))

GORNE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
ZN_GORNE = "⁰¹²³⁴⁵⁶⁷⁸⁹"

NAGLOWEK = re.compile(
    rf"^(?P<typ>Art\.|§)\s*(?P<num>\d+)(?P<lit>[a-z]{{0,8}})"
    rf"(?:(?P<gu>[{ZN_GORNE}]+)|\^(?P<gd>\d+)|_(?P<gp>\d+)|\[(?P<gn>\d+)\])?\s*\.\s*(?P<reszta>.*)$"
)
UST = re.compile(rf"^(\d+[a-z]{{0,4}}(?:[{ZN_GORNE}]+)?)\.\s+(\S.*)$")
PAR = re.compile(rf"^§\s*(\d+[a-z]{{0,4}}(?:[{ZN_GORNE}]+)?)\.\s*(.*)$")
PKT = re.compile(rf"^(\d+[a-z]{{0,4}}(?:[{ZN_GORNE}]+)?)\)\s*(.*)$")
LIT = re.compile(r"^([a-z]{1,3})\)\s*(.*)$")
NAGL_PRZYPIS = re.compile(r"^(Art\.|§)\s*(\d+?)([a-z]{0,8})(\d{1,3})\)\s*(.*)$")
TIRET = re.compile(r"^[–—-]\s+(\S.*)$")
SMIECI = [
    re.compile(r"^Dziennik Ustaw\s*[–-]\s*\d+\s*[–-]\s*Poz\.\s*\d+\s*$"),
    re.compile(r"^©\s*Kancelaria Sejmu.*$"),
    re.compile(r"^\d{4}-\d{2}-\d{2}\s*$"),
    re.compile(r"^Dokument\s*$|^podpisany przez\s*$|^Data: \d{4}\.\d{2}\.\d{2}\s*$"),
]


KATALOG_PUBLIKATORA = {"DU": ("dziennik-ustaw", "DzU"), "MP": ("monitor-polski", "MP")}


def plik_tekstu(eli):
    """Adres ELI (`DU/1964/93`) → plik biblioteki. Nazwa pliku bez zer wiodących."""
    pub, rok, poz = eli.split("/")
    if pub not in KATALOG_PUBLIKATORA:
        return None
    katalog, skrot = KATALOG_PUBLIKATORA[pub]
    sciezka = BIBLIOTEKA_AKTY / katalog / rok / f"{skrot}_{rok}_{int(poz)}.txt"
    if sciezka.exists() and sciezka.stat().st_size > 200:
        return str(sciezka)
    return None


def oczysc(tekst):
    wiersze = []
    for w in tekst.replace("\r", "").split("\n"):
        w = w.rstrip()
        if any(s.match(w.strip()) for s in SMIECI):
            continue
        wiersze.append(w)
    return wiersze


def kanon(num, lit, gorny):
    return f"{num}{lit}" + (f"_{gorny}" if gorny else "")


def klucz_numeru(numer):
    m = re.match(r"^(\d+)([a-z]*)(?:_(\d+))?$", numer)
    if not m:
        return None
    return int(m.group(1)), m.group(2), int(m.group(3) or 0)


def rozstrzygnij_splaszczenie(num, lit, poprzedni):
    """Zwraca (podstawa, górny, wada) dla numeru bez jawnego indeksu górnego."""
    if poprzedni is None:
        return num, None, None
    pb, pl, pg = poprzedni
    n = int(num)
    if pb < n <= pb + 25 or (n == pb and lit > pl and not pg):
        return num, None, None
    for k in range(len(num) - 1, 0, -1):
        baza, gorny = num[:k], num[k:]
        if gorny.startswith("0") or len(gorny) > 2:
            continue
        b, g = int(baza), int(gorny)
        if b == pb and 0 < g <= pg + 3 and g > pg:
            return baza, gorny, "indeks-gorny-splaszczony"
        if pb < b <= pb + 3 and g == 1 and len(num) > len(str(pb)):
            return baza, gorny, "indeks-gorny-splaszczony"
    return num, None, ("numeracja-nieciagla" if not (pb < n) else None)


def rozdziel_przypis(s, mp, poprzedni):
    """`Art. 1129)W brzmieniu...` = art. 11 z odnośnikiem 29; podział wg ciągłości numeracji."""
    cyfry = mp.group(2) + (mp.group(4) if not mp.group(3) else "")
    lit = mp.group(3)
    przypis = mp.group(4) if lit else None
    if lit:
        return f"{mp.group(1)} {mp.group(2)}{lit}. [przypis {przypis}] {mp.group(5)}"
    pb = poprzedni[0] if poprzedni else 0
    najlepszy = None
    for k in range(len(cyfry) - 1, 0, -1):
        baza = int(cyfry[:k])
        odl = baza - pb if baza >= pb else 10**6
        if najlepszy is None or odl < najlepszy[0]:
            najlepszy = (odl, cyfry[:k], cyfry[k:])
    return f"{mp.group(1)} {najlepszy[1]}. [przypis {najlepszy[2]}] {mp.group(5)}"


def w_cudzyslowie(bilans, wiersz):
    return bilans + wiersz.count("„") - wiersz.count("”")


def segmentuj(tekst):
    wiersze = oczysc(tekst)
    jednostki, biezaca, poprzedni, bilans = [], None, None, 0
    typ_glowny = None
    for w in wiersze:
        s = w.strip()
        m = NAGLOWEK.match(s) if bilans <= 0 else None
        if m is None and bilans <= 0 and (mp := NAGL_PRZYPIS.match(s)):
            s = rozdziel_przypis(s, mp, poprzedni)
            m = NAGLOWEK.match(s)
        if m and typ_glowny is None:
            typ_glowny = m.group("typ")
        if m and m.group("typ") == typ_glowny:
            gorny = m.group("gu") or m.group("gd") or m.group("gp") or m.group("gn")
            gorny = gorny.translate(GORNE) if gorny else None
            wady = []
            num, lit = m.group("num"), m.group("lit")
            if not gorny and not lit:
                num, gorny, wada = rozstrzygnij_splaszczenie(num, lit, poprzedni)
                if wada:
                    wady.append(wada)
            numer = kanon(num, lit, gorny)
            k = klucz_numeru(numer)
            if poprzedni and k and k <= poprzedni:
                wady.append("numeracja-nierosnaca")
            poprzedni = k or poprzedni
            biezaca = {"typ": "art" if typ_glowny == "Art." else "par", "numer": numer,
                       "wiersze": [m.group("reszta")], "wady": wady}
            jednostki.append(biezaca)
        elif biezaca is not None:
            biezaca["wiersze"].append(s)
        bilans = max(0, w_cudzyslowie(bilans, s)) if bilans > 0 or "„" in s else 0
    wynik = []
    for j in jednostki:
        tekst_j = sklej(j.pop("wiersze"))
        j["tekst"] = tekst_j
        j["podjednostki"] = podziel(tekst_j, j["typ"])
        if re.match(r"^\(?(uchylony|pominięty)\)?\.?$", tekst_j.strip(), re.IGNORECASE):
            j["uchylony"] = True
        wynik.append(j)
    return wynik


def sklej(wiersze):
    out = []
    for w in wiersze:
        if out and out[-1].endswith("-") and w[:1].islower():
            out[-1] = out[-1][:-1] + w
        else:
            out.append(w)
    return "\n".join(x for x in out if x != "")


def podziel(tekst, typ_glowny):
    """Hierarchia: [§ w art.] > ust. > pkt > lit. > tiret; zwraca płaską listę ścieżek."""
    wynik, sciezka = [], {}
    poziomy = ["par", "ust", "pkt", "lit", "tiret"]
    licznik_tiret = 0
    for w in tekst.split("\n"):
        dop = None
        if typ_glowny == "art" and (m := PAR.match(w)):
            dop = ("par", m.group(1).translate(GORNE))
        elif m := UST.match(w):
            dop = ("ust", m.group(1).translate(GORNE))
        elif m := PKT.match(w):
            dop = ("pkt", m.group(1).translate(GORNE))
        elif (m := LIT.match(w)) and "pkt" in sciezka:
            dop = ("lit", m.group(1))
        elif TIRET.match(w) and ("lit" in sciezka or "pkt" in sciezka):
            licznik_tiret = licznik_tiret + 1 if "tiret" in sciezka else 1
            dop = ("tiret", str(licznik_tiret))
        if not dop:
            continue
        poziom = poziomy.index(dop[0])
        for p in poziomy[poziom:]:
            sciezka.pop(p, None)
        sciezka[dop[0]] = dop[1]
        wynik.append(".".join(f"{p}_{sciezka[p]}" for p in poziomy if p in sciezka))
    return wynik


def normalizuj_stary(numer):
    n = (numer or "").strip()
    n = re.sub(r"\[(\d+)\]$", r"_\1", n)
    n = n.translate(GORNE) if not re.search(rf"[{ZN_GORNE}]", n) else re.sub(
        rf"([{ZN_GORNE}]+)$", lambda m: "_" + m.group(1).translate(GORNE), n)
    return n


def statystyka_o(jednostki):
    c = collections.Counter()
    c["jednostek"] = len(jednostki)
    c["podjednostek"] = sum(len(j["podjednostki"]) for j in jednostki)
    for j in jednostki:
        for w in j["wady"]:
            c["wada:" + w] += 1
    return c


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plik", help="segmentuj jeden plik biblioteki i wypisz jednostki")
    ap.add_argument("--eli", help="adres ELI aktu; plik znajdzie się w bibliotece")
    a = ap.parse_args()
    sciezka = a.plik or (plik_tekstu(a.eli) if a.eli else None)
    if not sciezka:
        ap.error("podaj --plik albo --eli aktu, który leży w bibliotece")
    with open(sciezka, encoding="utf-8") as plik:
        for j in segmentuj(plik.read()):
            print(json.dumps(j, ensure_ascii=False))

