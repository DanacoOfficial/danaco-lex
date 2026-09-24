"""Naprawa n150: gałąź komentarze i pismiennictwo/komentarze-zrodlowe (24.09.2026).

Zakres: zrodla_biblioteka/komentarze (komentarze do artykułów, jeden plik = jeden komentarz)
oraz zrodla_biblioteka/pismiennictwo/komentarze-zrodlowe (całe książki, z których komentarze
pocięto). Cztery wady:

1. Wpis ze spisu treści zamiast komentarza (prawo-o-prokuraturze). Treść krótsza niż 600 znaków
   z odsyłaczem do strony („[Legitymacja służbowa] … 428”) — plik zdejmowany (spis-tresci).
   Tej samej rodziny są pliki z samym nagłówkiem „Art. 115.” (po zdjęciu stopek wydawcy nie
   zostaje nic więcej) — zdejmowane tylko wtedy, gdy ten sam artykuł ma w katalogu inny plik
   z treścią (sam-naglowek).
2. Doklejony koniec książki: przypisy końcowe całej książki po kresce „-----”, bibliografia,
   literatura, wykaz orzecznictwa, skorowidz, noty o autorach, stopka ISBN/© — u komentarza do
   ostatniego artykułu książki albo jako cały plik (kawałki eksportu EPUB ze starej bazy,
   podpisane kolejnymi numerami artykułów: same przypisy, sama bibliografia, sam skorowidz).
   a) ucięcie ogona — plik zmieniany: treść do pierwszego nagłówka części końcowej; przypisy,
      do których odsyła sam komentarz (numery przyklejone do wyrazów w jego tekście), zostają
      pod kreską; blok przypisów, który jest w całości przypisami tego tekstu (np. wstęp
      książki), nie jest końcem książki i zostaje;
   b) ucięcie doklejonego początku następnego aktu (kreska, a pod nią „Ustawa z dnia …”);
   c) zdjęcie całego pliku, gdy po ucięciu nie zostaje nic albo sam nagłówek artykułu.
   Strażnik: za punktem cięcia nie może stać nagłówek artykułu („Art. N. [”, „§ N. [”,
   „Teza N”). Warunek bezstratności: ucinany (zdejmowany) tekst musi być w książkach
   w komentarze-zrodlowe — co najmniej 95 % jego sześciowyrazowych zakładek (po zdjęciu
   przeniesień wyrazów, wyrazy z samych liter, zakładki w obrębie akapitu) jest w indeksie
   książek, które zostają po (4), albo — drugi stopień — co najmniej 95 % jego wyrazów da się
   dopasować (difflib) do najbliższej książki w oknie wokół kotwicy każdego akapitu.
   Bez tego plik zostaje i trafia do wykazu. Pliki „bez-artykulu” (wstępy, całe książki)
   tylko tracą końcowy ogon, nigdy nie są zdejmowane w całości.
3. „Artykuł:” w metryczce niezgodny z pierwszym nagłówkiem artykułu w treści. Kontrola
   tożsamości zgłasza „artykul-nieobecny-w-tresci”; bieg rozróżnia: rozporządzenie pisane
   paragrafami (§ N — fałszywy alarm kontroli), komentarz zaczynający się od tezy albo tekstu
   bez nagłówka (nie wada), kawałek przypisów/końca książki (załatwia wada 2) i dopiero
   resztę: pierwszy nagłówek „Art. M” ≠ N, a „Art. N” nie pada w pierwszych 5000 znakach —
   wtedy „Artykuł:” i nazwa pliku biorą M (zbieg nazwy z tą samą treścią = kopia do zdjęcia,
   z inną treścią = wykaz).
4. Dwie wersje tej samej książki w komentarze-zrodlowe: pliki o tej samej nazwie w różnych
   podkatalogach i pary „x.txt” / „x (N).txt”; do tego (rozszerzenie zakresu) kopie linii
   orzeczniczych Legalis (rozpakowane/kierunki ↔ Uzupelnienie lex/linie orzecznicze-rozpakowane).
   Miara: zawieranie akapitami — udział zakładek wersji w akapitach obecnych w drugiej wersji
   (po zdjęciu przeniesień, żywej paginy i znaku wodnego). Zdejmowana jest tylko kopia, która
   zawiera się co do przecinka: identyczna po normalizacji (zostaje większa) oraz kopia linii
   Legalis w postaci markdown przy identycznej treści (zostaje postać z metryczką „Tytuł:”).
   Wersje EPUB i PDF tej samej książki zostają obie, choć mniejsza (EPUB) zawiera się w PDF
   w ≥ 99 % akapitów: PDF niesie spis treści ze stronami i akapity spoza EPUB (kpc 730–1217),
   a EPUB — wykazy i przypisy, z których pocięto komentarze i których PDF nie oddaje w tym
   układzie (bez EPUB ucięć z wady 2 nie da się potwierdzić w źródłach). Wypisane z miarą.

Pliku nie nadpisuje się w miejscu. Zdjęcie: os.rename do katalogu zdjętych. Zmiana: kopia
oryginału do katalogu zdjętych, nowa postać do pliku tymczasowego w katalogu zdjętych (ten sam
dysk, poza biblioteką) i os.replace. Każdy ruch ma wiersz w MANIFEST.tsv (rodzaj, ścieżka,
ścieżka_w_zdjętych, nowa_ścieżka, powód); cofnięcie = przeniesienie pliku z katalogu zdjętych
z powrotem (przy zmianie nazwy — i zdjęcie pliku pod nową ścieżką). Plik zmieniony w ostatnich
10 minutach (inny tor) jest pomijany i wypisywany.

Użycie:
    python-lex baza/naprawy/n150_komentarze.py            # próba na sucho (liczby, wykazy)
    python-lex baza/naprawy/n150_komentarze.py --wykonaj  # wykonanie
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBL = KORZEN / "zrodla_biblioteka"
KOM = BIBL / "komentarze"
ZRD = BIBL / "pismiennictwo" / "komentarze-zrodlowe"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-komentarze")
TMP = ZDJETE / ".tmp"
SWIEZE_S = 600
PROCESY = 10
PROG_ZRODLA = 0.95
PROG_DUPLIKATU = 0.99
PROG_WYROWNANIA = 0.95
K = 6

# --- wzorce ---------------------------------------------------------------------------------
W_SPIS = re.compile(r"…\s*\d{1,4}\b")
W_STOPKA_WK = re.compile(r"^(?:www\.wolterskluwer\.pl|Spis treści|\d{1,4})$")
W_SAM_NAGLOWEK = re.compile(r"^Art\.?[\s ]*\d+[a-z]*\.?$")
W_ZNACZNIK = re.compile(r"^[a-z0-9_-]*(?:epub|EPUB|_w12)[-_0-9A-Za-z]*$")
W_NAGL_KONCA = re.compile(
    r"^(?:Bibliografia|Literatura|Lite ?ratura|Wykaz orzecz ?nictwa|Wykaz literatury"
    r"|Skorowidz.{0,40}|Indeks.{0,40}|O [Aa]utorach|Noty? o [Aa]utorach|Autorzy)$")
# Noty o autorach bywają na początku książki — we wstępach („bez-artykulu”) nie są końcem.
W_NAGL_AUTOROW = re.compile(r"^(?:O [Aa]utorach|Noty? o [Aa]utorach|Autorzy)$")
# Nagłówki, które w spisie treści stoją jeden pod drugim: sąsiedztwo takiego wiersza znaczy,
# że nagłówek końca jest pozycją spisu, a nie początkiem części końcowej.
W_POZYCJA_SPISU = re.compile(
    r"^(?:Bibliografia|Literatura|Lite ?ratura|Wykaz [^\n]{0,40}|Orzecznictwo|Skorowidz.{0,40}"
    r"|Indeks.{0,40}|O [Aa]utorach|Noty? o [Aa]utorach|Autorzy|Spis treści|Wprowadzenie"
    r"|Słowo wstępne|Przedmowa|Wstęp)$")
W_STOPKA = re.compile(r"^(?:© Copyright.*|\[Ramka z tekstem Prawolubni.*|ISBN[: ].*)$")
W_KRESKA = re.compile(r"^-{20,}$")
W_PRZYPIS = re.compile(r"^(\d{1,5}) ?(?![.)\d])\S")
W_NAST_AKT = re.compile(r"^(?:USTAWA|Ustawa|ROZPORZĄDZENIE|Rozporządzenie) z dnia ")
W_NAGL_ART = re.compile(r"^(?:(?:Art\.|§)[\s ]*\d+[a-z]*\.?[\s ]*[\[(]|Teza \d+$)")
W_ODWOLANIE2 = re.compile(r"(?<=[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ)”\"’])(\d{1,4})(?=[\s.,;:)\]”\"’–-]|$)")
W_WYRAZ = re.compile(r"[a-ząćęłńóśźżäöüéß]+")
W_WYRAZ_CYFRY = re.compile(r"[0-9a-ząćęłńóśźżäöüéß]+")
W_ART_W_TRESCI = re.compile(r"(?m)^[\s ]*Art\.?[\s ]*(\d+[a-z]*)")


def swiezy(p: Path, teraz: float) -> bool:
    return teraz - p.stat().st_mtime < SWIEZE_S


def rozloz(tekst: str) -> tuple[str, str] | None:
    """Metryczka z wierszem „Treść:” i treść za nim."""
    i = tekst.find("\nTreść:")
    if i < 0:
        return None
    j = i + len("\nTreść:")
    return tekst[:j], tekst[j:]


def pole(tekst: str, klucz: str) -> str:
    m = re.search(rf"^{klucz}:[ \t]*(.*)$", tekst, re.M)
    return m.group(1).strip() if m else ""


# --- normalizacja i zakładki ------------------------------------------------------------------
def wyrazy(tekst: str, prog_powtorzen: int = 15, wzor: re.Pattern = W_WYRAZ) -> list[str]:
    tekst = re.sub(r"[­‑-][ \t]*\n\s*", "", tekst).replace("­", "")
    wiersze = [w.strip() for w in tekst.splitlines()]
    licz = Counter(w for w in wiersze if w)
    wiersze = [w for w in wiersze if licz[w] <= prog_powtorzen or len(w) > 150]
    return wzor.findall("\n".join(wiersze).lower())


def zakladki(ws: list[str]) -> list[int]:
    """Odciski sześciowyrazowych zakładek (blake2b, 8 bajtów — stałe między procesami)."""
    return [int.from_bytes(hashlib.blake2b(" ".join(ws[i:i + K]).encode(), digest_size=8).digest(), "little")
            for i in range(len(ws) - K + 1)]


def zakladki_pliku(p: str) -> set[int]:
    """Zakładki książki: z odfiltrowaną żywą paginą i znakiem wodnym oraz bez filtra."""
    t = Path(p).read_text(encoding="utf-8", errors="replace")
    return set(zakladki(wyrazy(t))) | set(zakladki(wyrazy(t, prog_powtorzen=10**9)))


_WYRAZY_KSIAZEK: dict[str, list[str]] = {}
_KOTWICE: dict[str, dict[int, list[int]]] = {}


def wyrownanie(tekst: str, ksiazka: str) -> float:
    return max(_wyrownanie(tekst, ksiazka, W_WYRAZ_CYFRY), _wyrownanie(tekst, ksiazka, W_WYRAZ))


def _wyrownanie(tekst: str, ksiazka: str, wzor: re.Pattern) -> float:
    """Drugi stopień sprawdzenia: udział wyrazów (z liczbami — daty i sygnatury rozróżniają
    krótkie przypisy) ucinanego tekstu dopasowanych (difflib) do książki w oknie wokół kotwicy. Znosi wtrącenia w książce (żywa pagina, przypis pod
    stroną, „LEX nr …”), które rwą zakładki, choć tekst jest."""
    from difflib import SequenceMatcher
    klucz = ksiazka + "|" + wzor.pattern
    if klucz not in _WYRAZY_KSIAZEK:
        ws = wyrazy(Path(ksiazka).read_text(encoding="utf-8", errors="replace"), 10**9, wzor)
        kot: dict[int, list[int]] = defaultdict(list)
        for i in range(len(ws) - 3):
            kot[hash(" ".join(ws[i:i + 4]))].append(i)
        _WYRAZY_KSIAZEK[klucz], _KOTWICE[klucz] = ws, kot
    ws, kot = _WYRAZY_KSIAZEK[klucz], _KOTWICE[klucz]
    razem = trafione = 0
    for akapit in re.split(r"\n[ \t]*\n", tekst):
        a = wyrazy(akapit, 10**9, wzor)
        # numer przypisu na początku akapitu bywa w drugim wydaniu inaczej osadzony — pomijany
        if a and a[0].isdigit():
            a = a[1:]
        if len(a) < 6:
            continue
        razem += len(a)
        glosy: Counter[int] = Counter()
        for i in range(len(a) - 3):
            poz = kot.get(hash(" ".join(a[i:i + 4])), [])
            if len(poz) <= 50:
                for q in poz:
                    glosy[q - i] += 1
        if not glosy:
            continue
        start = glosy.most_common(1)[0][0]
        okno = ws[max(0, start - 20):start + 2 * len(a) + 40]
        sm = SequenceMatcher(None, a, okno, autojunk=False)
        trafione += sum(b.size for b in sm.get_matching_blocks())
    return trafione / razem if razem else 1.0


def pokrycie(tekst: str, indeks: set[int]) -> tuple[float, int]:
    """Udział zakładek ucinanego tekstu obecnych w indeksie książek. Zakładki liczone w obrębie
    akapitu: w wydaniu PDF przypisy stoją pod stronami, więc zakładka spinająca dwa kolejne
    przypisy nie ma tam odpowiednika, choć każdy przypis jest."""
    z: list[int] = []
    for akapit in re.split(r"\n[ \t]*\n", tekst):
        z.extend(zakladki(wyrazy(akapit, prog_powtorzen=10**9)))
    if not z:
        return 1.0, 0
    return sum(1 for x in z if x in indeks) / len(z), len(z)


# --- wada 4: dwie wersje tej samej książki -----------------------------------------------------
def pary_ksiazek() -> list[tuple[str, str, str]]:
    pary = []
    glowne = [d for d in ("import-20260914", "inne", "dostawy-lex") if (ZRD / d).is_dir()]
    nazwy = defaultdict(list)
    for d in glowne:
        for p in (ZRD / d).glob("*.txt"):
            nazwy[p.name].append(p)
            m = re.match(r"^(.*) \(\d+\)\.txt$", p.name)
            if m:
                nazwy[m.group(1) + ".txt"].append(p)
    widziane = set()
    for grupa in nazwy.values():
        grupa = sorted(set(grupa))
        for i in range(len(grupa)):
            for j in range(i + 1, len(grupa)):
                a, b = grupa[i], grupa[j]
                klucz = tuple(sorted((str(a), str(b))))
                if klucz not in widziane:
                    widziane.add(klucz)
                    pary.append((str(a.relative_to(BIBL)), str(b.relative_to(BIBL)), "ksiazka"))
    kier = ZRD / "legalis" / "rozpakowane" / "kierunki"
    uzup = ZRD / "legalis" / "Uzupelnienie lex" / "linie orzecznicze-rozpakowane"
    if kier.is_dir() and uzup.is_dir():
        for p in sorted(kier.glob("*.txt")):
            q = uzup / ("kierunki_" + p.name)
            if q.exists():
                pary.append((str(p.relative_to(BIBL)), str(q.relative_to(BIBL)), "legalis"))
    return pary


def cialo_legalis(t: str) -> str:
    if t.startswith("# "):
        i = t.find("\n---\n")
        return t[i + 5:] if i >= 0 else t
    i = t.find("\nTreść:\n")
    return t[i + 8:] if i >= 0 else t


def zmierz_pare(para: tuple[str, str, str]) -> dict:
    a, b, rodz = para
    pa, pb = BIBL / a, BIBL / b
    ta = pa.read_text(encoding="utf-8", errors="replace")
    tb = pb.read_text(encoding="utf-8", errors="replace")
    if rodz == "legalis":
        # treść co do znaku (po ściśnięciu białych znaków) i te same dane nagłówka:
        # identyfikator Legalis i chwila pobrania
        wa, wb = cialo_legalis(ta).split(), cialo_legalis(tb).split()
        ida = re.findall(r"(?:Identyfikator Legalis|documentId):\s*(\S+)", ta[:2000])
        idb = re.findall(r"(?:Identyfikator Legalis|documentId):\s*(\S+)", tb[:2000])
        poba = re.findall(r"(?:Pobrano|pobrano):\s*([^\n]+)", ta[:2000])
        pobb = re.findall(r"(?:Pobrano|pobrano):\s*([^\n]+)", tb[:2000])
        rowne = wa == wb and ida == idb and poba == pobb
        return {"a": a, "b": b, "rodz": rodz, "na": len(wa), "nb": len(wb),
                "a_w_b": 1.0 if rowne else 0.0, "b_w_a": 1.0 if rowne else 0.0,
                "bajty_a": pa.stat().st_size, "bajty_b": pb.stat().st_size, "rowne": rowne}
    wa, wb = wyrazy(ta), wyrazy(tb)
    za, zb = set(zakladki(wa)) | set(zakladki(wyrazy(ta, 10**9))), set(zakladki(wb)) | set(zakladki(wyrazy(tb, 10**9)))
    a_w_b, braki_a = zawieranie_akapitami(ta, zb)
    b_w_a, braki_b = zawieranie_akapitami(tb, za)
    return {"a": a, "b": b, "rodz": rodz, "na": len(wa), "nb": len(wb), "a_w_b": a_w_b, "b_w_a": b_w_a,
            "braki_a": braki_a, "braki_b": braki_b,
            "bajty_a": pa.stat().st_size, "bajty_b": pb.stat().st_size, "rowne": wa == wb}


def zawieranie_akapitami(tekst: str, indeks: set[int]) -> tuple[float, list[tuple[int, float, str]]]:
    """Udział zakładek tekstu (liczonych w obrębie akapitów) w akapitach obecnych w drugiej
    wersji (akapit obecny = co najmniej 80 % jego zakładek). Zwraca też największe braki."""
    razem = obecne = 0
    braki = []
    for akapit in re.split(r"\n[ \t]*\n", tekst):
        z = zakladki(wyrazy(akapit, prog_powtorzen=10**9))
        if len(z) < 4:
            continue
        f = sum(1 for x in z if x in indeks) / len(z)
        razem += len(z)
        if f >= 0.8:
            obecne += len(z)
        else:
            braki.append((len(z), round(f, 3), " ".join(akapit.split())[:160]))
    braki.sort(reverse=True)
    return (obecne / razem if razem else 1.0), braki[:5]


def isbn(p: Path) -> str:
    t = p.read_text(encoding="utf-8", errors="replace")
    return " ".join(sorted(set(re.findall(r"ISBN[^0-9]{0,12}([0-9-]{13,17})", t))))


def postac(p: Path) -> str:
    """EPUB (czysty tekst, z niego pocięto komentarze) albo PDF (układ stron, znak wodny)."""
    glowa = p.read_text(encoding="utf-8", errors="replace")[:1500]
    if glowa.lstrip().startswith("[]") or "[cover]" in glowa[:200] or "[okładka]" in glowa[:200]:
        return "epub"
    if "kopii jest DANACO" in glowa:
        return "pdf"
    return "?"


def decyzja_pary(m: dict) -> dict:
    """Zdejmowana jest tylko kopia, której treść w całości stoi w drugiej wersji:
    kopia identyczna (po normalizacji) i kopia linii Legalis w postaci markdown (ta sama treść,
    zostaje postać z metryczką). Wersje EPUB i PDF tej samej książki nie zawierają się nawzajem
    co do przecinka (PDF: spis treści ze stronami, akapity spoza EPUB; EPUB: wykazy i przypisy,
    których PDF nie oddaje w tym układzie) — obie zostają i idą do wykazu z miarą."""
    if m["rodz"] == "legalis":
        if not m["rowne"]:
            return {"zdejmij": None, "powod": "legalis-rozna-tresc"}
        md = m["a"] if (BIBL / m["a"]).read_text(encoding="utf-8", errors="replace").startswith("# ") else m["b"]
        zostaje = m["b"] if md == m["a"] else m["a"]
        return {"zdejmij": md, "zostaje": zostaje,
                "powod": "wada4-kopia-linii-legalis-markdown-ta-sama-tresc"}
    if m["rowne"] or (m["a_w_b"] >= 0.999 and m["b_w_a"] >= 0.999):
        mniejsza = m["a"] if m["bajty_a"] <= m["bajty_b"] else m["b"]
        return {"zdejmij": mniejsza, "zostaje": m["b"] if mniejsza == m["a"] else m["a"],
                "powod": "wada4-identyczna-kopia"}
    fa, fb = postac(BIBL / m["a"]), postac(BIBL / m["b"])
    miara = f"a_w_b {m['a_w_b']:.3f}, b_w_a {m['b_w_a']:.3f}"
    if {fa, fb} == {"epub", "pdf"} and max(m["a_w_b"], m["b_w_a"]) >= PROG_DUPLIKATU:
        return {"zdejmij": None, "powod": f"wada4-ta-sama-ksiazka-epub-i-pdf-obie-zostaja ({miara})"}
    return {"zdejmij": None, "powod": f"wada4-rozne-wersje-obie-zostaja ({fa}/{fb}; {miara})"}


# --- wada 1 -----------------------------------------------------------------------------------
def rdzen_krotkiej(tresc: str) -> str:
    wiersze = [w.strip("﻿\x08 \t ") for w in tresc.splitlines()]
    return "\n".join(w for w in wiersze if w and not W_STOPKA_WK.match(w))


def rodzaj_krotkiej(tresc: str) -> str | None:
    t = tresc.strip()
    if len(t) >= 600:
        return None
    if W_SPIS.search(t) and re.match(r"Art\.?[\s ]*\d", t):
        return "spis-tresci"
    if W_SAM_NAGLOWEK.match(rdzen_krotkiej(t)):
        return "sam-naglowek"
    return None


# --- wada 2 -----------------------------------------------------------------------------------
def linie(tekst: str) -> list[tuple[int, str]]:
    out, poz = [], 0
    for w in tekst.split("\n"):
        out.append((poz, w.strip().strip("﻿\x08")))
        poz += len(w) + 1
    return out


def blok_przypisow(ls: list[tuple[int, str]], od: int) -> tuple[int, list[tuple[int, int, int]]]:
    """Od wiersza `od` (za kreską): wpisy przypisów (numer, wiersz początku, wiersz końca)
    do pierwszego nagłówka końca książki, stopki, kreski albo nagłówka następnego aktu."""
    wpisy, i = [], od
    while i < len(ls):
        w = ls[i][1]
        if W_NAGL_KONCA.match(w) or W_STOPKA.match(w) or W_KRESKA.match(w) or W_NAST_AKT.match(w):
            break
        if W_ZNACZNIK.match(w) and not wpisy:
            i += 1
            continue
        m = W_PRZYPIS.match(w)
        if m:
            if wpisy:
                wpisy[-1] = (wpisy[-1][0], wpisy[-1][1], i)
            wpisy.append((int(m.group(1)), i, len(ls)))
        elif not wpisy and w:
            break
        i += 1
    if wpisy:
        wpisy[-1] = (wpisy[-1][0], wpisy[-1][1], i)
    return i, wpisy


def odwolania(cialo: str, numery: set[int]) -> list[int]:
    r = sorted({int(x) for x in W_ODWOLANIE2.findall(cialo) if int(x) in numery})
    if not r:
        return []
    grupy, g = [], [r[0]]
    for x in r[1:]:
        if x - g[-1] <= 3:
            g.append(x)
        else:
            grupy.append(g)
            g = [x]
    grupy.append(g)
    return max(grupy, key=len)


def pozycja_spisu(ls: list[tuple[int, str]], i: int) -> bool:
    """Czy wiersz i stoi w spisie treści: w dwóch sąsiednich niepustych wierszach też nagłówek."""
    sasiedzi = []
    for krok in (-1, 1):
        j, n = i + krok, 0
        while 0 <= j < len(ls) and n < 2:
            if ls[j][1] and not W_ZNACZNIK.match(ls[j][1]):
                sasiedzi.append(ls[j][1])
                n += 1
            j += krok
    # ten sam nagłówek powtórzony (żywa pagina „Bibliografia” nad każdą stroną) to nie spis
    return any(W_POZYCJA_SPISU.match(x) and x != ls[i][1] for x in sasiedzi)


def punkt_ciecia(tresc: str, wstep: bool = False) -> dict | None:
    """Pierwszy wiersz, od którego do końca stoi koniec książki (albo początek następnego aktu).
    `wstep` — plik bez artykułu (wstęp, cała książka): noty o autorach nie są tam końcem."""
    ls = linie(tresc)
    i = 0
    while i < len(ls):
        w = ls[i][1]
        rodz = None
        if W_KRESKA.match(w):
            j = i + 1
            while j < len(ls) and (not ls[j][1] or W_ZNACZNIK.match(ls[j][1])):
                j += 1
            nast = ls[j][1] if j < len(ls) else ""
            if W_PRZYPIS.match(nast):
                koniec, wpisy = blok_przypisow(ls, j)
                numery = {n for n, _, _ in wpisy}
                cialo = tresc[:ls[i][0]]
                wlasne = odwolania(cialo, numery)
                if wlasne and numery:
                    lo, hi = wlasne[0], wlasne[-1]
                    udzial = sum(1 for n in numery if lo <= n <= hi) / len(numery)
                    if udzial >= 0.6:
                        i = koniec
                        continue
                rodz = ("przypisy-ksiazki", wpisy, wlasne)
            elif W_NAGL_KONCA.match(nast) or W_STOPKA.match(nast):
                rodz = ("koniec-ksiazki", [], [])
            elif W_NAST_AKT.match(nast):
                rodz = ("nastepny-akt", [], [])
        elif W_NAGL_KONCA.match(w) and not (wstep and W_NAGL_AUTOROW.match(w)):
            j = i + 1
            while j < len(ls) and not ls[j][1]:
                j += 1
            nast = ls[j][1] if j < len(ls) else ""
            if nast and not W_ZNACZNIK.match(nast) and not pozycja_spisu(ls, i):
                rodz = ("koniec-ksiazki", [], [])
        elif W_STOPKA.match(w):
            rodz = ("koniec-ksiazki", [], [])
        if rodz:
            reszta = [x for _, x in ls[i + 1:]]
            if not any(W_NAGL_ART.match(x) for x in reszta):
                return {"wiersz": i, "poz": ls[i][0], "rodz": rodz[0], "wpisy": rodz[1],
                        "wlasne": rodz[2], "ls": ls}
            return {"wiersz": i, "poz": ls[i][0], "rodz": "straznik", "wpisy": [], "wlasne": [], "ls": ls}
        i += 1
    return None


W_SMIEC_STRONY = re.compile(r"^(?:www\.wolterskluwer\.pl|\d{1,4})?$")


def cofnij_przed_ciecie(tresc: str, c: dict) -> dict:
    """Punkt cięcia cofa się nad wiersze, które należą już do części końcowej: puste, znaczniki
    eksportu, stopki stron („www.wolterskluwer.pl”, numer strony) i tytuł książki stojący jako
    żywa pagina (wiersz bez kropki na końcu, co najmniej trzy wyrazy, powtórzony w treści)."""
    ls = c["ls"]
    licz = Counter(w for _, w in ls if w)
    i = c["wiersz"]
    while i > 0:
        w = ls[i - 1][1]
        tytul = (len(w.split()) >= 3 and len(w) < 90 and not re.search(r"[.:;,)\]”]$", w)
                 and licz[w] >= 2 and not W_NAGL_ART.match(w))
        if W_SMIEC_STRONY.match(w) or W_ZNACZNIK.match(w) or tytul:
            i -= 1
            continue
        break
    if i != c["wiersz"]:
        c = dict(c, wiersz=i, poz=ls[i][0])
    return c


def caly_koniec(tresc: str) -> str | None:
    """Cały plik bez komentarza: kawałek przypisów końcowych, bibliografii, skorowidza, stopki."""
    ls = [w for _, w in linie(tresc)]
    niepuste = [w for w in ls if w]
    if not niepuste:
        return None
    zacz_znacznik = bool(W_ZNACZNIK.match(niepuste[0]))
    bez = [w for w in niepuste if not W_ZNACZNIK.match(w)]
    if not bez:
        return None
    # blok wiodący do pierwszego nagłówka końca/kreski/stopki (znaczniki eksportu pomijane)
    wiodacy = []
    for w in niepuste:
        if W_ZNACZNIK.match(w):
            continue
        if W_NAGL_KONCA.match(w) or W_KRESKA.match(w) or W_STOPKA.match(w):
            if wiodacy:
                break
            continue
        wiodacy.append(w)
    przyp = [w for w in wiodacy if W_PRZYPIS.match(w)]
    if W_PRZYPIS.match(bez[0]) and len(przyp) >= 20 and len(przyp) / len(wiodacy) >= 0.9:
        return "przypisy-koncowe-ksiazki"
    if W_NAGL_KONCA.match(bez[0]) or W_STOPKA.match(bez[0]):
        return "koniec-ksiazki"
    # sam wykaz orzecznictwa zakończony stopką wydawcy (kawałek końca książki)
    if bez[0] == "Orzecznictwo" and any(W_STOPKA.match(w) for w in bez) \
            and not any(W_NAGL_ART.match(w) for w in bez):
        return "koniec-ksiazki"
    if zacz_znacznik and not W_NAGL_ART.match(bez[0]):
        return "kawalek-eksportu-bez-komentarza"
    return None


# --- wada 3 -----------------------------------------------------------------------------------
def numer_art(s: str) -> str:
    return s.lower().replace("_", "").replace("^", "").replace(" ", "")


def zbadaj_artykul(glowa: str, tresc: str) -> tuple[str, str | None]:
    art = pole(glowa, "Artykuł")
    if not art:
        return "bez-artykulu-jawnie", None
    n = numer_art(art)
    norm = " ".join(tresc[:5000].replace("­", "").split()).lower()
    if re.search(rf"art\.?\s*{re.escape(n)}(?![0-9a-z])", norm):
        return "zgodny", None
    if re.match(rf"\s*§\s*{re.escape(n)}\b", tresc):
        return "paragraf-rozporzadzenia", None
    if caly_koniec(tresc):
        return "koniec-ksiazki-wada-2", None
    t = tresc.lstrip()
    if re.match(r"Teza\s*\d", t) or re.match(r"[^\n]{0,120}\n+\s*Teza\s*\d", t):
        return "teza-bez-naglowka", None
    m = W_ART_W_TRESCI.search(tresc[:3000])
    if not m:
        return "tekst-bez-naglowka", None
    inny = m.group(1).lower()
    if inny == n or norm.startswith(f"art. {n}"):
        return "zgodny", None
    return "inny-artykul", inny


# --- przegląd plików komentarzy ------------------------------------------------------------------
def zbadaj_plik(p: str) -> dict:
    sciezka = Path(p)
    t = sciezka.read_text(encoding="utf-8", errors="replace")
    r = rozloz(t)
    wynik = {"p": p, "rel": str(sciezka.relative_to(BIBL)), "dzial": sciezka.parent.name}
    if r is None:
        wynik["brak-tresci"] = True
        return wynik
    glowa, tresc = r
    wynik["art"] = pole(glowa, "Artykuł")
    wynik["krotka"] = rodzaj_krotkiej(tresc)
    wynik["art3"] = zbadaj_artykul(glowa, tresc)
    bez_art = not wynik["art"]
    caly = None if bez_art else caly_koniec(tresc)
    if caly:
        wynik["caly"] = caly
        return wynik
    c = punkt_ciecia(tresc, wstep=bez_art)
    if c and c["rodz"] != "straznik":
        c = cofnij_przed_ciecie(tresc, c)
    if c:
        ls = c.pop("ls")
        cialo = tresc[:c["poz"]].rstrip()
        wynik["ciecie"] = {k: v for k, v in c.items()}
        if c["rodz"] == "straznik":
            return wynik
        zostaje_przypisy = ""
        if c["wlasne"]:
            lo, hi = c["wlasne"][0], c["wlasne"][-1]
            kawalki = []
            for n, a, b in c["wpisy"]:
                if lo <= n <= hi:
                    # pierwszy akapit przypisu i dalsze akapity tylko wtedy, gdy są jego
                    # wyliczeniem („2. …”, „a) …”) — dalej w bloku bywa już inna część książki
                    wiersze, akapit, pusty = [], 0, False
                    for _, x in ls[a:b]:
                        if not x:
                            pusty = True
                            continue
                        if pusty:
                            if not re.match(r"^(?:\d{1,3}[.)]|[a-z]\))\s", x):
                                break
                            akapit += 1
                            wiersze.append("")
                        pusty = False
                        wiersze.append(x)
                    kawalki.append("\n".join(wiersze).strip())
            if kawalki:
                zostaje_przypisy = "\n\n" + "-" * 72 + "\n\n" + "\n\n".join(kawalki)
        ucinane = tresc[c["poz"]:]
        zostaje = [w.strip() for w in cialo.splitlines() if w.strip() and not W_ZNACZNIK.match(w.strip())]
        # Po ucięciu zostaje komentarz, chyba że nie zostaje nic albo sam nagłówek artykułu.
        wynik["bez_komentarza"] = (not zostaje or (len(zostaje) == 1 and bool(re.match(
            r"^(?:Art\.|§)[\s\u2004]*\d+[a-z]*\.?[\s\u2004]*(?:\[[^\]]*\])?$", zostaje[0]))))
        wynik["cialo_dl"] = len("\n".join(zostaje))
        wynik["nowa_tresc"] = cialo + zostaje_przypisy + "\n"
        wynik["ucinane"] = ucinane
        wynik["glowa"] = glowa
    return wynik


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    teraz = time.time()
    assert os.stat(BIBL).st_dev == os.stat(ZDJETE.parent).st_dev, "katalog zdjętych na innym dysku"
    tryb = "WYKONANIE" if arg.wykonaj else "PRÓBA NA SUCHO"
    print(f"n150 komentarze — {tryb}", flush=True)
    ZDJETE.mkdir(parents=True, exist_ok=True)
    przyr = "" if arg.wykonaj else ".na-sucho"
    liczby: Counter[str] = Counter()
    pominiete: list[tuple[str, str, str]] = []
    ruchy: list[dict] = []   # {rodzaj, rel, powod, [nowa_tresc], [nowa_rel]}

    # --- (4) pary książek ---
    pary = pary_ksiazek()
    print(f"(4) par do zmierzenia: {len(pary)}", flush=True)
    with Pool(PROCESY) as pula:
        miary = pula.map(zmierz_pare, pary, chunksize=4)
    zdejmowane_ksiazki: set[str] = set()
    braki_tsv: list = []
    with (ZDJETE / f"WADA4-pary{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("a\tb\trodzaj\twyrazy_a\twyrazy_b\ta_w_b\tb_w_a\tisbn_a\tisbn_b\tdecyzja\n")
        for m in miary:
            d = decyzja_pary(m)
            ia = isbn(BIBL / m["a"]) if m["rodz"] == "ksiazka" else ""
            ib = isbn(BIBL / m["b"]) if m["rodz"] == "ksiazka" else ""
            f.write(f"{m['a']}\t{m['b']}\t{m['rodz']}\t{m['na']}\t{m['nb']}\t{m['a_w_b']:.3f}\t"
                    f"{m['b_w_a']:.3f}\t{ia}\t{ib}\t{d['powod']}\n")
            if m["rodz"] == "ksiazka":
                braki_tsv.append((m["a"], m["b"], m["braki_a"]))
                braki_tsv.append((m["b"], m["a"], m["braki_b"]))
            if d["zdejmij"] and d["zdejmij"] not in zdejmowane_ksiazki:
                if d.get("zostaje") in zdejmowane_ksiazki:
                    pominiete.append((d["zdejmij"], "wada4", "druga wersja już zdejmowana — ta zostaje"))
                    continue
                zdejmowane_ksiazki.add(d["zdejmij"])
                ruchy.append({"rodzaj": "zdjecie", "rel": d["zdejmij"],
                              "powod": f"{d['powod']}; zostaje {d['zostaje']}"})
                liczby["wada4-zdjete-" + ("legalis" if m["rodz"] == "legalis" else "ksiazki")] += 1
            elif not d["zdejmij"]:
                liczby["wada4-zostaja-obie" + ("-legalis" if m["rodz"] == "legalis" else "")] += 1
                if m["rodz"] == "ksiazka":
                    pominiete.append((f"{m['a']} | {m['b']}", "wada4", d["powod"]))

    with (ZDJETE / f"WADA4-najwieksze-braki{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("wersja\tporownana_z\tzakladek_akapitu\tobecnosc\tpoczatek_akapitu\n")
        for a_, b_, br in braki_tsv:
            for n_, f_, t_ in br:
                f.write(f"{a_}\t{b_}\t{n_}\t{f_}\t{t_}\n")

    # --- indeks książek, które zostają ---
    ksiazki = [str(p) for p in ZRD.rglob("*.txt") if str(p.relative_to(BIBL)) not in zdejmowane_ksiazki]
    print(f"indeks źródeł: {len(ksiazki)} plików", flush=True)
    with Pool(PROCESY) as pula:
        czesci = pula.map(zakladki_pliku, ksiazki, chunksize=16)
    indeks: set[int] = set()
    for c in czesci:
        indeks |= c
    zbiory_ksiazek = dict(zip(ksiazki, czesci))

    def sprawdz_w_zrodlach(tekst: str) -> tuple[float, int, str]:
        pok, n = pokrycie(tekst, indeks)
        if pok >= PROG_ZRODLA:
            return pok, n, "zakladki"
        z = []
        for akapit in re.split(r"\n[ \t]*\n", tekst):
            z.extend(zakladki(wyrazy(akapit, prog_powtorzen=10**9)))
        naj = sorted(zbiory_ksiazek, key=lambda k: -sum(1 for x in z if x in zbiory_ksiazek[k]))[:2]
        wyr = max((wyrownanie(tekst, k) for k in naj), default=0.0)
        return (wyr, n, "wyrownanie:" + Path(naj[0]).name[:60]) if wyr >= PROG_WYROWNANIA else (pok, n, f"brak (wyrownanie {wyr:.3f})")
    print(f"  zakładek w indeksie: {len(indeks)}", flush=True)

    # --- przegląd komentarzy ---
    pliki = sorted(str(p) for p in KOM.rglob("*.txt"))
    print(f"komentarzy: {len(pliki)}", flush=True)
    with Pool(PROCESY) as pula:
        wyniki = pula.map(zbadaj_plik, pliki, chunksize=32)

    # (1) spis treści i sam nagłówek
    wedlug_art = defaultdict(list)
    for w in wyniki:
        if "art" in w:
            wedlug_art[(w["dzial"], w["art"])].append(w)
    zdjete_1 = set()
    for w in wyniki:
        k = w.get("krotka")
        if k == "spis-tresci":
            zdjete_1.add(w["rel"])
            ruchy.append({"rodzaj": "zdjecie", "rel": w["rel"], "powod": "wada1-wpis-ze-spisu-tresci"})
            liczby["wada1-spis-tresci"] += 1
    for w in wyniki:
        if w.get("krotka") == "sam-naglowek":
            rodzenstwo = [x for x in wedlug_art[(w["dzial"], w["art"])]
                          if x["rel"] != w["rel"] and not x.get("krotka")]
            if rodzenstwo:
                zdjete_1.add(w["rel"])
                ruchy.append({"rodzaj": "zdjecie", "rel": w["rel"],
                              "powod": "wada1-sam-naglowek-bez-tresci"})
                liczby["wada1-sam-naglowek"] += 1
            else:
                pominiete.append((w["rel"], "wada1", "sam nagłówek, ale jedyny plik artykułu"))
                liczby["wada1-sam-naglowek-jedyny-zostaje"] += 1
    bez_pliku = [k for k, v in wedlug_art.items() if v and all(x["rel"] in zdjete_1 for x in v)]
    liczby["wada1-artykuly-bez-zadnego-pliku-po-zdjeciu"] = len(bez_pliku)
    for dzial, art in bez_pliku:
        pominiete.append((f"komentarze/{dzial} art. {art}", "wada1",
                          "po zdjęciu wpisu ze spisu treści artykuł nie ma w bibliotece komentarza (luka)"))

    # (2) koniec książki
    weryf = open(ZDJETE / f"WADA2-weryfikacja{przyr}.tsv", "w", encoding="utf-8")
    weryf.write("plik\trodzaj\tznakow_ucinanych\tzakladek\tpokrycie_w_zrodlach\tzostaje_znakow\tdecyzja\tsposob\n")
    for w in wyniki:
        if w["rel"] in zdjete_1:
            continue
        if "caly" in w:
            tresc = rozloz(Path(w["p"]).read_text(encoding="utf-8", errors="replace"))[1]
            pok, n, jak = sprawdz_w_zrodlach(tresc)
            inne_pliki = [x["rel"] for x in wedlug_art[(w["dzial"], w["art"])] if x["rel"] != w["rel"]]
            if pok >= PROG_ZRODLA:
                ruchy.append({"rodzaj": "zdjecie", "rel": w["rel"],
                              "powod": f"wada2-caly-plik-{w['caly']} (w źródłach {pok:.3f})"})
                liczby["wada2-zdjete-cale-pliki"] += 1
                if not inne_pliki:
                    liczby["wada2-artykul-bez-innego-pliku"] += 1
                dec = "zdjecie"
            else:
                pominiete.append((w["rel"], "wada2", f"cały plik końcem książki, ale w źródłach tylko {pok:.3f}"))
                liczby["wada2-caly-bez-zrodla-zostaje"] += 1
                dec = "zostaje-brak-zrodla"
            weryf.write(f"{w['rel']}\t{w['caly']}\t{len(tresc)}\t{n}\t{pok:.3f}\t0\t{dec}\t{jak}\n")
            continue
        c = w.get("ciecie")
        if not c:
            continue
        if c["rodz"] == "straznik":
            liczby["wada2-kandydat-odrzucony-straznikiem"] += 1
            pominiete.append((w["rel"], "wada2", "za nagłówkiem końca książki stoi nagłówek artykułu — nie tnę"))
            weryf.write(f"{w['rel']}\tstraznik\t\t\t\t\tzostaje-nagłówek-artykułu-za-punktem\n")
            continue
        pok, n, jak = sprawdz_w_zrodlach(w["ucinane"])
        bez_art = not w["art"]
        if pok < PROG_ZRODLA:
            pominiete.append((w["rel"], "wada2", f"{c['rodz']}: ucinany tekst w źródłach tylko {pok:.3f}"))
            liczby["wada2-bez-zrodla-zostaje"] += 1
            dec = "zostaje-brak-zrodla"
        elif w["bez_komentarza"] and not bez_art:
            ruchy.append({"rodzaj": "zdjecie", "rel": w["rel"],
                          "powod": f"wada2-po-ucieciu-{c['rodz']}-nie-zostaje-komentarz (w źródłach {pok:.3f})"})
            liczby["wada2-zdjete-cale-pliki"] += 1
            dec = "zdjecie"
        else:
            nowa = w["glowa"] + w["nowa_tresc"]
            ruchy.append({"rodzaj": "zmiana", "rel": w["rel"], "nowa_tresc": nowa,
                          "powod": f"wada2-uciety-{c['rodz']} od wiersza {c['wiersz'] + 1}"
                                   + (f", zostają własne przypisy {c['wlasne'][0]}–{c['wlasne'][-1]}"
                                      if c["wlasne"] else "") + f" (w źródłach {pok:.3f})"})
            liczby["wada2-uciete-" + c["rodz"]] += 1
            dec = "ciecie"
        weryf.write(f"{w['rel']}\t{c['rodz']}\t{len(w['ucinane'])}\t{n}\t{pok:.3f}\t{w.get('cialo_dl', '')}\t{dec}\t{jak}\n")
    weryf.close()

    # (3) artykuł niezgodny z treścią
    zdejmowane = {r["rel"] for r in ruchy if r["rodzaj"] == "zdjecie"}
    with (ZDJETE / f"WADA3-klasyfikacja{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("plik\tartykul\tklasa\tartykul_w_tresci\n")
        for w in wyniki:
            if "art3" not in w:
                continue
            klasa, inny = w["art3"]
            if klasa == "zgodny":
                continue
            if w["rel"] in zdejmowane:
                klasa = "zdejmowany-w-wadzie-1-lub-2"
            liczby["wada3-" + klasa] += 1
            f.write(f"{w['rel']}\t{w.get('art', '')}\t{klasa}\t{inny or ''}\n")
            if klasa == "inny-artykul":
                pominiete.append((w["rel"], "wada3", f"treść zaczyna art. {inny}, metryczka {w['art']} — do oceny"))

    # --- pliki świeże (inny tor) ---
    gotowe = []
    for r in ruchy:
        p = BIBL / r["rel"]
        if not p.exists():
            pominiete.append((r["rel"], "brak", "plik zniknął przed ruchem"))
            continue
        if swiezy(p, teraz):
            pominiete.append((r["rel"], "swiezy", "zmieniony w ostatnich 10 minutach przez inny tor"))
            liczby["pominiete-swieze"] += 1
            continue
        gotowe.append(r)

    print("\nLICZBY:")
    for k in sorted(liczby):
        print(f"  {k:60} {liczby[k]}")
    print(f"  {'ruchów do wykonania':60} {len(gotowe)}")
    with (ZDJETE / f"POMINIETE{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("plik\twada\tpowod\n")
        for x in pominiete:
            f.write("\t".join(x) + "\n")
    with (ZDJETE / f"RUCHY{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("rodzaj\tsciezka\tpowod\n")
        for r in gotowe:
            f.write(f"{r['rodzaj']}\t{r['rel']}\t{r['powod']}\n")
    if not arg.wykonaj:
        print(f"\nwykazy: {ZDJETE}/*{przyr}.tsv")
        return 0

    # --- wykonanie ---
    TMP.mkdir(parents=True, exist_ok=True)
    manifest = ZDJETE / "MANIFEST.tsv"
    nowy = not manifest.exists()
    with manifest.open("a", encoding="utf-8") as mf:
        if nowy:
            mf.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
        for r in gotowe:
            src = BIBL / r["rel"]
            cel = ZDJETE / r["rel"]
            cel.parent.mkdir(parents=True, exist_ok=True)
            if cel.exists():
                pominiete.append((r["rel"], "kolizja", "plik już jest w katalogu zdjętych"))
                continue
            if r["rodzaj"] == "zdjecie":
                os.rename(src, cel)
                mf.write(f"zdjecie\t{r['rel']}\t{cel}\t\t{r['powod']}\n")
            else:
                shutil.copy2(src, cel)
                tmp = TMP / (src.name + ".nowy")
                tmp.write_text(r["nowa_tresc"], encoding="utf-8")
                os.replace(tmp, src)
                mf.write(f"zmiana\t{r['rel']}\t{cel}\t\t{r['powod']}\n")
            mf.flush()
    print(f"wykonano; manifest: {manifest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
