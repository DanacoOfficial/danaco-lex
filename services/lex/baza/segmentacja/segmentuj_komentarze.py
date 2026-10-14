#!/usr/bin/env python3
"""Segmentacja pełnej księgi komentarza (epub/pdf/txt/md) na jednostki per artykuł / paragraf.

Użycie: segmentuj_komentarze.py PLIK KODEKS SLUG KATALOG_WYJ [art|par|auto]

Wynik: KATALOG_WYJ/SLUG.jsonl (rekordy w schemacie komentarze.0001 + zrodlo, plik_zrodlowy,
jednostka_typ, tezy, wady) oraz KATALOG_WYJ/SLUG.meta.json.
Indeksy górne (⁹, ^9, (9), spłaszczone 3989) normalizowane jak w segmentuj_przepisy.py.
Nic nie jest odrzucane — wady trafiają do pola `wady`.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segmentuj_przepisy import (
    GORNE,
    ZN_GORNE,
    kanon,
    rozstrzygnij_splaszczenie,
)

PROJEKT = "/danaco-server/danaco-projects/danaco-lex"
NAZWISKO = r"[A-ZŁŚŻŹĆŃÓĘĄ][\w\-']+"
IMIE = r"[A-ZŁŚŻŹĆŃÓĘĄ][\w\-'.]+"
OSOBA = rf"{IMIE}(?:\s+{IMIE}){{0,2}}\s+{NAZWISKO}(?:-{NAZWISKO})?"
RE_AUTORZY = re.compile(rf"^\s*({OSOBA}(?:\s*,\s*{OSOBA})*)\s*$")
RE_ART = re.compile(
    rf"^\s*Art\.\s*(?P<num>\d+)(?P<lit>[a-z]{{0,3}})"
    rf"(?:(?P<gu>[{ZN_GORNE}]+)|\^(?P<gd>\d+)\^?|\((?P<gn>\d+)\)|\[(?P<gk>\d+)\])?"
    rf"(?P<kropka>\.)?\s*(?P<reszta>.*)$"
)
RE_PAR = re.compile(
    rf"^\s*§\s*(?P<num>\d+)(?P<lit>[a-z]{{0,3}})"
    rf"(?:(?P<gu>[{ZN_GORNE}]+)|\^(?P<gd>\d+)\^?|\((?P<gn>\d+)\)|\[(?P<gk>\d+)\])?"
    rf"(?P<kropka>\.)?\s*(?P<reszta>.*)$"
)
RE_TYTUL_NAWIAS = re.compile(r"^(\[[^\]]{1,200}\]|\((?:uchylon|utracił|skreślon|pominięt)[^)]*\))\s*(.*)$")
RE_TEZA = re.compile(r"^\s*(\d{1,3})\.\s+\S")
SMIECI = [
    re.compile(r"kopii jest DANACO HOLDING", re.IGNORECASE),
    re.compile(r"^\s*\d{1,4}\s*$"),
    re.compile(r"^\s*\f\s*$"),
]
KODEKSY_AUTO = [
    ("KPC", r"k\.p\.c\."), ("KC", r"k\.c\."), ("KPK", r"k\.p\.k\."), ("KK", r"k\.k\.(?![ws])"),
    ("KKW", r"k\.k\.w\."), ("KKS", r"k\.k\.s\."), ("KPA", r"k\.p\.a\."), ("KSH", r"k\.s\.h\."),
    ("KRO", r"k\.r\.o\."), ("KP", r"\bk\.p\.(?![ck])"), ("UKSC", r"u\.k\.s\.c\."), ("PrAut", r"pr\. ?aut\."),
    ("UoODO", r"u\.o\.d\.o\."), ("UDorE", r"u\.d\.e\.|doręczeni(?:a|ach) elektroniczn"),
]


def wydobadz_tekst(plik):
    roz = plik.lower().rsplit(".", 1)[-1]
    if roz == "epub":
        out = subprocess.run(["pandoc", plik, "-t", "plain", "--wrap=none"], capture_output=True, text=True, check=True)
        return out.stdout, "pandoc -t plain"
    if roz == "pdf":
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", plik, "-"], capture_output=True, text=True, check=True)
        return out.stdout, "pdftotext (kolejność czytania)"
    with open(plik, encoding="utf-8", errors="replace") as f:
        return f.read().lstrip("﻿"), "odczyt tekstu"


def metadane(plik, tekst):
    m = {"publikacja": None, "autor": None, "rok_wydania": None, "wydawnictwo": None, "stan_prawny": None, "autorzy_lista": []}
    roz = plik.lower().rsplit(".", 1)[-1]
    if roz == "epub":
        try:
            with zipfile.ZipFile(plik) as z:
                opf = next((n for n in z.namelist() if n.endswith(".opf")), None)
                if opf:
                    x = z.read(opf).decode("utf-8", "replace")
                    g = lambda t: re.search(rf"<dc:{t}[^>]*>([^<]*)<", x)
                    if g("title"): m["publikacja"] = g("title").group(1).strip()
                    if g("creator"):
                        m["autor"] = g("creator").group(1).strip()
                        m["autorzy_lista"] = [a.strip() for a in m["autor"].split(",")]
                    if g("date"): m["rok_wydania"] = g("date").group(1)[:4]
                    if g("publisher"): m["wydawnictwo"] = g("publisher").group(1).strip()
        except Exception:
            pass
    elif roz == "pdf":
        try:
            info = subprocess.run(["pdfinfo", plik], capture_output=True, text=True).stdout
            for k, pole in (("Title", "publikacja"), ("Author", "autor")):
                mm = re.search(rf"^{k}:\s*(.+)$", info, re.MULTILINE)
                if mm: m[pole] = mm.group(1).strip()
            mm = re.search(r"^CreationDate:\s*.*?(\d{4})", info, re.MULTILINE)
            if mm: m["rok_wydania"] = mm.group(1)
        except Exception:
            pass
    else:
        pierwsze = [w.strip() for w in tekst.splitlines()[:6] if w.strip()]
        if pierwsze:
            m["publikacja"] = " ".join(pierwsze[:2]) if len(pierwsze) > 1 and not pierwsze[1].startswith("Opublikowano") else pierwsze[0]
            red = re.findall(rf"({NAZWISKO}\s+{IMIE})\s*\(red\.\)", m["publikacja"])
            if red: m["autor"] = ", ".join(f"{r} (red.)" for r in red)
    glowa = "\n".join(tekst.splitlines()[:400])
    mm = re.search(r"Stan prawny(?: na)?:?\s*\n?\s*(\d{1,2}\s+\w+\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{4})", glowa)
    if mm: m["stan_prawny"] = mm.group(1).strip()
    if not m["wydawnictwo"]:
        mm = re.search(r"(Wolters Kluwer|C\.\s?H\.\s?Beck|WKP|LexisNexis|Difin|Wydawnictwo \w+)", glowa)
        if mm: m["wydawnictwo"] = mm.group(1)
    if not m["rok_wydania"]:
        mm = re.search(r"(?:Opublikowano|Warszawa|Wydanie)[:\s]+\D{0,12}(20\d\d)", glowa)
        if mm: m["rok_wydania"] = mm.group(1)
    if m["autor"] and not m["autorzy_lista"]:
        m["autorzy_lista"] = [a.strip() for a in re.split(r",|(?<=[a-ząćęłńóśźż])(?=[A-ZŁŚŻŹĆŃÓ][a-z])", m["autor"]) if a.strip()]
    return m


def rozpoznaj_kodeks(tekst):
    probka = tekst[:20000]
    wyniki = [(len(re.findall(wz, probka, re.IGNORECASE)), kod) for kod, wz in KODEKSY_AUTO]
    wyniki.sort(reverse=True)
    return wyniki[0][1] if wyniki and wyniki[0][0] > 0 else "NIEROZPOZNANY"


def numer_z(m, poprzedni):
    num, lit = m.group("num"), m.group("lit") or ""
    gorny = m.group("gu") or m.group("gd") or m.group("gn") or m.group("gk")
    gorny = gorny.translate(GORNE) if gorny else None
    wada = None
    if not gorny and not lit:
        num, gorny, wada = rozstrzygnij_splaszczenie(num, lit, poprzedni)
    return kanon(num, lit, gorny), (int(num), lit, int(gorny or 0)), wada


def naglowek(linia, typ, poprzedni, ostatni_nr):
    """Zwraca (numer, klucz, tytul, autor, wady) albo None. Odrzuca nagłówki bieżące PDF i cytaty."""
    m = RE_ART.match(linia) if typ != "par" else None
    jt = "art"
    if not m and typ != "art":
        m = RE_PAR.match(linia)
        jt = "par"
    if not m:
        return None
    reszta = m.group("reszta").strip()
    wady = []
    mt = RE_TYTUL_NAWIAS.match(reszta)
    if mt:
        tytul, ogon = mt.group(1), mt.group(2).strip()
    else:
        # bez nawiasu: krótki tytuł, bez kropki/cudzysłowu na końcu, z kropką po numerze albo txt LEX
        if len(reszta) > 90 or re.search(r"[.;:”\"»)]$", reszta) or (not m.group("kropka") and not reszta):
            return None
        if reszta and reszta[0].islower():
            return None
        tytul, ogon = reszta, ""
        wady.append("naglowek-bez-nawiasu")
    numer, klucz, wada = numer_z(m, poprzedni)
    if wada:
        wady.append(wada)
    if not mt and poprzedni and not (poprzedni[0] <= klucz[0] <= poprzedni[0] + 60):
        return None  # nagłówek bez nawiasu poza ciągłością numeracji — pewnie cytat
    if poprzedni and klucz[0] < poprzedni[0]:
        wady.append("numeracja-wstecz")
    autor = None
    if ogon:
        ma = RE_AUTORZY.match(ogon)
        if ma:
            autor = ma.group(1)
        else:
            tytul = f"{tytul} {ogon}".strip()
            wady.append("ogon-naglowka-nierozpoznany")
    return numer, klucz, tytul.strip(), autor, wady, jt


def czysc(tekst):
    out = []
    for w in tekst.replace("\f", "\n").splitlines():
        w = w.rstrip()
        if any(s.search(w) for s in SMIECI):
            continue
        out.append(w)
    return out


def ocen_smieci(tresc):
    if not tresc:
        return ["pusta-tresc"]
    w = []
    litery = sum(c.isalpha() for c in tresc)
    if litery / max(len(tresc), 1) < 0.55:
        w.append("smieci-ocr-malo-liter")
    if tresc.count("�") > 5 or len(re.findall(r"[^\x00-\x7F -ɏ‐-‧“-„⁰-₟€…]", tresc)) > len(tresc) * 0.01:
        w.append("smieci-ocr-znaki")
    return w


def rekord(kodeks, numer, tytul, autor, linie, meta, plik_rel, jt, wady, poz):
    tresc = "\n".join(linie).strip()
    tresc = re.sub(r"\n{3,}", "\n\n", tresc)
    tezy = []
    for w in linie:
        mt = RE_TEZA.match(w)
        if mt:
            tezy.append({"nr": mt.group(1), "poczatek": w.strip()[:120]})
    wady = list(wady) + ocen_smieci(tresc)
    if len(tresc) < 200:
        wady.append("bardzo-krotka-jednostka")
    return {
        "id": None,
        "kodeks": kodeks,
        "numer_artykulu": numer,
        "tytul_artykulu": tytul,
        "autor": autor or meta["autor"],
        "publikacja": meta["publikacja"],
        "rok_wydania": meta["rok_wydania"],
        "wydawnictwo": meta["wydawnictwo"],
        "stan_prawny": meta["stan_prawny"],
        "kompletnosc": "full",
        "liczba_znakow": len(tresc),
        "tresc": tresc,
        "hash": hashlib.sha256(tresc.encode("utf-8")).hexdigest(),
        "licencja": "własna (Danaco)",
        "sciezka": None,
        "zrodlo": "zakup-2026",
        "plik_zrodlowy": plik_rel,
        "jednostka_typ": jt,
        "pozycja_w_ksiedze": poz,
        "tezy": tezy if len(tezy) >= 2 else [],
        "wady": sorted(set(wady)),
        "duplikat_starej_bazy": False,
    }


def main():
    plik, kodeks, slug, katalog = sys.argv[1:5]
    typ = sys.argv[5] if len(sys.argv) > 5 else "auto"
    t0 = time.time()
    plik_rel = os.path.relpath(os.path.abspath(plik), PROJEKT)
    tekst, narzedzie = wydobadz_tekst(plik)
    meta = metadane(plik, tekst)
    wady_pub = []
    if kodeks == "auto":
        kodeks = rozpoznaj_kodeks(tekst)
        wady_pub.append("kodeks-rozpoznany-automatycznie")
    autorzy_znani = {a for a in meta["autorzy_lista"] if a.count(" ") >= 1}
    linie = czysc(tekst)
    jednostki, bufor, wady_biez = [], [], list(wady_pub)
    numer, tytul, autor, jt = None, "Wstęp, wykaz skrótów i treść przed pierwszym artykułem", None, "preambula"
    poprzedni = None
    biezacy_autor = None
    for w in linie:
        if w.strip() in autorzy_znani:  # stopka strony PDF z nazwiskiem autora rozdziału
            biezacy_autor = w.strip()
            continue
        n = naglowek(w, typ, poprzedni, numer)
        if n and n[0] == numer:  # ponowny nagłówek tego samego artykułu (cytowany przepis + komentarz) — jedna jednostka
            wady_biez.append("naglowek-powtorzony-scalony")
            bufor.append(w)
            continue
        if n:
            if bufor or numer is not None:
                jednostki.append(rekord(kodeks, numer, tytul, autor, bufor, meta, plik_rel, jt, wady_biez, len(jednostki)))
            numer, poprzedni, tytul, aut, wady_biez, jt = n
            wady_biez = list(wady_pub) + wady_biez
            if aut:
                biezacy_autor = aut
            autor = biezacy_autor
            bufor = [w]
            continue
        bufor.append(w)
    if bufor:
        jednostki.append(rekord(kodeks, numer, tytul, autor, bufor, meta, plik_rel, jt, wady_biez, len(jednostki)))
    if jednostki and jednostki[0]["jednostka_typ"] == "preambula":
        jednostki[0]["wady"] = sorted(set(jednostki[0]["wady"]) | {"preambula-bez-artykulu"})
        jednostki[0]["kompletnosc"] = "fragment"
    if len(jednostki) <= 1:
        for j in jednostki:
            j["wady"] = sorted(set(j["wady"]) | {"brak-naglowkow-artykulowych"})
    if slug.startswith("frag-"):
        for j in jednostki:
            j["kompletnosc"] = "fragment"
    os.makedirs(katalog, exist_ok=True)
    with open(os.path.join(katalog, f"{slug}.jsonl"), "w", encoding="utf-8") as f:
        for j in jednostki:
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
    art = sorted({j["numer_artykulu"] for j in jednostki if j["numer_artykulu"]})
    wady_licz = {}
    for j in jednostki:
        for wd in j["wady"]:
            wady_licz[wd] = wady_licz.get(wd, 0) + 1
    metryka = {
        "slug": slug, "plik_zrodlowy": plik_rel, "kodeks": kodeks, "narzedzie": narzedzie,
        "publikacja": meta["publikacja"], "autor": meta["autor"], "rok_wydania": meta["rok_wydania"],
        "wydawnictwo": meta["wydawnictwo"], "stan_prawny": meta["stan_prawny"],
        "znakow_tekstu": len(tekst), "jednostek": len(jednostki), "artykulow_pokrytych": len(art),
        "artykuly": art, "wady": wady_licz, "czas_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(katalog, f"{slug}.meta.json"), "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print(f"[{slug}] {kodeks}: {len(jednostki)} jednostek, {len(art)} artykułów, {len(tekst)} znaków, {metryka['czas_s']}s, wady={wady_licz}")


if __name__ == "__main__":
    main()
