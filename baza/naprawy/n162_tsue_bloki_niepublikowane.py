#!/usr/bin/env python3
"""Naprawa 162: bloki „Informacje dotyczące orzeczeń niepublikowanych” w plikach TSUE — w bloku zostaje tylko własna sprawa.

Dlaczego: w gałęzi orzeczenia/trybunal-sprawiedliwosci-ue około 150 plików niesie pod własną
treścią blok „Treść z kanału tsue-cellar:”, który zaczyna się wierszem „INFORMACJE DOTYCZĄCE
ORZECZEŃ NIEPUBLIKOWANYCH”. To tekst stron zbioru orzeczeń: obok właściwej sprawy stoją na tych
stronach urwane fragmenty SĄSIEDNICH spraw (np. w pliku C-317/09 P blok zaczyna się od sentencji
w sprawie z Tribunale di Trani, w pliku T-339/05 od „Informacji dotyczących sprawy” znaku
WATERFORD STELLENBOSCH, a kończy się początkiem następnej sprawy ze strony). Naprawa 155 zostawiła
te bloki w całości („ten-sam-dokument-inna-postac”), bo są tym samym orzeczeniem w innej postaci —
ale z cudzymi fragmentami.

Co robi (wyłącznie pliki tej gałęzi z jednym blokiem kanału, którego pierwszy niepusty wiersz to
„INFORMACJE DOTYCZĄCE ORZECZEŃ NIEPUBLIKOWANYCH”):

  1. Nagłówki spraw w bloku: wiersz „Wyrok|Postanowienie [prezesa] Trybunału|Sądu … z [dnia]
     D miesiąc RRRR r.” (data w tym albo następnym wierszu), a najwyżej 6 niepustych wierszy
     niżej wiersz z sygnaturą („(Sprawa C-317/09 P)”, „(sprawy połączone …)”, „sprawa C-26/05”,
     „(sprawie C-232/03)”). Nagłówek bez wiersza sygnatury nie jest nagłówkiem (tak cytuje się
     wyroki w tekście).
  2. Własna sprawa = nagłówek, którego sygnatury obejmują sygnaturę z metryczki (bez przyrostków
     P, R, P-DEP), a data równa się „Data:” metryczki. Część własna bloku biegnie od początku
     wiersza tego nagłówka do początku wiersza następnego nagłówka albo do końca bloku. Wszystko
     przed nią (poza wierszem „INFORMACJE …”) i za nią to fragmenty sąsiednich spraw.
  3. Fragment sąsiedniej sprawy schodzi z pliku TYLKO wtedy, gdy występuje w innym pliku gałęzi
     w postaci, jaką ten plik będzie miał PO biegu (bloki cięte w tym samym biegu nie świadczą
     tekstem, który same tracą). Dowód, jeden z dwóch:
       a) wierszowy — każdy wiersz fragmentu, rozcięty na kolumny (2+ spacje, tabulator,
          miękki dywiz ze spacją), po normalizacji (małe litery, same litery i cyfry: znikają
          białe znaki, przeniesienia „oczywi-/ście”, dywizy, myślniki) jest podciągiem
          znormalizowanej treści JEDNEGO innego pliku;
       b) ciągły — cały fragment po tej samej normalizacji jest podciągiem treści innego pliku.
     Nie liczą się wiersze-artefakty stron: „INFORMACJE DOTYCZĄCE ORZECZEŃ NIEPUBLIKOWANYCH”,
     numery stron „I - 150*”, „II - 61*”, puste. Świadek to plik tej gałęzi (nie ten sam),
     sprawdzany w stanie po biegu; zbiór plików do zmiany dochodzi do punktu stałego (plik
     zdjęty z planu przywraca swój tekst i może stać się świadkiem dla innych).
     Gdy choć jeden fragment nie ma świadka — plik zostaje bez zmian i idzie do wykazu.
  4. Blok bez własnej sprawy (sama cudza treść): gdy każdy jego fragment ma świadka — blok
     schodzi z pliku. Gdy nie — i w bloku stoi dokładnie jedna sprawa (jeden nagłówek z czytelną
     datą, przed nim same artefakty strony) — wydzielenie wedle zasad naprawy 148/155:
         Sygnatura: <sygnatura z nagłówka>
         Sąd: Trybunał Sprawiedliwości Unii Europejskiej
         Rodzaj: wyrok | postanowienie
         Data: <data z nagłówka>
         Źródło: wydzielony|wydzielone z <nazwa pliku źródłowego>

         Treść:
         <blok bez zmian>
     w katalogu roku daty, nazwa <sygnatura>_<data>.txt (zbieg nazwy — odcisk blake2b 8 hex,
     „odc-” przed odciskiem z samych cyfr). Gdy w gałęzi jest już plik tej sygnatury i daty
     z inną treścią albo daty nie da się odczytać — plik zostaje i idzie do wykazu.
  5. Blok, w którym stoi sama własna sprawa (bez cudzych fragmentów) — zostaje bez zmian.

Nowa postać pliku: oryginał od początku do wiersza „Treść z kanału tsue-cellar:” włącznie,
a pod nim ciągły wycinek oryginalnego bloku (część własna, bez końcowych pustych wierszy) i znak
końca wiersza. Nic nie jest dopisywane ani przeredagowane. Blok zdejmowany w całości (pkt 4) —
oryginał do końca własnej treści, jak w naprawie 155.

Pliku nie nadpisuje się w miejscu: oryginał kopiowany do katalogu zdjętych (ta sama ścieżka
względna), nowa postać przez plik tymczasowy w katalogu zdjętych (ten sam dysk, poza biblioteką)
i os.replace; nowy plik wchodzi przez os.link (nie nadpisze pliku, który w międzyczasie powstał).
Grupa, tryb i ACL jak u pliku źródłowego. Każdy ruch ma wiersz w MANIFEST.tsv (rodzaj, sciezka,
sciezka_w_zdjetych, nowa_sciezka, powod); każdy zdjęty fragment i jego świadek — w FRAGMENTY.tsv.
Cofnięcie: skopiować oryginał z kolumny sciezka_w_zdjetych na miejsce; plik z wiersza „nowy” usunąć.

Poza zakresem (wypisane w POMINIETE z powodem): pliki, w których tekst zbioru stoi jako własna
treść, bez bloku kanału (T-242/05, T-94/05), pliki z kilkoma blokami kanału.

    python-lex baza/naprawy/n162_tsue_bloki_niepublikowane.py            # próba na sucho
    python-lex baza/naprawy/n162_tsue_bloki_niepublikowane.py --wykonaj  # wykonanie
    python-lex baza/naprawy/n162_tsue_bloki_niepublikowane.py --sprawdz  # sprawdzenie po wykonaniu
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALAZ = BIBLIOTEKA / "orzeczenia" / "trybunal-sprawiedliwosci-ue"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-tsue-bloki-niepublikowane")
MANIFEST = ZDJETE / "MANIFEST.tsv"
POMINIETE = ZDJETE / "POMINIETE.tsv"
PLAN = ZDJETE / "PLAN.tsv"
FRAGMENTY = ZDJETE / "FRAGMENTY.tsv"
PROCESY = 8
SWIEZOSC_S = 600
SAD = "Trybunał Sprawiedliwości Unii Europejskiej"
ZNACZNIK = "INFORMACJE DOTYCZĄCE ORZECZEŃ NIEPUBLIKOWANYCH"

SEPARATOR = re.compile(r"\n\nTreść z kanału tsue-cellar:\n")
SEPARATOR_DOWOLNY = re.compile(r"\n\nTreść z kanału [^:\n]*:\n")
MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
            "lipca": 7, "sierpnia": 8, "września": 9, "października": 10, "listopada": 11,
            "grudnia": 12}
W_NAGL = re.compile(
    r"^[ \t\f]*(Wyrok|Postanowienie)[ \t]+[^\n]{0,60}?\b(?:Trybunału|Sądu|[Ss]ędziego)\b"
    r"[^\n]{0,160}?(?:\n[^\n]{0,160}?)?"
    r"\bz\s+(?:dnia\s+)?(\d{1,2})\s+(\w+)\s+(\d{4})\s*r\.", re.M)
W_WIERSZ_SPRAWY = re.compile(r"^[ \t\f]*\(?\s*[Ss]praw(?:a|y|ie|ach)\b")
W_SYGN = re.compile(r"(?<![0-9A-Za-z])([CTF])\s*[-‐‑‒–—−]\s*(\d{1,4})\s*/\s*(\d{2,4})(?!\d)")
W_ZNACZNIK = r"INFORMACJE\s+DOTYCZĄCE\s+ORZECZEŃ\s+NIEPUBLIKOWANY\w*"
W_ARTEFAKT = re.compile(r"^[ \t\f]*(?:" + W_ZNACZNIK + r"|I{1,3}\s*-\s*\d+\s*\*?)?[ \t\f]*$")
W_KOMORKI = re.compile(r"[ \t]{2,}|\t|­\s+")
W_NAZWA = re.compile(r"^(.+?)_(\d{4}-\d{2}-\d{2}|bez-daty)(?:_[^/]*)?\.txt$")
RODZAJ = {"Wyrok": "wyrok", "Postanowienie": "postanowienie"}
ZRODLO = {"wyrok": "wydzielony", "postanowienie": "wydzielone"}
DLUGOSC_TRESC = 200
MAKS_TRAFIEN = 3
MAKS_DNI = 62
RANGA = {"ciagly": 0, "wierszowy": 1, "wierszowy-bez-kolejnosci": 2, "wierszowy-kolumny": 3}


def norm(tekst: str) -> str:
    return re.sub(r"[\W_]+", "", tekst.lower())


def sygnatury(tekst: str) -> list[str]:
    return [f"{a}-{int(b)}/{c}" for a, b, c in W_SYGN.findall(tekst)]


def pole(tekst: str, klucz: str) -> str:
    m = re.search(rf"^{klucz}: ?(.*)$", tekst.split("\nTreść:\n", 1)[0], re.M)
    return m.group(1).strip() if m else ""


def data_iso(d: str, mies: str, rok: str) -> str | None:
    if mies not in MIESIACE or not 1 <= int(d) <= 31:
        return None
    return f"{rok}-{MIESIACE[mies]:02d}-{int(d):02d}"


def odcisk(tresc: str) -> str:
    h = hashlib.blake2b(tresc.encode("utf-8"), digest_size=4).hexdigest()
    return "odc-" + h if h.isdigit() else h


def naglowki(blok: str) -> list[dict]:
    """Nagłówki spraw w bloku, każdy z wierszem sygnatury najwyżej 6 niepustych wierszy niżej."""
    wynik = []
    for m in W_NAGL.finditer(blok):
        dalej = [w for w in blok[m.end():m.end() + 1500].split("\n")[1:] if w.strip()][:6]
        syg = None
        for i, w in enumerate(dalej):
            if W_WIERSZ_SPRAWY.match(w):
                syg = sygnatury(w + " " + (dalej[i + 1] if i + 1 < len(dalej) and ")" not in w else ""))
                wiersz_syg = w.strip()
                break
        if not syg:
            continue
        wynik.append({"poz": m.start(), "rodzaj": RODZAJ[m.group(1)], "data": data_iso(*m.groups()[1:]),
                      "sygnatury": syg, "wiersz": re.sub(r"\s+", " ", m.group(0)).strip(),
                      "wiersz_syg": wiersz_syg})
    return wynik


def tylko_artefakty(tekst: str) -> bool:
    return all(W_ARTEFAKT.match(w) for w in tekst.split("\n"))


def kawalki(fragment: str) -> list[str]:
    """Wiersze fragmentu rozcięte na kolumny i znormalizowane; bez artefaktów stron."""
    return [k for k, _ in komorki(fragment)]


def komorki(fragment: str) -> list[tuple[str, list[str]]]:
    """(komórka znormalizowana, jej wyrazy znormalizowane) dla każdej komórki każdego wiersza."""
    wynik = []
    for w in fragment.split("\n"):
        if W_ARTEFAKT.match(w):
            continue
        for k in W_KOMORKI.split(w.strip()):
            n = norm(k)
            if n:
                wynik.append((n, [x for x in (norm(s) for s in k.split()) if x]))
    return wynik


def zbadaj(sciezka: str) -> dict:
    """Rozbiór jednego pliku biblioteki."""
    p = Path(sciezka)
    return zbadaj_tekst(p.read_text(encoding="utf-8"), str(p.relative_to(BIBLIOTEKA)), p.stat().st_mtime)


def zbadaj_tekst(t: str, wzgl: str, mtime: float = 0.0) -> dict:
    """Rozbiór tekstu pliku: czy w zakresie, części bloku, fragmenty do potwierdzenia."""
    wynik = {"sciezka": wzgl, "skrot": hashlib.blake2b(t.encode(), digest_size=16).hexdigest(),
             "mtime": mtime}
    if not re.search(W_ZNACZNIK, t):
        return {**wynik, "decyzja": "poza-zakresem"}
    seps = list(SEPARATOR_DOWOLNY.finditer(t))
    if not seps:
        return {**wynik, "decyzja": "pominiety", "powod": "tekst-zbioru-jako-wlasna-tresc-bez-bloku-kanalu"}
    if len(seps) > 1:
        return {**wynik, "decyzja": "pominiety", "powod": "wiele-blokow-kanalu"}
    sep = seps[0]
    blok = t[sep.end():]
    if not SEPARATOR.fullmatch(sep.group(0)) or not re.search(W_ZNACZNIK, blok):
        return {**wynik, "decyzja": "poza-zakresem"}
    k = t.find("\nTreść:\n")
    if k < 0 or k > sep.start():
        return {**wynik, "decyzja": "pominiety", "powod": "brak-wiersza-tresc-przed-blokiem"}
    sygnatura, data_pliku = pole(t, "Sygnatura"), pole(t, "Data")
    syg_pliku = (sygnatury(sygnatura) or [""])[0]
    wynik.update(sygnatura=sygnatura, data_pliku=data_pliku, poczatek_bloku=sep.end())
    nagl = naglowki(blok)
    wynik["naglowki"] = [f"{n['rodzaj']} {n['data']} {'/'.join(n['sygnatury'])}" for n in nagl]
    wlasne = [i for i, n in enumerate(nagl) if syg_pliku in n["sygnatury"] and n["data"] == data_pliku]
    if len(wlasne) > 1:
        return {**wynik, "decyzja": "pominiety", "powod": "kilka-naglowkow-wlasnej-sprawy"}
    if wlasne:
        i = wlasne[0]
        od = nagl[i]["poz"]
        do = nagl[i + 1]["poz"] if i + 1 < len(nagl) else len(blok)
        wlasna = blok[od:do].rstrip() + "\n"
        przed, za = blok[:od], blok[od + len(wlasna.rstrip()):]
        fragmenty = [(0, przed), (od + len(wlasna.rstrip()), za)]
        fragmenty = [(poz, f) for poz, f in fragmenty if not tylko_artefakty(f)]
        wynik.update(naglowek=nagl[i]["wiersz"], wiersz_syg=nagl[i]["wiersz_syg"])
        if not fragmenty:
            return {**wynik, "decyzja": "zostaje", "powod": "sama-wlasna-sprawa-ta-sama-postac"}
        return {**wynik, "decyzja": "przytnij", "nowa_postac": t[:sep.end()] + wlasna,
                "wlasna_od": od, "wlasna_do": od + len(wlasna.rstrip()),
                "fragmenty": [{"poz": poz, "tekst": f, "kawalki": kawalki(f)} for poz, f in fragmenty]}
    tej_sprawy = [n for n in nagl if syg_pliku in n["sygnatury"]]
    if tej_sprawy:
        return {**wynik, "decyzja": "pominiety",
                "powod": "naglowek-tej-sprawy-z-inna-data:" + ",".join(str(n["data"]) for n in tej_sprawy)}
    # blok bez własnej sprawy: cały jest cudzy
    granice = [0] + [n["poz"] for n in nagl] + [len(blok)]
    fragmenty = [(granice[j], blok[granice[j]:granice[j + 1]]) for j in range(len(granice) - 1)]
    fragmenty = [(poz, f) for poz, f in fragmenty if f and not tylko_artefakty(f)]
    wynik.update(decyzja="zdejmij-blok", nowa_postac=t[:sep.start() + 1], blok=blok,
                 fragmenty=[{"poz": poz, "tekst": f, "kawalki": kawalki(f)} for poz, f in fragmenty])
    if len(nagl) == 1 and tylko_artefakty(blok[:nagl[0]["poz"]]):
        n = nagl[0]
        wynik["jedna_sprawa"] = {"sygnatura": n["sygnatury"][0], "data": n["data"], "rodzaj": n["rodzaj"],
                                 "naglowek": n["wiersz"], "wiersz_syg": n["wiersz_syg"],
                                 "sygnatura_pelna": re.sub(r"^\(|\)$", "", n["wiersz_syg"]).strip()}
    return wynik


def potwierdzony(fragment: dict, tekst_n: str) -> str | None:
    """Metoda dowodu fragmentu w znormalizowanym tekście świadka albo None (od najmocniejszej).

    ciagly — cały fragment jako podciąg; wierszowy — komórki kolejno, w porządku fragmentu;
    wierszowy-bez-kolejnosci — każda komórka gdziekolwiek w tekście świadka;
    wierszowy-kolumny — jak wyżej, a komórka, której nie ma w całości, rozpada się w jednym
    miejscu między wyrazami na dwie części obecne u świadka (dwie kolumny złamane w jeden
    wiersz bez podwójnej spacji, np. „… oznacze­ Waterford Wedgwood plc”)."""
    ciagly = norm("\n".join(w for w in fragment["tekst"].split("\n") if not W_ARTEFAKT.match(w)))
    if ciagly and ciagly in tekst_n:
        return "ciagly"
    kom = komorki(fragment["tekst"])
    poz = 0
    for k, _ in kom:
        j = tekst_n.find(k, poz)
        if j < 0:
            break
        poz = j + len(k)
    else:
        return "wierszowy"
    brak = [(k, slowa) for k, slowa in kom if k not in tekst_n]
    if not brak:
        return "wierszowy-bez-kolejnosci"
    for _k, slowa in brak:
        if not any("".join(slowa[:i]) in tekst_n and "".join(slowa[i:]) in tekst_n
                   for i in range(1, len(slowa))):
            return None
    return "wierszowy-kolumny"


_FRAGMENTY_DO_POTW: list = []


def _ustaw_fragmenty(fragmenty: list) -> None:
    global _FRAGMENTY_DO_POTW
    _FRAGMENTY_DO_POTW = fragmenty


def _szukaj_w_paczce(paczka: list[str]) -> list[tuple]:
    """Proces roboczy: które fragmenty potwierdza który plik z paczki (klucz, plik, metoda)."""
    wynik = []
    for sciezka in paczka:
        tekst_n = norm(Path(sciezka).read_text(encoding="utf-8"))
        for klucz, fr, najdluzsze, ciagly in _FRAGMENTY_DO_POTW:
            if any(k in tekst_n for k in najdluzsze) or (ciagly and ciagly in tekst_n):
                metoda = potwierdzony(fr, tekst_n)
                if metoda:
                    wynik.append((klucz, str(Path(sciezka).relative_to(BIBLIOTEKA)), metoda))
    return wynik


def swiadkowie_stali(fragmenty: list[tuple[tuple, dict]], pliki_stale: list[str]) -> dict:
    """Kandydaci na świadków spośród plików, których bieg nie zmienia:
    (plik, nr fragmentu) -> [(świadek, metoda), …]."""
    do_potw = []
    for klucz, fr in fragmenty:
        if not fr["kawalki"]:
            continue
        ciagly = norm("\n".join(w for w in fr["tekst"].split("\n") if not W_ARTEFAKT.match(w)))
        najdluzsze = sorted(fr["kawalki"], key=len, reverse=True)[:2]
        do_potw.append((klucz, fr, najdluzsze, ciagly))
    paczki = [pliki_stale[i:i + 200] for i in range(0, len(pliki_stale), 200)]
    wynik: dict = collections.defaultdict(list)
    with ProcessPoolExecutor(PROCESY, initializer=_ustaw_fragmenty, initargs=(do_potw,)) as ex:
        for czesc in ex.map(_szukaj_w_paczce, paczki):
            for klucz, swiadek, metoda in czesc:
                wynik[klucz].append((swiadek, metoda))
    return wynik


def rodzaj_swiadka(fragment: dict, swiadek: str, w_zakresie: bool) -> str:
    """zbior — inny plik z tekstem zbioru niepublikowanych (ta sama strona w innym bloku);
    sprawa — plik sąsiedniej sprawy (jego sygnatura stoi we fragmencie);
    tresc — inny plik gałęzi, który niesie ten tekst."""
    if w_zakresie:
        return "zbior"
    m = W_NAZWA.match(Path(swiadek).name)
    syg = sygnatury(m.group(1).replace("_", "/", 1)) if m else []
    if syg and syg[0] in sygnatury(fragment["tekst"]):
        return "sprawa"
    return "tresc"


def data_z_nazwy(sciezka: str) -> str:
    m = W_NAZWA.match(Path(sciezka).name)
    return m.group(2) if m else ""


def dni_miedzy(a: str, b: str) -> int | None:
    import datetime
    try:
        return abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days)
    except ValueError:
        return None


def dopuszczalny(fragment: dict, metoda: str, rodzaj: str, swiadek: str, data_pliku: str,
                 trafien_ciaglych: int) -> bool:
    """Plik zbioru albo plik sąsiedniej sprawy — każdy dowód. Inny plik („tresc”) — tylko gdy
    wygląda na plik sąsiedniej sprawy: dowód ciągły, fragment co najmniej DLUGOSC_TRESC znaków
    po normalizacji, ten tekst ma najwyżej MAKS_TRAFIEN plików gałęzi (formuły powtarzalne,
    jak sentencja „Skarga zostaje oddalona. Skarżąca zostaje obciążona kosztami…” w sprawach
    znaków towarowych, stoją w dziesiątkach cudzych orzeczeń i niczego nie dowodzą), a data
    świadka leży najwyżej MAKS_DNI dni od daty pliku (strona zbioru niesie orzeczenia z tych
    samych tygodni)."""
    if rodzaj in ("zbior", "sprawa"):
        return True
    odstep = dni_miedzy(data_z_nazwy(swiadek), data_pliku)
    return (metoda == "ciagly" and len(norm(fragment["tekst"])) >= DLUGOSC_TRESC
            and 1 <= trafien_ciaglych <= MAKS_TRAFIEN and odstep is not None and odstep <= MAKS_DNI)


def zaplanuj(wyniki: list[dict], pliki: list[str], stali: dict) -> None:
    """Punkt stały: plik zmieniany tylko wtedy, gdy każdy jego fragment ma świadka po biegu."""
    w_zakr = {w["sciezka"]: w for w in wyniki if w["decyzja"] in ("przytnij", "zdejmij-blok", "zostaje",
                                                                   "pominiety")}
    oryg_n = {s: norm((BIBLIOTEKA / s).read_text(encoding="utf-8")) for s in w_zakr}
    zmieniane = {s for s, w in w_zakr.items() if w["decyzja"] in ("przytnij", "zdejmij-blok")}
    nowe_n = {s: norm(w_zakr[s]["nowa_postac"]) for s in zmieniane}
    kolejnosc = {"zbior": 0, "sprawa": 1, "tresc": 2}
    while True:
        spadki = set()
        for s in sorted(zmieniane):
            w = w_zakr[s]
            w["swiadkowie"] = []
            for j, fr in enumerate(w["fragmenty"]):
                kand = [(sw, m, rodzaj_swiadka(fr, sw, False)) for sw, m in stali.get((s, j), [])]
                for s2 in sorted(w_zakr):
                    if s2 == s:
                        continue
                    po = s2 in zmieniane
                    metoda = potwierdzony(fr, nowe_n[s2] if po else oryg_n[s2])
                    if metoda:
                        kand.append((s2, metoda + ("|po-biegu" if po else ""), "zbior"))
                ciagle = len({k[0] for k in kand if k[1].split("|")[0] == "ciagly"})
                kand = [k for k in kand if dopuszczalny(fr, k[1].split("|")[0], k[2], k[0],
                                                        w["data_pliku"], ciagle)]
                if not kand:
                    spadki.add(s)
                    w["brak_swiadka"] = fr
                    break
                w["swiadkowie"].append(min(kand, key=lambda k: (RANGA[k[1].split("|")[0]],
                                                                 kolejnosc[k[2]], k[0])))
        if not spadki:
            break
        zmieniane -= spadki
    for s, w in w_zakr.items():
        if w["decyzja"] in ("przytnij", "zdejmij-blok") and s not in zmieniane:
            pierwszy = next((l.strip() for l in w["brak_swiadka"]["tekst"].split("\n")
                             if not W_ARTEFAKT.match(l)), "")[:90]
            if w["decyzja"] == "przytnij":
                w["decyzja"], w["powod"] = "pominiety", f"fragment-sasiedniej-sprawy-bez-swiadka:{pierwszy}"
            elif "jedna_sprawa" in w and w["jedna_sprawa"]["data"]:
                w["decyzja"] = "wydziel"
            else:
                w["decyzja"] = "pominiety"
                w["powod"] = ("cudzy-blok-bez-swiadka-data-nieczytelna" if "jedna_sprawa" in w
                              else f"cudzy-blok-bez-swiadka-kilka-spraw:{'|'.join(w['naglowki'])}")


def zaplanuj_wydzielenia(wyniki: list[dict], pliki: list[str]) -> None:
    """Cel wydzielenia: nowy plik; zbieg z plikiem tej sygnatury i daty o innej treści — wykaz."""
    indeks = collections.defaultdict(list)
    for s in pliki:
        m = W_NAZWA.match(Path(s).name)
        if m:
            indeks[(m.group(1), m.group(2))].append(Path(s))
    zajete = set()
    for w in wyniki:
        if w["decyzja"] != "wydziel":
            continue
        js = w["jedna_sprawa"]
        sygn_nazwy = js["sygnatura"].replace("/", "_")
        istn = indeks.get((sygn_nazwy, js["data"]), [])
        if istn:
            w["decyzja"] = "pominiety"
            w["powod"] = "w-galezi-jest-plik-tej-sygnatury-i-daty-z-inna-trescia:" + ",".join(p.name for p in istn)
            continue
        rok = js["data"][:4]
        for nazwa in (f"{sygn_nazwy}_{js['data']}.txt", f"{sygn_nazwy}_{js['data']}_{odcisk(w['blok'])}.txt"):
            wzgl = str((GALAZ / rok / nazwa).relative_to(BIBLIOTEKA))
            if wzgl not in zajete and not (BIBLIOTEKA / wzgl).exists():
                zajete.add(wzgl)
                w["cel"] = wzgl
                break
        else:
            w["decyzja"], w["powod"] = "pominiety", "nazwa-zajeta-takze-z-odciskiem"
            continue
        w["nowy"] = (f"Sygnatura: {js['sygnatura_pelna'] if W_SYGN.search(js['sygnatura_pelna']) else js['sygnatura']}\n"
                     f"Sąd: {SAD}\nRodzaj: {js['rodzaj']}\nData: {js['data']}\n"
                     f"Źródło: {ZRODLO[js['rodzaj']]} z {Path(w['sciezka']).name}\n\nTreść:\n{w['blok']}")


def zapisz_tsv(sciezka: Path, naglowek: str, wiersze: list[str]) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(naglowek + "\n")
        for w in wiersze:
            f.write(w + "\n")


def tymczasowy(tresc: str) -> str:
    tmpdir = ZDJETE / ".tmp"
    tmpdir.mkdir(parents=True, exist_ok=True)
    fd, sciezka = tempfile.mkstemp(dir=tmpdir, suffix=".txt")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(tresc)
        f.flush()
        os.fsync(f.fileno())
    return sciezka


def uprawnienia(cel: Path, wzor: Path) -> None:
    """Grupa, tryb i ACL jak u pliku wzorcowego (mkstemp daje 0600 i grupę katalogu zdjętych)."""
    st = wzor.stat()
    os.chown(cel, -1, st.st_gid)
    os.chmod(cel, st.st_mode & 0o7777)
    acl = subprocess.run(["getfacl", "-p", "--omit-header", str(wzor)], capture_output=True,
                         text=True, check=True).stdout
    subprocess.run(["setfacl", "--set-file=-", str(cel)], input=acl, text=True, check=True)


def wykonaj(wyniki: list[dict], manifest) -> collections.Counter:
    licz: collections.Counter = collections.Counter()
    for w in wyniki:
        if w["decyzja"] not in ("przytnij", "zdejmij-blok", "wydziel"):
            continue
        zrodlo = BIBLIOTEKA / w["sciezka"]
        teraz = zbadaj(str(zrodlo))
        if teraz["skrot"] != w["skrot"]:
            w["decyzja"], w["powod"] = "pominiety", "plik-zmieniony-miedzy-badaniem-a-wykonaniem"
            licz["pominiety-zmieniony"] += 1
            continue
        if time.time() - zrodlo.stat().st_mtime < SWIEZOSC_S:
            w["decyzja"], w["powod"] = "pominiety", "plik-zmieniony-w-ostatnich-10-minutach"
            licz["pominiety-swiezy"] += 1
            continue
        kopia = ZDJETE / w["sciezka"]
        kopia.parent.mkdir(parents=True, exist_ok=True)
        if kopia.exists():
            w["decyzja"], w["powod"] = "pominiety", "kopia-w-zdjetych-juz-istnieje"
            licz["pominiety-kopia-istnieje"] += 1
            continue
        shutil.copy2(zrodlo, kopia)
        if w["decyzja"] == "wydziel":
            cel = BIBLIOTEKA / w["cel"]
            cel.parent.mkdir(parents=True, exist_ok=True)
            tmp = tymczasowy(w["nowy"])
            uprawnienia(Path(tmp), zrodlo)
            try:
                os.link(tmp, cel)
            except FileExistsError:
                os.unlink(tmp)
                os.unlink(kopia)
                w["decyzja"], w["powod"] = "pominiety", "nazwa-zajeta-w-trakcie-biegu"
                licz["pominiety-zbieg"] += 1
                continue
            os.unlink(tmp)
            js = w["jedna_sprawa"]
            manifest.write(f"nowy\t{w['sciezka']}\t\t{w['cel']}\t{js['rodzaj']}-wydzielony-z-bloku-niepublikowanych\n")
            powod = f"zdjety-cudzy-blok-wydzielony-{js['rodzaj']}"
        elif w["decyzja"] == "zdejmij-blok":
            powod = "zdjety-cudzy-blok-z-swiadkiem:" + ",".join(Path(s).name for s, _, _ in w["swiadkowie"])
        else:
            powod = (f"przyciety-blok-do-wlasnej-sprawy:fragmentow={len(w['fragmenty'])}:swiadkowie="
                     + ",".join(Path(s).name for s, _, _ in w["swiadkowie"]))
        tmp = tymczasowy(w["nowa_postac"])
        uprawnienia(Path(tmp), zrodlo)
        os.replace(tmp, zrodlo)
        manifest.write(f"zmiana\t{w['sciezka']}\t{kopia}\t{w['sciezka']}\t{powod}\n")
        manifest.flush()
        licz[f"wykonane-{w['decyzja']}"] += 1
    return licz


def sprawdz() -> int:
    """Po wykonaniu: nowa postać = oryginał do bloku + ciągły wycinek bloku; fragmenty mają świadka w bibliotece."""
    bledy = 0
    wiersze = [l.rstrip("\n").split("\t") for l in open(MANIFEST, encoding="utf-8")][1:]
    fragm = collections.defaultdict(list)
    for l in list(open(FRAGMENTY, encoding="utf-8"))[1:]:
        s, _poz, swiadek, _metoda, _rodz, _dl, _pierwszy = l.rstrip("\n").split("\t")
        fragm[s].append(swiadek)
    for rodzaj, sciezka, zdj, nowa, _powod in wiersze:
        if rodzaj == "zmiana":
            org = Path(zdj).read_text(encoding="utf-8")
            teraz = (BIBLIOTEKA / sciezka).read_text(encoding="utf-8")
            sep = SEPARATOR.search(org)
            if teraz.startswith(org[:sep.end()]):
                wyc = teraz[sep.end():]
                if not wyc or wyc.rstrip("\n") not in org[sep.end():]:
                    print("BŁĄD wycinek bloku nie jest ciągłym fragmentem oryginału", sciezka)
                    bledy += 1
            elif teraz != org[:sep.start() + 1]:
                print("BŁĄD nowa postać nie jest wycinkiem oryginału", sciezka)
                bledy += 1
            # każdy zdjęty fragment ma świadka w bibliotece w obecnym stanie
            org_w = zbadaj_tekst(org, sciezka)
            for j, fr in enumerate(org_w.get("fragmenty", [])):
                sw = fragm[sciezka][j] if j < len(fragm[sciezka]) else ""
                if not sw or not (BIBLIOTEKA / sw).exists() or not potwierdzony(
                        fr, norm((BIBLIOTEKA / sw).read_text(encoding="utf-8"))):
                    print("BŁĄD fragment bez świadka po biegu", sciezka, j, sw)
                    bledy += 1
        elif rodzaj == "nowy":
            org = (ZDJETE / sciezka).read_text(encoding="utf-8")
            nowy = (BIBLIOTEKA / nowa).read_text(encoding="utf-8")
            if nowy.split("\nTreść:\n", 1)[1] != org[SEPARATOR.search(org).end():]:
                print("BŁĄD nowy plik nie niesie bloku bajt w bajt", nowa)
                bledy += 1
    print(f"wierszy manifestu: {len(wiersze)}, błędów: {bledy}")
    return 1 if bledy else 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--sprawdz", action="store_true")
    a.add_argument("--probka", type=int, default=20, help="ile losowych przypadków wypisać")
    arg = a.parse_args()
    if arg.sprawdz:
        return sprawdz()
    ZDJETE.mkdir(parents=True, exist_ok=True)
    if os.stat(ZDJETE).st_dev != os.stat(BIBLIOTEKA).st_dev:
        print("katalog zdjętych na innym dysku niż biblioteka — przerwane", file=sys.stderr)
        return 2
    pliki = sorted(str(p) for p in GALAZ.rglob("*.txt"))
    with ProcessPoolExecutor(PROCESY) as ex:
        wyniki = list(ex.map(zbadaj, pliki, chunksize=64))
    teraz = time.time()
    for w in wyniki:
        if w["decyzja"] != "poza-zakresem" and teraz - w["mtime"] < SWIEZOSC_S:
            w["decyzja"], w["powod"] = "pominiety", "plik-zmieniony-w-ostatnich-10-minutach"
    w_zakresie = [w for w in wyniki if w["decyzja"] != "poza-zakresem"]
    stale = [s for s, w in zip(pliki, wyniki) if w["decyzja"] == "poza-zakresem"]
    do_potw = [((w["sciezka"], j), fr) for w in w_zakresie if w["decyzja"] in ("przytnij", "zdejmij-blok")
               for j, fr in enumerate(w["fragmenty"])]
    stali = swiadkowie_stali(do_potw, stale)
    zaplanuj(w_zakresie, pliki, stali)
    zaplanuj_wydzielenia(w_zakresie, pliki)
    if arg.wykonaj:
        if MANIFEST.exists():
            print("MANIFEST.tsv już istnieje — bieg był wykonany; przerwane", file=sys.stderr)
            return 2
        with open(MANIFEST, "w", encoding="utf-8") as m:
            m.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
            licz_w = wykonaj(w_zakresie, m)
        try:
            (ZDJETE / ".tmp").rmdir()
        except OSError:
            pass
    licz = collections.Counter(w["decyzja"] for w in w_zakresie)
    powody = collections.Counter(w["powod"].split(":")[0] for w in w_zakresie
                                 if w["decyzja"] in ("pominiety", "zostaje"))
    pom = [f"{w['sciezka']}\t{w['decyzja']}\t{w['powod']}\t{' | '.join(w.get('naglowki', []))}"
           for w in w_zakresie if w["decyzja"] in ("pominiety", "zostaje")]
    zmiany = [w for w in w_zakresie if w["decyzja"] in ("przytnij", "zdejmij-blok", "wydziel")]
    plan = [f"{w['decyzja']}\t{w['sciezka']}\t{w.get('cel', '')}\t{w.get('naglowek', '')}"
            f"\t{len(w.get('fragmenty', []))}\t{len(w['nowa_postac']) if 'nowa_postac' in w else ''}"
            for w in zmiany]
    fr_wiersze = []
    for w in zmiany:
        for j, (fr, sw) in enumerate(zip(w.get("fragmenty", []), w.get("swiadkowie", []))):
            pierwszy = next((l.strip() for l in fr["tekst"].split("\n") if not W_ARTEFAKT.match(l)), "")
            fr_wiersze.append(f"{w['sciezka']}\t{fr['poz']}\t{sw[0]}\t{sw[1]}\t{sw[2]}\t{len(norm(fr['tekst']))}"
                              f"\t{pierwszy[:100]}")
    przyrostek = "" if arg.wykonaj else ".na-sucho"
    zapisz_tsv(POMINIETE.with_suffix(przyrostek + ".tsv"), "sciezka\tdecyzja\tpowod\tnaglowki_w_bloku", pom)
    zapisz_tsv(PLAN.with_suffix(przyrostek + ".tsv"),
               "decyzja\tsciezka\tcel\tnaglowek_wlasny\tfragmentow\tznakow_po", plan)
    zapisz_tsv(FRAGMENTY.with_suffix(przyrostek + ".tsv"),
               "sciezka\tpoz_w_bloku\tswiadek\tmetoda\trodzaj_swiadka\tznakow_norm\tpierwszy_wiersz", fr_wiersze)
    print("próba na sucho" if not arg.wykonaj else "WYKONANIE")
    print(f"plików w gałęzi: {len(pliki)}, w zakresie (znacznik zbioru niepublikowanych): {len(w_zakresie)}")
    for k, v in sorted(licz.items()):
        print(f"  {k}: {v}")
    print(f"  zdjętych fragmentów: {len(fr_wiersze)}; metody dowodu: "
          f"{dict(collections.Counter(l.split(chr(9))[3] for l in fr_wiersze))}; rodzaje świadków: "
          f"{dict(collections.Counter(l.split(chr(9))[4] for l in fr_wiersze))}")
    print("pominięte / zostają wg powodu:")
    for k, v in powody.most_common():
        print(f"  {k}: {v}")
    if not arg.wykonaj:
        print(f"\nlosowe {min(arg.probka, len(zmiany))} przypadków:")
        for w in random.Random(162).sample(zmiany, min(arg.probka, len(zmiany))):
            print(f"- {w['sciezka']} [{w['sygnatura']} {w['data_pliku']}] -> {w['decyzja']} {w.get('cel', '')}")
            if w["decyzja"] == "przytnij":
                blok_po = w["nowa_postac"][w["poczatek_bloku"]:]
                wl = [l.strip() for l in blok_po.split("\n") if l.strip()]
                print(f"    zostaje: {w['naglowek']!r} {w['wiersz_syg']!r} … ostatni wiersz {wl[-1][:70]!r}")
            for fr, sw in zip(w.get("fragmenty", []), w.get("swiadkowie", [])):
                wl = [l.strip() for l in fr["tekst"].split("\n") if not W_ARTEFAKT.match(l)]
                print(f"    zdjęty @{fr['poz']} ({len(wl)} w.): {wl[0][:60]!r} … {wl[-1][:40]!r}"
                      f"  świadek {Path(sw[0]).name} [{sw[1]}, {sw[2]}]")
    if arg.wykonaj:
        print("wykonane:", dict(licz_w))
    return 0


if __name__ == "__main__":
    sys.exit(main())
