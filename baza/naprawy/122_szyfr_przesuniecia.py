#!/usr/bin/env python3
"""Tekst z krojem przesuniętym o 29 znaków („5HDOL]DFMD” = „Realizacja”, „GQLD” = „dnia”, odstęp jako \\x03).

Skan składu 19.09.2026 (przy naprawie 121): ok. 2,2 tys. plików aktów — głównie dzienniki wojewódzkie małopolskie
i śląskie 2003–2011, także Dz.U. i M.P. 2011 — ma fragmenty zapisane krojem, w którym pdftotext oddaje każdy znak
przesunięty o 29 w dół tablicy: „a” jako „D”, „z” jako „]”, „P” jako „3”, odstęp jako znak sterujący \\x03, kropka
jako \\x11, cyfry jako \\x13–\\x1C. Polskie litery tego kroju wychodzą jako znaki Latin-1 („Ü”, „à”, „Þ”, „ë” …)
albo zostają polskie („wynikaMąF\\FK”). Odczyt:
  • w wierszu z co najmniej jednym znakiem sterującym przesunięcia (\\x03–\\x1F poza tabulacją) wyraz (ciąg między
    zwykłymi odstępami) jest szyfrem, gdy ma taki znak albo gdy nie ma małych liter ASCII (litery tego kroju leżą
    w \\x21–\\x5D) i nie jest zwykłym wyrazem pisanym wersalikami; wiersz jest odczytywany tylko wtedy, gdy daje
    co najmniej 2 słowa słownika (od 3 liter), 60 % odczytanych wyrazów, więcej słów niż przed odczytem i co najmniej
    70 % liter wśród odczytanych znaków (odczyt innego kroju daje ciągi cyfr i znaków „C7Q>A@H5”) — wiersze
    innego kroju (inne przesunięcie, znaki sterujące od \\x01, tabele liczb) zostają bez zmian;
  • znak szyfru z przedziału \\x03–\\x5D (poza zwykłym odstępem) → znak o 29 dalej; znaki Latin-1 (U+0080–U+00FF)
    w wyrazach szyfru — (inne bloki, np. cyfry kroju Calibri „ϭ”, należą do naprawy 121 i zostają); znak dostaje
    literę przy co najmniej 50 trafieniach, trzy razy więcej niż drugi kandydat, i gdy w 30 % wystąpień stoi między
    literami (ramki tabel i ozdobniki nie są literami)
    wedle mapy wyznaczonej słownikiem jak w naprawie 121 (kandydat, przy którym najwięcej wyrazów staje się
    słowami; co najmniej 10 trafień i dwa razy więcej niż drugi kandydat);
  • plik jest zapisywany, gdy co najmniej 60 % odczytanych wyrazów to słowa słownika.
Stary plik do `zrodla/kwarantanna/2026-09-19-szyfr-przesuniecia/` (ścieżka jak pod `zrodla/akty/`), mapa do
`ewidencja/akty/SZYFR-PRZESUNIECIA-MAPA-20260919.tsv`, wykaz `ewidencja/akty/SZYFR-PRZESUNIECIA-20260919.tsv`,
ścieżki zmienionych `…/SZYFR-PRZESUNIECIA-20260919.zmienione.txt` (bazę wyrównują naprawy 85, 86 i 104).

    python-lex baza/naprawy/122_szyfr_przesuniecia.py [--wykonaj] [--slownik PLIK]
    python-lex baza/naprawy/122_szyfr_przesuniecia.py --y-na-o [--wykonaj]   # „kosztyw” → „kosztów” po odczycie
"""
from __future__ import annotations

import argparse
import importlib.util
import itertools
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
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-szyfr-przesuniecia"
EW = ROBOCZE / "akty"
RG = "/danaco/programy/narzedzia/rg"
STERUJACE = re.compile(r"[\x03-\x08\x0b\x0e-\x1f]")
PRZESUNIECIE = {chr(c): chr(c + 29) for c in range(0x03, 0x5E) if c != 0x20 and chr(c) not in "\t\n\x0c\r"}
POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
# Tylko małe litery: słownik nie odróżnia wielkości („ą” i „Ą” remisowałyby); wielkość — z sąsiednich liter.
KANDYDACI = list("ąćęłńóśźż")
# Znaki Latin-1, które bywają sobą (miękki dywiz, mikro „µg”, cudzysłowy, stopień, paragraf) — poza nauką mapy.
NIE_LITERY = set("\xadµªº«»·¨¯´¸°±×÷§¶©®¬¦¢£¤¥¡¿")
RX_SLOWO = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+")
_spec = importlib.util.spec_from_file_location("n102", Path(__file__).with_name("102_rozstrzelone_litery_krojow.py"))
n102 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n102)


def przesun(tok: str, mapa: dict[str, str]) -> str:
    return "".join(PRZESUNIECIE.get(z) or mapa.get(z) or z for z in tok)


def trafienia(tekst: str, slowa: dict[str, int]) -> int:
    return sum(1 for w in RX_SLOWO.findall(tekst) if len(w) > 1 and w.lower() in slowa)


RX_MALE = re.compile(r"[a-z]")
# Znaki spoza przesunięcia (\x00–\x02): inny krój (polskie litery jako znaki sterujące, „postanowie\x05”).
RX_INNY_KROJ = re.compile(r"[\x00-\x02]")


def jawne_znaki(tok: str) -> bool:
    """Same cyfry i znaki przestankowe ASCII, bez liter i znaków sterujących („267”, „1.291,50”, „-”, „%”)."""
    return all(0x21 <= ord(z) <= 0x7E and not z.isalpha() for z in tok)


RX_LICZBA = re.compile(r"[0-9.,:;%/()+\-]+")


def czy_szyfr(tok: str, slowa: dict[str, int], mapa: dict[str, str], w_szyfrze: bool = False) -> bool:
    """Wyraz szyfru (część ciągu między zwykłymi odstępami, rozdzielona odstępem szyfru \x03). Obok \x03 szyfrem
    jest każda część (ciąg z małymi literami ASCII albo znakami \x00–\x02 nie trafia tu wcale — patrz
    `odczyt_wiersza`). Poza sąsiedztwem \x03: liczba („267”, „99,9”, „-” w kolumnach tabeli — w szyfrze cyfry to
    \x13–\x1C) zostaje jawna; inny ciąg samych znaków ASCII bez liter jest szyfrem tylko wtedy, gdy odczyt daje
    słowo słownika od 3 liter („3/$1” = „PLAN”); wyraz ze znakiem sterującym jest szyfrem; wyraz pisany wersalikami
    — gdy nie jest słowem słownika („DZIAŁ” zostaje)."""
    if not tok:
        return False
    if w_szyfrze:
        return True
    if RX_LICZBA.fullmatch(tok):
        return False
    if jawne_znaki(tok):
        jawny = przesun(tok, mapa)
        return len(jawny) >= 3 and RX_SLOWO.fullmatch(jawny) is not None and jawny.lower() in slowa
    if STERUJACE.search(tok):
        return True
    return not (RX_SLOWO.fullmatch(tok) and tok.lower() in slowa)


def odczyt_wiersza(wiersz: str, slowa: dict[str, int], mapa: dict[str, str]) -> tuple[str, int, int] | None:
    """Wiersz po odczycie wyrazów szyfru albo None, gdy odczyt nie daje słów (inny krój, tabela liczb). Wyraz to część
    ciągu między zwykłymi odstępami rozdzielona odstępem szyfru \x03 — każda część rozstrzygana osobno."""
    czesci, wyrazow, trafionych, surowe, zmiana = [], 0, 0, 0, False
    liter = znakow = 0
    for t in wiersz.split(" "):
        # Ciąg z małymi literami ASCII albo znakami \x00–\x02 to inny krój („si\x03” = „się”, „postanowie\x05”) — cały
        # zostaje jak jest.
        if RX_MALE.search(t) or RX_INNY_KROJ.search(t):
            czesci.append(t)
            continue
        kawalki = []
        for k in t.split("\x03"):
            if czy_szyfr(k, slowa, mapa, "\x03" in t):
                jawny = przesun(k, mapa)
                znakow += sum(1 for z in jawny if not z.isspace())
                liter += sum(1 for z in jawny if z.isalpha())
                slowa_t = [x for x in RX_SLOWO.findall(jawny) if len(x) > 2]
                wyrazow += len(slowa_t)
                trafionych += sum(1 for x in slowa_t if x.lower() in slowa)
                surowe += sum(1 for x in RX_SLOWO.findall(k) if len(x) > 2 and x.lower() in slowa)
                kawalki.append(jawny)
                zmiana = zmiana or jawny != k
            else:
                kawalki.append(k)
        czesci.append(" ".join(kawalki))
        zmiana = zmiana or "\x03" in t
    # Dowód odczytu: co najmniej 2 słowa słownika (od 3 liter), 60 % odczytanych wyrazów i więcej niż przed odczytem —
    # inaczej to inny krój (inne przesunięcie), ramka albo tabela liczb i wiersz zostaje.
    if not zmiana or trafionych < 2 or trafionych < 0.6 * wyrazow or trafionych <= surowe or liter < 0.7 * znakow:
        return None
    return " ".join(czesci), wyrazow, trafionych


def wyrazy_szyfru(tekst: str, slowa: dict[str, int]) -> list[str]:
    """Wyrazy szyfru z wierszy, których odczyt daje słowa — do nauki mapy znaków Latin-1 (dzielone na \\x03)."""
    wynik = []
    for wiersz in tekst.split("\n"):
        if STERUJACE.search(wiersz) and odczyt_wiersza(wiersz, slowa, {}):
            wynik += [s for t in wiersz.split(" ") if not (RX_MALE.search(t) or RX_INNY_KROJ.search(t))
                       for s in t.split("\x03") if s and czy_szyfr(s, slowa, {}, "\x03" in t)]
    return wynik


def trafienie_w_miejscu(w: str, znak: str, kand: str, mapa: dict[str, str], slowa: dict[str, int]) -> int:
    """Czy wyraz, w którym stoi odczytywany znak, jest po podstawieniu kandydata słowem słownika (liczy się tylko
    ten wyraz — reszta ciągu dawałaby punkty każdemu kandydatowi: „si” w „si#”)."""
    jawny = przesun(w, {**mapa, znak: kand})
    miejsca = {i for i, z in enumerate(w) if z == znak}
    return sum(1 for m in RX_SLOWO.finditer(jawny)
               if len(m.group(0)) > 1 and any(m.start() <= i < m.end() for i in miejsca) and m.group(0).lower() in slowa)


def ucz(wyrazy: Counter, slowa: dict[str, int]) -> dict[str, str]:
    """Znaki spoza przesunięcia (Latin-1) w wyrazach szyfru → polska litera wedle trafień słownika."""
    mapa: dict[str, str] = {}
    obce = Counter()
    indeks = defaultdict(list)
    for w, n in wyrazy.items():
        for z in set(w):
            if z not in PRZESUNIECIE and 0x80 <= ord(z) <= 0xFF and z not in NIE_LITERY:
                obce[z] += n
                indeks[z].append(w)
    zmiana = True
    while zmiana:
        zmiana = False
        for znak, _ in obce.most_common():
            if znak in mapa:
                continue
            wynik = Counter()
            for w in indeks[znak]:
                if any(z not in PRZESUNIECIE and 0x80 <= ord(z) <= 0xFF and z not in mapa and z != znak for z in w):
                    continue
                for kand in KANDYDACI:
                    wynik[kand] += wyrazy[w] * trafienie_w_miejscu(w, znak, kand, mapa, slowa)
            ranking = wynik.most_common(2)
            # Znak musi stać głównie wewnątrz wyrazu (między literami) — ramki tabel i ozdobniki („«”, „É”) nie są
            # literami, choć przypadkiem dają „ł” w kilku wyrazach; próg: 50 trafień i trzy razy więcej niż drugi.
            wewnatrz = sum(wyrazy[w] * sum(1 for i, z in enumerate(w) if z == znak and 0 < i < len(w) - 1
                                           and przesun(w[i - 1], mapa).isalpha() and przesun(w[i + 1], mapa).isalpha())
                           for w in indeks[znak])
            wszystkie = sum(wyrazy[w] * w.count(znak) for w in indeks[znak])
            if ranking and ranking[0][1] >= 50 and (len(ranking) == 1 or ranking[0][1] >= 3 * ranking[1][1]) \
                    and wszystkie and wewnatrz >= 0.3 * wszystkie:
                litera = ranking[0][0]
                if litera.isalpha():
                    jawne = [przesun(w, mapa) for w in indeks[znak]]
                    wielkie = sum(sum(1 for z in j if z.isupper()) for j in jawne)
                    male = sum(sum(1 for z in j if z.islower()) for j in jawne)
                    na_poczatku = sum(wyrazy[w] for w in indeks[znak] if w[0] == znak and len(w) > 1)
                    wszystkie = sum(wyrazy[w] for w in indeks[znak] if len(w) > 1)
                    if wielkie > male or (wszystkie and na_poczatku >= 0.9 * wszystkie):
                        litera = litera.upper()
                mapa[znak] = litera
                zmiana = True
    return mapa


def odczytaj(tekst: str, slowa: dict[str, int], mapa: dict[str, str]) -> tuple[str, int, int]:
    """Odczyt pliku: wiersze ze znakiem sterującym przesunięcia, o ile ich odczyt daje słowa (inaczej bez zmian)."""
    wiersze, wyrazow, trafionych = [], 0, 0
    for wiersz in tekst.split("\n"):
        wynik = odczyt_wiersza(wiersz, slowa, mapa) if STERUJACE.search(wiersz) else None
        if wynik is None:
            wiersze.append(wiersz)
            continue
        nowy, w, t = wynik
        wiersze.append(nowy)
        wyrazow += w
        trafionych += t
    return "\n".join(wiersze), wyrazow, trafionych


POLSKIE_MALE = "ąćęłńóśźż"
RX_WYRAZ_EXT = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźżĀ-ſ]+")
# Wyraz szyfru kroju (naprawa 121: „ŝ” to „i”, „Đ” to „c”) — znaki spoza Latin Extended-A; taki wyraz zostaje.
RX_INNY_SZYFR = re.compile(r"[\u0180-\u02FF\u0370-\u03FF]")
RX_TOKEN = re.compile(r"\S+")


def symbole(w: str) -> list[int]:
    return [i for i, z in enumerate(w) if 0x100 <= ord(z) <= 0x17F and z not in POLSKIE]


def do_odczytu(w: str) -> bool:
    """Wyraz odczytany z przesunięcia: litery ASCII obok najwyżej tylu symboli Latin Extended-A, ile jest liter."""
    ascii_ = sum(1 for z in w if z.isascii())
    return ascii_ >= 1 and ascii_ >= len(symbole(w))


def zwykla_wielkosc(w: str) -> bool:
    """Litery ASCII wyrazu: wszystkie małe, pierwsza wielka i reszta małe, albo wszystkie wielkie („PyZ”, „kosztyW” — nie)."""
    a = [z for z in w if z.isascii() and z.isalpha()]
    return not a or all(z.islower() for z in a[1:]) or all(z.isupper() for z in a)


def wersaliki(w: str) -> bool:
    ascii_ = [z for z in w if z.isascii()]
    return len(ascii_) >= 2 and all(z.isupper() for z in ascii_)


def wielkie_symbole(wiersze: list[str]) -> set[str]:
    """Symbole stojące za wielką literą: częściej w wyrazach pisanych wersalikami niż w środku wyrazu pisanego
    małymi („ĝ”, „ĩ”, „ĉ”, „ē” — „ĝRODKI”, „BUDĩETU”; „Ğ”, „Ī”, „Ĕ” to małe „ś”, „ż”, „ń”)."""
    licz = defaultdict(Counter)
    for wiersz in wiersze:
        for tok in RX_TOKEN.findall(wiersz):
            if RX_INNY_SZYFR.search(tok):
                continue
            for w in RX_WYRAZ_EXT.findall(tok):
                if not do_odczytu(w):
                    continue
                duze = wersaliki(w)
                male = all(z.islower() for z in w if z.isascii())
                for i in symbole(w):
                    if duze:
                        licz[w[i]]["duze"] += 1
                    elif male and i > 0:
                        licz[w[i]]["male"] += 1
    return {z for z, c in licz.items() if c["duze"] > c["male"]}


def y_na_o(wiersz: str, slowa: dict[str, int], wielkie: set[str] = frozenset()) -> str:
    """Druga warstwa w wierszach odczytanych: (1) w części krojów „ó” i „y” mają ten sam kod („kosztyw”, „budynkyw”);
    (2) polskie litery bywają znakami z Latin Extended-A („Ğrodków”, „paĨdziernika”, „budĪetu”, „zadaĔ”). Wariant
    z polską literą wchodzi, gdy jest w słowniku co najmniej 10 razy częstszy od wyrazu zastanego i od każdego innego
    wariantu (słownik z treści orzeczeń ma też błędne formy: „kosztyw” 4 razy, „pażdziernika” 170); gdy wyraz zastany
    jest w słowniku co najmniej 10 razy — 100 razy częstszy. Wyraz o nieregularnej wielkości liter zostaje. Wielka litera:
    w wyrazie pisanym wersalikami oraz na początku wyrazu, gdy symbol stoi za wielką literą (`wielkie_symbole`).
    W wyrazie pisanym wersalikami małe polskie litery z pierwszej warstwy stają się wielkie („ZłOTYCH”)."""
    def popraw(m: re.Match) -> str:
        w = m.group(0)
        if not do_odczytu(w) or not zwykla_wielkosc(w):
            return w
        duze = wersaliki(w)
        miejsca = [i for i, z in enumerate(w) if z in "yY"] + symbole(w)
        if not miejsca or len(miejsca) > 3:
            return w.upper() if duze and any(z in POLSKIE_MALE for z in w) else w
        opcje = [[w[i], "ó"] if w[i] in "yY" else list(POLSKIE_MALE) for i in miejsca]
        czestosci = {}
        for kombinacja in itertools.product(*opcje):
            z = list(w)
            for i, litera in zip(miejsca, kombinacja):
                z[i] = litera
            kand = "".join(z)
            if kand != w and kand.lower() in slowa:
                czestosci[kand] = slowa[kand.lower()]
        if not czestosci:
            return w.upper() if duze and any(z in POLSKIE_MALE for z in w) else w
        ranking = sorted(czestosci.items(), key=lambda x: -x[1])
        najlepszy, ile = ranking[0]
        zastany = slowa.get(w.lower(), 0)
        drugi = max([ranking[1][1] if len(ranking) > 1 else 0, zastany])
        # Wyraz zastany obecny w słowniku co najmniej 10 razy to zwykle prawdziwe słowo („pył”, „byle”) — wariant
        # musi być wtedy 100 razy częstszy („obiektyw” 64 wobec „obiektów” 27 716).
        if ile < (100 if zastany >= 10 else 10) * max(drugi, 1):
            return w.upper() if duze and any(z in POLSKIE_MALE for z in w) else w
        if duze:
            return najlepszy.upper()
        z = list(najlepszy)
        for i in miejsca:
            if w[i] == "Y" or (i == 0 and w[i] in wielkie):
                z[i] = z[i].upper()
        return "".join(z)

    return RX_TOKEN.sub(lambda t: t.group(0) if RX_INNY_SZYFR.search(t.group(0)) else
                        RX_WYRAZ_EXT.sub(popraw, t.group(0)), wiersz)


def popraw_y(slowa: dict[str, int], wykonaj: bool) -> int:
    """Druga warstwa po odczycie: tylko wiersze zmienione przez naprawę (różne od oryginału w kwarantannie)."""
    zmienione = (EW / "SZYFR-PRZESUNIECIA-20260919.zmienione.txt").read_text(encoding="utf-8").split()
    liczby, pliki = Counter(), []
    pary = {}
    for s in zmienione:
        sciezka = KORZEN / s
        oryginal = KWARANTANNA / sciezka.relative_to(AKTY)
        if oryginal.exists():
            stare, nowe = oryginal.read_text(encoding="utf-8").split("\n"), sciezka.read_text(encoding="utf-8").split("\n")
            if len(stare) == len(nowe):
                pary[s] = (stare, nowe)
    wielkie = wielkie_symbole([n for stare, nowe in pary.values() for o, n in zip(stare, nowe) if n != o])
    print(f"symbole wielkich liter: {''.join(sorted(wielkie))}", flush=True)
    for s, (stare, nowe) in pary.items():
        sciezka = KORZEN / s
        wynik = [y_na_o(n, slowa, wielkie) if n != o else n for o, n in zip(stare, nowe)]
        zmian = sum(1 for a, b in zip(nowe, wynik) if a != b)
        if zmian:
            liczby["plików"] += 1
            liczby["wierszy"] += zmian
            pliki.append(s)
            if wykonaj:
                sciezka.write_text("\n".join(wynik), encoding="utf-8")
    print(dict(liczby))
    if wykonaj:
        # Wykaz sumuje biegi warstwy (kolejny bieg dopisuje pliki, nie gubi wcześniejszych).
        wykaz = EW / "SZYFR-PRZESUNIECIA-20260919-y-na-o.zmienione.txt"
        dawne = wykaz.read_text(encoding="utf-8").split() if wykaz.exists() else []
        wykaz.write_text("".join(f"{x}\n" for x in sorted(set(dawne) | set(pliki))), encoding="utf-8")
    return 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--y-na-o", action="store_true", help="druga warstwa: „y” → „ó” w wierszach już odczytanych")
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
    if w.y_na_o:
        return popraw_y(slowa, w.wykonaj)
    # rg kończy się kodem 1, gdy nic nie znajdzie — to nie błąd
    kandydaci = subprocess.run([RG, "-l", r"\x03", str(AKTY)], capture_output=True, text=True, check=False).stdout.split()
    teksty, wyrazy = {}, Counter()
    for p in kandydaci:
        t = Path(p).read_text(encoding="utf-8")
        ws = wyrazy_szyfru(t, slowa)
        if len(ws) >= 5:
            teksty[Path(p)] = t
            wyrazy.update(ws)
    print(f"plików z szyfrem: {len(teksty)}; wyrazów szyfru: {sum(wyrazy.values())}", flush=True)
    mapa = ucz(wyrazy, slowa)
    EW.joinpath("SZYFR-PRZESUNIECIA-MAPA-20260919.tsv").write_text(
        "znak\tkod\todczyt\n" + "".join(f"{z}\tU+{ord(z):04X}\t{j}\n" for z, j in sorted(mapa.items())), encoding="utf-8")
    print(f"mapa znaków Latin-1: {mapa}", flush=True)
    liczby, wykaz, zmienione = Counter(), [], []
    for sciezka, tekst in sorted(teksty.items()):
        nowy, wyrazow, trafionych = odczytaj(tekst, slowa, mapa)
        udzial = trafionych / wyrazow if wyrazow else 0.0
        wykaz.append(f"{sciezka.relative_to(KORZEN)}\t{wyrazow}\t{trafionych}\t{udzial:.3f}")
        if udzial < 0.6 or nowy == tekst:
            liczby["poniżej 60 % słów — bez zmian"] += 1
            continue
        liczby["plików"] += 1
        liczby["wyrazów"] += wyrazow
        if w.wykonaj:
            cel = KWARANTANNA / sciezka.relative_to(AKTY)
            cel.parent.mkdir(parents=True, exist_ok=True)
            if not cel.exists():
                os.rename(sciezka, cel)
            sciezka.write_text(nowy, encoding="utf-8")
            zmienione.append(str(sciezka.relative_to(KORZEN)))
    print(dict(liczby))
    EW.joinpath("SZYFR-PRZESUNIECIA-20260919.tsv").write_text(
        "plik\twyrazow\tslow_slownika\tudzial\n" + "".join(f"{x}\n" for x in wykaz), encoding="utf-8")
    if w.wykonaj:
        EW.joinpath("SZYFR-PRZESUNIECIA-20260919.zmienione.txt").write_text("".join(f"{x}\n" for x in zmienione),
                                                                           encoding="utf-8")
        print(f"zapisano: {len(zmienione)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
