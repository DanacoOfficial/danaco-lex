"""Parser przepisów zmieniających: nanosi nowelizacje na tekst bazowy aktu.

Rozpoznaje polecenia nowelizacyjne w akcie zmieniającym („otrzymuje brzmienie”, „dodaje się”,
„uchyla się”, „skreśla się”, „wyrazy … zastępuje się wyrazami …”), stosuje je chronologicznie
według dat wejścia w życie i składa tekst ujednolicony z historią brzmień. Polecenia
nierozpoznane trafiają do flag przeglądu — nic nie jest zgadywane. Zapis wyłącznie do
zrodla/wyciag/naprawa/akty-ujednolicone-v1/.
"""
import argparse
import collections
import html as modul_html
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segmentuj_przepisy as seg

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)

# Lista aktów do naniesienia zmian i wynik biegu leżą poza projektem (baza/miejsca.py).
LISTA = str(miejsca.roboczy("nowelizacje") / "lista-do-parsera.jsonl")
WYJSCIE = str(miejsca.roboczy("nowelizacje") / "akty-ujednolicone")

GORNE = seg.GORNE
CUDZ_OTW, CUDZ_ZAM = "„", "”"
NUMER = r"\d+[a-z]{0,4}(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?"
CEL = rf"(?:art\.|§)\s*{NUMER}"
PODCEL = r"(?:(?:§|ust\.|pkt|lit\.|tiret)\s*[\w⁰-⁹]+\s*)*"

R_ADRES = re.compile(r"(art\.|§|ust\.|pkt|lit\.)\s*(\d+[a-z]{0,4}|[a-z]{1,3})(?![\w.])", re.IGNORECASE)
POZIOMY = ["jedn", "ust", "pkt", "lit"]
RZECZOWNIK = r"(?:wyraz|wyrazy|wyrażenie|zwrot|liczbę|liczba|kwotę|kwota|oznaczenie|skrót|przecinek|" \
             r"wyrazami|wyrazem|wyrażeniem|zwrotem|liczbą|kwotą|oznaczeniem|wyrazie|wyrazach|"\
             r"liczbie|kwocie|oznaczeniu|zwrocie|wyrażeniu)"

R_OTRZYMUJE = re.compile(
    rf"(?:^|[;:,]\s*|\)\s*)(?:w\s+)?(?P<cel>{CEL})\s+(?P<pod>{PODCEL})otrzymuje\s+brzmienie", re.IGNORECASE)
R_DODAJE_PO = re.compile(
    rf"po\s+(?P<kotwica>{CEL})\s+dodaje\s+się\s+(?P<nowe>{CEL}(?:\s*[-–—]\s*{CEL})?)\s*"
    rf"(?:.{{0,40}}?)w\s+brzmieniu", re.IGNORECASE)
R_DODAJE_KONIEC = re.compile(
    rf"dodaje\s+się\s+(?P<nowe>{CEL})\s*(?:.{{0,40}}?)w\s+brzmieniu", re.IGNORECASE)
R_UCHYLA = re.compile(
    rf"(?:uchyla\s+się|skreśla\s+się)\s+(?P<cele>{CEL}(?:\s*(?:,|i|oraz|[-–—])\s*(?:{CEL}|{NUMER}))*)", re.IGNORECASE)
R_UCHYLA_POST = re.compile(
    rf"(?:^|[;:,]\s*|\)\s*)(?:w\s+)?(?P<cel>{CEL})\s+(?P<pod>{PODCEL})(?:uchyla|skreśla)\s+się", re.IGNORECASE)
R_WYRAZY = re.compile(
    rf"{RZECZOWNIK}\s+{CUDZ_OTW}(?P<stare>[^{CUDZ_ZAM}]{{1,400}}){CUDZ_ZAM}\s+"
    rf"zastępuje\s+się\s+{RZECZOWNIK}\s+{CUDZ_OTW}(?P<nowe>[^{CUDZ_ZAM}]{{0,400}}){CUDZ_ZAM}", re.IGNORECASE)
R_WYRAZY_SKRESL = re.compile(
    rf"(?:{RZECZOWNIK}\s+{CUDZ_OTW}(?P<stare1>[^{CUDZ_ZAM}]{{1,400}}){CUDZ_ZAM}\s+skreśla\s+się"
    rf"|skreśla\s+się\s+{RZECZOWNIK}\s+{CUDZ_OTW}(?P<stare2>[^{CUDZ_ZAM}]{{1,400}}){CUDZ_ZAM})", re.IGNORECASE)
R_PO_WYRAZACH = re.compile(
    rf"po\s+{RZECZOWNIK}\s+{CUDZ_OTW}(?P<kotwica>[^{CUDZ_ZAM}]{{1,400}}){CUDZ_ZAM}\s+dodaje\s+się\s+"
    rf"{RZECZOWNIK}\s+{CUDZ_OTW}(?P<dodane>[^{CUDZ_ZAM}]{{1,400}}){CUDZ_ZAM}", re.IGNORECASE)
R_DODAJE_POD = re.compile(
    r"(?:po\s+(?P<kotwica>(?:ust\.|pkt|lit\.|§)\s*[\w⁰-⁹]+)\s+)?dodaje\s+się\s+"
    r"(?P<nowe>(?:ust\.|pkt|lit\.|§)\s*[\w⁰-⁹]+)(?:\s*[-–—]\s*[\w⁰-⁹]+)?\s*(?:.{0,40}?)w\s+brzmieniu", re.IGNORECASE)
R_UCHYLA_POD = re.compile(
    r"(?:uchyla|skreśla)\s+się\s+(?P<cele>(?:ust\.|pkt|lit\.|§)\s*[\w⁰-⁹]+"
    r"(?:\s*(?:,|i|oraz)\s*[\w⁰-⁹]+)*)", re.IGNORECASE)
R_ZAKRES_W = re.compile(rf"^\s*w\s+(?P<cel>{CEL})\b", re.IGNORECASE)
R_POLECENIE = re.compile(
    r"otrzymuj\w+\s+brzmienie|dodaje\s+się|uchyla\s+się|skreśla\s+się|zastępuje\s+się|"
    r"nadaje\s+się\s+brzmienie|zmienia\s+się", re.IGNORECASE)
R_NAGL_ZMIENIAJACY = re.compile(
    r"^\s*(?:Art\.|§)\s*[\w⁰-⁹]+\s*\.?\s*(?:W|w)\s+(?:ustaw|rozporządzeni|dekreci|kodeksi)", re.IGNORECASE)


def normalizuj_cel(s):
    s = s.replace("\xa0", " ").translate(GORNE)
    m = re.match(r"\s*(art\.|§)\s*(\d+[a-z]{0,4})", s, re.IGNORECASE)
    if not m:
        return None
    typ = "art" if m.group(1).lower().startswith("art") else "par"
    return f"{typ}_{m.group(2).lower()}"


def czytaj_html(sciezka):
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        t = f.read()
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?i)</(p|div|h[1-6]|li|tr|section)>", "\n", t)
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    t = re.sub(r"(?i)<h3[^>]*>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = modul_html.unescape(t).replace("\xa0", " ")
    return "\n".join(re.sub(r"[ \t]+", " ", w).strip() for w in t.split("\n"))


def czytaj_md(sciezka):
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        t = f.read()
    t = re.sub(r"^---\n.*?\n---\n", "", t, flags=re.DOTALL)
    wiersze = []
    for w in t.split("\n"):
        w = re.sub(r"^\s*>\s?", "", w)
        w = re.sub(r"^\s*[-*]\s+(?=[\w§⁰-⁹])", "", w)
        if re.match(r"^\s*\|", w) or re.match(r"^\s*#", w):
            continue
        w = w.replace("**", "").replace("\xa0", " ").rstrip()
        wiersze.append(w[:-2].rstrip() if w.endswith("  ") else w)
    return "\n".join(wiersze)


def czytaj_jsonl_jednostki(sciezka):
    czesci = []
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        for l in f:
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get("tekst"):
                czesci.append(r["tekst"])
    return "\n".join(czesci)


def czytaj_przepisane(sciezka):
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        d = json.load(f)
    czesci = []
    for j in d.get("jednostki", []):
        czesci.append(f"{j.get('oznaczenie', '')}\n{j.get('tekst', '')}")
    return "\n".join(czesci)


def czytaj_txt(sciezka):
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        return f.read()


PIERWSZENSTWO = [".jsonl", ".json", ".md", ".html", ".txt"]


def wczytaj(sciezki):
    """Zwraca (tekst, użyta ścieżka). Kolejność: jednostki > przepisane > md > html > txt."""
    kandydaci = []
    for p in sciezki:
        r = os.path.splitext(p)[1].lower()
        if r in PIERWSZENSTWO and os.path.exists(p) and os.path.getsize(p) > 200:
            kandydaci.append((PIERWSZENSTWO.index(r), p))
    for _, p in sorted(kandydaci):
        r = os.path.splitext(p)[1].lower()
        try:
            t = {".jsonl": czytaj_jsonl_jednostki, ".json": czytaj_przepisane, ".md": czytaj_md,
                 ".html": czytaj_html, ".txt": czytaj_txt}[r](p)
        except Exception:
            continue
        if t and len(t.strip()) > 200:
            return t, p
    return None, None


def wytnij_cytat(tekst, od):
    """Zwraca treść pierwszego cudzysłowu od pozycji `od` z uwzględnieniem zagnieżdżeń."""
    i = tekst.find(CUDZ_OTW, od)
    if i < 0 or i - od > 200:
        return None, od
    glebokosc, j = 0, i
    while j < len(tekst):
        if tekst[j] == CUDZ_OTW:
            glebokosc += 1
        elif tekst[j] == CUDZ_ZAM:
            glebokosc -= 1
            if glebokosc == 0:
                return tekst[i + 1:j], j + 1
        j += 1
    return tekst[i + 1:], len(tekst)


R_NAGL_AKT = re.compile(
    r"W\s+(?:ustawie|rozporządzeniu|dekrecie|obwieszczeniu|uchwale|zarządzeniu)\b.{0,400}?"
    r"\(\s*Dz\.\s*U\.[^)]{0,400}\)",
    re.IGNORECASE | re.DOTALL)
R_ROK = re.compile(r"\b(1[89]\d\d|20\d\d)\b")
PROG_DUZEGO_TEKSTU = 15000


def adresat_pasuje(cytat, rok, poz):
    """Czy nagłówek „W ustawie … (Dz. U. …)” wskazuje pozycję `rok/poz`."""
    if not re.search(rf"poz\.\s*{poz}\b", cytat):
        return False
    lata = set(R_ROK.findall(cytat))
    return not lata or rok in lata


def sekcje_aktu(tekst, eli):
    """Zostawia fragmenty nowelizacji dotyczące aktu `eli`; nowelizacja bywa wieloaktowa.

    Zwraca (tekst albo None, rozstrzygnięcie). None znaczy: akt zmieniający ma wielu adresatów,
    a naszego wśród nich nie rozpoznano — wtedy nie wolno nanosić niczego. Wcześniej w takim
    razie brano całą treść, przez co polecenia kierowane do innych ustaw (a w aktach-omnibusach
    i w nowych ustawach cytujących nasz akt tylko w „z późn. zm.” są ich tysiące) trafiały do
    aktu bazowego i kończyły się flagą „brak-jednostki-docelowej”.
    """
    naglowki = list(R_NAGL_AKT.finditer(tekst))
    rok, poz = eli.split("/")[1], str(int(eli.split("/")[2]))
    if len(naglowki) < 2:
        # Obszerny tekst bez nagłówka wskazującego nasz akt to z reguły nowa ustawa, która
        # cytuje go tylko w łańcuchu „z późn. zm.” albo w przepisie uchylającym. Branie jej
        # w całości za nowelizację aktu bazowego daje tysiące poleceń bez celu.
        if len(tekst) > PROG_DUZEGO_TEKSTU \
                and not any(adresat_pasuje(m.group(0), rok, poz) for m in naglowki):
            return None, "adresat-niewskazany-w-duzym-tekscie"
        return tekst, "jeden-adresat"
    wybrane = []
    for k, m in enumerate(naglowki):
        koniec = naglowki[k + 1].start() if k + 1 < len(naglowki) else len(tekst)
        if adresat_pasuje(m.group(0), rok, poz):
            wybrane.append(tekst[m.start():koniec])
    if not wybrane:
        return None, "adresat-nierozpoznany"
    return "\n".join(wybrane), "adresat-dopasowany"


def bloki_polecen(tekst):
    """Dzieli tekst aktu zmieniającego na polecenia: fragmenty od jednego czasownika do następnego."""
    linie = [w for w in tekst.split("\n")]
    pelny = "\n".join(linie)
    spany = spany_cytatow(pelny)
    granice = [m.start() for m in R_POLECENIE.finditer(pelny) if not w_cytacie(spany, m.start())]
    bloki = []
    for k, g in enumerate(granice):
        poczatek = pelny.rfind("\n", 0, g)
        poczatek = 0 if poczatek < 0 else poczatek + 1
        if bloki and poczatek <= bloki[-1][0]:
            continue
        koniec = len(pelny)
        for g2 in granice[k + 1:]:
            p2 = pelny.rfind("\n", 0, g2)
            p2 = 0 if p2 < 0 else p2 + 1
            if p2 > poczatek:
                koniec = p2
                break
        bloki.append((poczatek, pelny[poczatek:koniec]))
    glowa = pelny[:bloki[0][0]] if bloki else pelny
    return glowa, [b for _, b in bloki]


def spany_cytatow(tekst):
    """Zakresy (początek, koniec) domkniętych cudzysłowów najwyższego poziomu.

    Nowe brzmienie jednostki bywa samo aktem zmieniającym i zawiera w cudzysłowie zwroty
    „dodaje się”, „otrzymuje brzmienie”. Bez tej maski parser bierze je za polecenia kierowane
    do aktu bazowego i produkuje operacje bez celu. Cudzysłów niedomknięty (typowe w OCR)
    jest pomijany — maskowanie ogona tekstu byłoby gorsze od nadmiaru poleceń.
    """
    spany, glebokosc, start = [], 0, None
    for i, z in enumerate(tekst):
        if z == CUDZ_OTW:
            if glebokosc == 0:
                start = i
            glebokosc += 1
        elif z == CUDZ_ZAM and glebokosc:
            glebokosc -= 1
            if glebokosc == 0:
                spany.append((start, i + 1))
    return spany


def w_cytacie(spany, poz):
    return any(a < poz < b for a, b in spany)


def bez_cytatow(s):
    return re.sub(rf"{CUDZ_OTW}[^{CUDZ_ZAM}]*{CUDZ_ZAM}?", " ", s)


def adres_tokeny(fragment):
    """Zamienia „w art. 5 w ust. 2 pkt 3” na [("jedn","art_5"),("ust","2"),("pkt","3")]."""
    tokeny = []
    for m in R_ADRES.finditer(bez_cytatow(fragment)):
        etykieta, numer = m.group(1).lower(), m.group(2).lower().translate(GORNE)
        if etykieta.startswith("art"):
            poziom, wartosc = "jedn", f"art_{numer}"
        elif etykieta == "§":
            poziom, wartosc = ("ust", numer) if any(t[0] == "jedn" for t in tokeny) \
                else ("jedn", f"par_{numer}")
        else:
            poziom = {"ust.": "ust", "pkt": "pkt", "lit.": "lit"}[etykieta]
            wartosc = numer
        tokeny.append((poziom, wartosc))
    return tokeny


def zloz_adres(zakres, tokeny):
    a = dict(zakres)
    for poziom, wartosc in tokeny:
        for gl in POZIOMY[POZIOMY.index(poziom):]:
            a.pop(gl, None)
        a[poziom] = wartosc
    return a


def podsciezka(adres):
    return [(p, adres[p]) for p in POZIOMY[1:] if p in adres]


L_PAR = re.compile(r"^\s*§\s*(\d{1,3}[a-z]{0,4}(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?)\.(?:\s|$)")
L_UST = re.compile(r"^\s*(\d{1,3}[a-z]{0,4}(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?)\.(?:\s|$)")
L_PKT = re.compile(r"^\s*(\d{1,3}[a-z]{0,4}(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?)\)(?:\s|$)")
L_LIT = re.compile(r"^\s*([a-z]{1,3})\)(?:\s|$)")

R_CZASOWNIK = re.compile(
    r"otrzymuj\w+\s+brzmienie|dodaje\s+się|uchyla\s+się|skreśla\s+się|zastępuje\s+się", re.IGNORECASE)


def rozpoznaj(blok, zakres):
    """Zwraca (operacje, zakres) — zakres to adres dziedziczony z poprzednich poleceń."""
    ops, kursor = [], 0
    spany = spany_cytatow(blok)
    for mv in R_CZASOWNIK.finditer(blok):
        if mv.start() < kursor or w_cytacie(spany, mv.start()):
            continue
        prefiks = blok[kursor:mv.start()]
        czasownik = mv.group(0).lower()
        okno = blok[mv.start():mv.start() + 600]
        adres = zloz_adres(zakres, adres_tokeny(prefiks))
        if czasownik.startswith("otrzymuj"):
            if czasownik.startswith("otrzymują") or re.search(
                    r"(?:,|\bi\b|oraz|[-–—])\s*[\w⁰-⁹]+\s*$", bez_cytatow(prefiks).strip()):
                ops.append({"operacja": "zakres-wielokrotny", "adres": adres})
                _, kursor = wytnij_cytat(blok, mv.end())
                continue
            tresc, koniec = wytnij_cytat(blok, mv.end())
            if tresc is None:
                ops.append({"operacja": "nowe-brzmienie-bez-cytatu", "adres": adres})
                continue
            kursor = koniec
            ops.append({"operacja": "nowe-brzmienie", "adres": adres, "tresc": tresc})
        elif czasownik == "dodaje się":
            if mw := R_PO_WYRAZACH.search(blok[max(0, mv.start() - 200):mv.end() + 400]):
                ops.append({"operacja": "zamiana-wyrazow", "adres": adres,
                            "stare": mw.group("kotwica"),
                            "nowe": mw.group("kotwica") + " " + mw.group("dodane")})
                kursor = mv.end()
                continue
            md = R_DODAJE_PO.search(okno) or R_DODAJE_POD.search(okno) or R_DODAJE_KONIEC.search(okno)
            if not md:
                continue
            tresc, koniec = wytnij_cytat(blok, mv.start() + md.end())
            if tresc is None:
                ops.append({"operacja": "dodanie-bez-cytatu", "adres": adres})
                continue
            kursor = koniec
            tokeny_nowe = adres_tokeny(md.group("nowe"))
            kotwica = md.groupdict().get("kotwica")
            tokeny_kotwicy = adres_tokeny(kotwica) if kotwica else adres_tokeny(prefiks)[-1:]
            ops.append({"operacja": "dodanie", "adres": zloz_adres(adres, tokeny_nowe),
                        "po": zloz_adres(adres, tokeny_kotwicy) if tokeny_kotwicy else None,
                        "tresc": tresc})
        elif czasownik in ("uchyla się", "skreśla się"):
            if ms := R_WYRAZY_SKRESL.search(okno):
                ops.append({"operacja": "zamiana-wyrazow", "adres": adres,
                            "stare": ms.group("stare1") or ms.group("stare2"), "nowe": ""})
                kursor = mv.start() + ms.end()
                continue
            po_czasowniku = blok[mv.end():mv.end() + 120]
            mu = R_UCHYLA_POD.match(blok[mv.start():]) or R_UCHYLA.match(blok[mv.start():])
            cele = []
            if mu:
                glowa = adres_tokeny(mu.group("cele"))
                if glowa:
                    poziom_glowy = glowa[0][0]
                    biezacy = []
                    for token in glowa:
                        cele.append(zloz_adres(adres, biezacy + [token]))
                    for kawalek in re.findall(r"(?:,|i|oraz)\s*(\d+[a-z]{0,4})(?![\w.)])",
                                              mu.group("cele")):
                        cele.append(zloz_adres(adres, [(poziom_glowy, kawalek)]))
            if not cele:
                cele = [adres] if podsciezka(adres) or adres.get("jedn") else []
            for c in cele:
                ops.append({"operacja": "uchylenie", "adres": c})
            kursor = mv.end() + len(po_czasowniku) if cele else kursor
        elif czasownik == "zastępuje się":
            mz = R_WYRAZY.search(blok[max(0, mv.start() - 450):mv.end() + 450])
            if not mz:
                continue
            ops.append({"operacja": "zamiana-wyrazow", "adres": adres,
                        "stare": mz.group("stare"), "nowe": mz.group("nowe")})
    jedn = (ops[-1]["adres"].get("jedn") if ops else None) or zakres.get("jedn")
    zakres = zloz_adres({"jedn": jedn} if jedn else {}, adres_tokeny(blok[kursor:]))
    return ops, zakres


def klucz_sort(jed):
    m = re.match(r"(art|par)_(\d+)([a-z]*)", jed["id"])
    return (int(m.group(2)), m.group(3)) if m else (0, "")


def sciezki_linii(linie):
    """Dla każdego wiersza jednostki zwraca ścieżkę {ust,pkt,lit} wyznaczoną z oznaczeń."""
    wynik, sciezka = [], {}
    for w in linie:
        dop = None
        if m := L_PAR.match(w):
            dop = ("ust", m.group(1).translate(GORNE))
        elif m := L_UST.match(w):
            dop = ("ust", m.group(1).translate(GORNE))
        elif m := L_PKT.match(w):
            dop = ("pkt", m.group(1).translate(GORNE))
        elif (m := L_LIT.match(w)) and "pkt" in sciezka:
            dop = ("lit", m.group(1))
        if dop:
            for gl in POZIOMY[POZIOMY.index(dop[0]):]:
                sciezka.pop(gl, None)
            sciezka[dop[0]] = dop[1]
        wynik.append(dict(sciezka))
    return wynik


def zakres_linii(linie, sciezka_celu):
    """Zwraca (i, j) — zakres wierszy podjednostki albo None."""
    sciezki = sciezki_linii(linie)
    pasuje = lambda s: all(s.get(p) == n for p, n in sciezka_celu)
    poczatek = next((i for i, s in enumerate(sciezki) if pasuje(s)), None)
    if poczatek is None:
        return None
    koniec = poczatek + 1
    while koniec < len(linie) and pasuje(sciezki[koniec]):
        koniec += 1
    return poczatek, koniec


def oznaczenie_wiersza(wiersz):
    m = re.match(r"^\s*((?:§\s*)?[\w⁰-⁹]+[.)])", wiersz)
    return m.group(1) if m else ""


def zastosuj(jednostki, op, zmiana, flagi):
    """Nanosi jedną operację na listę jednostek. Zwraca True, gdy trafiła w cel."""
    indeks = {j["id"]: j for j in jednostki}
    adres = op["adres"]
    sciezka = podsciezka(adres)
    wpis = {"data": zmiana["wejscie_w_zycie"], "eli_zmieniajacego": zmiana["eli_zmieniajacego"],
            "operacja": op["operacja"], "adres": "/".join(f"{p}_{n}" for p, n in
                                                          [("", adres.get("jedn", "?"))] + sciezka)}
    cel = indeks.get(adres.get("jedn"))
    if op["operacja"] == "dodanie" and not sciezka:
        if not adres.get("jedn") or adres["jedn"] in indeks:
            flagi.append({"powod": "dodanie-jednostki-istniejacej", "zmiana": zmiana["eli_zmieniajacego"],
                          "szczegol": str(adres.get("jedn"))})
            return False
        nowa = {"id": adres["jedn"], "tekst": op["tresc"].strip(),
                "historia": [dict(wpis, po=op["tresc"].strip())], "zrodlo": "dodana"}
        po = (op.get("po") or {}).get("jedn")
        poz = jednostki.index(indeks[po]) + 1 if po in indeks else len(jednostki)
        jednostki.insert(poz, nowa)
        return True
    if cel is None:
        if op["operacja"] == "zamiana-wyrazow":
            trafione = 0
            for j in jednostki:
                if op["stare"] and op["stare"] in j["tekst"]:
                    przed = j["tekst"]
                    j["tekst"] = j["tekst"].replace(op["stare"], op["nowe"])
                    j["historia"].append(dict(wpis, przed=przed, po=j["tekst"]))
                    trafione += 1
            if trafione:
                return True
        flagi.append({"powod": "brak-jednostki-docelowej", "zmiana": zmiana["eli_zmieniajacego"],
                      "szczegol": wpis["adres"]})
        return False
    linie = cel["tekst"].split("\n")
    if sciezka:
        zakres = zakres_linii(linie, sciezka)
        if zakres is None and op["operacja"] != "dodanie":
            flagi.append({"powod": "brak-podjednostki-docelowej",
                          "zmiana": zmiana["eli_zmieniajacego"], "szczegol": wpis["adres"]})
            return False
    else:
        zakres = (0, len(linie))
    przed = cel["tekst"]
    if op["operacja"] == "nowe-brzmienie":
        nowe_linie = [w for w in op["tresc"].strip().split("\n") if w.strip()]
        linie[zakres[0]:zakres[1]] = nowe_linie
    elif op["operacja"] == "uchylenie":
        oznaczenie = oznaczenie_wiersza(linie[zakres[0]]) if sciezka else ""
        linie[zakres[0]:zakres[1]] = [f"{oznaczenie} (uchylony)".strip()]
        if not sciezka:
            cel["uchylony"] = True
    elif op["operacja"] == "zamiana-wyrazow":
        fragment = "\n".join(linie[zakres[0]:zakres[1]])
        if not op["stare"] or op["stare"] not in fragment:
            splaszczony = re.sub(r"\s+", " ", fragment)
            szukane = re.sub(r"\s+", " ", op["stare"])
            if op["stare"] and szukane in splaszczony:
                fragment = splaszczony.replace(szukane, op["nowe"])
                linie[zakres[0]:zakres[1]] = fragment.split("\n")
            else:
                flagi.append({"powod": "wyrazow-nie-znaleziono",
                              "zmiana": zmiana["eli_zmieniajacego"],
                              "szczegol": op["stare"][:120]})
                return False
        else:
            linie[zakres[0]:zakres[1]] = fragment.replace(op["stare"], op["nowe"]).split("\n")
    elif op["operacja"] == "dodanie":
        kotwica = podsciezka(op.get("po") or {})
        miejsce = zakres_linii(linie, kotwica) if kotwica else None
        wstaw = miejsce[1] if miejsce else (zakres[1] if zakres else len(linie))
        linie[wstaw:wstaw] = [w for w in op["tresc"].strip().split("\n") if w.strip()]
    else:
        flagi.append({"powod": "operacja-nieobslugiwana", "zmiana": zmiana["eli_zmieniajacego"],
                      "szczegol": op["operacja"]})
        return False
    cel["tekst"] = "\n".join(linie)
    cel["historia"].append(dict(wpis, przed=przed, po=cel["tekst"]))
    return True


def baza_jednostki(tekst):
    out = []
    for j in seg.segmentuj(tekst):
        out.append({"id": f"{j['typ']}_{j['numer'].replace('^', '')}", "tekst": j["tekst"],
                    "historia": [], "zrodlo": "baza"})
    widziane, unikalne = set(), []
    for j in out:
        if j["id"] in widziane:
            continue
        widziane.add(j["id"])
        unikalne.append(j)
    return unikalne


def przetworz(rekord):
    wynik = {"eli": rekord["eli"], "stan_bazy_od": rekord["stan_bazy_od"], "flagi": [],
             "licznik": collections.Counter()}
    tekst_bazy, plik_bazy = wczytaj([rekord["tekst_bazowy"]])
    if not tekst_bazy:
        wynik["blad"] = "brak-czytelnego-tekstu-bazowego"
        return wynik
    jednostki = baza_jednostki(tekst_bazy)
    wynik["plik_bazowy"] = plik_bazy
    wynik["jednostek_bazy"] = len(jednostki)
    if not jednostki:
        wynik["blad"] = "segmentacja-bazy-pusta"
        return wynik
    zmiany = sorted(rekord["zmiany_do_naniesienia"], key=lambda z: (z["wejscie_w_zycie"] or "",
                                                                   z["eli_zmieniajacego"]))
    for z in zmiany:
        tekst_zm, plik_zm = wczytaj(z["pliki_lokalne"])
        wynik["licznik"]["zmian"] += 1
        if not tekst_zm:
            wynik["licznik"]["zmian-bez-tekstu"] += 1
            wynik["flagi"].append({"powod": "brak-tekstu-zmieniajacego",
                                   "zmiana": z["eli_zmieniajacego"], "szczegol": ""})
            continue
        tekst_zm, dopasowanie = sekcje_aktu(tekst_zm, rekord["eli"])
        wynik["licznik"]["zakres:" + dopasowanie] += 1
        if tekst_zm is None:
            wynik["flagi"].append({"powod": "adresat-nowelizacji-nierozpoznany",
                                   "zmiana": z["eli_zmieniajacego"], "szczegol": dopasowanie})
            continue
        glowa, bloki = bloki_polecen(tekst_zm)
        wynik["licznik"]["blokow"] += len(bloki)
        zakres = zloz_adres({}, adres_tokeny(glowa[-400:]))
        zakres = {"jedn": zakres["jedn"]} if "jedn" in zakres else {}
        for blok in bloki:
            ops, zakres = rozpoznaj(blok, zakres)
            if not ops:
                wynik["licznik"]["blokow-nierozpoznanych"] += 1
                wynik["flagi"].append({"powod": "polecenie-nierozpoznane",
                                       "zmiana": z["eli_zmieniajacego"],
                                       "szczegol": re.sub(r"\s+", " ", blok)[:200]})
                continue
            for op in ops:
                wynik["licznik"]["operacji"] += 1
                if op["operacja"] == "zakres-wielokrotny":
                    wynik["licznik"]["operacji-nieuzytych"] += 1
                    wynik["flagi"].append({"powod": "zakres-wielokrotny-do-przegladu",
                                           "zmiana": z["eli_zmieniajacego"],
                                           "szczegol": str(op["adres"])})
                    continue
                if op["operacja"].endswith("bez-cytatu"):
                    wynik["licznik"]["operacji-nieuzytych"] += 1
                    wynik["flagi"].append({"powod": "brak-cytowanej-tresci",
                                           "zmiana": z["eli_zmieniajacego"],
                                           "szczegol": op.get("cel") or ""})
                    continue
                if zastosuj(jednostki, op, z, wynik["flagi"]):
                    wynik["licznik"]["operacji-naniesionych"] += 1
                else:
                    wynik["licznik"]["operacji-nieuzytych"] += 1
    jednostki.sort(key=klucz_sort)
    wynik["jednostki"] = jednostki
    wynik["stan_na"] = zmiany[-1]["wejscie_w_zycie"] if zmiany else rekord["stan_bazy_od"]
    wynik["jednostek_zmienionych"] = sum(1 for j in jednostki if j["historia"])
    wynik["licznik"] = dict(wynik["licznik"])
    return wynik


def tekst_ujednolicony(wynik):
    czesci = []
    for j in wynik.get("jednostki", []):
        typ, numer = j["id"].split("_", 1)
        czesci.append(f"{'Art.' if typ == 'art' else '§'} {numer}.\n{j['tekst']}")
    return "\n\n".join(czesci)


def zapisz(wynik, katalog):
    os.makedirs(katalog, exist_ok=True)
    nazwa = wynik["eli"].replace("/", "_")
    with open(f"{katalog}/{nazwa}.json", "w", encoding="utf-8") as f:
        json.dump(wynik, f, ensure_ascii=False, indent=1)
    if wynik.get("jednostki"):
        with open(f"{katalog}/{nazwa}.txt", "w", encoding="utf-8") as f:
            f.write(tekst_ujednolicony(wynik))


def wczytaj_liste(sciezka=LISTA):
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def metryka(wyniki):
    c = collections.Counter()
    powody = collections.Counter()
    for w in wyniki:
        c["aktow"] += 1
        if w.get("blad"):
            c["aktow-bez-wyniku"] += 1
            powody["baza:" + w["blad"]] += 1
            continue
        for k, v in w.get("licznik", {}).items():
            c[k] += v
        c["jednostek-zmienionych"] += w.get("jednostek_zmienionych", 0)
        c["flag"] += len(w.get("flagi", []))
        for fl in w.get("flagi", []):
            powody[fl["powod"]] += 1
    b, n = c["blokow"], c["blokow-nierozpoznanych"]
    o, na = c["operacji"], c["operacji-naniesionych"]
    return {"liczby": dict(c), "powody_flag": dict(powody.most_common()),
            "udzial_polecen_rozpoznanych": round((b - n) / b, 4) if b else None,
            "udzial_operacji_naniesionych": round(na / o, 4) if o else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilotaz", type=int, default=0, help="N aktów o największej liczbie zmian")
    ap.add_argument("--wszystko", action="store_true")
    ap.add_argument("--eli")
    ap.add_argument("--katalog", default=WYJSCIE)
    ap.add_argument("--lista", default=LISTA, help="plik jsonl z tekstami bazowymi i zmianami")
    a = ap.parse_args()
    lista = wczytaj_liste(a.lista)
    if a.eli:
        lista = [r for r in lista if r["eli"] == a.eli]
    elif a.pilotaz:
        lista = sorted(lista, key=lambda r: -len(r["zmiany_do_naniesienia"]))[:a.pilotaz]
    katalog = a.katalog
    wyniki = []
    for k, r in enumerate(lista, 1):
        try:
            w = przetworz(r)
        except Exception as e:
            w = {"eli": r["eli"], "blad": f"wyjatek:{type(e).__name__}:{e}"[:200], "flagi": []}
        zapisz(w, katalog)
        wyniki.append(w)
        if k % 50 == 0:
            print(f"{k}/{len(lista)}", flush=True)
    m = metryka(wyniki)
    nazwa = "METRYKA-pilotaz.json" if a.pilotaz else "METRYKA.json"
    with open(f"{katalog}/{nazwa}", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    print(json.dumps(m, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
