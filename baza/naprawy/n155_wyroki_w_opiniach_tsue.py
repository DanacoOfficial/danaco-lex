#!/usr/bin/env python3
"""Naprawa 155: wyroki i postanowienia TSUE doklejone do plików opinii — jeden dokument w jednym pliku.

Dlaczego: naprawa 148 wydzieliła opinie rzeczników generalnych doklejone do plików wyroków,
ale pominęła układ odwrotny — plik opinii rzecznika (metryczka „Rodzaj: opinia rzecznika”),
a za nią blok „Treść z kanału tsue-cellar:” ze streszczeniem wyroku i samym wyrokiem
(317 plików, POMINIETE.tsv naprawy 148). Wyrok to osobny dokument (inny autor, inna data,
inny rodzaj) i w pliku opinii rozjeżdża metryczkę, datę i numer pozycji.

Co robi (wyłącznie gałąź orzeczenia/trybunal-sprawiedliwosci-ue, pliki z blokiem kanału):

  A) Plik opinii (Rodzaj zaczyna się od „opinia”) z blokiem, w którym stoi dokładnie jeden
     nagłówek orzeczenia „WYROK|POSTANOWIENIE TRYBUNAŁU|SĄDU …” (także z literówkami
     „WYRO”, „TRYBUNŁU” spotkanymi w źródle), a najwyżej trzy wiersze niżej „z dnia D miesiąc
     RRRR r.”. Data z nagłówka musi się zgadzać z wierszem streszczenia „Wyrok Trybunału (…)
     z dnia …” (jeśli taki wiersz jest), rodzaj też. W bloku nie może stać nagłówek opinii
     ani stanowiska rzecznika, sygnatura z metryczki musi stać w wierszu „Sprawa…”/„W sprawie…”
     bloku, a data orzeczenia musi być późniejsza niż data opinii z metryczki.
  B) Plik wyroku albo postanowienia, w którego bloku stoi INNY dokument tej samej sprawy
     rozpoznany po nagłówku: postanowienie (np. w przedmiocie środka tymczasowego) o innej
     dacie albo innym rodzaju niż metryczka, albo „STANOWISKO RZECZNIKA GENERALNEGO …
     przedstawione w dniu …”. Te same bramki: jeden nagłówek, jednoznaczna data, sygnatura
     sprawy w bloku.

  Rozpoznany blok idzie do osobnego pliku w katalogu roku daty z nagłówka:
         Sygnatura: <ta sama co w pliku, z którego wydzielono>
         Sąd: Trybunał Sprawiedliwości Unii Europejskiej
         Rodzaj: wyrok | postanowienie | stanowisko rzecznika generalnego
         Data: <data z nagłówka>
         Źródło: wydzielony|wydzielone z <nazwa pliku źródłowego>

         Treść:
         <treść bloku bez zmian — streszczenie stojące przed wyrokiem idzie razem z nim>
  Nazwa <sygnatura z nazwy pliku>_<data>.txt. Gdy w bibliotece jest już plik
  <sygnatura>_<data>*.txt tej gałęzi z tą samą treścią (po normalizacji: małe litery, same
  litery i cyfry; także bez wstępnego kodu CELEX/„Wydanie tymczasowe”) — nowy plik nie
  powstaje, blok schodzi jako kopia. Gdy jest z inną treścią — plik bez zmian, wypis do
  sprawdzenia (to zwykle ten sam wyrok w innej postaci, drugi egzemplarz byłby duplikatem).
  Zbieg samej nazwy <sygnatura>_<data>.txt w tym biegu rozstrzyga odcisk blake2b 8 hex
  („odc-” przed odciskiem z samych cyfr).
  W pliku źródłowym zostaje ciągły prefiks oryginału: od początku do końca własnej treści
  (bez bloku kanału), nic nie jest dopisywane.

Plik zostaje bez zmian i trafia do POMINIETE.tsv z powodem, gdy: daty nie da się odczytać
z nagłówka jednoznacznie, nagłówków jest kilka albo żadnego, sygnatura sprawy nie stoi
w bloku (blok z innej sprawy, np. procedura opiniodawcza 1/09, 1/13, 2/13), blok to ten sam
dokument w innej postaci (skan zbioru „Informacje dotyczące orzeczeń niepublikowanych”,
wydanie zbiorowe tego samego wyroku) — wtedy zostaje, bo nie jest osobnym dokumentem —
albo plik zmieniono w ostatnich 10 minutach.

Pliku nie nadpisuje się w miejscu: oryginał kopiowany do katalogu zdjętych, nowa postać
przez plik tymczasowy w katalogu zdjętych (ten sam dysk) i os.replace; nowy plik wchodzi
przez os.link z pliku tymczasowego (nie nadpisze pliku, który w międzyczasie powstał).
Grupa, tryb i ACL nowych plików jak u pliku źródłowego. Każdy ruch ma wiersz w MANIFEST.tsv —
cofnięcie: skopiować oryginał z kolumny sciezka_w_zdjetych na miejsce i usunąć plik
z kolumny nowa_sciezka (wiersz „nowy”).

    python-lex baza/naprawy/n155_wyroki_w_opiniach_tsue.py            # próba na sucho
    python-lex baza/naprawy/n155_wyroki_w_opiniach_tsue.py --wykonaj  # wykonanie
    python-lex baza/naprawy/n155_wyroki_w_opiniach_tsue.py --sprawdz  # sprawdzenie po wykonaniu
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
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-wyroki-w-opiniach-tsue")
MANIFEST = ZDJETE / "MANIFEST.tsv"
POMINIETE = ZDJETE / "POMINIETE.tsv"
PLAN = ZDJETE / "PLAN.tsv"
PROCESY = 8
SWIEZOSC_S = 600
SAD = "Trybunał Sprawiedliwości Unii Europejskiej"

SEPARATOR = re.compile(r"\n\nTreść z kanału [^:\n]*:\n")
MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
            "lipca": 7, "sierpnia": 8, "września": 9, "października": 10, "listopada": 11,
            "grudnia": 12}
# Nagłówek orzeczenia: same wersaliki (cytowane orzeczenia w tekście są pisane małymi).
# „WYRO” i „TRYBUNŁU” to literówki źródła (C-36/04, C-184/04).
W_NAGL_ORZ = re.compile(
    r"^[ \t]*(WYROK|WYRO|POSTANOWIENIE)[ \t]+((?:PREZESA|WICEPREZESA|[A-ZĄĆĘŁŃÓŚŹŻ ]{0,40})?"
    r"(?:TRYBUNA?ŁU|SĄDU)\b[^\n]*)$", re.M)
W_NAGL_STAN = re.compile(r"^[ \t]*STANOWISKO\s+RZECZNIKA\s+GENERALNEGO\s*$", re.M)
W_NAGL_OPINII = re.compile(r"^[ \t]*OPINIA\s+RZECZNI(?:KA|K|CZKI)\s+GENERALN(?:EGO|EJ)\s*$", re.M)
W_Z_DNIA = re.compile(r"^[ \t]*z\s+dnia\s+(\d{1,2})\s+(\w+)\s+(\d{4})\s*r\.", re.M)
# Postać niepełna spotkana w źródle: „z dnia 1 grudnia 2005 ( * )”, „1 grudnia 2005 r. ( * )” —
# przyjmowana tylko wtedy, gdy wiersz streszczenia „Wyrok Trybunału … z dnia …” podaje tę samą datę.
W_Z_DNIA_NIEPELNA = re.compile(
    r"^[ \t]*(?:z\s+dnia\s+)?(\d{1,2})\s+(\w+)\s+(\d{4})\s*(?:r\.)?\s*(?:\(\s*\*\s*\))?\s*$", re.M)
W_PRZEDST = re.compile(r"^[ \t]*przedstawione\s+w\s+dniu\s+(\d{1,2})\s+(\w+)\s+(\d{4})\s*r\.", re.M)
# Wiersz streszczenia: „Wyrok Trybunału (wielka izba) z dnia 16 czerwca 2005 r.”
W_STRESZCZ = re.compile(
    r"^(Wyrok|Postanowienie)\s+(?:prezesa\s+|wiceprezesa\s+)?(?:Trybunału|Sądu)\b[^\n]{0,120}?"
    r"z\s+dnia\s+(\d{1,2})\s+(\w+)\s+(\d{4})\s*r\.", re.M)
W_SPRAWA = re.compile(r"^[ \t]*(?:Sprawa|Sprawy|W sprawie|W sprawach)\b.*$", re.M)
W_NAZWA = re.compile(r"^(.+?)_(\d{4}-\d{2}-\d{2}|bez-daty)(?:_[^/]*)?\.txt$")
W_CELEX = re.compile(r"^\d{5}[A-Z]{1,2}\d{4}(?:_PL)?$")
RODZAJ_Z_NAGL = {"WYROK": "wyrok", "WYRO": "wyrok", "POSTANOWIENIE": "postanowienie"}
ZRODLO = {"wyrok": "wydzielony", "postanowienie": "wydzielone",
          "stanowisko rzecznika generalnego": "wydzielone"}


def norm(tekst: str) -> str:
    return re.sub(r"[\W_]+", "", tekst.lower())


def norm_sygn(tekst: str) -> str:
    return re.sub(r"[\s ]+", "", re.sub(r"[‐-―−]", "-", tekst)).upper()


def pole(tekst: str, klucz: str) -> str:
    m = re.search(rf"^{klucz}: ?(.*)$", tekst.split("\nTreść:\n", 1)[0], re.M)
    return m.group(1).strip() if m else ""


def bez_wierszy_wstepnych(blok: str) -> str:
    wiersze = blok.split("\n")
    while wiersze and (not wiersze[0].strip() or W_CELEX.match(wiersze[0].strip())
                       or wiersze[0].strip() == "Wydanie tymczasowe"):
        wiersze.pop(0)
    return "\n".join(wiersze)


def odcisk(tresc: str) -> str:
    h = hashlib.blake2b(tresc.encode("utf-8"), digest_size=4).hexdigest()
    return "odc-" + h if h.isdigit() else h


def data_iso(d: str, mies: str, rok: str) -> str | None:
    if mies not in MIESIACE:
        return None
    return f"{rok}-{MIESIACE[mies]:02d}-{int(d):02d}"


def data_pod(blok: str, poz: int, wzor: re.Pattern) -> tuple[str | None, str]:
    """Data z wiersza pod nagłówkiem: najwyżej 3 niepuste wiersze niżej (wiersz nagłówka też)."""
    wiersze = [w for w in blok[poz:poz + 600].split("\n") if w.strip()][:4]
    for w in wiersze:
        m = wzor.match(w + "\n")
        if m:
            return data_iso(*m.groups()), w.strip()
    return None, ""


def naglowki(blok: str) -> list[dict]:
    """Nagłówki dokumentów w bloku: orzeczenia, stanowiska, opinie (z datą, jeśli jest)."""
    wynik = []
    for m in W_NAGL_ORZ.finditer(blok):
        data, wiersz = data_pod(blok, m.start(), W_Z_DNIA)
        niepelna = False
        if not data:
            data, wiersz = data_pod(blok, m.start(), W_Z_DNIA_NIEPELNA)
            niepelna = bool(data)
        wynik.append({"typ": "orzeczenie", "rodzaj": RODZAJ_Z_NAGL[m.group(1)], "data": data,
                      "poz": m.start(), "wiersz": m.group(0).strip(), "wiersz_daty": wiersz,
                      "niepelna": niepelna})
    for m in W_NAGL_STAN.finditer(blok):
        data, wiersz = data_pod(blok, m.start(), W_PRZEDST)
        wynik.append({"typ": "stanowisko", "rodzaj": "stanowisko rzecznika generalnego",
                      "data": data, "poz": m.start(), "wiersz": m.group(0).strip(),
                      "wiersz_daty": wiersz})
    for m in W_NAGL_OPINII.finditer(blok):
        wynik.append({"typ": "opinia", "rodzaj": "opinia rzecznika generalnego", "data": None,
                      "poz": m.start(), "wiersz": m.group(0).strip(), "wiersz_daty": ""})
    return sorted(wynik, key=lambda n: n["poz"])


def ta_sama_postac(blok: str, sygnatura: str, rodzaj: str, data: str) -> bool:
    """Blok opisuje to samo orzeczenie: jego sygnatura i „<Rodzaj> … z dnia <data>” w tekście."""
    if not (sygnatura and re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or "")):
        return False
    plaski = re.sub(r"\s+", " ", blok)
    rok, mies, dzien = data.split("-")
    nazwa_mies = next(k for k, v in MIESIACE.items() if v == int(mies))
    w_daty = rf"z (?:dnia )?{int(dzien)} {nazwa_mies} {rok} r"
    rodz = {"wyrok": "(?:Wyrok|WYROK)", "postanowienie": "(?:Postanowienie|POSTANOWIENIE)"}.get(rodzaj)
    if not rodz or not re.search(rf"{rodz}\b[^.]{{0,160}}?{w_daty}", plaski):
        return False
    return norm_sygn(sygnatura) in norm_sygn(plaski)


def sygnatura_w_bloku(blok: str, sygnatura: str) -> bool:
    obszar = "|".join(norm_sygn(w) for w in W_SPRAWA.findall(blok[:20000]))
    return bool(sygnatura) and norm_sygn(sygnatura) in obszar


def zbadaj(sciezka: str) -> dict:
    """Rozstrzygnięcie dla jednego pliku (bez zapisu). Zwraca słownik z kluczem 'decyzja'."""
    p = Path(sciezka)
    wzgl = str(p.relative_to(BIBLIOTEKA))
    t = p.read_text(encoding="utf-8")
    wynik = {"sciezka": wzgl, "skrot": hashlib.blake2b(t.encode(), digest_size=16).hexdigest(),
             "mtime": p.stat().st_mtime}
    seps = list(SEPARATOR.finditer(t))
    if not seps:
        return {**wynik, "decyzja": "poza-zakresem"}
    if len(seps) > 1:
        return {**wynik, "decyzja": "pominiety", "powod": "wiele-blokow-kanalu"}
    sep = seps[0]
    k = t.find("\nTreść:\n")
    if k < 0 or k > sep.start():
        return {**wynik, "decyzja": "pominiety", "powod": "brak-wiersza-tresc-przed-blokiem"}
    blok = t[sep.end():]
    rodzaj_pliku = pole(t, "Rodzaj")
    sygnatura = pole(t, "Sygnatura")
    data_pliku = pole(t, "Data")
    wynik.update(rodzaj_pliku=rodzaj_pliku, sygnatura=sygnatura, nowa_postac=t[:sep.start() + 1])
    m_n = W_NAZWA.match(p.name)
    if not m_n:
        return {**wynik, "decyzja": "pominiety", "powod": "nazwa-pliku-poza-wzorem"}
    wynik["sygn_nazwy"] = m_n.group(1)
    rdzen = bez_wierszy_wstepnych(blok)
    if norm(rdzen) == norm(t[k + 8:sep.start()]):
        return {**wynik, "decyzja": "pominiety", "powod": "blok-identyczny-z-trescia-pliku"}

    plik_opinii = rodzaj_pliku.startswith("opinia")
    nagl = naglowki(blok)
    if not nagl:
        if not plik_opinii and ta_sama_postac(blok, sygnatura, rodzaj_pliku, data_pliku):
            return {**wynik, "decyzja": "zostaje",
                    "powod": "ten-sam-dokument-inna-postac-bez-naglowka"}
        if "Opinion of the Advocate-General" in blok[:400]:
            powod = "opinia-bez-naglowka-i-daty"
        elif re.match(r"\s*(?:\d{5}[A-Z]{2}\d{4}(?:_PL)?\s*)?OPINIA \d+/\d+", blok):
            powod = "blok-opinii-trybunalu-z-innej-sprawy"
        else:
            powod = "brak-nagłówka-z-datą-w-bloku"
        return {**wynik, "decyzja": "pominiety", "powod": powod}
    if len(nagl) > 1:
        return {**wynik, "decyzja": "pominiety",
                "powod": "kilka-naglowkow-w-bloku:" + "+".join(n["typ"] for n in nagl)}
    n = nagl[0]
    wynik["naglowek"], wynik["wiersz_daty"] = n["wiersz"], n["wiersz_daty"]
    if n["typ"] == "opinia":
        return {**wynik, "decyzja": "pominiety", "powod": "blok-z-opinia-rzecznika-poza-zakresem"}
    if not n["data"]:
        return {**wynik, "decyzja": "pominiety", "powod": "data-z-naglowka-nieczytelna"}
    rodzaj, data = n["rodzaj"], n["data"]
    # wiersze streszczenia „Wyrok Trybunału (…) z dnia …” przed nagłówkiem — muszą się zgadzać
    streszcz = [(RODZAJ_Z_NAGL[m.group(1).upper()], data_iso(*m.groups()[1:]), m.group(0))
                for m in W_STRESZCZ.finditer(blok[:n["poz"]])]
    wynik["wiersz_streszczenia"] = streszcz[0][2] if streszcz else ""
    if n["typ"] == "orzeczenie" and any((r, d) != (rodzaj, data) for r, d, _ in streszcz):
        return {**wynik, "decyzja": "pominiety", "powod": "streszczenie-i-naglowek-rozne-daty-lub-rodzaj"}
    if n.get("niepelna") and not streszcz:
        return {**wynik, "decyzja": "pominiety",
                "powod": "data-w-naglowku-niepelna-bez-potwierdzenia-w-streszczeniu"}
    if not sygnatura_w_bloku(blok, sygnatura):
        return {**wynik, "decyzja": "pominiety", "powod": "sygnatura-pliku-nie-w-bloku-inna-sprawa",
                "data": data}
    if plik_opinii:
        if n["typ"] != "orzeczenie":
            return {**wynik, "decyzja": "pominiety", "powod": "plik-opinii-z-blokiem-stanowiska"}
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", data_pliku) and data <= data_pliku:
            return {**wynik, "decyzja": "pominiety", "powod": "data-orzeczenia-nie-po-opinii",
                    "data": data}
    else:
        if (rodzaj, data) == (rodzaj_pliku, data_pliku):
            return {**wynik, "decyzja": "zostaje", "powod": "ten-sam-dokument-inna-postac"}
        if n["typ"] == "orzeczenie" and ta_sama_postac(blok[:n["poz"]], sygnatura, rodzaj_pliku,
                                                       data_pliku):
            return {**wynik, "decyzja": "pominiety", "powod": "blok-mieszany-niejednoznaczny"}
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", data_pliku) and data > data_pliku:
            return {**wynik, "decyzja": "pominiety", "powod": "dokument-z-bloku-pozniejszy-niz-plik",
                    "data": data}
    return {**wynik, "decyzja": "wydziel", "rodzaj": rodzaj, "data": data, "blok": blok,
            "nowy": (f"Sygnatura: {sygnatura}\nSąd: {SAD}\nRodzaj: {rodzaj}\nData: {data}\n"
                     f"Źródło: {ZRODLO[rodzaj]} z {p.name}\n\nTreść:\n{blok}")}


def lista_plikow() -> list[str]:
    return sorted(str(p) for p in GALAZ.rglob("*.txt"))


def tresc_istniejacego(sciezka: Path) -> str:
    return sciezka.read_text(encoding="utf-8").split("\nTreść:\n", 1)[-1]


def indeks_sygnatur(pliki: list[str]) -> dict[str, list[Path]]:
    """Sygnatura z nazwy (np. „C-442_03”) -> pliki gałęzi, w których nazwie stoi."""
    indeks: dict[str, list[Path]] = collections.defaultdict(list)
    for s in pliki:
        p = Path(s)
        for tok in set(re.findall(r"(?<![0-9A-Za-z])[A-Z]-\d+_\d+(?=_)", p.name)):
            indeks[tok].append(p)
    return indeks


def zaplanuj(wyniki: list[dict], indeks: dict[str, list[Path]]) -> None:
    """Cel każdego wydzielenia: kopia istniejącego pliku, nowy plik albo wypis do sprawdzenia."""
    zajete: dict[str, str] = {}
    for w in wyniki:
        if w["decyzja"] != "wydziel":
            continue
        rok = w["data"][:4]
        baza = f"{w['sygn_nazwy']}_{w['data']}"
        n_blok, n_rdzen = norm(w["blok"]), norm(bez_wierszy_wstepnych(w["blok"]))
        # pliki tej sprawy z tą datą — także pod sygnaturą łączoną („C-442_03_P_i_C-471_03_P_…”)
        istniejace = sorted({p for p in indeks.get(w["sygn_nazwy"], [])
                             if f"_{w['data']}" in p.name and str(p.relative_to(BIBLIOTEKA)) != w["sciezka"]})
        rowne = []
        for p in istniejace:
            n_ist = norm(tresc_istniejacego(p))
            if n_ist in (n_blok, n_rdzen) or norm(bez_wierszy_wstepnych(tresc_istniejacego(p))) == n_rdzen:
                rowne.append(p)
        if rowne:
            w["decyzja"], w["cel"] = "kopia", str(rowne[0].relative_to(BIBLIOTEKA))
            continue
        if istniejace:
            w["decyzja"] = "pominiety"
            w["powod"] = "w-bibliotece-jest-juz-plik-tej-sygnatury-i-daty-z-inna-trescia:" + ",".join(
                p.name for p in istniejace)
            continue
        w["cel"] = None
        for nazwa in (f"{baza}.txt", f"{baza}_{odcisk(w['blok'])}.txt"):
            wzgl = str((GALAZ / rok / nazwa).relative_to(BIBLIOTEKA))
            istn = zajete.get(wzgl)
            if istn is None and (BIBLIOTEKA / wzgl).exists():
                istn = norm(tresc_istniejacego(BIBLIOTEKA / wzgl))
            if istn is None:
                w["decyzja"], w["cel"] = "nowy", wzgl
                zajete[wzgl] = n_blok
                break
            if istn == n_blok:
                w["decyzja"], w["cel"] = "kopia", wzgl
                break
        if w["cel"] is None:
            w["decyzja"], w["powod"] = "pominiety", "nazwa-zajeta-takze-z-odciskiem"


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
        if w["decyzja"] not in ("nowy", "kopia"):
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
        if w["decyzja"] == "kopia":
            cel = BIBLIOTEKA / w["cel"]
            if not cel.exists() or norm(bez_wierszy_wstepnych(tresc_istniejacego(cel))) != norm(
                    bez_wierszy_wstepnych(w["blok"])):
                w["decyzja"], w["powod"] = "pominiety", "kopia-bez-pokrycia-w-chwili-wykonania"
                licz["pominiety-kopia-bez-pokrycia"] += 1
                continue
        shutil.copy2(zrodlo, kopia)
        if w["decyzja"] == "nowy":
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
            manifest.write(f"nowy\t{w['sciezka']}\t\t{w['cel']}\t{w['rodzaj']}-wydzielony-z-pliku\n")
            powod = f"wydzielony-{w['rodzaj']}"
        else:
            manifest.write(f"bez-nowego-pliku\t{w['sciezka']}\t\t{w['cel']}\t"
                           f"{w['rodzaj']}-juz-w-bibliotece-ta-sama-tresc\n")
            powod = f"zdjety-blok-kopia-{w['rodzaj']}"
        tmp = tymczasowy(w["nowa_postac"])
        uprawnienia(Path(tmp), zrodlo)
        os.replace(tmp, zrodlo)
        manifest.write(f"zmiana\t{w['sciezka']}\t{kopia}\t{w['sciezka']}\t{powod}\n")
        manifest.flush()
        licz[f"wykonane-{w['decyzja']}-{w['rodzaj']}"] += 1
    return licz


def sprawdz() -> int:
    """Po wykonaniu: plik źródłowy = prefiks oryginału bez bloku; nowy plik niesie blok bajt w bajt."""
    bledy = 0
    wiersze = [l.rstrip("\n").split("\t") for l in open(MANIFEST, encoding="utf-8")][1:]
    for rodzaj, sciezka, zdj, nowa, _powod in wiersze:
        if rodzaj == "zmiana":
            org = Path(zdj).read_text(encoding="utf-8")
            teraz = (BIBLIOTEKA / sciezka).read_text(encoding="utf-8")
            if not org.startswith(teraz) or SEPARATOR.search(teraz):
                print("BŁĄD zmiana", sciezka)
                bledy += 1
        elif rodzaj in ("nowy", "bez-nowego-pliku"):
            org = (ZDJETE / sciezka).read_text(encoding="utf-8")
            nowy = (BIBLIOTEKA / nowa).read_text(encoding="utf-8")
            blok = org[SEPARATOR.search(org).end():]
            tresc = nowy.split("\nTreść:\n", 1)[1]
            if rodzaj == "nowy" and tresc != blok:
                print("BŁĄD nowy plik nie niesie bloku bajt w bajt", nowa)
                bledy += 1
            if rodzaj == "bez-nowego-pliku" and norm(bez_wierszy_wstepnych(tresc)) != norm(
                    bez_wierszy_wstepnych(blok)):
                print("BŁĄD kopia nie jest tą samą treścią", nowa)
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
    pliki = lista_plikow()
    with ProcessPoolExecutor(PROCESY) as ex:
        wyniki = list(ex.map(zbadaj, pliki, chunksize=64))
    teraz = time.time()
    for w in wyniki:
        if w["decyzja"] not in ("poza-zakresem",) and teraz - w["mtime"] < SWIEZOSC_S:
            w["decyzja"], w["powod"] = "pominiety", "plik-zmieniony-w-ostatnich-10-minutach"
    zaplanuj(wyniki, indeks_sygnatur(pliki))
    if arg.wykonaj:
        if MANIFEST.exists():
            print("MANIFEST.tsv już istnieje — bieg był wykonany; przerwane", file=sys.stderr)
            return 2
        with open(MANIFEST, "w", encoding="utf-8") as m:
            m.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
            licz_w = wykonaj(wyniki, m)
        try:
            (ZDJETE / ".tmp").rmdir()
        except OSError:
            pass
    w_zakresie = [w for w in wyniki if w["decyzja"] != "poza-zakresem"]
    licz = collections.Counter(w["decyzja"] for w in w_zakresie)
    powody = collections.Counter(w["powod"].split(":")[0] for w in w_zakresie
                                 if w["decyzja"] in ("pominiety", "zostaje"))
    pom = [f"{w['sciezka']}\t{w['decyzja']}\t{w['powod']}\t{w.get('rodzaj_pliku', '')}\t{w.get('data', '')}"
           for w in w_zakresie if w["decyzja"] in ("pominiety", "zostaje")]
    plan = [f"{w['decyzja']}\t{w['sciezka']}\t{w.get('cel', '')}\t{w['rodzaj']}\t{w['data']}"
            f"\t{w.get('naglowek', '')}\t{w.get('wiersz_daty', '')}\t{w.get('wiersz_streszczenia', '')}"
            for w in w_zakresie if w["decyzja"] in ("nowy", "kopia")]
    przyrostek = "" if arg.wykonaj else ".na-sucho"
    zapisz_tsv(POMINIETE.with_suffix(przyrostek + ".tsv"), "sciezka\tdecyzja\tpowod\trodzaj_pliku\tdata", pom)
    zapisz_tsv(PLAN.with_suffix(przyrostek + ".tsv"),
               "decyzja\tsciezka\tcel\trodzaj\tdata\tnaglowek\twiersz_daty\twiersz_streszczenia", plan)
    print("próba na sucho" if not arg.wykonaj else "WYKONANIE")
    print(f"plików w gałęzi: {len(pliki)}, z blokiem kanału: {len(w_zakresie)}")
    for k, v in sorted(licz.items()):
        print(f"  {k}: {v}")
    rodzaje = collections.Counter((w["decyzja"], w["rodzaj_pliku"][:6], w["rodzaj"])
                                  for w in w_zakresie if w["decyzja"] in ("nowy", "kopia"))
    for k, v in sorted(rodzaje.items()):
        print(f"    {k}: {v}")
    print(f"  nowe z odciskiem w nazwie: "
          f"{sum(1 for w in w_zakresie if w['decyzja'] == 'nowy' and not w['cel'].endswith(w['data'] + '.txt'))}")
    print("pominięte / zostają wg powodu:")
    for k, v in powody.most_common():
        print(f"  {k}: {v}")
    if not arg.wykonaj:
        do_wydz = [w for w in w_zakresie if w["decyzja"] in ("nowy", "kopia")]
        print(f"\nlosowe {min(arg.probka, len(do_wydz))} przypadków:")
        for w in random.Random(155).sample(do_wydz, min(arg.probka, len(do_wydz))):
            print(f"- {w['sciezka']} [{w['rodzaj_pliku']}] -> {w['decyzja']} {w['cel']}")
            print(f"    nagłówek: {w.get('naglowek')!r} | {w.get('wiersz_daty')!r}")
            print(f"    streszczenie: {w.get('wiersz_streszczenia', '')[:110]!r}")
    if arg.wykonaj:
        print("wykonane:", dict(licz_w))
    return 0


if __name__ == "__main__":
    sys.exit(main())
