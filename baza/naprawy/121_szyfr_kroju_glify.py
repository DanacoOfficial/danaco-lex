#!/usr/bin/env python3
"""Tekst jako numery glifów kroju (Calibri bez mapy ToUnicode): „Ɛŝħ” = „się”, „ŐŵŝŶǇ” = „gminy”, „ϮϬϭϵ” = „2019”.

Przy naprawie 120 (19.09.2026) wyszło 216 plików składu aktów (dzienniki wojewódzkie, także Dz.U. 2024 i M.P.
2023–2025 — zwykle załączniki), w których część tekstu pdftotext oddał jako numery glifów: litera „a” to glif 258
(U+0102 „Ă”), „e” — 286 („Ğ”), „i” — 349 („ŝ”), cyfry 0–9 — 1004–1013 („Ϭ”–„ϵ”), kropka — „͘”. To szyfr
podstawieniowy stały dla kroju. Mapa jest wyznaczana z tekstu, nie zgadywana:
  • odstęp to glif 3 (znak sterujący \x03), wyrazy szyfru dzielone są także na nim;
  • punkt wyjścia — litery z wyrazów pewnych („Ɛŝħ” się, „ĚŶŝĂ” dnia, „ŐŵŝŶǇ” gminy, „ǌĂďǇƚŬĂŵŝ” zabytkami …)
    i cyfry (glify kolejne);
  • każdy następny znak szyfru (od najczęstszego) dostaje tę literę, cyfrę albo znak przestankowy, przy której
    najwięcej wyrazów szyfru, w całości już odczytywalnych, staje się słowami słownika (200 tys. treści orzeczeń,
    jak w naprawie 102) — tylko gdy wynik ma co najmniej 10 trafień i dwa razy więcej niż drugi kandydat.
Odczyt dotyczy wyłącznie wyrazów szyfru (wyraz z co najmniej jednym znakiem spoza polskiego alfabetu z mapy);
zwykły tekst obok (nagłówek dziennika, podpis) zostaje; znaki ASCII w wyrazie szyfru zostają, poza glifami wielkich
liter na początku wyrazu (osobna nauka: „^ƚĂƌŽƐƚĂ” = „Starosta”; pomijane, gdy glif to ta sama litera co wielka
ASCII — to zwykły tekst). Wyrazy sklejone bez odstępu zostają sklejone (próba dzielenia słownikiem dawała błędy). Plik jest zapisywany tylko, gdy co najmniej 90 % wyrazów
szyfru da się odczytać (próg 70 %); wyrazy nieodczytane zostają w szyfrze. Stary plik do
`zrodla/kwarantanna/2026-09-19-szyfr-kroju/` (ścieżka jak pod `zrodla/akty/`), mapa do
`ewidencja/akty/SZYFR-KROJU-MAPA-20260919.tsv`, wykaz `ewidencja/akty/SZYFR-KROJU-20260919.tsv`, ścieżki zmienionych
`ewidencja/akty/SZYFR-KROJU-20260919.zmienione.txt` (bazę wyrównują naprawy 85 i 86).

    python-lex baza/naprawy/121_szyfr_kroju_glify.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
AKTY = KORZEN / "zrodla" / "akty"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-szyfr-kroju"
EW = ROBOCZE / "akty"
RG = "/danaco/programy/narzedzia/rg"
# Znaki, które w polskim tekście się nie zdarzają, a w szyfrze są literami — po nich poznaje się wyraz szyfru.
RX_SZYFR = re.compile(r"[ǌǇƚƐƌƉŶŵŬĞĚĐďĂ]")
PEWNE = {"Ɛŝħ": "się", "ĚŶŝĂ": "dnia", "ŐŵŝŶǇ": "gminy", "ǌĂďǇƚŬĂŵŝ": "zabytkami", "ŽƉŝĞŬŝ": "opieki",
         "ĚǌŝĞĚǌŝĐƚǁĂ": "dziedzictwa", "ŽďŝĞŬƚſǁ": "obiektów", "ǌĂŐŽƐƉŽĚĂƌŽǁĂŶŝĂ": "zagospodarowania",
         "ƑƌŽĚŽǁŝƐŬĂ": "środowiska", "ŬŽƑĐŝŽųĂ": "kościoła", "ŝĐŚ": "ich", "ĚǌŝĂųĂŷ": "działań", "ĐǌħƑĐŝ": "części"}
CYFRY = {chr(0x3EC + i): str(i) for i in range(10)}
# Tylko małe litery: słownik nie odróżnia wielkości, więc „u” i „U” remisowałyby. Wielkość — z sąsiednich liter.
KANDYDACI = list("aąbcćdeęfghijklłmnńoópqrsśtuvwxyzźż")
_spec = importlib.util.spec_from_file_location("n102", Path(__file__).with_name("102_rozstrzelone_litery_krojow.py"))
n102 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n102)
RX_TOKEN = re.compile(r"\S+")
RX_SLOWO = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+")


def mapa_z_pewnych() -> dict[str, str]:
    mapa = dict(CYFRY)
    # Glif 3 kroju TrueType to odstęp — pdftotext oddaje go jako znak sterujący \x03. Polskie litery bywają w wyrazach
    # szyfru zapisane wprost („ŽƚƌǌǇŵĂć” = „otrzymać”) — poza „Ś”, które w szyfrze jest „h”.
    mapa.update({"͘": ".", "͕": ",", "\x03": " "})
    mapa.update({z: z for z in "ąćęłńóśźżĄĆĘŁŃÓŹŻ"})
    for szyfr, jawny in PEWNE.items():
        for s, j in zip(szyfr, jawny):
            mapa[s] = j
    return mapa


def trafienia(tekst: str, slowa: dict[str, int]) -> int:
    """Liczba całych wyrazów słownika (co najmniej 2 litery) w odczytanym ciągu."""
    return sum(1 for w in RX_SLOWO.findall(tekst) if len(w) > 1 and w.lower() in slowa)


def slowa_w(tekst: str, slowa: dict[str, int]) -> int:
    """Pokrycie słownikiem: ile liter odczytanego ciągu da się złożyć z wyrazów słownika (co najmniej 3 litery).
    Ciąg bywa sklejony bez odstępów („uwarunkowaniawewnętrzne”), więc liczy się najlepszy podział, nie cały wyraz."""
    razem = 0
    for ciag in RX_SLOWO.findall(tekst.lower()):
        n = len(ciag)
        best = [0] * (n + 1)
        for i in range(1, n + 1):
            best[i] = best[i - 1]
            for j in range(max(0, i - 25), i - 2):
                if best[j] + (i - j) > best[i] and ciag[j:i] in slowa:
                    best[i] = best[j] + (i - j)
        razem += best[n]
    return razem


def ucz(wyrazy: Counter, slowa: dict[str, int], mapa: dict[str, str]) -> dict[str, str]:
    znaki, indeks = Counter(), defaultdict(list)
    for w, n in wyrazy.items():
        for z in w:
            znaki[z] += n
        for z in set(w):
            indeks[z].append(w)
    zmiana = True
    while zmiana:
        zmiana = False
        for znak, _ in znaki.most_common():
            if znak in mapa:
                continue
            if ord(znak) < 0x80:
                continue  # znaki ASCII w wyrazach szyfru zostają (bywają zwykłym tekstem obok szyfru)
            wynik = Counter()
            for w in indeks[znak]:
                n = wyrazy[w]
                if any(z not in mapa and z != znak and ord(z) >= 0x80 for z in w):
                    continue
                # Liczy się tylko wyraz, w którym stoi odczytywany znak — reszta ciągu dawałaby punkty każdemu.
                for kand in KANDYDACI:
                    jawny = "".join(kand if z == znak else mapa.get(z, z) for z in w)
                    wynik[kand] += n * sum(1 for m in RX_SLOWO.finditer(jawny) if len(m.group(0)) > 1
                                           and any(m.start() <= i < m.end() for i, z in enumerate(w) if z == znak)
                                           and m.group(0).lower() in slowa)
            ranking = wynik.most_common(2)
            if ranking and ranking[0][1] >= 10 and (len(ranking) == 1 or ranking[0][1] >= 2 * ranking[1][1]):
                litera = ranking[0][0]
                if litera.isalpha():
                    # Wielka litera, gdy w wyrazach z tym znakiem pozostałe litery są w większości wielkie (wersaliki)
                    # albo gdy znak stoi niemal zawsze na początku wyrazu („^ƚĂƌŽƐƚĂ” = „Starosta”).
                    wielkie = sum(wyrazy[w] * sum(1 for z in w if z in mapa and mapa[z].isupper()) for w in indeks[znak])
                    male = sum(wyrazy[w] * sum(1 for z in w if z in mapa and mapa[z].islower()) for w in indeks[znak])
                    na_poczatku = sum(wyrazy[w] for w in indeks[znak] if w[0] == znak and len(w) > 1)
                    wszystkie = sum(wyrazy[w] for w in indeks[znak] if len(w) > 1)
                    if wielkie > male or (wszystkie and na_poczatku >= 0.9 * wszystkie):
                        litera = litera.upper()
                mapa[znak] = litera
                zmiana = True
    return mapa


def ucz_wielkie(wyrazy: Counter, slowa: dict[str, int], mapa: dict[str, str]) -> dict[str, str]:
    """Wielkie litery kroju mają numery glifów z zakresu ASCII („^ƚĂƌŽƐƚĂ” = „Starosta”, „dĞŶ” = „Ten”) — ustalane
    tylko na początku wyrazu szyfru, gdy reszta wyrazu jest już odczytana."""
    wynik = defaultdict(Counter)
    for w, n in wyrazy.items():
        if len(w) < 3 or ord(w[0]) >= 0x80 or not all(z in mapa for z in w[1:]) or not RX_SZYFR.search(w[1:]):
            continue
        reszta = "".join(mapa[z] for z in w[1:])
        for kand in "AĄBCĆDEĘFGHIJKLŁMNŃOÓPRSŚTUWZŹŻ":
            if (kand + reszta).lower() in slowa or RX_SLOWO.match(kand + reszta) and \
                    RX_SLOWO.match(kand + reszta).group(0).lower() in slowa:
                wynik[w[0]][kand] += n
    wielkie = {}
    for znak, licz in wynik.items():
        ranking = licz.most_common(2)
        if ranking[0][1] >= 10 and (len(ranking) == 1 or ranking[0][1] >= 2 * ranking[1][1]):
            wielkie[znak] = ranking[0][0]
    return wielkie


def wyrazy_szyfru(tekst: str) -> list[str]:
    """Wyrazy szyfru do nauki mapy — dzielone także na odstępie szyfru (\x03)."""
    return [w for t in RX_TOKEN.findall(tekst) if RX_SZYFR.search(t) for w in t.split("\x03") if w]


WIELKIE: dict[str, str] = {}


def odczytaj(tok: str, mapa: dict[str, str], stat: Counter, slowa: dict[str, int] | None = None) -> str:
    if not RX_SZYFR.search(tok):
        return tok
    if all(z in mapa or ord(z) < 0x80 for z in tok):
        stat["odczytane"] += 1
        # glif wielkiej litery (zakres ASCII) — tylko na początku wyrazu szyfru (początek ciągu albo po odstępie \x03)
        jawny = "".join(WIELKIE[z] if z in WIELKIE and (i == 0 or tok[i - 1] == "\x03") and i + 1 < len(tok)
                        and ord(tok[i + 1]) >= 0x80 else mapa.get(z, z) for i, z in enumerate(tok))
        return jawny
    stat["nieodczytane"] += 1
    return tok


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--slownik", type=Path, help="plik JSON ze słownikiem (zapisany przy pierwszym biegu, wczytany przy kolejnych)")
    w = a.parse_args()
    if w.slownik and w.slownik.exists():
        slowa = json.loads(w.slownik.read_text(encoding="utf-8"))
    else:
        with psycopg.connect(DSN) as c:
            slowa = n102.slownik(c)
        if w.slownik:
            w.slownik.write_text(json.dumps(slowa, ensure_ascii=False), encoding="utf-8")
    print(f"słownik: {len(slowa)} słów", flush=True)
    # rg kończy się kodem 1, gdy nic nie znajdzie — to nie błąd
    kandydaci = subprocess.run([RG, "-l", "Ɛŝħ|ĚŶŝĂ|ŐŵŝŶǇ|ƚǇŵ|ƉŽǁ", str(AKTY)], capture_output=True, text=True,
                               check=False).stdout.split()
    teksty = {}
    wyrazy = Counter()
    for p in kandydaci:
        t = Path(p).read_text(encoding="utf-8")
        ws = wyrazy_szyfru(t)
        if len(ws) > 20:
            teksty[Path(p)] = t
            wyrazy.update(ws)
    print(f"plików z szyfrem: {len(teksty)}; wyrazów szyfru: {sum(wyrazy.values())} ({len(wyrazy)} różnych)", flush=True)
    mapa = ucz(wyrazy, slowa, mapa_z_pewnych())
    WIELKIE.update({z: w for z, w in ucz_wielkie(wyrazy, slowa, mapa).items() if w != z.upper()})
    print(f"wielkie litery (glify ASCII na początku wyrazu): {WIELKIE}", flush=True)
    EW.joinpath("SZYFR-KROJU-MAPA-20260919.tsv").write_text(
        "znak\tkod\todczyt\n" + "".join(f"{z}\tU+{ord(z):04X}\t{j}\n" for z, j in sorted(mapa.items(), key=lambda x: ord(x[0]))),
        encoding="utf-8")
    print(f"mapa: {len(mapa)} znaków", flush=True)
    with EW.joinpath("SZYFR-KROJU-MAPA-20260919.tsv").open("a", encoding="utf-8") as f:
        f.writelines(f"{z}\tU+{ord(z):04X}\t{j} (tylko na początku wyrazu)\n" for z, j in sorted(WIELKIE.items()))
    liczby, wykaz, zmienione = Counter(), [], []
    for sciezka, tekst in sorted(teksty.items()):
        stat = Counter()
        nowy = RX_TOKEN.sub(lambda m, stat=stat: odczytaj(m.group(0), mapa, stat, slowa), tekst)
        razem = stat["odczytane"] + stat["nieodczytane"]
        udzial = stat["odczytane"] / razem if razem else 0.0
        wykaz.append(f"{sciezka.relative_to(KORZEN)}\t{razem}\t{stat['odczytane']}\t{udzial:.3f}")
        if udzial < 0.7:
            liczby["poniżej 70 % — bez zmian"] += 1
            continue
        liczby["plików"] += 1
        liczby["wyrazów odczytanych"] += stat["odczytane"]
        if w.wykonaj:
            cel = KWARANTANNA / sciezka.relative_to(AKTY)
            cel.parent.mkdir(parents=True, exist_ok=True)
            if not cel.exists():
                os.rename(sciezka, cel)
            sciezka.write_text(nowy, encoding="utf-8")
            zmienione.append(str(sciezka.relative_to(KORZEN)))
    print(dict(liczby))
    EW.joinpath("SZYFR-KROJU-20260919.tsv").write_text(
        "plik\twyrazow_szyfru\todczytanych\tudzial\n" + "".join(f"{x}\n" for x in wykaz), encoding="utf-8")
    if w.wykonaj:
        EW.joinpath("SZYFR-KROJU-20260919.zmienione.txt").write_text("".join(f"{x}\n" for x in zmienione),
                                                                      encoding="utf-8")
        print(f"zapisano: {len(zmienione)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
