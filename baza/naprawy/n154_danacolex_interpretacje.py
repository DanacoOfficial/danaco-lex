#!/usr/bin/env python3
"""Naprawa 154: wiersz „DanacoLex:” w metryczce interpretacji z eureki.

Dlaczego: metryka biblioteki z 24.09.2026 (dokumentacja/METRYKA-BIBLIOTEKI-20260924.md,
rozdział „Interpretacje podatkowe”) wykazała, że interpretacje wczytane z eureki nie mają
w metryczce wiersza `DanacoLex:`, a niosą `Identyfikator Danaco:` — dawny numer eureki.
Numer DanacoLex stoi w nazwie pliku jako ostatni człon (`<sygnatura>_<data>_<numer>.txt`,
u pozycji bez sygnatury `bez-sygnatury_<data>_eureka-<id>_<numer>.txt`) i jest numerem
pozycji bazy (sprawdzone w metryce: 222427252 to w `interpretacje_budowa.interpretacja`
pozycja IPPB1/415-1024/11-2/IF). Brakuje więc tylko wiersza w metryczce.

Co robi (wyłącznie gałąź `interpretacje-podatkowe`): w każdym pliku, którego metryczka
(część nad pierwszym wierszem `Treść:`) ma dokładnie jeden wiersz `Identyfikator Danaco: <cyfry>`
i nie ma wiersza `DanacoLex:`, a ostatni człon nazwy to same cyfry (bez odcisku i bez `odc-`),
dopisuje zaraz pod wierszem `Identyfikator Danaco:` wiersz `DanacoLex: <numer z nazwy>`.
Wiersz `Identyfikator Danaco:` zostaje, treść i reszta metryczki bez zmian (sprawdzane:
nowa postać bez dopisanego wiersza jest bajt w bajt równa staremu plikowi).

Czego nie robi — wypisuje z powodem:
  * plik ma wiersz `DanacoLex:` różny od numeru z nazwy (nie zmienia go),
  * ostatni człon nazwy nie jest samymi cyframi albo ma 8 lub 16 cyfr (postać odcisku),
  * nazwa z `eureka-<id>`, w której id nie zgadza się z `Identyfikator Danaco:`,
  * numer z nazwy stoi już w innym pliku gałęzi (w nazwie albo w wierszu `DanacoLex:`),
  * plik zmieniony w ostatnich 10 minutach (pracuje nad nim ktoś inny),
  * plik nieczytelny jako UTF-8.

Pliku nie nadpisuje się w miejscu (zasada 7 opisu biblioteki): oryginał najpierw trafia kopią
do katalogu zdjętych, nowa postać powstaje w pliku tymczasowym na tym samym dysku poza
biblioteką (grupa, prawa i ACL jak u sąsiednich plików) i wchodzi przez os.replace. Każda
zmiana ma wiersz w MANIFEST.tsv (rodzaj, ścieżka, ścieżka_w_zdjętych, nowa_ścieżka, powód);
cofnięcie = przeniesienie kopii z powrotem. Wykaz pominiętych: POMINIETE.tsv obok manifestu.

    python-lex baza/naprawy/n154_danacolex_interpretacje.py            # próba na sucho
    python-lex baza/naprawy/n154_danacolex_interpretacje.py --wykonaj  # wykonanie
"""
from __future__ import annotations

import argparse
import os
import random
import re
import shutil
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALAZ = BIBLIOTEKA / "interpretacje-podatkowe"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-danacolex-interpretacje")
TYMCZASOWE = ZDJETE / ".tymczasowe"
MANIFEST = ZDJETE / "MANIFEST.tsv"
POMINIETE = ZDJETE / "POMINIETE.tsv"
POWOD = "dopisany wiersz DanacoLex z numeru w nazwie (interpretacja z eureki)"
ACL = "system.posix_acl_access"
SWIEZOSC_S = 600

W_NAZWA = re.compile(r"^(?P<syg>.+)_(?P<data>\d{4}-\d{2}-\d{2}|bez-daty)"
                     r"(?:_eureka-(?P<eureka>\d+))?_(?P<ostatni>[^_]+)\.txt$")
W_ID = re.compile(r"^Identyfikator Danaco: *(\d+) *$")


def metryczka(tekst: str) -> str:
    return tekst.split("\nTreść:", 1)[0]


def ocen(sciezka: Path) -> tuple[str, str, str]:
    """(werdykt, numer, szczegół); werdykt: 'do-zmiany', 'juz-jest', 'poza' albo powód pominięcia."""
    try:
        tekst = sciezka.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return "nieczytelny-utf8", "", ""
    wiersze = metryczka(tekst).split("\n")
    idy = [w for w in wiersze if w.startswith("Identyfikator Danaco:")]
    dl = [w for w in wiersze if w.startswith("DanacoLex:")]
    m = W_NAZWA.match(sciezka.name)
    numer = m.group("ostatni") if m else ""
    if not idy:
        # Poza zakresem; numer z wiersza DanacoLex liczy się tylko do sprawdzenia zbiegów.
        wartosc = dl[0].split(":", 1)[1].strip() if dl else ""
        return "poza", wartosc if wartosc.isdigit() else "", ""
    if dl:
        wartosc = dl[0].split(":", 1)[1].strip()
        if len(dl) == 1 and wartosc == numer:
            return "juz-jest", numer, ""
        return "danacolex-rozny-od-nazwy", numer, " | ".join(dl)
    if len(idy) > 1:
        return "kilka-wierszy-identyfikatora", numer, " | ".join(idy)
    mid = W_ID.match(idy[0])
    if not mid:
        return "identyfikator-nie-liczba", numer, idy[0]
    if not m or not numer.isdigit():
        return "ostatni-czlon-nie-cyfry", numer, sciezka.name
    if len(numer) in (8, 16):
        return "numer-w-postaci-odcisku", numer, sciezka.name
    if m.group("eureka") and m.group("eureka") != mid.group(1):
        return "eureka-rozna-od-identyfikatora", numer, f"{m.group('eureka')} != {mid.group(1)}"
    return "do-zmiany", numer, ""


def nowa_postac(tekst: str, numer: str) -> str:
    glowa, znacznik, reszta = tekst.partition("\nTreść:")
    wiersze = glowa.split("\n")
    i = next(k for k, w in enumerate(wiersze) if w.startswith("Identyfikator Danaco:"))
    wiersze.insert(i + 1, f"DanacoLex: {numer}")
    return "\n".join(wiersze) + znacznik + reszta


def zbadaj_katalog(katalog: str) -> list[tuple[str, str, str, str]]:
    wynik = []
    for nazwa in sorted(os.listdir(katalog)):
        p = Path(katalog) / nazwa
        if p.is_file() and not p.is_symlink() and nazwa.endswith(".txt"):
            werdykt, numer, szczegol = ocen(p)
            wynik.append((str(p.relative_to(GALAZ)), werdykt, numer, szczegol))
    return wynik


def wzorzec_katalogu(katalog: Path, pomin: set[str]) -> tuple[int, bytes | None]:
    """Grupa katalogu i ACL sąsiedniego pliku tej grupy spoza zmienianych."""
    gid = katalog.stat().st_gid
    # Gdy w katalogu nie ma takiego sąsiada, wzorzec daje sąsiedni rocznik tej gałęzi
    # (wszystkie roczniki mają tę samą grupę i ACL domyślne).
    for k in [katalog] + sorted(p for p in GALAZ.iterdir() if p.is_dir() and p != katalog):
        with os.scandir(k) as it:
            for e in it:
                if (k == katalog and e.name in pomin) or not e.is_file():
                    continue
                if e.stat().st_gid == gid:
                    try:
                        return gid, os.getxattr(e.path, ACL)
                    except OSError:
                        continue
    return gid, None


def zmien_katalog(zadanie: tuple[str, list[tuple[str, str]]]) -> Counter:
    katalog_wzgl, pliki = zadanie
    liczby: Counter[str] = Counter()
    katalog = GALAZ / katalog_wzgl
    gid, acl = wzorzec_katalogu(katalog, {Path(w).name for w, _ in pliki})
    fd_man = os.open(MANIFEST, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o664)
    fd_pom = os.open(POMINIETE, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o664)
    try:
        for wzgl, numer in pliki:
            sciezka = GALAZ / wzgl
            st = sciezka.stat()
            if time.time() - st.st_mtime < SWIEZOSC_S:
                os.write(fd_pom, f"interpretacje-podatkowe/{wzgl}\tzmieniony-w-ostatnich-10-min\t{numer}\t\n".encode())
                liczby["pominiety-swiezy"] += 1
                continue
            stare = sciezka.read_bytes()
            werdykt, numer2, _ = ocen(sciezka)
            if werdykt != "do-zmiany" or numer2 != numer:
                os.write(fd_pom, f"interpretacje-podatkowe/{wzgl}\tzmienil-sie-w-trakcie\t{numer}\t{werdykt}\n".encode())
                liczby["pominiety-zmiana-w-trakcie"] += 1
                continue
            tekst = stare.decode("utf-8")
            nowy = nowa_postac(tekst, numer)
            assert nowy.replace(f"\nDanacoLex: {numer}\n", "\n", 1) == tekst, wzgl
            kopia = ZDJETE / "interpretacje-podatkowe" / wzgl
            kopia.parent.mkdir(parents=True, exist_ok=True)
            if kopia.exists():
                raise RuntimeError(f"kopia już istnieje, nie nadpisuję: {kopia}")
            shutil.copy2(sciezka, kopia)
            tymczasowy = TYMCZASOWE / f"{os.getpid()}-{sciezka.name}"
            tymczasowy.write_bytes(nowy.encode("utf-8"))
            os.chmod(tymczasowy, st.st_mode & 0o7777 | 0o664)
            os.chown(tymczasowy, -1, gid)
            if acl is not None:
                os.setxattr(tymczasowy, ACL, acl)
            os.write(fd_man, (f"zmiana\tinterpretacje-podatkowe/{wzgl}\t{kopia}\t"
                              f"interpretacje-podatkowe/{wzgl}\t{POWOD}\n").encode())
            os.replace(tymczasowy, sciezka)
            liczby["zmienione"] += 1
    finally:
        os.close(fd_man)
        os.close(fd_pom)
    return liczby


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--procesy", type=int, default=8)
    a.add_argument("--probka", type=int, default=20)
    arg = a.parse_args()

    katalogi = [k for k, _d, pliki in os.walk(GALAZ) if pliki]
    rekordy: list[tuple[str, str, str, str]] = []
    with ProcessPoolExecutor(max_workers=min(arg.procesy, 8)) as pula:
        for czesc in pula.map(zbadaj_katalog, katalogi):
            rekordy.extend(czesc)

    # Numer może stać tylko w jednym pliku gałęzi: w nazwie albo w wierszu DanacoLex.
    wystapienia: Counter[str] = Counter()
    for wzgl, werdykt, numer, _ in rekordy:
        if numer.isdigit() and werdykt in ("do-zmiany", "juz-jest", "poza"):
            wystapienia[numer] += 1
    do_zmiany: dict[str, list[tuple[str, str]]] = {}
    pominiete: list[str] = []
    liczby: Counter[str] = Counter()
    for wzgl, werdykt, numer, szczegol in rekordy:
        if werdykt == "do-zmiany" and wystapienia[numer] > 1:
            werdykt, szczegol = "numer-w-kilku-plikach", str(wystapienia[numer])
        liczby[werdykt] += 1
        if werdykt == "do-zmiany":
            do_zmiany.setdefault(str(Path(wzgl).parent), []).append((wzgl, numer))
        elif werdykt not in ("poza", "juz-jest"):
            pominiete.append(f"interpretacje-podatkowe/{wzgl}\t{werdykt}\t{numer}\t{szczegol}")

    print(f"plików w gałęzi: {len(rekordy)}")
    for k, v in sorted(liczby.items()):
        print(f"  {k:36} {v}")

    wszystkie = [p for grupa in do_zmiany.values() for p in grupa]
    random.seed(154)
    for wzgl, numer in random.sample(wszystkie, min(arg.probka, len(wszystkie))):
        tekst = (GALAZ / wzgl).read_text(encoding="utf-8")
        glowa = metryczka(nowa_postac(tekst, numer))
        print(f"\n== {wzgl}\n" + "\n".join("   " + w for w in glowa.split("\n")[:9]))

    if not arg.wykonaj:
        print("\npróba na sucho — nic nie zmieniono")
        return 0

    ZDJETE.mkdir(parents=True, exist_ok=True)
    TYMCZASOWE.mkdir(parents=True, exist_ok=True)
    with open(POMINIETE, "a", encoding="utf-8") as f:
        if f.tell() == 0:
            f.write("ścieżka\tpowód\tnumer_z_nazwy\tszczegół\n")
        f.writelines(w + "\n" for w in pominiete)
    if not MANIFEST.exists():
        MANIFEST.write_text("rodzaj\tścieżka\tścieżka_w_zdjętych\tnowa_ścieżka\tpowód\n", encoding="utf-8")
    suma: Counter[str] = Counter()
    with ProcessPoolExecutor(max_workers=min(arg.procesy, 8)) as pula:
        for wynik in pula.map(zmien_katalog, sorted(do_zmiany.items())):
            suma.update(wynik)
    TYMCZASOWE.rmdir()
    print("\nwykonanie:")
    for k, v in sorted(suma.items()):
        print(f"  {k:36} {v}")
    print(f"manifest: {MANIFEST}\npominięte: {POMINIETE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
