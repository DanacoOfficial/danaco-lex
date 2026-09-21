#!/usr/bin/env python3
"""Dzienniki wojewódzkie: ten sam plik pod nazwą kilku pozycji jednego zeszytu — każda pozycja wycięta z niego.

Próba naprawy 108 (19.09.2026) trafiła na `DzUrzWoj-lubuskie_2011_76-1437.txt` z całym zeszytem nr 76 (412 tys.
znaków, spis treści i 46 pozycji); te same bajty stały pod nazwą każdej z 46 pozycji. Przegląd składu: 8 043 grupy
plików o identycznej treści w obrębie jednego zeszytu (28 862 pliki, głównie 1999–2011) — od dwóch krótkich pozycji
ze wspólnej strony po całe zeszyty. Pobieranie wzięło plik strony albo zeszytu zamiast pliku pozycji.

Większość takich plików to strony w układzie dwuszpaltowym (pdftotext -layout: w jednym wierszu lewa i prawa szpalta,
często dwóch różnych aktów). Strona dwuszpaltowa wraca najpierw do kolejności czytania: rynna to kolumna w środkowej
części strony (40–60 % szerokości), najmniej zajęta, przy której co najmniej 30 % wierszy ma tekst po obu stronach,
a obie szpalty to proza (średnio co najmniej 20 znaków, prawa nie zaczyna się w większości od cyfry, co najmniej 80 %
znaków to litery albo co najmniej 60 % i po dwa przeniesienia wyrazu w każdej szpalcie — tabele zostają);
wiersze przez całą szerokość (nagłówek strony, tytuł) stoją na swoim miejscu, między nimi najpierw lewa szpalta,
potem prawa. Strona bez takiej rynny zostaje bez zmian. Wycinek, w którym nadal ponad 20 % wierszy ma dwie szpalty,
nie jest zapisywany.

Nagłówek pozycji bywa rozstrzelony („3    6   0” — podlaskie 2009): wiersz z samych cyfr rozdzielonych spacjami,
który po ściśnięciu daje numer jednej z pozycji grupy (albo do pięciu dalej), jest przed cięciem ściskany do numeru.

Cięcie wedle znaczników wydawcy, regułami naprawy 64 (`wytnij`): nagłówek pozycji to jej numer w wierszu (albo
w dwóch kolejnych), po którym stoi rodzaj aktu; pozycja kończy się przed nagłówkiem następnej (do pięciu dalej) albo
na stopce zeszytu; nie tnie się, gdy nagłówek nie jest jednoznaczny albo w wycinku stoi nagłówek innej pozycji.
Wycinek musi nieść treść (`ma_tresc` naprawy 109: co najmniej 200 znaków i znamię treści albo 400 znaków — inaczej
to sam nagłówek i tytuł, a treść stoi gdzie indziej) i być krótszy od pliku wspólnego. Pozycje, których nie udało się wyciąć,
zostają ze wspólnym plikiem (wykaz). Stary plik do `zrodla/kwarantanna/2026-09-19-wspolne-pliki-dzurzwoj/<woj>/<rok>/`,
wpis do `ewidencja/akty/POCHODZENIE-v2.tsv`, wykaz grup `ewidencja/akty/DzUrzWoj/WSPOLNE-PLIKI-20260919.tsv`,
nazwy zmienionych plików `ewidencja/akty/DzUrzWoj/WSPOLNE-PLIKI-20260919.zmienione.txt`. Bazę wyrównują potem
naprawy 86 (akty miejscowe) i 108 (akty nadzoru).

    python-lex baza/naprawy/113_wspolne_pliki_dzurzwoj.py [--wykonaj] [--tura=-tura2]
    python-lex baza/naprawy/113_wspolne_pliki_dzurzwoj.py --popraw [--wykonaj]   # pliki pierwszego biegu od nowa
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzWoj"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-wspolne-pliki-dzurzwoj"
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
WYKAZ = ROBOCZE / "akty" / "DzUrzWoj" / "WSPOLNE-PLIKI-20260919.tsv"
ZMIENIONE = ROBOCZE / "akty" / "DzUrzWoj" / "WSPOLNE-PLIKI-20260919.zmienione.txt"
RX = re.compile(r"^DzUrzWoj-(.+)_(\d{4})_(\d+)-(\d+)\.txt$")
RX_ROZSTRZELONY = re.compile(r"^([ \t]*)(\d(?:[ \t]{1,6}\d){1,4})[ \t]*$", re.MULTILINE)
RX_PRZENIESIENIE = re.compile(r"[a-ząćęłńóśźż]-$")
RX_DWIE_SZPALTY = re.compile(r"\S {6,}\S")
# Nagłówek strony dziennika: „Dziennik Urzędowy … Nr 161 … 7936 … Poz. 3326, 3327”.
RX_NAGLOWEK_STRONY = re.compile(r"Poz\.\s*\d|Dziennik\s+(?:Urz|Ustaw)|Monitor\s+Polski|—\s*\d+\s*—|-\s+\d+\s+-")
_spec = importlib.util.spec_from_file_location("n64", Path(__file__).with_name("64_pozycje_z_zeszytu.py"))
n64 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n64)
_spec = importlib.util.spec_from_file_location("n109", Path(__file__).with_name("109_wspolne_strony_dzu_mp.py"))
n109 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n109)


def rynna(wiersze: list[str]) -> int | None:
    tresc = [w for w in wiersze if w.strip()]
    if len(tresc) < 8:
        return None
    szer = max(len(w) for w in tresc)
    najlepsza, wynik = None, -1.0
    for c in range(int(szer * 0.4), int(szer * 0.6) + 1):
        zajete = sum(1 for w in tresc if len(w) > c and w[c] != " ")
        obie = sum(1 for w in tresc if w[:c].strip() and w[c:].strip())
        if obie - 4 * zajete > wynik:
            najlepsza, wynik = c, obie - 4 * zajete
    if najlepsza is None:
        return None
    c = najlepsza
    zajete = sum(1 for w in tresc if len(w) > c and w[c] != " ")
    obie = [w for w in tresc if w[:c].strip() and w[c:].strip()]
    if len(obie) < max(8, 0.3 * len(tresc)) or zajete > 0.15 * len(tresc):
        return None
    lewe, prawe = [w[:c].strip() for w in obie], [w[c:].strip() for w in obie]
    if sum(map(len, lewe)) / len(obie) < 20 or sum(map(len, prawe)) / len(obie) < 20 \
            or sum(1 for x in prawe if x[:1].isdigit()) > 0.5 * len(obie):
        return None
    # Proza w obu szpaltach: co najmniej 80 % znaków (bez spacji) to litery, albo co najmniej 60 % i w każdej szpalcie
    # co najmniej dwa przeniesienia wyrazu na końcu wiersza (szpalta justowana — cytaty z Dz.U. obniżają udział liter).
    # Tabela (budżet, wykaz zadań) ma kolumny liczb i kresek i nie przenosi wyrazów — jej rynna nie dzieli szpalt.
    litery = min(udzial_liter(lewe), udzial_liter(prawe))
    przeniesien = min(sum(1 for x in lewe if RX_PRZENIESIENIE.search(x)), sum(1 for x in prawe if RX_PRZENIESIENIE.search(x)))
    if litery < 0.6 or (litery < 0.8 and przeniesien < 2):
        return None
    return c


def udzial_liter(wiersze: list[str]) -> float:
    znaki = "".join(wiersze).replace(" ", "")
    return sum(1 for z in znaki if z.isalpha()) / len(znaki) if znaki else 0.0


def przechodzi(w: str, c: int) -> bool:
    """Wiersz przez całą szerokość: tekst po obu stronach rynny, a w miejscu rynny litera albo jedna spacja."""
    if len(w) <= c or not w[:c].strip() or not w[c:].strip():
        return False
    if w[c] != " ":
        return w[c - 1] != " " or (len(w) > c + 1 and w[c + 1] != " ")
    lewo, prawo = c, c
    while lewo > 0 and w[lewo - 1] == " ":
        lewo -= 1
    while prawo < len(w) and w[prawo] == " ":
        prawo += 1
    return prawo - lewo < 2


def rozszpaltuj(tekst: str) -> tuple[str, int]:
    """Strony dwuszpaltowe (strony dzieli \\f) w kolejności czytania; zwraca tekst i liczbę zmienionych stron."""
    strony, zmienione = [], 0
    for strona in tekst.split("\f"):
        wiersze = strona.split("\n")
        c = rynna(wiersze)
        if c is None:
            strony.append(strona)
            continue
        zmienione += 1
        wynik, lewa, prawa = [], [], []
        pierwsze = [i for i, w in enumerate(wiersze) if w.strip()][:3]
        naglowek = {i for i in pierwsze if RX_NAGLOWEK_STRONY.search(wiersze[i])}
        for i, w in enumerate(wiersze):
            if i in naglowek or przechodzi(w, c):
                wynik.extend(lewa + prawa)
                lewa, prawa = [], []
                wynik.append(w.strip())
                continue
            lewy, prawy = w[:c].strip(), w[c:].strip()
            if lewy or not prawy:
                lewa.append(lewy)
            if prawy:
                prawa.append(prawy)
        wynik.extend(lewa + prawa)
        strony.append("\n".join(wynik))
    return "\f".join(strony), zmienione


def scisnij_naglowki(tekst: str, numery: set[int]) -> str:
    """Rozstrzelony numer pozycji („3    6   0”) → „360”, tylko dla numerów z podanego zbioru."""
    def zamien(m: re.Match) -> str:
        n = re.sub(r"\s", "", m.group(2))
        return m.group(1) + n if int(n) in numery else m.group(0)
    return RX_ROZSTRZELONY.sub(zamien, tekst)


def grupy() -> list[list[tuple[int, Path]]]:
    """Pliki jednego zeszytu (woj, rok, nr) o identycznej treści — najpierw po rozmiarze, potem po MD5."""
    wg_rozmiaru = defaultdict(list)
    for woj in os.scandir(SKLAD):
        if not woj.is_dir():
            continue
        for rok in os.scandir(woj.path):
            if not rok.is_dir():
                continue
            for p in os.scandir(rok.path):
                m = RX.match(p.name)
                if m:
                    wg_rozmiaru[(m[1], m[2], m[3], p.stat().st_size)].append((int(m[4]), Path(p.path)))
    wynik = []
    for pliki in wg_rozmiaru.values():
        if len(pliki) < 2:
            continue
        wg_md5 = defaultdict(list)
        for poz, sciezka in pliki:
            wg_md5[hashlib.md5(sciezka.read_bytes()).hexdigest()].append((poz, sciezka))
        wynik.extend(sorted(g) for g in wg_md5.values() if len(g) >= 2)
    return sorted(wynik, key=lambda g: str(g[0][1]))


def potnij(pozycje: list[int], wspolny: str) -> tuple[dict[int, tuple[str | None, str]], int]:
    """Wycinek (albo None i powód) dla każdej pozycji z pliku wspólnego; druga wartość — stron rozszpaltowanych."""
    numery = {p + k for p in pozycje for k in range(-5, 6)}
    czytany, stron = rozszpaltuj(scisnij_naglowki(wspolny, numery))
    wynik = {}
    for poz in pozycje:
        wycinek, powod = n64.wytnij(czytany, poz)
        if wycinek is not None and not (100 <= len(wycinek) < len(wspolny)):
            wycinek, powod = None, "wycinek pusty albo cały plik"
        if wycinek is not None:
            niepuste = [x for x in wycinek.split("\n") if x.strip()]
            if sum(1 for x in niepuste if RX_DWIE_SZPALTY.search(x.strip())) > 0.2 * len(niepuste):
                wycinek, powod = None, "dwie szpalty w wycinku"
        if wycinek is not None and not n109.ma_tresc(wycinek):
            wycinek, powod = None, "wycinek bez treści (sam nagłówek i tytuł)"
        wynik[poz] = (wycinek, powod)
    return wynik, stron


def popraw(wykonaj: bool, teraz: str) -> int:
    """Pliki pocięte pierwszym biegiem (19.09.2026 ok. 15:40) liczone od nowa z oryginału w kwarantannie — po
    zaostrzeniu rozpoznania szpalt (tabela budżetu brana była za dwie szpalty i jej kolumny szły jedna po drugiej)
    i po ściśnięciu rozstrzelonych nagłówków. Gdy nowy wycinek jest inny — zapis; gdy pozycji nie da się już wyciąć —
    wraca plik wspólny (oryginał)."""
    grupy_k = defaultdict(list)
    for sciezka in KWARANTANNA.rglob("*.txt"):
        m = RX.match(sciezka.name)
        if m:
            grupy_k[(m[1], m[2], m[3], hashlib.md5(sciezka.read_bytes()).hexdigest())].append((int(m[4]), sciezka))
    liczby, zmienione = Counter(), []
    with POCHODZENIE.open("a", encoding="utf-8") as poch:
        for oryginaly in grupy_k.values():
            wspolny = oryginaly[0][1].read_text(encoding="utf-8")
            wyciete, _ = potnij([p for p, _ in oryginaly], wspolny)
            for poz, oryginal in oryginaly:
                sciezka = SKLAD / oryginal.relative_to(KWARANTANNA)
                wycinek, powod = wyciete[poz]
                nowy = wycinek if wycinek is not None else wspolny
                if sciezka.exists() and sciezka.read_text(encoding="utf-8") == nowy:
                    liczby["bez zmian"] += 1
                    continue
                liczby["nowy wycinek" if wycinek is not None else f"przywrócony plik wspólny: {powod[:40]}"] += 1
                if wykonaj:
                    sciezka.write_text(nowy, encoding="utf-8")
                    zmienione.append(sciezka.name)
                    poch.write(f"{sciezka.name}\tDzUrzWoj\t{sciezka.relative_to(KORZEN)}\t{oryginal.relative_to(KORZEN)}"
                               f"\t113_wspolne_pliki_dzurzwoj --popraw\t{teraz}\t"
                               + ("ciecie-wedle-naglowkow\tpozycja wycięta ponownie (tabela nie jest układem dwuszpaltowym)"
                                  if wycinek is not None else f"przywrocenie\tplik wspólny wraca: {powod}") + "\n")
    print(dict(liczby))
    if wykonaj:
        ZMIENIONE.with_name(ZMIENIONE.name.replace(".zmienione", "-poprawka.zmienione")).write_text(
            "".join(f"{x}\n" for x in zmienione), encoding="utf-8")
    return 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--tura", default="", help="przyrostek nazw wykazów przy kolejnym biegu (np. -tura2)")
    a.add_argument("--proba", type=Path, help="katalog na wycinki co setnej grupy — do przejrzenia przed --wykonaj")
    a.add_argument("--popraw", action="store_true", help="pliki pierwszego biegu od nowa z oryginałów w kwarantannie")
    w = a.parse_args()
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if w.popraw:
        return popraw(w.wykonaj, teraz)
    liczby, wykaz, zmienione = Counter(), [], []
    wszystkie = grupy()
    print(f"grup: {len(wszystkie)}; plików: {sum(map(len, wszystkie))}", flush=True)
    for nr_grupy, grupa in enumerate(wszystkie):
        wspolny = grupa[0][1].read_text(encoding="utf-8")
        wyciete, stron = potnij([p for p, _ in grupa], wspolny)
        liczby["grup ze stronami dwuszpaltowymi"] += bool(stron)
        wyniki = {}
        for poz, sciezka in grupa:
            wycinek, powod = wyciete[poz]
            liczby[powod.split(" ")[0] if wycinek is None else "wycięta"] += 1
            wykaz.append(f"{sciezka.name}\t{len(grupa)}\t{len(wspolny)}\t{'wycięta' if wycinek else powod}")
            if wycinek:
                wyniki[poz] = (sciezka, wycinek)
                if w.proba and nr_grupy % 100 == 0:
                    w.proba.mkdir(parents=True, exist_ok=True)
                    (w.proba / sciezka.name).write_text(wycinek, encoding="utf-8")
        if not w.wykonaj or not wyniki:
            continue
        pierwsza = next(iter(wyniki.values()))[0]
        zrodlo = (KWARANTANNA / pierwsza.relative_to(SKLAD)).relative_to(KORZEN)
        with POCHODZENIE.open("a", encoding="utf-8") as poch:
            for poz, (sciezka, wycinek) in wyniki.items():
                cel = KWARANTANNA / sciezka.relative_to(SKLAD)
                cel.parent.mkdir(parents=True, exist_ok=True)
                if not cel.exists():
                    os.rename(sciezka, cel)
                sciezka.write_text(wycinek, encoding="utf-8")
                zmienione.append(sciezka.name)
                poch.write(f"{sciezka.name}\tDzUrzWoj\t{sciezka.relative_to(KORZEN)}\t{zrodlo}"
                           f" (plik wspólny {len(grupa)} pozycji)\t113_wspolne_pliki_dzurzwoj\t{teraz}"
                           f"\tciecie-wedle-naglowkow\tpozycja {poz} wycięta z pliku wspólnego\n")
    print(dict(liczby))
    if w.wykonaj:
        wykaz_plik = WYKAZ.with_name(WYKAZ.stem + w.tura + WYKAZ.suffix)
        zmienione_plik = ZMIENIONE.with_name(ZMIENIONE.name.replace(".zmienione", w.tura + ".zmienione"))
        wykaz_plik.write_text("plik\tpozycji_w_grupie\tznakow_wspolnego\twynik\n" + "".join(f"{x}\n" for x in wykaz),
                         encoding="utf-8")
        zmienione_plik.write_text("".join(f"{x}\n" for x in zmienione), encoding="utf-8")
        print(f"zapisano: {len(zmienione)}; wykaz: {wykaz_plik}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
