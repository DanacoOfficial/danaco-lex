"""Naprawa n150, pętla poprawkowa 3: ostatnie 19 plików z wykazów WER-P3 (24.09.2026).

Weryfikacja po pętli 2 wypisała w katalogu naprawy cztery wykazy WER-P3-1…WER-P3-4. Ten bieg
bierze wyłącznie wymienione tam pliki — stałą listę ścieżek — i dopisuje ruchy do tego samego
MANIFEST.tsv z przedrostkiem „petla-3;” w kolumnie powodu.

1. Kryterium (3), „Artykuł:” niezgodny z treścią (pierwsza pętla uznała je za nie-wadę):
   a) kk „art. 93” — osiem plików starej bazy (Filar, Giezek, Konarska-Wrzosek, Kulesza,
      Majewski, Mozgawa ×2, Wróbel). Treść i Tytuł zaczynają się od „(b) …” — to ucięta litera
      nagłówka „Art. 93(b)”; treść omawia art. 93b § 1–5, a art. 93 k.k. jest uchylony.
      Plik dostaje „Artykuł: 93b”, Tytuł traci przedrostek „(b)”, nazwa `art-93b_<autor>_<id>`.
      Treści nie ruszamy: to tekst źródła, a pierwsza jego linia mówi prawdę o ucięciu.
      Kozłowska-Kalisz („Art. 93. (uchylony)”) jest poprawna i zostaje. Warunek: w treści
      wzmianka „93b” i żadnej wzmianki o innym artykule w pierwszym wierszu.
   b) kpa Przybysz „art. 260” → 260a (pomoc organom państw UE; dalej działy 260(b)–260(g))
      i „art. 268” → 268a (upoważnienie pracowników). Oba artykuły bez litery są uchylone.
   c) prawo-o-prokuraturze art-192_173827379: to wstęp książki (wykaz skrótów, wprowadzenie),
      nie komentarz do art. 192 (ten stoi w art-192_173827380). Pierwsze trzy wiersze treści to
      końcówka spisu treści („Art. 192.”, „[Wejście w życie ustawy] … 624”, „Bibliografia … 627”)
      — schodzą (są w książce import-20260914/prawo-o-prokuraturze-komentarz (1).txt).
      Metryczka: Artykuł pusty, Tytuł „Wstęp, wykaz skrótów i treść przed pierwszym artykułem”,
      nazwa `bez-artykulu_173827379.txt` (istniejący bez-artykulu_173829286 to karta tytułowa,
      inny tekst — kolizji treści nie ma).
2. Kryterium (2), doklejony materiał książki:
   a) kk art-18_Mozgawa_173825633: wiersze 14–239 pliku (skorowidz, wykaz skrótów, literatura,
      początek tekstu ustawy) schodzą; komentarz zaczyna się w wierszu „Art. 18. [Postacie
      zjawiskowe czynu zabronionego]”. Ucinany tekst jest w inne/kodeks-karny-komentarz.txt
      (miara znakowa pętli 2, próg 99,5 %).
   b) u.k.w.h. art-10_Fras_173825287: cały plik to przypisy 99–145 książki Fras/Habdas
      (wyd. II), bez komentarza. Książki nie ma w komentarze-zrodlowe, więc NAJPIERW treść pliku
      co do znaku wchodzi jako źródło `inne/ustawa-o-ksiegach-wieczystych-i-hipotece-komentarz-
      fras-habdas-wyd-ii-przypisy-99-145.txt` (rodzaj „dodanie”), dopiero potem plik schodzi.
3. Kryterium (4), mniejsza wersja zawarta w większej (komentarze-zrodlowe):
   a) Legalis 0292 ⊂ 0302 i 0220 ⊂ 0219 (bez wierszy „Identyfikator Legalis:”/„Pobrano:”;
      każdy wiersz mniejszej musi być w większej).
   b) wycinki LEX inne/komentarz-do-niektorych-przepisow-ustawy-kodeks.txt (Sieńko) i
      …-ustawy-o.txt (Dziurda) zawierają się w książce import-20260914/kodeks-postepowania-
      cywilnego-i-inne-ustawy-komentarz-do-nowelizacji-z-2025-roku(.txt | „ (1)”); poza książką
      wolno zostać tylko wierszom metryczki eksportu LEX (autor fragmentu, „Opublikowano:”,
      „Autorzy fragmentu:”, tytuł wycinka), a w wierszu treści — tylko numer przypisu. Sieńko
      zostaje: wycinek ma poprawioną datę wyroku TSUE C-570/21 (8.06.2023), której obie wersje
      książki nie mają (8.06.2022) — to nie jest tekst zawarty w książce.
4. Rodzina wady (1), sam nagłówek bez treści: kc bez-artykulu_173827595 (jeden wiersz cytowania,
   który stoi w legalis/Uzupelnienie lex/post-A.txt) i prawo-autorskie bez-artykulu_173829285
   (sama metryczka eksportu LEX, która otwiera dostawy-lex/prawo-autorskie-komentarz-wyd-ii-
   komentarze-lex.txt) — zdjęcie.

Poza zakresem, tylko wypisane: art-93_Mozgawa_173826291 (Komentarz aktualizowany 2026) zawiera
się 144/145 wierszy w art-93b_Mozgawa_173826302 (bez metryczki wydania) — powtórzenie w gałęzi
komentarze, do osobnego rozstrzygnięcia.

Ruchy i manifest jak w pętli 2. Zdjęcie: os.rename do katalogu zdjętych. Zmiana: kopia
oryginału do katalogu zdjętych, nowa postać przez plik tymczasowy w katalogu zdjętych (ten sam
dysk, poza biblioteką) i os.replace; przy zmianie nazwy oryginał schodzi os.rename, a nowa postać
wchodzi pod nową ścieżką (kolumna nowa_ścieżka). Dodanie: nowy plik przez plik tymczasowy
i os.replace; cofnięcie = przeniesienie dodanego pliku do katalogu zdjętych. Plik zmieniony
w ostatnich 10 minutach (inny tor) jest pomijany i wypisywany.

Użycie:
    python-lex baza/naprawy/n150_komentarze_petla3.py            # próba na sucho
    python-lex baza/naprawy/n150_komentarze_petla3.py --wykonaj  # wykonanie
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


def _laduj(nazwa: str, plik: str):
    spec = importlib.util.spec_from_file_location(nazwa, KORZEN / "baza" / "naprawy" / plik)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


n150 = _laduj("n150", "n150_komentarze.py")
p2 = _laduj("n150p2", "n150_komentarze_petla2.py")
rozloz, swiezy = n150.rozloz, n150.swiezy
norm, pokrycie_znakowe, czytaj = p2.norm, p2.pokrycie_znakowe, p2.czytaj

BIBL = n150.BIBL
ZDJETE = n150.ZDJETE
TMP = n150.TMP
ZNAK = "petla-3"
PROG_ZNAKOWY = 0.995

KK = "komentarze/kodeks-karny"
KPA = "komentarze/kodeks-postepowania-administracyjnego"
PPP = "komentarze/prawo-o-prokuraturze"
KZ = "pismiennictwo/komentarze-zrodlowe"
KIER = f"{KZ}/legalis/rozpakowane/kierunki"

ART93 = ["art-93_Filar_173826295.txt", "art-93_Giezek_173826294.txt", "art-93_Konarska-Wrzosek_173826292.txt",
         "art-93_Kulesza_173826297.txt", "art-93_Majewski_173826298.txt", "art-93_Mozgawa_173826291.txt",
         "art-93_Mozgawa_173826296.txt", "art-93_Wrobel_173826293.txt"]
KPA_LITERY = [  # (plik, nowy artykuł, wzmianka wymagana w treści, opis)
    (f"{KPA}/art-260_Przybysz_173821374.txt", "260a", "260c",
     "Teza 1 o pomocy organom innych państw UE, dalej działy Art. 260(b)–260(g); art. 260 uchylony"),
    (f"{KPA}/art-268_Przybysz_173821382.txt", "268a", "268a",
     "Tezy 1–16 o upoważnieniu pracowników do załatwiania spraw; art. 268 uchylony"),
]
PPP192 = f"{PPP}/art-192_173827379.txt"
PPP192_NOWA = f"{PPP}/bez-artykulu_173827379.txt"
KSIAZKA_PPP = [f"{KZ}/import-20260914/prawo-o-prokuraturze-komentarz (1).txt"]
TYTUL_WSTEPU = "Wstęp, wykaz skrótów i treść przed pierwszym artykułem"

ART18 = f"{KK}/art-18_Mozgawa_173825633.txt"
KSIAZKA_KK = [f"{KZ}/inne/kodeks-karny-komentarz.txt"]
FRAS = "komentarze/ustawa-o-ksiegach-wieczystych-i-hipotece/art-10_Fras_173825287.txt"
FRAS_ZRODLO = f"{KZ}/inne/ustawa-o-ksiegach-wieczystych-i-hipotece-komentarz-fras-habdas-wyd-ii-przypisy-99-145.txt"

LEGALIS = [  # (schodzi, zostaje)
    ("0292_Dopuszczalność żądania przez współwłaściciela wynagrodzenia za korzystanie z rze.txt",
     "0302_Dopuszczalność żądania przez współwłaściciela wynagrodzenia za korzystanie z rze.txt"),
    ("0220_Opodatkowanie podatkiem od towarów i usług opłat za zajęcie pasa drogi wewnętrzn.txt",
     "0219_Opodatkowanie podatkiem od towarów i usług opłat za zajęcie pasa drogi wewnętrzn.txt"),
]
KSIAZKA_NOWELIZACJA = [f"{KZ}/import-20260914/kodeks-postepowania-cywilnego-i-inne-ustawy-komentarz-do-nowelizacji-z-2025-roku.txt",
                       f"{KZ}/import-20260914/kodeks-postepowania-cywilnego-i-inne-ustawy-komentarz-do-nowelizacji-z-2025-roku (1).txt"]
WYCINKI = [  # (plik, autor fragmentu)
    (f"{KZ}/inne/komentarz-do-niektorych-przepisow-ustawy-kodeks.txt", "Sieńko Małgorzata"),
    (f"{KZ}/inne/komentarz-do-niektorych-przepisow-ustawy-o.txt", "Dziurda"),
]
SAM_NAGLOWEK = [  # (plik, źródło, opis)
    ("komentarze/kodeks-cywilny/bez-artykulu_173827595.txt", f"{KZ}/legalis/Uzupelnienie lex/post-A.txt",
     "treść to jeden wiersz cytowania (K. Wielgus [w:] W. Borysiak (red.), Kodeks cywilny. Komentarz, wyd. 35, "
     "2026, art. 535), bez wstępu"),
    ("komentarze/prawo-autorskie/bez-artykulu_173829285.txt",
     f"{KZ}/dostawy-lex/prawo-autorskie-komentarz-wyd-ii-komentarze-lex.txt",
     "treść to sama metryczka eksportu LEX (Niewęgłowski, Prawo autorskie. Komentarz, wyd. II, WKP 2025), "
     "bez wstępu; komentarz książki w art-1_Nieweglowski_173825407 i art-1_173825408"),
]
# Numer przypisu w eksporcie LEX: „charakter 134 . Zauważyć” — dwie-trzy cyfry osobno przed
# kropką, przecinkiem albo końcem wiersza. Wiersz wycinka dzielony w tym miejscu; każdy kawałek
# musi stać w książce dosłownie (po normalizacji), więc różnić się może wyłącznie numer.
W_NR_PRZYPISU_LEX = re.compile(r"(?<=\S) \d{2,3} ?(?=[.,;:]|\s|$)")
MOZGAWA_POWTORZENIE = (f"{KK}/art-93_Mozgawa_173826291.txt", f"{KK}/art-93b_Mozgawa_173826302.txt")


def ustaw_pole(glowa: str, klucz: str, wartosc: str) -> str:
    """Podmienia wartość pola metryczki; pole puste zostaje jak w reszcie biblioteki: „Klucz: ”."""
    nowa, n = re.subn(rf"(?m)^{klucz}:.*$", lambda _: f"{klucz}: {wartosc}", glowa, count=1)
    assert n == 1, klucz
    return nowa


def wiersze_zawarte(mniejsza: str, wieksza_norm: str) -> tuple[int, list[str]]:
    """Liczba znaczących wierszy mniejszej i wiersze, których (po normalizacji) nie ma w większej."""
    ws = [w for w in mniejsza.splitlines() if norm(w)]
    return len(ws), [w.strip() for w in ws if norm(w) not in wieksza_norm]


def bez_legalis(t: str) -> str:
    return "\n".join(w for w in t.splitlines() if not w.startswith(("Identyfikator Legalis:", "Pobrano:")))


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
    weryf: list[tuple[str, str, str, str]] = []

    # (1a) kk art. 93 → 93b
    for nazwa in ART93:
        rel = f"{KK}/{nazwa}"
        glowa, tr = rozloz(czytaj(rel))
        pierwszy = next(w for w in tr.splitlines() if w.strip())
        tytul = re.search(r"(?m)^Tytuł:(.*)$", glowa).group(1).strip()
        if not (pierwszy.startswith("(b)") and tytul.startswith("(b)") and "93b" in tr
                and re.search(r"(?m)^Artykuł: 93$", glowa)):
            pominiete.append((rel, "wada3", "treść nie wskazuje jednoznacznie art. 93b"))
            continue
        nowy_tytul = tytul[3:].strip()
        g = ustaw_pole(ustaw_pole(glowa, "Artykuł", "93b"), "Tytuł", nowy_tytul)
        nowa_rel = f"{KK}/{nazwa.replace('art-93_', 'art-93b_', 1)}"
        ruchy.append({"rodzaj": "zmiana", "rel": rel, "nowa_rel": nowa_rel, "nowa_tresc": g + tr,
                      "powod": f"{ZNAK}; wada3-inny-artykul: treść to komentarz do art. 93b (Tytuł i treść zaczynają "
                               f"się od „(b)” — ucięta litera nagłówka „Art. 93(b)”; treść omawia art. 93b § 1–5; "
                               f"art. 93 k.k. uchylony); Artykuł: 93 → 93b, Tytuł „{tytul}” → „{nowy_tytul}”, "
                               f"treść bez zmian"})
        weryf.append((rel, "artykul", "93b", f"93b w treści {tr.count('93b')}×; pierwszy wiersz „{pierwszy[:60]}”"))

    # (1b) kpa 260 → 260a, 268 → 268a
    for rel, nowy, wzmianka, opis in KPA_LITERY:
        glowa, tr = rozloz(czytaj(rel))
        stary = re.search(r"(?m)^Artykuł:(.*)$", glowa).group(1).strip()
        nowa_rel = rel.replace(f"art-{stary}_", f"art-{nowy}_", 1)
        if wzmianka not in tr or not tr.lstrip().startswith("Teza 1"):
            pominiete.append((rel, "wada3", f"treść nie wskazuje art. {nowy}"))
            continue
        g = ustaw_pole(glowa, "Artykuł", nowy)
        ruchy.append({"rodzaj": "zmiana", "rel": rel, "nowa_rel": nowa_rel, "nowa_tresc": g + tr,
                      "powod": f"{ZNAK}; wada3-inny-artykul: treść to komentarz do art. {nowy} ({opis}); "
                               f"Artykuł: {stary} → {nowy}"})
        weryf.append((rel, "artykul", nowy, f"„{wzmianka}” w treści {tr.count(wzmianka)}×"))

    # (1c) prawo o prokuraturze art-192_173827379 → bez-artykulu, bez końcówki spisu treści
    t = czytaj(PPP192)
    glowa, tr = rozloz(t)
    ws = tr.split("\n")
    i0 = next(i for i, w in enumerate(ws) if w.strip())
    spis = ws[i0:i0 + 3]
    if not (re.fullmatch(r"Art\.\s*192\.", spis[0].strip()) and spis[1].startswith("[Wejście w życie ustawy]")
            and spis[2].startswith("Bibliografia") and "Wykaz skrótów" in tr[:500]):
        pominiete.append((PPP192, "wada3", "początek treści nie jest końcówką spisu treści"))
    else:
        pok, _, braki = pokrycie_znakowe("\n".join(spis), KSIAZKA_PPP)
        reszta = "\n".join(ws[i0 + 3:]).lstrip("\n")
        nowa = ustaw_pole(ustaw_pole(glowa, "Artykuł", ""), "Tytuł", TYTUL_WSTEPU) + "\n" + reszta
        weryf.append((PPP192, "spis-w-ksiazce", f"{pok:.4f}", "zdjęte wiersze: " + " | ".join(s.strip() for s in spis)))
        if pok < PROG_ZNAKOWY:
            pominiete.append((PPP192, "wada3", f"wiersze spisu w książce tylko {pok:.4f}"))
        else:
            ruchy.append({"rodzaj": "zmiana", "rel": PPP192, "nowa_rel": PPP192_NOWA, "nowa_tresc": nowa,
                          "powod": f"{ZNAK}; wada3-wstep-ksiazki-nie-artykul: treść to wykaz skrótów i wprowadzenie "
                                   f"książki, ani słowa o art. 192 (komentarz w art-192_173827380.txt); Artykuł: 192 "
                                   f"→ pusty, Tytuł „{TYTUL_WSTEPU}”; zdjęte 3 wiersze końcówki spisu treści "
                                   f"(w książce {pok:.4f}); bez-artykulu_173829286 to karta tytułowa — inny tekst"})

    # (2a) kk art-18 Mozgawa — ucięcie doklejonego materiału książki
    t = czytaj(ART18)
    ws = t.split("\n")
    od = 13  # wiersz 14 pliku
    do = next((i for i, w in enumerate(ws) if w.startswith("Art. 18. [Postacie zjawiskowe czynu zabronionego]")), -1)
    if ws[od].strip() != "Art. 18. [Wejście w życie ustawy]" or ws[od - 1] != "Treść:" or do != 239:
        pominiete.append((ART18, "wada2", f"granice cięcia nie zgadzają się z wykazem (koniec w wierszu {do + 1})"))
    else:
        wyciete = "\n".join(ws[od:do])
        pok, n, braki = pokrycie_znakowe(wyciete, KSIAZKA_KK)
        nowa = "\n".join(ws[:od] + ws[do:])
        weryf.append((ART18, "znakowa-ucinane", f"{pok:.4f}",
                      f"wiersze 14–{do} ({len(wyciete)} znaków); braki: " +
                      " | ".join(f"w.{b[0] + od}: {b[1][:60]}" for b in braki[:5])))
        if pok < PROG_ZNAKOWY:
            pominiete.append((ART18, "wada2", f"ucinany tekst w źródłach tylko {pok:.4f}"))
        else:
            ruchy.append({"rodzaj": "zmiana", "rel": ART18, "nowa_tresc": nowa,
                          "powod": f"{ZNAK}; wada2-uciety-doklejony-material-ksiazki (nagłówek „Art. 18. [Wejście w życie "
                                   f"ustawy]”, skorowidz, wykaz skrótów, literatura, początek tekstu ustawy) wiersze "
                                   f"14–{do}; treść zaczyna się od „Art. 18. [Postacie zjawiskowe czynu zabronionego]”; "
                                   f"tekst w {KSIAZKA_KK[0]} ({pok:.4f} miarą znakową)"})

    # (2b) u.k.w.h. art-10 Fras — najpierw źródło, potem zdjęcie
    glowa, tr = rozloz(czytaj(FRAS))
    zrodlo = tr.lstrip("\n")
    zrodlo = zrodlo if zrodlo.endswith("\n") else zrodlo + "\n"
    numery = re.findall(r"(?m)^(\d{2,3})$", tr)
    if not (numery and numery[0] == "99" and numery[-1] == "145"):
        pominiete.append((FRAS, "wada2", "treść nie jest blokiem przypisów 99–145"))
    else:
        weryf.append((FRAS, "przypisy", f"{len(numery)} numerów 99–145", f"źródło {FRAS_ZRODLO}, {len(zrodlo)} znaków"))
        ruchy.append({"rodzaj": "dodanie", "rel": FRAS_ZRODLO, "nowa_tresc": zrodlo,
                      "powod": f"{ZNAK}; wada2-zrodlo-dla-zdjecia: przypisy 99–145 książki M. Fras, M. Habdas (red.), "
                               f"Ustawa o księgach wieczystych i hipotece. Komentarz, wyd. II (2026) co do znaku z treści "
                               f"{Path(FRAS).name}; książki nie było w komentarze-zrodlowe"})
        ruchy.append({"rodzaj": "zdjecie", "rel": FRAS,
                      "powod": f"{ZNAK}; wada2-caly-plik-przypisy-ksiazki (przypisy 99–145, żadnego odwołania w treści, "
                               f"„Artykuł: 10” i Tytuł fałszywe); tekst w {FRAS_ZRODLO} (1.0000)"})

    # (3a) Legalis: mniejsza zawarta w większej
    for schodzi, zostaje in LEGALIS:
        rs, rz = f"{KIER}/{schodzi}", f"{KIER}/{zostaje}"
        n, brak = wiersze_zawarte(bez_legalis(czytaj(rs)), norm(bez_legalis(czytaj(rz))))
        weryf.append((rs, "wiersze-w-wiekszej", f"{n - len(brak)}/{n}", f"zostaje {zostaje}"))
        if brak:
            pominiete.append((rs, "wada4", f"{len(brak)} wierszy mniejszej poza większą: {brak[0][:60]}"))
            continue
        ruchy.append({"rodzaj": "zdjecie", "rel": rs,
                      "powod": f"{ZNAK}; wada4-mniejsza-wersja-zawarta-w-wiekszej (linia Legalis; {n}/{n} wierszy bez "
                               f"Identyfikatora i czasu pobrania); zostaje {rz}"})

    # (3b) wycinki LEX zawarte w książce nowelizacji kpc 2025 (obie wersje książki zostają,
    # więc wiersz wycinka wystarczy znaleźć w którejkolwiek; numer przypisu we wycinku LEX
    # jest inny niż w książce — „charakter 134 .” wobec „charakter(208).” — i tylko on może się różnić)
    istnieje = [k for k in KSIAZKA_NOWELIZACJA if (BIBL / k).exists()]
    kn = "\x00".join(_norm_ksiazki(k) for k in istnieje)
    for rel, autor in WYCINKI:
        t = czytaj(rel).replace("\ufeff", "")
        n, brak = wiersze_zawarte(t, kn)
        metr = [b for b in brak if _wiersz_metryczki(b, autor)]
        przypis = [b for b in brak if b not in metr and W_NR_PRZYPISU_LEX.search(b)
                   and all(norm(k) in kn for k in W_NR_PRZYPISU_LEX.split(b))]
        zle = [b for b in brak if b not in metr and b not in przypis]
        weryf.append((rel, "wiersze-w-ksiazce", f"{n - len(brak)}/{n} dosłownie, {len(przypis)} z innym numerem "
                      f"przypisu, {len(metr)} metryczki LEX, {len(zle)} poza książką",
                      " | ".join(zle) if zle else "książka: " + ", ".join(Path(k).name for k in istnieje)))
        if zle or not istnieje:
            pominiete.append((rel, "wada4", f"{len(zle)} wierszy wycinka poza książką: {zle[0][:60] if zle else ''}"))
            continue
        ruchy.append({"rodzaj": "zdjecie", "rel": rel,
                      "powod": f"{ZNAK}; wada4-wycinek-zawarty-w-ksiazce (fragment {autor}, WKP 2025, stan 9.09.2025): "
                               f"{n - len(brak)}/{n} wierszy dosłownie i {len(przypis)} różniących się tylko numerem "
                               f"przypisu w {KSIAZKA_NOWELIZACJA[0]} (wersja zwykła lub „ (1)”, obie zostają); poza "
                               f"książką tylko metryczka eksportu LEX ({len(metr)} wierszy)"})

    # (4) sam nagłówek bez treści
    for rel, zr, opis in SAM_NAGLOWEK:
        glowa, tr = rozloz(czytaj(rel))
        n, brak = wiersze_zawarte(tr, norm(czytaj(zr)))
        weryf.append((rel, "wiersze-w-zrodle", f"{n - len(brak)}/{n}", zr))
        if brak or len(tr.strip()) > 600:
            pominiete.append((rel, "wada1", "treść nie jest samym nagłówkiem obecnym w źródle"))
            continue
        ruchy.append({"rodzaj": "zdjecie", "rel": rel,
                      "powod": f"{ZNAK}; wada1-sam-naglowek-bez-tresci: {opis}; ten tekst stoi w {zr}"})

    # poza zakresem — tylko pomiar
    a_, b_ = MOZGAWA_POWTORZENIE
    n, brak = wiersze_zawarte(rozloz(czytaj(a_))[1], norm(rozloz(czytaj(b_))[1]))
    weryf.append((a_, "powtorzenie-poza-zakresem", f"{n - len(brak)}/{n}",
                  f"w {b_}; po naprawie nazwa art-93b_Mozgawa_173826291.txt — do osobnego rozstrzygnięcia"))

    # --- pliki świeże i kolizje ---
    gotowe = []
    for r in ruchy:
        p = BIBL / r["rel"]
        if r["rodzaj"] == "dodanie":
            if p.exists() or (ZDJETE / r["rel"]).exists():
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
        elif r.get("nowa_rel") and ((BIBL / r["nowa_rel"]).exists() or (ZDJETE / r["nowa_rel"]).exists()):
            pominiete.append((r["rel"], "kolizja", f"nowa nazwa zajęta: {r['nowa_rel']}"))
            continue
        gotowe.append(r)
    if FRAS_ZRODLO not in {r["rel"] for r in gotowe if r["rodzaj"] == "dodanie"}:
        gotowe = [r for r in gotowe if r["rel"] != FRAS]

    liczby: dict[str, int] = {}
    for r in gotowe:
        liczby[r["rodzaj"]] = liczby.get(r["rodzaj"], 0) + 1
    print("LICZBY:", liczby, "pominięte:", len(pominiete))
    with (ZDJETE / f"WER-petla3-weryfikacja{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("plik\tmiara\twynik\tuwagi\n")
        for x in weryf:
            f.write("\t".join(s.replace("\t", " ").replace("\n", " ") for s in x) + "\n")
    with (ZDJETE / f"RUCHY-petla3{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("rodzaj\tsciezka\tnowa_sciezka\tpowod\n")
        for r in gotowe:
            f.write(f"{r['rodzaj']}\t{r['rel']}\t{r.get('nowa_rel', '')}\t{r['powod']}\n")
    with (ZDJETE / f"POMINIETE-petla3{przyr}.tsv").open("w", encoding="utf-8") as f:
        f.write("plik\twada\tpowod\n")
        for x in pominiete:
            f.write("\t".join(x) + "\n")
    for r in gotowe:
        print(f"  {r['rodzaj']:8} {r['rel']}" + (f" -> {r['nowa_rel']}" if r.get("nowa_rel") else ""))
    for x in weryf:
        print("  WER", *x)
    for x in pominiete:
        print("  POMINIĘTE", *x)
    if not arg.wykonaj:
        return 0

    TMP.mkdir(parents=True, exist_ok=True)
    manifest = ZDJETE / "MANIFEST.tsv"
    with manifest.open("a", encoding="utf-8") as mf:
        for r in gotowe:  # kolejność: dodanie przed zdjęciem (tak zbudowana lista)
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


_NORM_K: dict[str, str] = {}


def _norm_ksiazki(rel: str) -> str:
    if rel not in _NORM_K:
        _NORM_K[rel] = norm(czytaj(rel))
    return _NORM_K[rel]


def _wiersz_metryczki(w: str, autor: str) -> bool:
    """Wiersz metryczki eksportu LEX: autor fragmentu, tytuł wycinka, „Opublikowano:”, „Autorzy fragmentu:”."""
    w = w.strip()
    return (w.startswith(autor.split()[0]) or w.startswith(("Opublikowano:", "Autorzy fragmentu:"))
            or w.startswith(("cywilnego i inne ustawy. Komentarz do nowelizacji",
                             "[w:] Kodeks postępowania cywilnego i inne ustawy. Komentarz do nowelizacji")))


if __name__ == "__main__":
    sys.exit(main())
