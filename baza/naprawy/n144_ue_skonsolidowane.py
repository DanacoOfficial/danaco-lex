#!/usr/bin/env python3
"""Naprawa 144: teksty skonsolidowane EUR-Lex schodzą z biblioteki, gdy jest wydanie aktu.

Dlaczego: zasada 6 opisu biblioteki — tekst ujednolicony/skonsolidowany nie jest wydaniem
i w bibliotece nie stoi. W gałęzi akty/dziennik-urzedowy-unii-europejskiej leży ok. 21,5 tys.
plików DzUrzUE_<rok>_0<reszta CELEX>-<RRRRMMDD>.txt: konsolidacje EUR-Lex z zastrzeżeniem,
że tekst „nie ma mocy prawnej”.

Co robi (zakres: wyłącznie akty/dziennik-urzedowy-unii-europejskiej):
  1. Dla każdego tekstu skonsolidowanego ustala akt podstawowy: CELEX z wiersza
     „TEKST skonsolidowany: …” w treści, a gdy go brak — CELEX z nazwy z „3” w miejscu
     wiodącego „0”, bez daty konsolidacji (02012R0269-20180813 → 32012R0269; po 3 próbuje
     sektorów 2, 1, 4 — umowy międzynarodowe EUR-Lex to sektor 2), i plik wydania
     DzUrzUE_<rok aktu>_<CELEX>.txt w katalogu roku aktu. Pętla 2: gdy CELEX z nagłówka
     nie ma wydania (bywa numerem wewnętrznym EBC/WPZiB, np. 32001R0018(01)), próbowany
     jest CELEX z nazwy — przyjęty tylko przy zgodnym tytule (tytul_rdzen).
  2. Jeśli wydanie jest w bibliotece (a jego metryczka ma to Oznaczenie i nie jest tekstem
     skonsolidowanym) — tekst skonsolidowany schodzi do zdjętych (os.rename).
  3. Jeśli wydania nie ma — plik zostaje bez zmian (jedyny polski tekst aktu) i trafia do
     wykazu BEZ-WYDANIA.tsv w katalogu zdjętych.
  4. Nie rusza plików, które są kandydatami albo pozycjami manifestów równoległych torów
     (20260924-powtorzenia, 20260924-wady-aktow, WADY.tsv z kodami tamtego toru) ani plików
     zmienionych po znaczniku 20260924-START. Plik zniknięty w trakcie jest pomijany.

Nic nie jest kasowane. Każdy ruch ma wiersz w MANIFEST.tsv (rodzaj, ścieżka,
ścieżka_w_zdjętych, powód); cofnięcie = przeniesienie z powrotem. Bez --wykonaj bieg jest
próbą na sucho (same liczby).

    python-lex baza/naprawy/n144_ue_skonsolidowane.py            # próba na sucho
    python-lex baza/naprawy/n144_ue_skonsolidowane.py --wykonaj  # wykonanie
    python-lex baza/naprawy/n144_ue_skonsolidowane.py --sprawdz  # sprawdzenie końcowe
    python-lex baza/naprawy/n144_ue_skonsolidowane.py --wykonaj --petla petla-2

Pętla 3: wydanie bywa zapisane pod numerem wewnętrznym EBC zamiast CELEX-u
(DzUrzUE_2001_32001D0015(01).txt ma w treści „EUR-Lex - 32001D0913 - PL”). Wydania są więc
indeksowane także po CELEX-ie z pierwszego wiersza treści „EUR-Lex - <CELEX> - <język>”.
Tekst skonsolidowany bez wydania pod nazwą zdejmuje się, gdy w indeksie treści stoi dokładnie
jedno wydanie o tym CELEX-ie, niebędące tekstem skonsolidowanym, a rdzeń tytułu jednego
jest początkiem drugiego (tytuł konsolidacji dokłada zwykle numer „(2001/913/WE)”).
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

BIBL = "/danaco/projekty/danaco-lex/zrodla_biblioteka"
GALAZ = "akty/dziennik-urzedowy-unii-europejskiej"
ZAKRES = os.path.join(BIBL, GALAZ)
ZDJETE_ROOT = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete"
ZDJETE = os.path.join(ZDJETE_ROOT, "20260924-ue-skonsolidowane")
MANIFEST = os.path.join(ZDJETE, "MANIFEST.tsv")
BEZ_WYDANIA = os.path.join(ZDJETE, "BEZ-WYDANIA.tsv")
POMINIETE = os.path.join(ZDJETE, "POMINIETE-KOLIZJA.tsv")
START = os.path.join(ZDJETE_ROOT, "20260924-START")
OBCE_MANIFESTY = [
    os.path.join(ZDJETE_ROOT, "20260924-powtorzenia", "MANIFEST.tsv"),
    os.path.join(ZDJETE_ROOT, "20260924-wady-aktow", "MANIFEST.tsv"),
]
WADY = ("/danaco/uzytkownik/admin/tmp/claude-1001/-danaco-projekty-danaco-lex/"
        "f8192cfa-4e1a-4313-af1e-ade477e36023/scratchpad/kontrole/robocze/"
        "danaco-lex-biegi/tozsamosc/WADY.tsv")
KODY_OBCE = {"metryczka-bez-oznaczenia", "dolar-zamiast-paragrafu",
             "metryczka-zepsute-polskie-litery"}

WZOR = re.compile(r"^DzUrzUE_(\d{4})_0(\d{4})(.+)-(\d{8})\.txt$")
POWOD = "tekst skonsolidowany; wydanie aktu podstawowego jest w bibliotece (zasada 6)"


def metryczka(sciezka: str) -> dict[str, str]:
    """Czyta pola metryczki do wiersza „Treść:”."""
    pola: dict[str, str] = {}
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        for i, wiersz in enumerate(f):
            if wiersz.startswith("Treść:") or i > 60:
                break
            if ": " in wiersz:
                k, v = wiersz.rstrip("\n").split(": ", 1)
                pola.setdefault(k.strip(), v.strip())
    return pola


def obce_sciezki() -> set[str]:
    """Ścieżki względne (od biblioteki) zajęte przez równoległe tory."""
    zajete: set[str] = set()
    try:
        with open(WADY, encoding="utf-8") as f:
            for wiersz in f:
                pola = wiersz.rstrip("\n").split("\t")
                if len(pola) > 1 and pola[1] in KODY_OBCE and pola[0].startswith(GALAZ):
                    zajete.add(pola[0])
    except FileNotFoundError:
        pass
    for m in OBCE_MANIFESTY:
        try:
            with open(m, encoding="utf-8") as f:
                for wiersz in f:
                    for pole in wiersz.rstrip("\n").split("\t"):
                        if GALAZ in pole:
                            p = pole
                            if p.startswith(BIBL + "/"):
                                p = p[len(BIBL) + 1:]
                            if p.startswith(GALAZ):
                                zajete.add(p)
        except FileNotFoundError:
            pass
    return zajete


NAGLOWEK = re.compile(r"^TEKST skonsolidowany:\s*([0-9][0-9]{4}[A-Z][^\s]*)", re.M)
SEKTORY = ("3", "2", "1", "4")


def naglowek_celex(sciezka: str) -> str:
    """CELEX aktu podstawowego z wiersza „TEKST skonsolidowany: …” na początku treści."""
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        poczatek = f.read(6000)
    m = NAGLOWEK.search(poczatek)
    return m.group(1) if m else ""


def wydanie_ok(celex: str) -> tuple[str, str]:
    """(ścieżka względna wydania, stan) dla CELEX aktu podstawowego."""
    rok = celex[1:5]
    wydanie = f"{GALAZ}/{rok}/DzUrzUE_{rok}_{celex.replace('/', '_')}.txt"
    pw = os.path.join(BIBL, wydanie)
    if not os.path.isfile(pw):
        return wydanie, "bez-wydania"
    mw = metryczka(pw)
    if mw.get("Oznaczenie", "") not in (celex, celex.replace("/", "_")):
        return wydanie, "wydanie-inne-oznaczenie"
    if "skonsolid" in mw.get("Rodzaj", "").lower() or mw.get("Wersja skonsolidowana") == "tak":
        return wydanie, "wydanie-skonsolidowane"
    return wydanie, "do-zdjecia"


def tytul_rdzen(t: str) -> str:
    """Tytuł bez twardych spacji, bez numeru „2004/732/WPZiB:” na początku i w nawiasie
    na końcu, same litery i cyfry małymi — do porównania tytułu konsolidacji z wydaniem."""
    t = t.replace("\xa0", " ").strip()
    t = re.sub(r"^\d{4}/\d+/[^\s:]+:\s*", "", t)
    t = re.sub(r"\s*\([^()]*\)\s*$", "", t)
    return re.sub(r"[\W_]+", "", t.lower())


def ocen(wzgl: str) -> tuple[str, str, str, str]:
    """Zwraca (wzgl, stan, wydanie_wzgl, celex) dla jednego tekstu skonsolidowanego.

    Akt podstawowy: CELEX z wiersza „TEKST skonsolidowany:” w treści, gdy jest; inaczej
    CELEX z nazwy z „3” w miejscu wiodącego „0” (umowy międzynarodowe EUR-Lex mają sektor 2,
    traktaty 1, akty uzupełniające 4 — te sektory próbowane są po 3).
    """
    nazwa = os.path.basename(wzgl)
    m = WZOR.match(nazwa)
    rdzen = m.group(2) + m.group(3)
    pelna = os.path.join(BIBL, wzgl)
    try:
        mk = metryczka(pelna)
        z_naglowka = naglowek_celex(pelna)
    except FileNotFoundError:
        return wzgl, "zniknal", "", ""
    rodzaj = mk.get("Rodzaj", "")
    if "skonsolid" not in rodzaj.lower() and mk.get("Wersja skonsolidowana", "") != "tak":
        return wzgl, "nie-skonsolidowany", "", rodzaj
    z_nazwy = [s + rdzen for s in SEKTORY]
    if z_naglowka and z_naglowka[0] != "0":
        kandydaci = [z_naglowka] + [c for c in z_nazwy if c != z_naglowka]
    else:
        kandydaci = z_nazwy
    pierwszy = None
    for celex in kandydaci:
        wydanie, stan = wydanie_ok(celex)
        if stan == "do-zdjecia" and z_naglowka and celex != z_naglowka:
            # Pętla 2: nagłówek bywa numerem wewnętrznym EBC/WPZiB (np. 32001R0018(01)
            # dla 32002R0063); CELEX z nazwy przyjmujemy tylko przy zgodnym tytule.
            tw = metryczka(os.path.join(BIBL, wydanie)).get("Tytuł", "")
            if tytul_rdzen(tw) != tytul_rdzen(mk.get("Tytuł", "")):
                stan = "wydanie-inny-tytul"
        if stan == "do-zdjecia":
            return wzgl, stan, wydanie, celex
        if pierwszy is None or (pierwszy[1] == "bez-wydania" and stan != "bez-wydania"):
            pierwszy = (wydanie, stan, celex)
    return wzgl, pierwszy[1], pierwszy[0], pierwszy[2]


TRESC_CELEX = re.compile(r"^EUR-Lex - (\S+) - [A-Z]{2}\b", re.M)


def celex_z_tresci(wzgl: str) -> tuple[str, str, str]:
    """(wzgl, CELEX z pierwszego wiersza „EUR-Lex - <CELEX> - PL” treści, Oznaczenie)."""
    pelna = os.path.join(BIBL, wzgl)
    try:
        with open(pelna, encoding="utf-8", errors="replace") as f:
            poczatek = f.read(8000)
        mk = metryczka(pelna)
    except FileNotFoundError:
        return wzgl, "", ""
    i = poczatek.find("\nTreść:")
    m = TRESC_CELEX.search(poczatek, i if i >= 0 else 0)
    if "skonsolid" in mk.get("Rodzaj", "").lower() or mk.get("Wersja skonsolidowana") == "tak":
        return wzgl, "", mk.get("Oznaczenie", "")
    return wzgl, (m.group(1) if m else ""), mk.get("Oznaczenie", "")


def indeks_tresci() -> dict[str, list[str]]:
    """CELEX z treści -> wydania, których nazwa/Oznaczenie niesie inny numer (pętla 3)."""
    wydania = []
    for kat, _, pliki in os.walk(ZAKRES):
        for p in pliki:
            if p.endswith(".txt") and not WZOR.match(p):
                wydania.append(os.path.relpath(os.path.join(kat, p), BIBL))
    idx: dict[str, list[str]] = {}
    with ProcessPoolExecutor(10) as ex:
        for wzgl, celex, ozn in ex.map(celex_z_tresci, wydania, chunksize=500):
            if celex and celex != ozn:
                idx.setdefault(celex, []).append(wzgl)
    return idx


def po_tresci(wzgl: str, idx: dict[str, list[str]]) -> tuple[str, str]:
    """(wydanie, CELEX) z indeksu treści dla tekstu bez wydania pod nazwą; ("", "") gdy brak."""
    pelna = os.path.join(BIBL, wzgl)
    m = WZOR.match(os.path.basename(wzgl))
    rdzen = m.group(2) + m.group(3)
    try:
        z_naglowka = naglowek_celex(pelna)
        tk = tytul_rdzen(metryczka(pelna).get("Tytuł", ""))
    except FileNotFoundError:
        return "", ""
    kandydaci = ([z_naglowka] if z_naglowka and z_naglowka[0] != "0" else [])
    kandydaci += [s + rdzen for s in SEKTORY if s + rdzen not in kandydaci]
    for celex in kandydaci:
        trafienia = idx.get(celex, [])
        if len(trafienia) != 1:
            continue
        tw = tytul_rdzen(metryczka(os.path.join(BIBL, trafienia[0])).get("Tytuł", ""))
        if tw and tk and (tk.startswith(tw) or tw.startswith(tk)):
            return trafienia[0], celex
    return "", ""


def lista() -> list[str]:
    wynik = []
    for kat, _, pliki in os.walk(ZAKRES):
        for p in pliki:
            if WZOR.match(p):
                wynik.append(os.path.relpath(os.path.join(kat, p), BIBL))
    return sorted(wynik)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--sprawdz", action="store_true")
    ap.add_argument("--petla", default="", help="oznaczenie pętli poprawkowej w manifeście")
    a = ap.parse_args()

    pliki = lista()
    if a.sprawdz:
        zostalo = Counter()
        with ProcessPoolExecutor(10) as ex:
            for _, stan, _, _ in ex.map(ocen, pliki, chunksize=200):
                zostalo[stan] += 1
        print(f"teksty skonsolidowane w bibliotece: {len(pliki)}", dict(zostalo))
        ruchy = 0
        brak_w_zdjetych = 0
        if os.path.exists(MANIFEST):
            with open(MANIFEST, encoding="utf-8") as f:
                for w in csv.DictReader(f, delimiter="\t"):
                    ruchy += 1
                    if not os.path.exists(w["sciezka_w_zdjetych"]) or os.path.exists(
                            os.path.join(BIBL, w["sciezka"])):
                        brak_w_zdjetych += 1
        print(f"wiersze manifestu: {ruchy}; niespójne (brak w zdjętych albo nadal w bibliotece): "
              f"{brak_w_zdjetych}")
        return 0

    start_t = os.path.getmtime(START)
    zajete = obce_sciezki()
    with ProcessPoolExecutor(10) as ex:
        oceny = list(ex.map(ocen, pliki, chunksize=200))

    idx = indeks_tresci()
    print(f"wydania z innym CELEX-em w treści niż w nazwie: {sum(map(len, idx.values()))}")
    poprawione = []
    for wzgl, stan, wydanie, uwaga in oceny:
        if stan != "do-zdjecia" and stan not in ("zniknal", "nie-skonsolidowany"):
            w2, c2 = po_tresci(wzgl, idx)
            if w2:
                print(f"  po treści: {wzgl} -> {w2} ({c2})")
                stan, wydanie, uwaga = "do-zdjecia", f"{w2} (CELEX w treści: {c2})", c2
        poprawione.append((wzgl, stan, wydanie, uwaga))
    oceny = poprawione

    stany = Counter()
    do_zdjecia, bez_wydania, kolizje = [], [], []
    for wzgl, stan, wydanie, uwaga in oceny:
        if stan == "do-zdjecia":
            pelna = os.path.join(BIBL, wzgl)
            try:
                nowszy = os.path.getmtime(pelna) > start_t
            except FileNotFoundError:
                stany["zniknal"] += 1
                continue
            if wzgl in zajete or nowszy:
                kolizje.append((wzgl, "kolizja z pierwszą orkiestrą"))
                stany["kolizja"] += 1
                continue
            do_zdjecia.append((wzgl, wydanie))
        elif stan == "bez-wydania":
            bez_wydania.append((wzgl, wydanie))
        stany[stan] += 1

    print(f"teksty skonsolidowane (wzór nazwy): {len(pliki)}")
    for k, v in sorted(stany.items()):
        print(f"  {k}: {v}")
    if not a.wykonaj:
        print("próba na sucho — nic nie przeniesiono")
        return 0

    os.makedirs(ZDJETE, exist_ok=True)
    nowy = not os.path.exists(MANIFEST)
    zdjete = zniknale = 0
    with open(MANIFEST, "a", encoding="utf-8", newline="") as mf:
        if nowy:
            mf.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tpowod\n")
        for wzgl, wydanie in do_zdjecia:
            zrodlo = os.path.join(BIBL, wzgl)
            cel = os.path.join(ZDJETE, wzgl)
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            if os.path.exists(cel):
                print(f"cel już istnieje, pomijam: {cel}", file=sys.stderr)
                continue
            try:
                os.rename(zrodlo, cel)
            except FileNotFoundError:
                zniknale += 1
                continue
            znak = f"{a.petla}: " if a.petla else ""
            mf.write(f"zdjecie\t{wzgl}\t{cel}\t{znak}{POWOD}: {wydanie}\n")
            mf.flush()
            zdjete += 1
    with open(BEZ_WYDANIA, "w", encoding="utf-8") as f:
        f.write("sciezka\toczekiwane_wydanie\n")
        for wzgl, wydanie in bez_wydania:
            f.write(f"{wzgl}\t{wydanie}\n")
    with open(POMINIETE, "w", encoding="utf-8") as f:
        f.write("sciezka\tpowod\n")
        for wzgl, powod in kolizje:
            f.write(f"{wzgl}\t{powod}\n")
    print(f"zdjęte: {zdjete}; zniknęły w trakcie: {zniknale}; bez wydania (zostają): "
          f"{len(bez_wydania)}; kolizje: {len(kolizje)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
