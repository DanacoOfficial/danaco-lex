#!/usr/bin/env python3
"""Naprawa 148: opinie rzeczników generalnych TSUE — jeden dokument w jednym pliku.

Dlaczego: w gałęzi orzeczenia/trybunal-sprawiedliwosci-ue za treścią wyroku albo
postanowienia doklejono blok „Treść z kanału tsue-cellar:”, a w nim opinię rzecznika
generalnego wydaną w tej samej sprawie. Opinia to osobny dokument (inny autor, inna data,
inny rodzaj) — w jednym pliku z wyrokiem rozjeżdża metryczkę, datę i numer pozycji.

Co robi (wyłącznie gałąź orzeczenia/trybunal-sprawiedliwosci-ue, pliki z blokiem kanału):
  a) Blok, którego treść po normalizacji (małe litery, tylko litery i cyfry; bez wiersza
     z kodem CELEX i „Wydanie tymczasowe”) jest równa treści pliku — to drugi egzemplarz
     tego samego orzeczenia: blok schodzi z pliku.
  b) Blok z opinią rzecznika generalnego (nagłówek „OPINIA RZECZNIKA GENERALNEGO” /
     „RZECZNIK GENERALNEJ” / „RZECZNICZKI GENERALNEJ” albo kod CELEX z „CC”) w pliku
     wyroku lub postanowienia — opinia idzie do osobnego pliku w tej samej gałęzi,
     w katalogu roku daty opinii:
         Sygnatura: <ta sama co w pliku orzeczenia>
         Sąd: Trybunał Sprawiedliwości Unii Europejskiej
         Rodzaj: opinia rzecznika generalnego
         Data: <data przedstawienia opinii z jej nagłówka>
         Źródło: wydzielona z <nazwa pliku orzeczenia>

         Treść:
         <treść bloku bez zmian>
     Nazwa <sygnatura z nazwy pliku>_<data opinii>.txt; przy zajętej nazwie dopisany odcisk
     8 znaków hex treści opinii (blake2b, digest_size=4), z przedrostkiem „odc-”, gdy odcisk
     złożyłby się z samych cyfr. Zajęta nazwa z tą samą treścią — nowy plik nie powstaje.
  W pliku orzeczenia zostaje ciągły fragment oryginału: od początku do końca treści
  orzeczenia (bez bloku kanału), nic nie jest dopisywane.

Plik zostaje bez zmian i trafia do POMINIETE.tsv, gdy: data opinii nie daje się odczytać
z nagłówka jednoznacznie (brak, kilka różnych dat, postać „Opinion of the Advocate-General”
bez nagłówka), sygnatury sprawy nie ma w nagłówku opinii, data opinii nie poprzedza daty
orzeczenia, blok zawiera treść orzeczenia, blok nie jest opinią ani identyczną kopią
(stanowisko rzecznika, „Informacje dotyczące orzeczeń niepublikowanych”, inna postać
wyroku, streszczenie z wyrokiem doklejone do pliku opinii), plik zmieniono w ostatnich
10 minutach.

Pliku nie nadpisuje się w miejscu: oryginał orzeczenia kopiowany do katalogu zdjętych,
nowa postać przez plik tymczasowy w katalogu zdjętych (ten sam dysk) i os.replace; nowy
plik opinii wchodzi przez os.link z pliku tymczasowego (nie nadpisze pliku, który
w międzyczasie powstał). Każdy ruch ma wiersz w MANIFEST.tsv — cofnięcie: skopiować
oryginał z katalogu zdjętych na miejsce i usunąć plik z kolumny nowa_sciezka (wiersz „nowy”).

    python-lex baza/naprawy/n148_opinie_rzecznikow_tsue.py            # próba na sucho
    python-lex baza/naprawy/n148_opinie_rzecznikow_tsue.py --wykonaj  # wykonanie
    python-lex baza/naprawy/n148_opinie_rzecznikow_tsue.py --sprawdz  # sprawdzenie po wykonaniu
    python-lex baza/naprawy/n148_opinie_rzecznikow_tsue.py --popraw-uprawnienia
        # pętla poprawkowa: pierwszy bieg (24.09.2026) zostawił plikom z manifestu tryb 0600,
        # grupę admin i puste ACL z mkstemp; teraz wykonanie samo przenosi uprawnienia wzoru
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import os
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
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-opinie-tsue")
MANIFEST = ZDJETE / "MANIFEST.tsv"
POMINIETE = ZDJETE / "POMINIETE.tsv"
PLAN = ZDJETE / "PLAN.tsv"
PROCESY = 10
SWIEZOSC_S = 600
SAD = "Trybunał Sprawiedliwości Unii Europejskiej"
RODZAJ = "opinia rzecznika generalnego"

SEPARATOR = re.compile(r"\n\nTreść z kanału [^:\n]*:\n")
MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
            "lipca": 7, "sierpnia": 8, "września": 9, "października": 10, "listopada": 11,
            "grudnia": 12}
W_NAGLOWEK_OPINII = re.compile(
    r"^OPINIA\s+RZECZNI(?:KA|K|CZKI)\s+GENERALN(?:EGO|EJ)\s*$", re.M)
W_CELEX_CC = re.compile(r"^\d{5}CC\d{4}$")
W_CELEX = re.compile(r"^\d{5}[A-Z]{1,2}\d{4}(?:_PL)?$")
W_DATA = re.compile(
    r"(?:(?:[Pp]rzedstawion[ae]|[Pp]rzedłożon[ae]|[Ww]ydan[ae])\s+w\s+dniu|z\s+dnia)"
    r"\s+(\d{1,2})\s+(\w+)\s+(\d{4})(?:\s*r\.|\s*\()")
W_SPRAWA = re.compile(r"^\s*(?:Sprawa|Sprawy|W sprawie)\b", re.M)
W_NAZWA = re.compile(r"^(.+?)_(\d{4}-\d{2}-\d{2}|bez-daty)(?:_[^/]*)?\.txt$")


def norm(tekst: str) -> str:
    return re.sub(r"[\W_]+", "", tekst.lower())


def norm_sygn(tekst: str) -> str:
    return re.sub(r"[\s ]+", "", re.sub(r"[‐-―−]", "-", tekst)).upper()


def pole(tekst: str, klucz: str) -> str:
    m = re.search(rf"^{klucz}: ?(.*)$", tekst.split("\nTreść:\n", 1)[0], re.M)
    return m.group(1).strip() if m else ""


def bez_wierszy_wstepnych(blok: str) -> str:
    """Blok bez pustych wierszy, kodu CELEX i „Wydanie tymczasowe” na początku (do porównań)."""
    wiersze = blok.split("\n")
    while wiersze and (not wiersze[0].strip() or W_CELEX.match(wiersze[0].strip())
                       or wiersze[0].strip() == "Wydanie tymczasowe"):
        wiersze.pop(0)
    return "\n".join(wiersze)


def odcisk(tresc: str) -> str:
    h = hashlib.blake2b(tresc.encode("utf-8"), digest_size=4).hexdigest()
    return "odc-" + h if h.isdigit() else h


def zbadaj(sciezka: str) -> dict:
    """Rozstrzygnięcie dla jednego pliku (bez zapisu). Zwraca słownik z kluczem 'decyzja'."""
    p = Path(sciezka)
    wzgl = str(p.relative_to(BIBLIOTEKA))
    t = p.read_text(encoding="utf-8")
    wynik = {"sciezka": wzgl, "skrot": hashlib.blake2b(t.encode(), digest_size=16).hexdigest()}
    seps = list(SEPARATOR.finditer(t))
    if not seps:
        return {**wynik, "decyzja": "poza-zakresem"}
    if len(seps) > 1:
        return {**wynik, "decyzja": "pominiety", "powod": "wiele-blokow-kanalu"}
    sep = seps[0]
    k = t.find("\nTreść:\n")
    if k < 0 or k > sep.start():
        return {**wynik, "decyzja": "pominiety", "powod": "brak-wiersza-tresc-przed-blokiem"}
    tresc_orzeczenia = t[k + 8:sep.start()]
    blok = t[sep.end():]
    nowa_postac = t[:sep.start() + 1]
    rodzaj = pole(t, "Rodzaj")
    sygnatura = pole(t, "Sygnatura")
    data_orz = pole(t, "Data")
    rdzen = bez_wierszy_wstepnych(blok)
    n_orz, n_blok = norm(tresc_orzeczenia), norm(rdzen)
    wynik.update(rodzaj=rodzaj, sygnatura=sygnatura, nowa_postac=nowa_postac)

    # a) drugi egzemplarz tego samego orzeczenia
    if n_blok and (n_blok == n_orz or norm(blok) == n_orz):
        return {**wynik, "decyzja": "kopia", "powod": "drugi-egzemplarz-tego-samego-orzeczenia"}

    naglowek = rdzen[:400]
    wiersz1 = blok.lstrip("\n").split("\n", 1)[0].strip()
    jest_opinia = bool(W_NAGLOWEK_OPINII.search(naglowek) or W_CELEX_CC.match(wiersz1))
    if not jest_opinia:
        if "Opinion of the Advocate-General" in blok[:300]:
            powod = "opinia-bez-naglowka-z-data-postac-PL"
        elif re.search(r"STANOWISKO\s+RZECZNIKA", blok[:400]):
            powod = "stanowisko-rzecznika-nie-opinia"
        elif rodzaj.startswith("opinia"):
            powod = "plik-opinii-z-doklejonym-streszczeniem-lub-wyrokiem-poza-zakresem"
        elif blok.lstrip().startswith("INFORMACJE DOTYCZĄCE ORZECZEŃ NIEPUBLIKOWANYCH"):
            powod = "blok-informacje-o-orzeczeniu-niepublikowanym-inna-postac-nie-identyczna"
        elif re.search(r"^(?:WYROK|POSTANOWIENIE)\b", rdzen[:200], re.M) or wiersz1.startswith("6"):
            powod = "blok-to-inna-postac-orzeczenia-nie-identyczna"
        else:
            powod = "blok-nie-jest-opinia-ani-kopia"
        return {**wynik, "decyzja": "pominiety", "powod": powod}
    if rodzaj not in ("wyrok", "postanowienie"):
        return {**wynik, "decyzja": "pominiety", "powod": f"opinia-w-pliku-rodzaju-{rodzaj or 'pusty'}"}

    # nagłówek opinii: do wiersza „Sprawa …” (albo pierwsze 1500 znaków)
    m_spr = W_SPRAWA.search(blok, 0, 3000)
    koniec = m_spr.start() if m_spr else 1500
    daty = set()
    for d, mies, rok in W_DATA.findall(blok[:koniec]):
        if mies not in MIESIACE:
            return {**wynik, "decyzja": "pominiety", "powod": "data-opinii-nieznany-miesiac"}
        daty.add(f"{rok}-{MIESIACE[mies]:02d}-{int(d):02d}")
    if len(daty) != 1:
        return {**wynik, "decyzja": "pominiety",
                "powod": "data-opinii-brak" if not daty else "data-opinii-niejednoznaczna"}
    data_op = daty.pop()
    if data_orz and re.fullmatch(r"\d{4}-\d{2}-\d{2}", data_orz) and data_op >= data_orz:
        return {**wynik, "decyzja": "pominiety", "powod": "data-opinii-nie-przed-orzeczeniem",
                "data_opinii": data_op}
    # sygnatura w nagłówku: początek bloku albo wiersze „Sprawa/Sprawy …” (sprawy połączone)
    obszar = norm_sygn(blok[:(m_spr.end() + 600) if m_spr else 2500]) + "|" + "|".join(
        norm_sygn(w) for w in re.findall(r"^\s*(?:Sprawa|Sprawy|W sprawie)\b.*$", blok[:10000], re.M))
    if not sygnatura or norm_sygn(sygnatura) not in obszar:
        return {**wynik, "decyzja": "pominiety", "powod": "sygnatura-nie-w-naglowku-opinii",
                "data_opinii": data_op}
    if len(W_NAGLOWEK_OPINII.findall(blok)) > 1:
        return {**wynik, "decyzja": "pominiety", "powod": "wiele-naglowkow-opinii-w-bloku"}
    if len(n_orz) > 200 and n_orz in norm(blok):
        return {**wynik, "decyzja": "pominiety", "powod": "blok-zawiera-tresc-orzeczenia"}
    m_n = W_NAZWA.match(p.name)
    if not m_n:
        return {**wynik, "decyzja": "pominiety", "powod": "nazwa-pliku-poza-wzorem"}
    return {**wynik, "decyzja": "opinia", "data_opinii": data_op, "sygn_nazwy": m_n.group(1),
            "opinia": (f"Sygnatura: {sygnatura}\nSąd: {SAD}\nRodzaj: {RODZAJ}\nData: {data_op}\n"
                       f"Źródło: wydzielona z {p.name}\n\nTreść:\n{blok}"),
            "tresc_opinii": blok}


def lista_plikow() -> list[str]:
    return sorted(str(p) for p in GALAZ.rglob("*.txt"))


def zaplanuj(wyniki: list[dict]) -> None:
    """Nazwy plików opinii; zbieg nazw rozstrzygany odciskiem, ta sama treść — bez nowego pliku."""
    zajete: dict[str, str] = {}  # ścieżka względna -> znormalizowana treść (plany tego biegu)
    for w in wyniki:
        if w["decyzja"] != "opinia":
            continue
        rok = w["data_opinii"][:4]
        baza = f"{w['sygn_nazwy']}_{w['data_opinii']}"
        n_op = norm(w["tresc_opinii"])
        kandydaci = [f"{baza}.txt", f"{baza}_{odcisk(w['tresc_opinii'])}.txt"]
        w["cel"] = None
        for nazwa in kandydaci:
            wzgl = str((GALAZ / rok / nazwa).relative_to(BIBLIOTEKA))
            istn = zajete.get(wzgl)
            if istn is None and (BIBLIOTEKA / wzgl).exists():
                istn = norm((BIBLIOTEKA / wzgl).read_text(encoding="utf-8").split("\nTreść:\n", 1)[-1])
            if istn is None:
                w["cel"], w["cel_nowy"] = wzgl, True
                zajete[wzgl] = n_op
                break
            if istn == n_op:
                w["cel"], w["cel_nowy"] = wzgl, False
                break
        if w["cel"] is None:
            w["decyzja"], w["powod"] = "pominiety", "nazwa-opinii-zajeta-takze-z-odciskiem"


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


def popraw_uprawnienia() -> int:
    """Pętla poprawkowa: pliki z manifestu dostają grupę, tryb i ACL sąsiada spoza biegu."""
    wiersze = [l.rstrip("\n").split("\t") for l in open(MANIFEST, encoding="utf-8")][1:]
    dotkniete = {w[1] for w in wiersze if w[0] == "zmiana"} | {w[3] for w in wiersze if w[0] == "nowy"}
    wzor = next(p for p in sorted(GALAZ.rglob("*.txt"))
                if str(p.relative_to(BIBLIOTEKA)) not in dotkniete)
    for wzgl in sorted(dotkniete):
        uprawnienia(BIBLIOTEKA / wzgl, wzor)
    print(f"uprawnienia poprawione: {len(dotkniete)} plików (wzór: {wzor.relative_to(BIBLIOTEKA)})")
    return 0


def wykonaj(wyniki: list[dict], manifest) -> collections.Counter:
    licz: collections.Counter = collections.Counter()
    for w in wyniki:
        if w["decyzja"] not in ("opinia", "kopia"):
            continue
        zrodlo = BIBLIOTEKA / w["sciezka"]
        # ponowny odczyt: plik musi być tym samym, który zbadano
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
        if w["decyzja"] == "opinia":
            cel = BIBLIOTEKA / w["cel"]
            if w["cel_nowy"]:
                cel.parent.mkdir(parents=True, exist_ok=True)
                tmp = tymczasowy(w["opinia"])
                uprawnienia(Path(tmp), zrodlo)
                try:
                    os.link(tmp, cel)
                except FileExistsError:
                    os.unlink(tmp)
                    os.unlink(kopia)
                    w["decyzja"], w["powod"] = "pominiety", "nazwa-opinii-zajeta-w-trakcie-biegu"
                    licz["pominiety-zbieg"] += 1
                    continue
                os.unlink(tmp)
                manifest.write(f"nowy\t{w['sciezka']}\t\t{w['cel']}\topinia-rzecznika-wydzielona-z-orzeczenia\n")
                licz["opinia-nowy-plik"] += 1
            else:
                manifest.write(f"bez-nowego-pliku\t{w['sciezka']}\t\t{w['cel']}\topinia-juz-w-bibliotece-ta-sama-tresc\n")
                licz["opinia-juz-byla"] += 1
            powod = "wydzielona-opinia-rzecznika"
        else:
            powod = w["powod"]
        tmp = tymczasowy(w["nowa_postac"])
        uprawnienia(Path(tmp), zrodlo)
        os.replace(tmp, zrodlo)
        manifest.write(f"zmiana\t{w['sciezka']}\t{kopia}\t{w['sciezka']}\t{powod}\n")
        manifest.flush()
        licz[f"zmiana-{w['decyzja']}"] += 1
    return licz


def sprawdz() -> int:
    """Po wykonaniu: każdy wiersz manifestu ma pokrycie w plikach; treść = oryginał bez zmian."""
    bledy = 0
    wiersze = [l.rstrip("\n").split("\t") for l in open(MANIFEST, encoding="utf-8")][1:]
    for rodzaj, sciezka, zdj, nowa, powod in wiersze:
        if rodzaj == "zmiana":
            org = Path(zdj).read_text(encoding="utf-8")
            teraz = (BIBLIOTEKA / sciezka).read_text(encoding="utf-8")
            if not org.startswith(teraz) or SEPARATOR.search(teraz):
                print("BŁĄD zmiana", sciezka); bledy += 1
        elif rodzaj in ("nowy", "bez-nowego-pliku"):
            org = (ZDJETE / sciezka).read_text(encoding="utf-8")
            op = (BIBLIOTEKA / nowa).read_text(encoding="utf-8")
            blok = org[SEPARATOR.search(org).end():]
            if norm(op.split("\nTreść:\n", 1)[1]) != norm(blok):
                print("BŁĄD opinia", nowa); bledy += 1
            if rodzaj == "nowy" and op.split("\nTreść:\n", 1)[1] != blok:
                print("BŁĄD opinia nie bajt w bajt", nowa); bledy += 1
    print(f"wierszy manifestu: {len(wiersze)}, błędów: {bledy}")
    return 1 if bledy else 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--sprawdz", action="store_true")
    a.add_argument("--popraw-uprawnienia", action="store_true")
    arg = a.parse_args()
    if arg.sprawdz:
        return sprawdz()
    if arg.popraw_uprawnienia:
        return popraw_uprawnienia()
    if os.stat(ZDJETE.parent).st_dev != os.stat(BIBLIOTEKA).st_dev:
        print("katalog zdjętych na innym dysku niż biblioteka — przerwane", file=sys.stderr)
        return 2
    pliki = lista_plikow()
    with ProcessPoolExecutor(PROCESY) as ex:
        wyniki = list(ex.map(zbadaj, pliki, chunksize=64))
    zaplanuj(wyniki)
    if arg.wykonaj:
        if MANIFEST.exists():
            print("MANIFEST.tsv już istnieje — bieg był wykonany; przerwane", file=sys.stderr)
            return 2
        ZDJETE.mkdir(parents=True, exist_ok=True)
        with open(MANIFEST, "w", encoding="utf-8") as m:
            m.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
            licz_w = wykonaj(wyniki, m)
        try:
            (ZDJETE / ".tmp").rmdir()
        except OSError:
            pass
    licz = collections.Counter(w["decyzja"] for w in wyniki)
    powody = collections.Counter(w["powod"] for w in wyniki if w["decyzja"] == "pominiety")
    nowe = sum(1 for w in wyniki if w["decyzja"] == "opinia" and w.get("cel_nowy"))
    z_odciskiem = sum(1 for w in wyniki if w["decyzja"] == "opinia" and w.get("cel_nowy")
                      and not w["cel"].endswith(f"_{w['data_opinii']}.txt"))
    pom = [f"{w['sciezka']}\t{w['powod']}\t{w.get('data_opinii', '')}"
           for w in wyniki if w["decyzja"] == "pominiety"]
    plan = [f"{w['decyzja']}\t{w['sciezka']}\t{w.get('cel', '')}\t{w.get('data_opinii', '')}"
            for w in wyniki if w["decyzja"] in ("opinia", "kopia")]
    przyrostek = "" if arg.wykonaj else ".na-sucho"
    zapisz_tsv(POMINIETE.with_suffix(przyrostek + ".tsv") if przyrostek else POMINIETE,
               "sciezka\tpowod\tdata_opinii", pom)
    zapisz_tsv(PLAN.with_suffix(przyrostek + ".tsv") if przyrostek else PLAN,
               "decyzja\tsciezka\tplik_opinii\tdata_opinii", plan)
    print("próba na sucho" if not arg.wykonaj else "WYKONANIE")
    print(f"plików w gałęzi: {len(pliki)}")
    for k, v in sorted(licz.items()):
        print(f"  {k}: {v}")
    print(f"  opinie do nowych plików: {nowe} (z odciskiem w nazwie: {z_odciskiem})")
    print("pominięte wg powodu:")
    for k, v in powody.most_common():
        print(f"  {k}: {v}")
    if arg.wykonaj:
        print("wykonane:", dict(licz_w))
    return 0


if __name__ == "__main__":
    sys.exit(main())
