"""Naprawa n150, pętla poprawkowa 2: resztki wad w komentarze i komentarze-zrodlowe (24.09.2026).

Pierwsza pętla (`baza/naprawy/n150_komentarze.py`) zostawiła 22 pliki, które weryfikacja
wypisała w WER-1…WER-4 w katalogu naprawy. Ten bieg bierze wyłącznie je — stałą listę ścieżek,
bez przeglądu całej gałęzi — i dopisuje ruchy do tego samego MANIFEST.tsv z przedrostkiem
„petla-2;” w kolumnie powodu.

1. Wpis ze spisu treści (prawo-o-prokuraturze, 4 pliki ponad 600 znaków, które reguła „< 600”
   ominęła): zdjęcie. Każdy z tych artykułów ma drugi plik z treścią komentarza, a tekst spisu
   jest w książce `import-20260914/prawo-o-prokuraturze-komentarz (1).txt`.
2. Koniec książki:
   a) Świeczkowski, kpc art. 1–4, 6–9, 11 (same przypisy końcowe książki kpc 730–1217) i art. 13
      (wykaz orzecznictwa) oraz Mozgawa kk art. 1_173825411 (przypisy do tekstu k.k. i początek
      ustawy wprowadzającej): zdjęcie całego pliku. Pierwsza pętla mierzyła sześciowyrazowymi
      zakładkami i wychodziło jej 0,73–0,95, bo książka niesie „LEX nr …”/„Legalis 2024”, których
      plik komentarza nie ma, a numery przypisów stoją w pliku przy tekście, w książce osobno.
      Tu miara jest znakowa: z obu stron zdjęte odsyłacze „LEX nr N”/„Legalis nr N” i same słowa
      „LEX”/„Legalis” (rok zostaje), z wiersza pliku zdjęty numer przypisu, dalej tylko litery
      i cyfry; każdy wiersz pliku musi się znaleźć w książce w całości albo w kawałkach po 20
      znaków. Warunek zdjęcia: ≥ 99,5 % znaków obecnych, a braki to tylko znaczniki eksportu EPUB
      („kpc_kom_epub-2”) albo pojedyncze kawałki na łamaniu strony PDF (przypis przechodzi na
      następną stronę). Braki trafiają do wykazu weryfikacji.
   b) Przybysz, kpa art. 269: od nagłówka działu „Literatura” (blok „Przybysz Piotr Marek, …
      Autorzy fragmentu: …”, który w tej książce otwiera każdy dział) do końca pliku stoi
      bibliografia A–Ż i skorowidz. Książki Przybysza nie ma w komentarze-zrodlowe, więc NAJPIERW
      ogon (od bloku do końca, co do znaku) wchodzi jako nowe źródło
      `pismiennictwo/komentarze-zrodlowe/inne/kodeks-postepowania-administracyjnego-komentarz-aktualizowany-literatura-skorowidz.txt`,
      a dopiero potem plik komentarza jest ucinany. Strażnik pierwszej pętli zadziałał na
      wierszach „Teza N” w bibliografii — to przeniesione na nową stronę końcówki pozycji
      („…, poz.” / „Teza 185”); bieg sprawdza, że każdy taki wiersz stoi między pozycjami
      bibliografii, i tylko wtedy tnie.
   c) Currit (kk, bez-artykułu): cała książka z bibliografią, wykazem orzecznictwa i druków na
      końcu. NAJPIERW cała treść pliku (co do znaku) wchodzi jako źródło
      `pismiennictwo/komentarze-zrodlowe/inne/przestepstwa-z-art-300-i-301-1-kk.txt`, potem plik
      komentarza traci wszystko od pierwszego nagłówka „Bibliografia” (ankieta i „VII. NOTATKI”
      przed nim to aneks książki — zostają).
   Przed każdym cięciem bieg mierzy, czy ucinany tekst jest w źródłach (po dodaniu nowych).
3. Przybysz, kpa „art. 121” (metryczka: ugoda) niesie komentarz do art. 122a (tezy o milczącym
   załatwieniu sprawy, odesłanie do art. 122a) i dalej działy „Art. 122(b)”–„Art. 122(h)”.
   Plik dostaje „Artykuł: 122a” i nazwę `art-122a_Przybysz_173821263.txt`; „Tytuł: Skutki
   zatwierdzonej ugody” jest błędny, a tytułu działu 122a w materiale nie ma — pole zostaje
   puste (nie zgadujemy). Na części 122a–122h pliku nie rozcinamy: nowe pliki wymagałyby
   numerów DanacoLex, których baza nie nadała.
4. Trzy pary linii orzeczniczych Legalis (rozpakowane/kierunki 0447/0448, 0291/0294, 0293/0297):
   treść co do wyrazu ta sama, różnią się identyfikatorem, czasem pobrania i miejscem kropki
   względem cudzysłowu. Rozstrzygnięcie stałe: zostaje pobrana wcześniej (niższy numer), schodzi
   ponowne pobranie. Bieg sprawdza równość ciągów wyrazów bez wierszy „Identyfikator Legalis:”
   i „Pobrano:”.

Ruchy i manifest. Zdjęcie: os.rename do katalogu zdjętych. Zmiana: kopia oryginału do katalogu
zdjętych, nowa postać przez plik tymczasowy w katalogu zdjętych (ten sam dysk, poza biblioteką)
i os.replace; przy zmianie nazwy oryginał schodzi os.rename, a nowa postać wchodzi pod nową
ścieżką (kolumna nowa_ścieżka). Dodanie (nowy rodzaj tej pętli): nowy plik źródłowy przez plik
tymczasowy i os.replace; cofnięcie = przeniesienie dodanego pliku do katalogu zdjętych.
Plik zmieniony w ostatnich 10 minutach (inny tor) jest pomijany i wypisywany.

Użycie:
    python-lex baza/naprawy/n150_komentarze_petla2.py            # próba na sucho
    python-lex baza/naprawy/n150_komentarze_petla2.py --wykonaj  # wykonanie
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("n150", KORZEN / "baza" / "naprawy" / "n150_komentarze.py")
n150 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n150)
rozloz, swiezy = n150.rozloz, n150.swiezy

BIBL = n150.BIBL
ZDJETE = n150.ZDJETE
TMP = n150.TMP
ZNAK = "petla-2"
PROG_ZNAKOWY = 0.995
KAWALEK = 20

KPC = "komentarze/kodeks-postepowania-cywilnego"
KPA = "komentarze/kodeks-postepowania-administracyjnego"
PPP = "komentarze/prawo-o-prokuraturze"
KZ = "pismiennictwo/komentarze-zrodlowe"
KIER = f"{KZ}/legalis/rozpakowane/kierunki"

KSIAZKA_KPC = [f"{KZ}/import-20260914/kodeks-postepowania-cywilnego-komentarz-art-730-1217.txt",
               f"{KZ}/inne/kodeks-postepowania-cywilnego-komentarz-art-730-1217.txt"]
KSIAZKA_KK = [f"{KZ}/import-20260914/kodeks-karny-komentarz.txt", f"{KZ}/inne/kodeks-karny-komentarz.txt"]
KSIAZKA_PPP = [f"{KZ}/import-20260914/prawo-o-prokuraturze-komentarz (1).txt"]

SPIS = [  # (plik, drugi plik tego artykułu z treścią)
    (f"{PPP}/art-134_173827251.txt", f"{PPP}/art-134_173827252.txt"),
    (f"{PPP}/art-93_173827543.txt", f"{PPP}/art-93_173827544.txt"),
    (f"{PPP}/art-171_173827333.txt", f"{PPP}/art-171_173827334.txt"),
    (f"{PPP}/art-12b_173827239.txt", f"{PPP}/art-12b_173827240.txt"),
]
CALE = [(f"{KPC}/art-{a}_Swieczkowski_{d}.txt", KSIAZKA_KPC, r)
        for a, d, r in [("1", "173821465", "przypisy-koncowe-ksiazki"), ("2", "173821900", "przypisy-koncowe-ksiazki"),
                        ("3", "173821916", "przypisy-koncowe-ksiazki"), ("4", "173821936", "przypisy-koncowe-ksiazki"),
                        ("6", "173821960", "przypisy-koncowe-ksiazki"), ("7", "173821975", "przypisy-koncowe-ksiazki"),
                        ("8", "173822137", "przypisy-koncowe-ksiazki"), ("9", "173822349", "przypisy-koncowe-ksiazki"),
                        ("11", "173821639", "przypisy-koncowe-ksiazki"), ("13", "173821886", "wykaz-orzecznictwa-ksiazki")]]
CALE.append(("komentarze/kodeks-karny/art-1_Mozgawa_173825411.txt", KSIAZKA_KK,
             "przypisy-do-tekstu-kk-i-poczatek-ustawy-wprowadzajacej"))

PRZYBYSZ = f"{KPA}/art-269_Przybysz_173821383.txt"
PRZYBYSZ_ZRODLO = f"{KZ}/inne/kodeks-postepowania-administracyjnego-komentarz-aktualizowany-literatura-skorowidz.txt"
CURRIT = "komentarze/kodeks-karny/bez-artykulu_Currit_173828552.txt"
CURRIT_ZRODLO = f"{KZ}/inne/przestepstwa-z-art-300-i-301-1-kk.txt"
ART121 = f"{KPA}/art-121_Przybysz_173821263.txt"
ART122A = f"{KPA}/art-122a_Przybysz_173821263.txt"

PARY = [  # (schodzi, zostaje)
    ("0448_Czas trwania postępowania przed TK a stosowanie przesłanki zawieszenia postępowa.txt",
     "0447_Czas trwania postępowania przed TK a stosowanie przesłanki zawieszenia postępowa.txt"),
    ("0294_Usunięcie niezgodności treści księgi wieczystej z rzeczywistym stanem prawnym - .txt",
     "0291_Usunięcie niezgodności treści księgi wieczystej z rzeczywistym stanem prawnym - .txt"),
    ("0297_Obowiązek doręczania odpisów pism procesowych pomiędzy fachowymi pełnomocnikami.txt",
     "0293_Obowiązek doręczania odpisów pism procesowych pomiędzy fachowymi pełnomocnikami.txt"),
]

W_ODSYLACZ = re.compile(r"(?:LEX|Legalis)\s+nr\s+\d+|Legalis|LEX(?:/el\.)?")
W_NR_PRZYPISU = re.compile(r"^\s*\d{1,5}\s")
W_ZNAKI = re.compile(r"[0-9a-ząćęłńóśźżäöüéß]+")
W_ZNACZNIK_EPUB = re.compile(r"^[a-z0-9_]+_(?:epub|w12)-\d+$")
# Pozycja bibliografii: „Nazwisko I.,” / „Nazwisko-Nazwisko I.J. (red.)”; albo blok nagłówka działu.
W_POZYCJA_BIBL = re.compile(
    r"^(?:[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:-[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)? (?:[A-ZĄĆĘŁŃÓŚŹŻ][a-z]?\.)+[ ,(]"
    r"|Przybysz Piotr Marek, Kodeks postępowania administracyjnego)")
W_TEZA = re.compile(r"^Teza \d+$")


def czytaj(rel: str) -> str:
    return (BIBL / rel).read_text(encoding="utf-8")


def norm(t: str) -> str:
    t = re.sub(r"[­‑-][ \t]*\n\s*", "", t).replace("­", "")
    return "".join(W_ZNAKI.findall(W_ODSYLACZ.sub(" ", t).lower()))


_KSIAZKI: dict[str, str] = {}


def _ksiazka(rel: str) -> str:
    """Znormalizowana książka źródłowa (pamięć podręczna na czas biegu)."""
    if rel not in _KSIAZKI:
        _KSIAZKI[rel] = norm(czytaj(rel))
    return _KSIAZKI[rel]


def pokrycie_znakowe(tekst: str, ksiazki: list[str]) -> tuple[float, int, list[tuple[int, str, list[str]]]]:
    """Udział znaków tekstu obecnych w książkach (ścieżki względne) i wiersze z brakami (nr, wiersz, brakujące kawałki)."""
    k = "\x00".join(_ksiazka(x) for x in ksiazki)
    razem = brak = 0
    braki = []
    for i, w in enumerate(tekst.splitlines(), 1):
        if W_ZNACZNIK_EPUB.match(w.strip()):  # znacznik eksportu EPUB: nie tekst, poza miarą
            braki.append((i, w.strip(), ["<znacznik>"]))
            continue
        n = norm(W_NR_PRZYPISU.sub("", w))
        if not n:
            continue
        razem += len(n)
        if n in k:
            continue
        zle = [n[j:j + KAWALEK] for j in range(0, len(n), KAWALEK) if n[j:j + KAWALEK] not in k]
        if zle:
            brak += sum(len(z) for z in zle)
            braki.append((i, w.strip(), zle))
    return (1 - brak / razem) if razem else 1.0, razem, braki


def braki_dopuszczalne(braki: list[tuple[int, str, list[str]]]) -> tuple[bool, str]:
    """Braki wolno pominąć, gdy to znaczniki eksportu EPUB albo pojedynczy kawałek (łamanie strony)."""
    znaczniki = [b for b in braki if W_ZNACZNIK_EPUB.match(b[1])]
    inne = [b for b in braki if not W_ZNACZNIK_EPUB.match(b[1])]
    ok = all(len(b[2]) == 1 for b in inne) and len(inne) <= 3
    opis = f"znaczniki EPUB {len(znaczniki)}, łamania strony {len(inne)}"
    return ok, opis


def wyrazy_legalis(t: str) -> list[str]:
    t = "\n".join(w for w in t.splitlines() if not w.startswith(("Identyfikator Legalis:", "Pobrano:")))
    return W_ZNAKI.findall(t.lower())


def ciecie_przybysz(tekst: str) -> tuple[int, str]:
    """Numer (od 0) pierwszego wiersza bloku nagłówka działu „Literatura” i powód odmowy albo ''."""
    ws = tekst.split("\n")
    lit = [i for i, w in enumerate(ws) if w.strip() == "Literatura"]
    if len(lit) != 1:
        return -1, f"nagłówków „Literatura”: {len(lit)}"
    i = lit[0]
    blok = i - 6
    if not (ws[blok].startswith("Przybysz Piotr Marek, Kodeks postępowania administracyjnego")
            and ws[i - 2].strip() == "Autorzy fragmentu:"):
        return -1, "przed „Literatura” nie ma bloku nagłówka działu"
    if not any(W_TEZA.match(w.strip()) for w in ws[:blok]):
        return -1, "przed cięciem nie ma żadnej tezy"
    niepewne = []
    for j in range(blok, len(ws)):
        if not W_TEZA.match(ws[j].strip()):
            continue
        prev = next((ws[x].strip() for x in range(j - 1, -1, -1) if ws[x].strip()), "")
        nast = next((ws[x].strip() for x in range(j + 1, len(ws)) if ws[x].strip()), "")
        if not (W_POZYCJA_BIBL.match(prev) and W_POZYCJA_BIBL.match(nast)):
            niepewne.append(f"{j + 1}")
    if niepewne:
        return -1, "„Teza N” za cięciem poza bibliografią w wierszach " + ",".join(niepewne)
    return blok, ""


def ciecie_currit(tekst: str) -> tuple[int, str]:
    ws = tekst.split("\n")
    bib = [i for i, w in enumerate(ws) if w.strip() == "Bibliografia"]
    if not bib or bib[0] < len(ws) * 0.8:
        return -1, "nagłówek „Bibliografia” nie stoi w końcowej części pliku"
    i = bib[0]
    while i > 0 and not ws[i - 1].replace("﻿", "").strip():
        i -= 1
    return i, ""


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    teraz = time.time()
    assert os.stat(BIBL).st_dev == os.stat(ZDJETE).st_dev, "katalog zdjętych na innym dysku"
    przyr = "" if arg.wykonaj else ".na-sucho"
    print(f"n150 komentarze, {ZNAK} — {'WYKONANIE' if arg.wykonaj else 'PRÓBA NA SUCHO'}", flush=True)
    ruchy: list[dict] = []
    pominiete: list[tuple[str, str, str]] = []
    weryf: list[tuple[str, str, str, str]] = []  # plik, miara, wynik, uwagi

    # (1) spis treści
    for rel, siostra in SPIS:
        tr = rozloz(czytaj(rel))[1]
        pok, n, braki = pokrycie_znakowe(tr, KSIAZKA_PPP)
        if not (BIBL / siostra).exists():
            pominiete.append((rel, "wada1", f"brak drugiego pliku artykułu {siostra}"))
            continue
        if pok < PROG_ZNAKOWY:
            pominiete.append((rel, "wada1", f"tekst spisu w książce tylko {pok:.4f}"))
            continue
        ruchy.append({"rodzaj": "zdjecie", "rel": rel,
                      "powod": f"{ZNAK}; wada1-wpis-ze-spisu-tresci (ponad 600 znaków); treść artykułu w "
                               f"{Path(siostra).name}; tekst spisu w książce {pok:.4f}"})
        weryf.append((rel, "znakowa", f"{pok:.4f}", f"{n} znaków"))

    # (2a) całe pliki końca książki
    for rel, ksiazki, rodz in CALE:
        tr = rozloz(czytaj(rel))[1]
        pok, n, braki = pokrycie_znakowe(tr, ksiazki)
        ok, opis = braki_dopuszczalne(braki)
        uwagi = opis + "; " + " | ".join(f"w.{b[0]}: {b[1][:70]}" for b in braki)
        weryf.append((rel, "znakowa", f"{pok:.4f}", uwagi))
        if pok < PROG_ZNAKOWY or not ok:
            pominiete.append((rel, "wada2", f"{rodz}: w źródłach {pok:.4f} ({opis})"))
            continue
        ruchy.append({"rodzaj": "zdjecie", "rel": rel,
                      "powod": f"{ZNAK}; wada2-caly-plik-{rodz} (w źródłach {pok:.4f} miarą znakową bez "
                               f"odsyłaczy LEX/Legalis i numerów przypisów; braki: {opis})"})

    # (2b) Przybysz art. 269 — najpierw źródło, potem cięcie
    t = czytaj(PRZYBYSZ)
    glowa, tr = rozloz(t)
    ws = t.split("\n")
    blok, odmowa = ciecie_przybysz(t)
    if blok < 0:
        pominiete.append((PRZYBYSZ, "wada2", odmowa))
    else:
        ogon = "\n".join(ws[blok:])
        nowa = "\n".join(ws[:blok]).rstrip() + "\n"
        zrodlo = ogon if ogon.endswith("\n") else ogon + "\n"
        pok = 1.0 if norm(ogon) in norm(zrodlo) else 0.0
        weryf.append((PRZYBYSZ, "ogon-w-nowym-zrodle", f"{pok:.4f}",
                      f"cięcie od wiersza {blok + 1} (blok nagłówka działu Literatura), zostaje {len(nowa)} znaków"))
        ruchy.append({"rodzaj": "dodanie", "rel": PRZYBYSZ_ZRODLO, "nowa_tresc": zrodlo,
                      "powod": f"{ZNAK}; wada2-zrodlo-dla-ciecia: bibliografia A–Ż i skorowidz książki Przybysza "
                               f"(k.p.a. Komentarz aktualizowany, 2026) co do znaku z {Path(PRZYBYSZ).name} "
                               f"od wiersza {blok + 1}; książki nie było w komentarze-zrodlowe"})
        ruchy.append({"rodzaj": "zmiana", "rel": PRZYBYSZ, "nowa_tresc": nowa,
                      "powod": f"{ZNAK}; wada2-uciety-koniec-ksiazki (literatura A–Ż, skorowidz) od wiersza "
                               f"{blok + 1}; tekst w {PRZYBYSZ_ZRODLO} ({pok:.4f}); strażnik pierwszej pętli "
                               f"zadziałał na „Teza N” wewnątrz bibliografii (przeniesione końcówki pozycji) "
                               f"— każdy stoi między pozycjami bibliografii"})

    # (2c) Currit — najpierw cała książka jako źródło, potem cięcie bibliografii
    t = czytaj(CURRIT)
    glowa, tr = rozloz(t)
    ws = t.split("\n")
    i, odmowa = ciecie_currit(t)
    if i < 0:
        pominiete.append((CURRIT, "wada2", odmowa))
    else:
        zrodlo = tr.lstrip("\n")
        zrodlo = zrodlo if zrodlo.endswith("\n") else zrodlo + "\n"
        ogon = "\n".join(ws[i:])
        nowa = "\n".join(ws[:i]).rstrip() + "\n"
        pok = 1.0 if norm(ogon) in norm(zrodlo) else 0.0
        assert norm(nowa.split("\nTreść:", 1)[1]) in norm(zrodlo)
        weryf.append((CURRIT, "ogon-w-nowym-zrodle", f"{pok:.4f}",
                      f"cięcie od wiersza {i + 1}, ucinane {len(ogon)} znaków, zostaje {len(nowa)} znaków"))
        ruchy.append({"rodzaj": "dodanie", "rel": CURRIT_ZRODLO, "nowa_tresc": zrodlo,
                      "powod": f"{ZNAK}; wada2-zrodlo-dla-ciecia: cała książka M. Currit „Przestępstwa z art. 300 "
                               f"i 301 § 1 k.k.” (ISBN 978-83-8223-642-2) co do znaku z treści "
                               f"{Path(CURRIT).name}; książki nie było w komentarze-zrodlowe"})
        ruchy.append({"rodzaj": "zmiana", "rel": CURRIT, "nowa_tresc": nowa,
                      "powod": f"{ZNAK}; wada2-uciety-koniec-ksiazki (bibliografia, orzecznictwo, druki sejmowe) "
                               f"od wiersza {i + 1}; tekst w {CURRIT_ZRODLO} ({pok:.4f})"})

    # (3) art. 121 → 122a
    t = czytaj(ART121)
    glowa, tr = rozloz(t)
    if (BIBL / ART122A).exists():
        pominiete.append((ART121, "wada3", f"kolizja nazwy: {ART122A} już jest"))
    elif "122a" not in tr[:1500] or "ugod" in tr.lower():
        pominiete.append((ART121, "wada3", "treść nie wskazuje jednoznacznie art. 122a"))
    else:
        nowa_glowa = re.sub(r"(?m)^Artykuł:.*$", "Artykuł: 122a", glowa, count=1)
        nowa_glowa = re.sub(r"(?m)^Tytuł:.*$", "Tytuł: ", nowa_glowa, count=1)
        ruchy.append({"rodzaj": "zmiana", "rel": ART121, "nowa_rel": ART122A, "nowa_tresc": nowa_glowa + tr,
                      "powod": f"{ZNAK}; wada3-inny-artykul: treść to komentarz do art. 122a (milczące "
                               f"załatwienie sprawy, odesłanie do art. 122a; dalej działy Art. 122(b)–122(h)), "
                               f"w treści ani słowa o ugodzie; Artykuł: 121 → 122a, Tytuł „Skutki zatwierdzonej "
                               f"ugody” (błędny) wyczyszczony — tytułu działu 122a w materiale nie ma"})
        weryf.append((ART121, "artykul", "122a", "pierwsza pętla: teza-bez-naglowka (błąd klasyfikacji)"))

    # (4) pary Legalis
    for schodzi, zostaje in PARY:
        rs, rz = f"{KIER}/{schodzi}", f"{KIER}/{zostaje}"
        ts, tz = czytaj(rs), czytaj(rz)
        rowne = wyrazy_legalis(ts) == wyrazy_legalis(tz)
        weryf.append((rs, "wyrazy-bez-identyfikatora", "identyczne" if rowne else "rozne", f"zostaje {zostaje}"))
        if not rowne:
            pominiete.append((rs, "wada4", "treść nie jest identyczna co do wyrazu"))
            continue
        ruchy.append({"rodzaj": "zdjecie", "rel": rs,
                      "powod": f"{ZNAK}; wada4-ponowne-pobranie-linii-legalis (treść co do wyrazu identyczna, "
                               f"inny identyfikator i czas pobrania); zostaje wcześniej pobrana {rz}"})

    # --- pliki świeże i kolizje ---
    gotowe = []
    for r in ruchy:
        p = BIBL / r["rel"]
        if r["rodzaj"] == "dodanie":
            if p.exists():
                pominiete.append((r["rel"], "kolizja", "plik źródłowy już istnieje"))
                continue
        elif not p.exists():
            pominiete.append((r["rel"], "brak", "plik zniknął przed ruchem"))
            continue
        elif swiezy(p, teraz):
            pominiete.append((r["rel"], "swiezy", "zmieniony w ostatnich 10 minutach przez inny tor"))
            continue
        elif (ZDJETE / r["rel"]).exists():
            pominiete.append((r["rel"], "kolizja", "plik już jest w katalogu zdjętych"))
            continue
        gotowe.append(r)
    # cięcie bez swojego źródła nie wchodzi
    dodane = {r["rel"] for r in gotowe if r["rodzaj"] == "dodanie"}
    for rel, zr in ((PRZYBYSZ, PRZYBYSZ_ZRODLO), (CURRIT, CURRIT_ZRODLO)):
        if zr not in dodane:
            gotowe = [r for r in gotowe if r["rel"] != rel]

    liczby: dict[str, int] = {}
    for r in gotowe:
        liczby[r["rodzaj"]] = liczby.get(r["rodzaj"], 0) + 1
    print("LICZBY:", liczby, "pominięte:", len(pominiete))
    with (ZDJETE / f"WER-petla2-weryfikacja{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("plik\tmiara\twynik\tuwagi\n")
        for x in weryf:
            f.write("\t".join(x) + "\n")
    with (ZDJETE / f"RUCHY-petla2{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("rodzaj\tsciezka\tnowa_sciezka\tpowod\n")
        for r in gotowe:
            f.write(f"{r['rodzaj']}\t{r['rel']}\t{r.get('nowa_rel', '')}\t{r['powod']}\n")
    with (ZDJETE / f"POMINIETE-petla2{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("plik\twada\tpowod\n")
        for x in pominiete:
            f.write("\t".join(x) + "\n")
    for r in gotowe:
        print(f"  {r['rodzaj']:8} {r['rel']}" + (f" -> {r['nowa_rel']}" if r.get("nowa_rel") else ""))
    for x in pominiete:
        print("  POMINIĘTE", *x)
    if not arg.wykonaj:
        return 0

    TMP.mkdir(parents=True, exist_ok=True)
    manifest = ZDJETE / "MANIFEST.tsv"
    with manifest.open("a", encoding="utf-8") as mf:
        for r in gotowe:  # kolejność: dodania przed cięciami (tak zbudowana lista)
            src = BIBL / r["rel"]
            cel = ZDJETE / r["rel"]
            if r["rodzaj"] == "dodanie":
                src.parent.mkdir(parents=True, exist_ok=True)
                tmp = TMP / (src.name + ".nowy")
                tmp.write_text(r["nowa_tresc"], encoding="utf-8")
                os.replace(tmp, src)
                mf.write(f"dodanie\t{r['rel']}\t\t\t{r['powod']}\n")
            elif r["rodzaj"] == "zdjecie":
                cel.parent.mkdir(parents=True, exist_ok=True)
                os.rename(src, cel)
                mf.write(f"zdjecie\t{r['rel']}\t{cel}\t\t{r['powod']}\n")
            elif r.get("nowa_rel"):
                nowa = BIBL / r["nowa_rel"]
                cel.parent.mkdir(parents=True, exist_ok=True)
                tmp = TMP / (nowa.name + ".nowy")
                tmp.write_text(r["nowa_tresc"], encoding="utf-8")
                os.rename(src, cel)
                os.replace(tmp, nowa)
                mf.write(f"zmiana\t{r['rel']}\t{cel}\t{r['nowa_rel']}\t{r['powod']}\n")
            else:
                cel.parent.mkdir(parents=True, exist_ok=True)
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
