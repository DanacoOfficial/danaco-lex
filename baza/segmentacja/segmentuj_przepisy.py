"""Segmentacja tekstu ogłoszonego (postać O) na jednostki redakcyjne: art./§/ust./pkt/lit./tiret.

Obsługuje indeksy górne zapisane znakami ⁰-⁹, znacznikami `^n`, `_n`, `[n]` oraz spłaszczone
w warstwie tekstowej PDF (`Art. 3989.` po `Art. 398⁸.`), rozstrzygane ciągłością numeracji.
Tryb `pilotaz` porównuje wynik z obecną tabelą `artykuly` z wyciągu. Zapis wyłącznie do
zrodla/wyciag/naprawa/przepisy-v2/.
"""
import argparse
import collections
import difflib
import glob
import json
import os
import random
import re
import subprocess
import sys
import time

KORZEN = "/danaco/projekty/danaco-lex/zrodla"
ARTYKULY = f"{KORZEN}/wyciag/artykuly/artykuly.0*.jsonl.zst"
TEKSTY = [f"{KORZEN}/akty-prawne/eli-O-tekst", f"{KORZEN}/akty-prawne/eli-O-ocr"]
WYJSCIE = f"{KORZEN}/wyciag/naprawa/przepisy-v2"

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


def plik_tekstu(eli):
    pub, rok, poz = eli.split("/")
    if pub != "DU":
        return None
    for baza in TEKSTY:
        sciezka = f"{baza}/DU/{rok}/D{rok}{int(poz):04d}.txt"
        if os.path.exists(sciezka) and os.path.getsize(sciezka) > 200:
            return sciezka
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
        if re.match(r"^\(?(uchylony|pominięty)\)?\.?$", tekst_j.strip(), re.I):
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


def wczytaj_obecne(eli_zbior):
    obecne = collections.defaultdict(list)
    for f in sorted(glob.glob(ARTYKULY)):
        p = subprocess.Popen(["zstdcat", f], stdout=subprocess.PIPE, text=True)
        for l in p.stdout:
            d = json.loads(l)
            if d["akt_skrot"] in eli_zbior:
                obecne[d["akt_skrot"]].append(d)
    return obecne


def prosty(t):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]{0,300}\]", "", t or "")).strip()


def porownaj(eli, nowe, stare):
    nowe_m = {j["numer"]: j for j in nowe}
    stare_m = {}
    for d in stare:
        n = normalizuj_stary(d["numer"])
        stare_m.setdefault(n, d)
    wspolne = set(nowe_m) & set(stare_m)
    podob = []
    for n in wspolne:
        a = prosty(nowe_m[n]["tekst"])[:1500]
        b = prosty(re.sub(r"^\s*(Art\.|§|art\.)\s*\S+\s*", "", stare_m[n]["tekst"] or ""))[:1500]
        podob.append(difflib.SequenceMatcher(None, a, b, autojunk=False).quick_ratio())
    return {
        "eli": eli, "nowych": len(nowe_m), "obecnych": len(stare_m), "wspolnych": len(wspolne),
        "tylko_nowe": sorted(set(nowe_m) - set(stare_m))[:30],
        "tylko_obecne": sorted(set(stare_m) - set(nowe_m))[:30],
        "podobienstwo_srednie": round(sum(podob) / len(podob), 4) if podob else None,
        "podobnych_ponad_09": sum(1 for x in podob if x >= 0.9),
        "splaszczen": sum(1 for j in nowe if "indeks-gorny-splaszczony" in j["wady"]),
    }


def czytaj_artykuly():
    for f in sorted(glob.glob(ARTYKULY)):
        p = subprocess.Popen(["zstdcat", f], stdout=subprocess.PIPE, text=True)
        for l in p.stdout:
            yield json.loads(l)


def statystyka_o(jednostki):
    c = collections.Counter()
    c["jednostek"] = len(jednostki)
    c["podjednostek"] = sum(len(j["podjednostki"]) for j in jednostki)
    for j in jednostki:
        for w in j["wady"]:
            c["wada:" + w] += 1
    return c


def pilotaz(liczba, ziarno):
    """Część A: tekst O (akty bez jednostek w bazie) - kontrola wewnętrzna.
    Część B: tekst H złożony z obecnych jednostek aktu - zgodność z obecnym podziałem."""
    katalog = f"{WYJSCIE}/pilotaz-{liczba}"
    os.makedirs(katalog, exist_ok=True)
    rnd = random.Random(ziarno)
    pliki = sorted(glob.glob(f"{TEKSTY[0]}/DU/*/*.txt") + glob.glob(f"{TEKSTY[1]}/DU/*/*.txt"))
    wybrane_o = rnd.sample(pliki, liczba)
    suma_o = collections.Counter()
    with open(f"{katalog}/jednostki-O.jsonl", "w") as fj, open(f"{katalog}/akty-O.jsonl", "w") as fa:
        for sciezka in wybrane_o:
            nazwa = os.path.basename(sciezka)
            eli = f"DU/{nazwa[1:5]}/{int(nazwa[5:9])}"
            nowe = segmentuj(open(sciezka, encoding="utf-8", errors="replace").read())
            st = statystyka_o(nowe)
            suma_o.update(st)
            suma_o["aktow_bez_jednostek"] += not nowe
            fa.write(json.dumps({"eli": eli, "zrodlo": sciezka, **st}, ensure_ascii=False) + "\n")
            for j in nowe:
                fj.write(json.dumps({"eli": eli, "zrodlo": sciezka, **j}, ensure_ascii=False) + "\n")
    akty = collections.defaultdict(list)
    for d in czytaj_artykuly():
        akty[d["akt_skrot"]].append(d)
    wybrane_h = rnd.sample(sorted(akty), liczba)
    suma = collections.Counter()
    with open(f"{katalog}/porownanie-H.jsonl", "w") as fp, open(f"{katalog}/jednostki-H.jsonl", "w") as fj:
        for skrot in wybrane_h:
            stare = sorted(akty[skrot], key=lambda d: (d["pozycja"] or 0, d["id"]))
            tekst = "\n".join((d["tekst"] or "") for d in stare)
            tekst = re.sub(r"^(\s*)art\.", r"\1Art.", tekst, flags=re.M)
            nowe = segmentuj(tekst)
            for j in nowe:
                fj.write(json.dumps({"akt_skrot": skrot, **j}, ensure_ascii=False) + "\n")
            por = porownaj(skrot, nowe, stare)
            fp.write(json.dumps(por, ensure_ascii=False) + "\n")
            for k in ("nowych", "obecnych", "wspolnych", "podobnych_ponad_09", "splaszczen"):
                suma[k] += por[k]
            suma["aktow_zgodnych_numeracja"] += por["nowych"] == por["obecnych"] == por["wspolnych"]
            suma["obecnych_scalonych"] += sum(
                1 for d in stare if re.search(r"\n\s*(Art\.|§)\s*\d+[a-z]*\.\s", d["tekst"] or ""))
    metryka = {
        "wykonano": time.strftime("%Y-%m-%dT%H:%M:%S"), "ziarno": ziarno,
        "czesc_A_tekst_O": {"aktow": liczba, **suma_o},
        "czesc_B_tekst_H_z_obecnych_jednostek": {
            "aktow": liczba, **suma,
            "precyzja_numerow": round(suma["wspolnych"] / max(1, suma["nowych"]), 4),
            "pokrycie_numerow": round(suma["wspolnych"] / max(1, suma["obecnych"]), 4),
            "udzial_tekstow_zgodnych_09": round(suma["podobnych_ponad_09"] / max(1, suma["wspolnych"]), 4),
        },
        "uwaga": "zbiory O i obecnych jednostek są rozłączne (0 wspólnych ELI), stąd dwie części",
    }
    json.dump(metryka, open(f"{katalog}/METRYKA-pilotaz.json", "w"), ensure_ascii=False, indent=2)
    print(json.dumps(metryka, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilotaz", type=int, default=200)
    ap.add_argument("--ziarno", type=int, default=20260914)
    ap.add_argument("--plik", help="segmentuj jeden plik i wypisz wynik")
    a = ap.parse_args()
    if a.plik:
        for j in segmentuj(open(a.plik, encoding="utf-8").read()):
            print(json.dumps(j, ensure_ascii=False))
        sys.exit(0)
    pilotaz(a.pilotaz, a.ziarno)
