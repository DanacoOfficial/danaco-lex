#!/usr/bin/env python3
"""Pamięć tłumaczeniowa przekładów ręcznych (sesja Claude): szkic z powtarzalnych wierszy, reszta ręcznie.

Orzeczenia ETPCz przeciwko Polsce mają dużo stałych formuł (ugody, decyzje zabużańskie, skład,
pouczenia). Wiersz oryginału, który już raz przełożono ręcznie, dostaje ten sam przekład; daty
i liczby w wierszu podstawia się w polskiej postaci. Pamięć buduje się wyłącznie z wcześniejszych
przekładów ręcznych (`tlumaczenia/reczne/*.pl.txt`) zestawionych wiersz w wiersz z oryginałem.
Wiersz z rodzajem gramatycznym skarżącego („skarżący/skarżąca”, „jego/jej”) przechodzi tylko
do dokumentu o tym samym rodzaju.

    python-lex baza/tlumaczenie/pamiec_reczna.py szkic --n 6      # szkice kolejnych dokumentów
    python-lex baza/tlumaczenie/pamiec_reczna.py scal --plik UZUP  # wiersze dopisane ręcznie → .pl.txt

Szkic: `reczne/<ścieżka>.szkic.txt`, wiersz nieprzełożony ma postać `⟦nr⟧ tekst oryginału`.
Plik uzupełnień: nagłówek `### <ścieżka w bibliotece>`, pod nim wiersze `nr| przekład`.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp

RECZNE = pody.KATALOG / "reczne"
KOLEJKA = pody.KATALOG / "RECZNE-KOLEJKA-2.tsv"
ZNACZNIK = "\nTreść oryginalna ("

MIESIACE_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"]
MIESIACE_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
               "septembre", "octobre", "novembre", "décembre"]
MIESIACE_PL = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
               "września", "października", "listopada", "grudnia"]
W_DATA_OBCA = re.compile(r"\b(\d{1,2})(?:er)? (" + "|".join(MIESIACE_EN + MIESIACE_FR) + r") (\d{4})\b")
W_DATA_PL = re.compile(r"\b(\d{1,2}) (" + "|".join(MIESIACE_PL) + r") (\d{4}) r\.")
W_LICZBA_OBCA = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:[/.]\d+)*")
W_LICZBA_PL = re.compile(r"\d{1,3}(?: \d{3})+(?:,\d+)?|\d+(?:[/.,]\d+)*")
W_RODZAJ = re.compile(r"\b(skarżąc\w*|urodził\w*|mieszkał\w*|zmarł\w*|jego|jej|go|ją|niego|niej|nim|nią|"
                      r"pan|pani|panu|pana|panią|obywatel\w*|wniósł|wniosła|wnieśli|zarzucił\w*|"
                      r"poinformował\w*|złożył\w*|reprezentował\w*|był|była|byli|został\w*|"
                      r"przyjmuję|zrzekam|oświadczam|jego|swoj\w*|mu|jemu)\b", re.IGNORECASE)


def rodzaj(tekst: str) -> str:
    """Rodzaj skarżącego z oryginału: m, ż, mn (kilku skarżących) albo ? (nie wiadomo)."""
    p = tekst[:3000]
    if re.search(r"\b(The applicants|Les requérants|les requérants)\b", p) or re.search(
            r"^(?:by|présentée par|introduite par) .+ (?:and Others|et autres)\s*$", p, re.MULTILINE):
        return "mn"
    if re.search(r"(applicant|lodged by|introduced by|brought by),? (Ms|Mrs|Miss)\b|requérante|par Mme\b", p):
        return "ż"
    if re.search(r"(applicant|lodged by|introduced by|brought by),? (Mr|Mr\.)\b|requérant,? M\.|par M\.", p):
        return "m"
    imie = re.search(r"^(?:by|présentée par|introduite par) ([A-ZŁŚŻŹĆŃÓ][a-ząćęłńóśźż]+) ", p, re.MULTILINE)
    if imie:
        return "ż" if imie.group(1).endswith("a") and imie.group(1) not in ("Kuba", "Barnaba", "Bonawentura") else "m"
    she = len(re.findall(r"\b(she|her)\b", tekst[:20000]))
    he = len(re.findall(r"\b(he|his|him)\b", tekst[:20000]))
    return "ż" if she > 2 * he else "m" if he > 2 * she else "?"


def rodzaj_pl(tekst: str) -> str:
    """Rodzaj skarżącego z przekładu polskiego — tam jest jawny."""
    z = len(re.findall(r"\bskarżąc(a|ej|ą)\b", tekst, re.IGNORECASE))
    m = len(re.findall(r"\bskarżąc(ego|emu|ym)\b|\bSkarżący, pan\b", tekst, re.IGNORECASE))
    mn = len(re.findall(r"\bskarżąc(ych|ymi)\b|\bSkarżący zarzucili\b", tekst, re.IGNORECASE))
    if mn > max(z, m):
        return "mn"
    return "ż" if z > 2 * m else "m" if m > 2 * z else "?"


def liczba_pl(zeton: str) -> str:
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", zeton):
        cala, _, ulamek = zeton.partition(".")
        return cala.replace(",", " ") + ("," + ulamek if ulamek else "")
    return zeton


def norm_liczba(zeton: str) -> str:
    return re.sub(r"[ ,.](?=\d{3}\b)", "", zeton).replace(",", ".")


def klucz_obcy(wiersz: str) -> tuple[str, list[tuple[str, str]]]:
    """Wiersz z datami i liczbami zamienionymi na znaczniki oraz lista wartości."""
    wartosci: list[tuple[str, str]] = []
    # Odstęp przed przecinkiem i podwojone przecinki to ślady składu HUDOC, nie treść.
    wiersz = re.sub(r",{2,}", ",", re.sub(r"\s+([,.;:)])", r"\1", re.sub(r"\(\s+", "(", wiersz)))
    wiersz = re.sub(r"\s{2,}", " ", wiersz)

    def data(m: re.Match) -> str:
        nazwa = m.group(2)
        mies = (MIESIACE_EN.index(nazwa) if nazwa in MIESIACE_EN else MIESIACE_FR.index(nazwa))
        wartosci.append(("D", f"{int(m.group(1))} {MIESIACE_PL[mies]} {m.group(3)}"))
        return "D"

    k = W_DATA_OBCA.sub(data, wiersz)

    def liczba(m: re.Match) -> str:
        wartosci.append(("N", m.group(0)))
        return "N"

    k = W_LICZBA_OBCA.sub(liczba, k)
    return k, wartosci


def szablon_pl(wiersz: str, wartosci: list[tuple[str, str]]) -> str | None:
    """Polski wiersz ze znacznikami w miejscu tych samych dat i liczb; None, gdy się nie zgadzają."""
    daty = [v for t, v in wartosci if t == "D"]
    liczby = [norm_liczba(v) for t, v in wartosci if t == "N"]
    znal_daty = [f"{int(m.group(1))} {m.group(2)} {m.group(3)}" for m in W_DATA_PL.finditer(wiersz)]
    if znal_daty != daty:
        return None
    s = W_DATA_PL.sub("D r.", wiersz)
    znal_liczby = [norm_liczba(m.group(0)) for m in W_LICZBA_PL.finditer(s)]
    if znal_liczby != liczby:
        return None
    return W_LICZBA_PL.sub("N", s)


def wypelnij(szablon: str, wartosci: list[tuple[str, str]]) -> str:
    daty = iter([v for t, v in wartosci if t == "D"])
    liczby = iter([liczba_pl(v) for t, v in wartosci if t == "N"])
    wynik = re.sub("D", lambda _m: next(daty), szablon)
    return re.sub("N", lambda _m: next(liczby), wynik)


def oryginal(sciezka: Path) -> str:
    t = sciezka.read_text(encoding="utf-8")
    i = t.find(ZNACZNIK)
    if i >= 0:
        return t[t.find("):\n", i) + 3:]
    return pp.tresc_i_metryczka(sciezka)[1]


def zbuduj_pamiec() -> dict[tuple[str, str], str]:
    glosy: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for plik_pl in RECZNE.rglob("*.pl.txt"):
        wzgl = str(plik_pl.relative_to(RECZNE))[:-len(".pl.txt")] + ".txt"
        sciezka = pp.BIBLIOTEKA / wzgl
        if not sciezka.is_file():
            continue
        org = oryginal(sciezka)
        kan = org.find("\nTreść z kanału")
        if kan >= 0:
            org = org[:kan]
        w_org = [w.strip() for w in org.splitlines() if w.strip()]
        w_pl = [w.strip() for w in plik_pl.read_text(encoding="utf-8").splitlines() if w.strip()]
        if len(w_org) != len(w_pl):
            continue
        r = rodzaj_pl("\n".join(w_pl))
        for a, b in zip(w_org, w_pl):
            k, wart = klucz_obcy(a)
            sz = szablon_pl(b, wart)
            if sz is None:
                continue
            if not wart and not 0.5 <= len(b) / max(len(a), 1) <= 2.6:
                continue
            if W_RODZAJ.search(b):
                if r == "?":
                    continue
                glosy[(k, r)][sz] += 1
            else:
                glosy[(k, "*")][sz] += 1
    return {k: c.most_common(1)[0][0] for k, c in glosy.items()}


def szkic(n: int, lista: Path | None = None) -> None:
    """Szkice kolejnych dokumentów z kolejki albo z wykazu (wykaz: także dokumenty z wadliwym przekładem)."""
    pamiec = zbuduj_pamiec()
    zrodlo = lista or KOLEJKA
    kolejka = [w.split("\t")[0] for w in zrodlo.read_text(encoding="utf-8").splitlines() if w.strip()]
    zrobione = 0
    for wzgl in kolejka:
        if zrobione >= n:
            break
        sciezka = pp.BIBLIOTEKA / wzgl
        cel = RECZNE / (wzgl[:-4] + ".pl.txt")
        szk = RECZNE / (wzgl[:-4] + ".szkic.txt")
        if cel.exists() or not sciezka.is_file() or (lista is None and ZNACZNIK in sciezka.read_text(encoding="utf-8")):
            continue
        org = oryginal(sciezka).strip("\n")
        r = rodzaj(org)
        wyjscie, brakujace = [], []
        for nr, wiersz in enumerate(org.splitlines()):
            s = wiersz.strip()
            if not s:
                wyjscie.append("")
                continue
            k, wart = klucz_obcy(s)
            sz = (pamiec.get((k, r)) if r != "?" else None) or pamiec.get((k, "*"))
            if sz is not None:
                wyjscie.append(wypelnij(sz, wart))
            else:
                wyjscie.append(f"⟦{nr}⟧ {s}")
                brakujace.append(f"{nr}| {s}")
        szk.parent.mkdir(parents=True, exist_ok=True)
        szk.write_text("\n".join(wyjscie) + "\n", encoding="utf-8")
        z_pamieci = sum(1 for w in wyjscie if w and not w.startswith("⟦"))
        print(f"### {wzgl}\n# rodzaj {r}; z pamięci {z_pamieci}, do przekładu {len(brakujace)}")
        print("\n".join(brakujace))
        zrobione += 1


def scal(plik: Path) -> int:
    bloki: dict[str, dict[int, str]] = {}
    biezacy = None
    for wiersz in plik.read_text(encoding="utf-8").splitlines():
        if wiersz.startswith("### "):
            biezacy = wiersz[4:].strip()
            bloki[biezacy] = {}
        elif biezacy and re.match(r"^\d+\| ", wiersz):
            nr, _, tekst = wiersz.partition("| ")
            bloki[biezacy][int(nr)] = tekst
    bledy = 0
    for wzgl, uzup in bloki.items():
        szk = RECZNE / (wzgl[:-4] + ".szkic.txt")
        if not szk.exists():
            print(f"brak szkicu: {wzgl}")
            bledy += 1
            continue
        wynik, braki = [], []
        for w in szk.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^⟦(\d+)⟧ ", w)
            if m:
                nr = int(m.group(1))
                if nr in uzup:
                    wynik.append(uzup[nr])
                else:
                    braki.append(nr)
                    wynik.append(w)
            else:
                wynik.append(w)
        if braki:
            print(f"{wzgl}: brak przekładu wierszy {braki[:10]}")
            bledy += 1
            continue
        (RECZNE / (wzgl[:-4] + ".pl.txt")).write_text("\n".join(wynik).strip("\n") + "\n", encoding="utf-8")
        szk.unlink()
        print(f"gotowe: {wzgl}")
    return 1 if bledy else 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("polecenie", choices=["szkic", "scal"])
    a.add_argument("--n", type=int, default=6)
    a.add_argument("--plik", type=Path)
    a.add_argument("--lista", type=Path, help="wykaz ścieżek zamiast kolejki")
    arg = a.parse_args()
    if arg.polecenie == "szkic":
        szkic(arg.n, arg.lista)
        return 0
    return scal(arg.plik)


if __name__ == "__main__":
    raise SystemExit(main())
