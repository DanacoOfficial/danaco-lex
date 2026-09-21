#!/usr/bin/env python3
"""Paczki orzecznictwa (`.jsonl`, `.jsonl.zst`) rozłożone na pliki biblioteki.

W `zrodla_biblioteka/orzeczenia/` zostały paczki z rekordami: korpus starej bazy,
standardyprawa, treści Portalu MS, biegi SN. Każdy rekord to orzeczenie, a biblioteka
ma trzymać jedno orzeczenie w jednym pliku `.txt`. Ten bieg przechodzi paczki
strumieniowo i dla każdego rekordu robi jedno:

  nowy         — orzeczenia o tej sygnaturze i dacie nie ma w bibliotece: zakłada plik,
  uzupelniony  — plik biblioteki jest, ale niesie samą metrykę portalu (krótki, ze
                 znamieniem karty): treść z paczki wchodzi w miejsce metryki,
  pominiety    — orzeczenie jest w bibliotece z własną treścią: rekord nic nie dokłada.

Rekordy bez sygnatury albo bez daty idą do wykazu, nie do biblioteki. Nic nie jest
kasowane — podmieniony plik biblioteki ma kopię w `kwarantanna/2026-09-21-paczki/`.

Rejestr: `ewidencja/orzeczenia/PACZKI-WYKONANIE-20260921.tsv`.

    python-lex baza/naprawy/126_paczki_orzeczen_do_biblioteki.py --na-sucho --paczka korpus
    python-lex baza/naprawy/126_paczki_orzeczen_do_biblioteki.py --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
# Wykaz orzeczeń bazy (sygnatura, data, G/D) — bez niego rekordy orzeczeń oznaczonych
# w bazie jako dublety wyglądają na nowe, bo biblioteka celowo nie ma dla nich plików.
WYKAZ_BAZY = Path(os.environ.get("DANACO_LEX_WYKAZ_BAZY", "")) if os.environ.get(
    "DANACO_LEX_WYKAZ_BAZY") else None
BIBLIOTEKA = KORZEN / "zrodla_biblioteka" / "orzeczenia"
KWARANTANNA = miejsca.ROBOCZE / "kopie-przed-zmiana" / "2026-09-21-paczki"
REJESTR = ROBOCZE / "orzeczenia" / "PACZKI-WYKONANIE-20260921.tsv"
PROG_KARTY = 2500          # plik biblioteki krótszy niż to i ze znamieniem karty = sama metryka
GONT = 8

PACZKI = {
    "korpus": "korpus",
    "standardyprawa": "standardyprawa",
    "portal-ms-tresc": "portal",
    "portal-ms-brakujace": "portal",
    "sn": "sn",
    "sn-p2-uzupelnienia": "sn",
}
INSTANCJE = (
    "wojewodzkie-sady-administracyjne", "naczelny-sad-administracyjny", "sady-okregowe",
    "sad-najwyzszy", "sady-rejonowe", "sady-apelacyjne", "krajowa-izba-odwolawcza",
    "trybunal-sprawiedliwosci-ue", "trybunal-konstytucyjny", "europejski-trybunal-praw-czlowieka",
    "sady-powszechne-szczebel-nieustalony", "inne-organy",
)
INSTANCJA_TYPU = {
    "WSA": "wojewodzkie-sady-administracyjne", "NSA": "naczelny-sad-administracyjny",
    "SN": "sad-najwyzszy", "SA": "sady-apelacyjne", "SO": "sady-okregowe",
    "SR": "sady-rejonowe", "KIO": "krajowa-izba-odwolawcza", "TK": "trybunal-konstytucyjny",
    "TSUE": "trybunal-sprawiedliwosci-ue", "ETPCz": "europejski-trybunal-praw-czlowieka",
}
SADY = (
    ("Naczelny Sąd Administracyjny", "naczelny-sad-administracyjny"),
    ("Wojewódzki Sąd Administracyjny", "wojewodzkie-sady-administracyjne"),
    ("Sąd Najwyższy", "sad-najwyzszy"),
    ("Sąd Apelacyjny", "sady-apelacyjne"),
    ("Sąd Okręgowy", "sady-okregowe"),
    ("Sąd Rejonowy", "sady-rejonowe"),
    ("Trybunał Konstytucyjny", "trybunal-konstytucyjny"),
    ("Krajowa Izba Odwoławcza", "krajowa-izba-odwolawcza"),
)
W_ZNAMIE_KARTY = re.compile(r"Stan prawny aktualny na:|Artykuły przypisane do orzeczenia")
W_ZNACZNIK = re.compile(r"<[^>]+>")
W_DATA = re.compile(r"(\d{4}-\d{2}-\d{2})")


def klucz_sygnatury(syg: str) -> str:
    """Klucz bez separatorów: „XII 1 Co 3701/15", „XII_1Co_3701_15" i „XII 1Co 3701/15"
    dają ten sam klucz. Bez tego ten sam wyrok zapisany dwoma sposobami wygląda na dwa."""
    return re.sub(r"[^A-Z0-9]", "", syg.upper().replace("Ł", "L").replace("Ó", "O"))


def bez_znacznikow(tekst: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", html.unescape(W_ZNACZNIK.sub(" ", tekst))).strip()


def gonty(tekst: str) -> set[str]:
    slowa = tekst.lower().split()
    if len(slowa) < GONT:
        return {" ".join(slowa)} if slowa else set()
    return {" ".join(slowa[i:i + GONT]) for i in range(len(slowa) - GONT + 1)}


def indeks_biblioteki() -> tuple[dict[str, tuple[str, int]], dict[str, list[str]]]:
    """Dwa indeksy: „sygnatura|data" → (ścieżka, rozmiar) oraz sygnatura → ścieżki.

    Drugi jest konieczny, bo daty w paczkach starej bazy rozjeżdżają się z datami
    biblioteki (OSK 169/04: paczka 2002-05-21, biblioteka 2004-05-21). Bez niego
    każde takie orzeczenie wyglądałoby na nowe i weszłoby drugi raz.
    """
    indeks: dict[str, tuple[str, int]] = {}
    po_sygnaturze: dict[str, list[str]] = {}
    for instancja in INSTANCJE:
        korzen = BIBLIOTEKA / instancja
        if not korzen.is_dir():
            continue
        for rok in os.scandir(korzen):
            if not rok.is_dir():
                continue
            for wpis in os.scandir(rok.path):
                czesci = wpis.name.removesuffix(".txt").rsplit("_", 2)
                if len(czesci) != 3:
                    continue
                syg, data, _nr = czesci
                kl = klucz_sygnatury(syg)
                klucz = f"{kl}|{data}"
                if klucz not in indeks:
                    indeks[klucz] = (wpis.path, wpis.stat().st_size)
                po_sygnaturze.setdefault(kl, []).append(wpis.path)
    return indeks, po_sygnaturze


# --- czytniki paczek: każdy oddaje (sygnatura, data, sad, rodzaj, teza, tekst) ------

def _rekordy_pliku(sciezka: Path):
    if sciezka.suffix == ".zst":
        with subprocess.Popen(["zstdcat", str(sciezka)], stdout=subprocess.PIPE) as proces:
            yield from io.TextIOWrapper(proces.stdout, encoding="utf-8", errors="replace")
    else:
        with sciezka.open(encoding="utf-8", errors="replace") as f:
            yield from f


# Sygnatura sądowa: „I SA/Gd 2069/02", „FSK 389/04", „XII 1 Co 3701/15", „X P(upr) 776/11".
# Kończy się numerem i rokiem, zaczyna oznaczeniem literowym — tylko tyle da się przyjąć,
# bo zapisów jest kilkadziesiąt.
W_SYGNATURA = re.compile(r"[A-ZĄĆĘŁŃÓŚŹŻIVXL][A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9/().\- ]{0,34}\d{1,5}\s?/\s?\d{2,4}")
W_SYGN_AKT = re.compile(r"Sygn(?:atura)?\.?\s*(?:akt[:.]?)?\s*([^\n]{3,40})", re.IGNORECASE)


def poprawna_sygnatura(syg: str) -> bool:
    syg = (syg or "").strip()
    if not syg or len(syg) > 40 or not any(z.isalpha() for z in syg):
        return False
    if " i " in syg or syg.count("/") > 2:      # dwie sygnatury w jednym napisie
        return False
    return bool(re.search(r"\d{1,5}\s?/\s?\d{2,4}$", syg))
W_NAGLOWEK_KORPUSU = re.compile(
    r"^\s*(?P<rodzaj>[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+)\s+(?P<sad>.{3,80}?)\s+"
    r"(?P<data>\d{4}-\d{2}-\d{2})\s+(?P<ogon>.{0,60})")
W_SCIEZKA_KORPUSU = re.compile(r"-(?P<data>\d{4}-\d{2}-\d{2})-(?P<syg>.+?)-\d+\.rtf$")


def sygnatura_z_nazwy(kawalki: str) -> str:
    """„i-sa-gd-1119-01" → „I SA/Gd 1119/01", „fsk-389-04" → „FSK 389/04".

    Nazwa pliku archiwum zapisuje sygnaturę łącznikami. Dwie końcowe grupy cyfr to numer
    i rok, człony literowe to oznaczenie izby i wydziału — ostatni po ukośniku.
    """
    czlony = [c for c in kawalki.split("-") if c]
    cyfry = [c for c in czlony if c.isdigit()]
    litery = [c for c in czlony if not c.isdigit()]
    if len(cyfry) < 2 or not litery:
        return ""
    numer = f"{cyfry[-2].lstrip('0') or '0'}/{cyfry[-1]}"
    if len(litery) == 1:
        glowa = litery[0].upper()
    elif len(litery) == 2:
        glowa = f"{litery[0].upper()} {litery[1].upper()}"
    else:
        glowa = f"{litery[0].upper()} {litery[1].upper()}/{litery[2].capitalize()}"
        if len(litery) > 3:
            glowa += " " + " ".join(c.capitalize() for c in litery[3:])
    return f"{glowa} {numer}"


def czytaj_korpus(d: dict) -> tuple[str, str, str, str, str, str]:
    """Metryka z nagłówka treści, nie z pól rekordu.

    W korpusie starej bazy pola `sygnatura` i `data_wyroku` bywają rozjechane z treścią:
    rekord podpisany „I SA/Gd 2069/02" niesie wyrok „FSK 389/04" z 2004-11-08 (to samo
    mówi `sciezka`). Naprawa 96 poprawiła to w bazie wedle wiersza metryki wydawcy —
    tutaj czytamy tak samo, a pola rekordu zostają dopiero jako trzecie wyjście.
    """
    tekst = d.get("tekst") or ""
    naglowek = W_NAGLOWEK_KORPUSU.match(tekst[:400].replace("\n", " "))
    if naglowek:
        syg = W_SYGNATURA.search(naglowek.group("ogon"))
        if syg and poprawna_sygnatura(syg.group(0)):
            return (syg.group(0).strip(), naglowek.group("data"), naglowek.group("sad"),
                    naglowek.group("rodzaj").lower(), d.get("teza") or "", tekst)
    plaski = " ".join(tekst[:1500].split())
    z_aktu = W_SYGN_AKT.search(plaski)
    if z_aktu:
        kandydat = W_SYGNATURA.search(z_aktu.group(1))
        if kandydat and poprawna_sygnatura(kandydat.group(0)):
            data_z_tekstu = W_DATA.search(plaski)
            return (kandydat.group(0).strip(),
                    (data_z_tekstu.group(1) if data_z_tekstu else (d.get("data_wyroku") or "")[:10]),
                    d.get("sad") or "", d.get("rodzaj") or "", d.get("teza") or "", tekst)
    sciezka = W_SCIEZKA_KORPUSU.search(d.get("sciezka") or "")
    if sciezka:
        syg = sygnatura_z_nazwy(sciezka.group("syg"))
        # Sygnaturę z nazwy pliku przyjmujemy tylko wtedy, gdy stoi także w treści —
        # inaczej mogłaby założyć plik pod zmyśloną nazwą.
        if syg and " ".join(tekst[:4000].split()).find(syg) >= 0:
            return (syg, sciezka.group("data"), d.get("sad") or "", d.get("rodzaj") or "",
                    d.get("teza") or "", tekst)
    return (d.get("sygnatura") or "", (d.get("data_wyroku") or "")[:10], d.get("sad") or "",
            d.get("rodzaj") or "", d.get("teza") or "", tekst)


def czytaj_standardyprawa(d: dict) -> tuple[str, str, str, str, str, str]:
    return (d.get("sygnatura") or "", (d.get("data_wyroku") or "")[:10], d.get("sad") or "",
            d.get("rodzaj") or "", d.get("teza") or "", d.get("tekst") or "")


def czytaj_portal(d: dict) -> tuple[str, str, str, str, str, str]:
    xml = d.get("szczegoly") or ""
    syg = re.search(r"<signature>(.*?)</signature>", xml, re.DOTALL)
    data = re.search(r"<date>(\d{4}-\d{2}-\d{2})", xml)
    sad = re.search(r"<courtName>(.*?)</courtName>", xml, re.DOTALL)
    rodzaj = re.search(r"<judgementType>(.*?)</judgementType>", xml, re.DOTALL)
    tresc = re.search(r"<textContent>(.*?)</textContent>", xml, re.DOTALL)
    surowa = tresc.group(1) if tresc else (d.get("tresc") or "")
    return ((syg.group(1).strip() if syg else ""), (data.group(1) if data else ""),
            (html.unescape(sad.group(1)).strip() if sad else ""),
            (rodzaj.group(1).strip().lower() if rodzaj else ""), "", bez_znacznikow(surowa))


def czytaj_sn(d: dict) -> tuple[str, str, str, str, str, str]:
    m = d.get("metryka") or {}
    forma = (m.get("forma_orzeczenia") or "").replace(" SN", "").strip().lower()
    return ((m.get("sygnatura_sprawy") or ""), (m.get("data_wydania") or "")[:10],
            "Sąd Najwyższy", forma, "", bez_znacznikow(d.get("tresc") or ""))


CZYTNIKI = {"korpus": czytaj_korpus, "standardyprawa": czytaj_standardyprawa,
            "portal": czytaj_portal, "sn": czytaj_sn}

_INDEKS: dict[str, tuple[str, int]] = {}
_PO_SYGNATURZE: dict[str, list[str]] = {}
_DUBLETY: set[int] = set()
_GLOWNE: set[int] = set()
_BAZA_SYG: set[int] = set()
_WYKONAJ = False


def odcisk(klucz: str) -> int:
    """Ośmiobajtowy odcisk klucza — zbiór 2,9 mln napisów zjadałby wielokrotnie więcej."""
    return int.from_bytes(hashlib.blake2b(klucz.encode("utf-8"), digest_size=8).digest(), "big")


def wykaz_bazy(sciezka: Path) -> tuple[set[int], set[int], set[int]]:
    glowne: set[int] = set()
    dublety: set[int] = set()
    sygnatury: set[int] = set()
    with sciezka.open(encoding="utf-8", errors="replace") as f:
        for linia in f:
            pola = linia.rstrip("\n").split("\t")
            if len(pola) < 3:
                continue
            syg, data, rodzaj = pola[0], pola[1], pola[2]
            kl = klucz_sygnatury(syg)
            (dublety if rodzaj == "D" else glowne).add(odcisk(f"{kl}|{data}"))
            sygnatury.add(odcisk(kl))
    return glowne, dublety, sygnatury


def _przygotuj(indeks: dict[str, tuple[str, int]], po_sygnaturze: dict[str, list[str]],
               glowne: set[int], dublety: set[int], sygnatury: set[int], wykonaj: bool) -> None:
    global _INDEKS, _PO_SYGNATURZE, _GLOWNE, _DUBLETY, _BAZA_SYG, _WYKONAJ
    _INDEKS, _PO_SYGNATURZE, _WYKONAJ = indeks, po_sygnaturze, wykonaj
    _GLOWNE, _DUBLETY, _BAZA_SYG = glowne, dublety, sygnatury


def instancja_z_sadu(sad: str, sad_typ: str, galaz: str) -> str:
    if sad_typ and sad_typ.upper() in INSTANCJA_TYPU:
        return INSTANCJA_TYPU[sad_typ.upper()]
    for wzor, instancja in SADY:
        if wzor in sad:
            return instancja
    if galaz.startswith("sn"):
        return "sad-najwyzszy"
    return "sady-powszechne-szczebel-nieustalony"


def wolna_sciezka(katalog: Path, nazwa: str) -> Path:
    cel = katalog / nazwa
    if not cel.exists():
        return cel
    trzon, kropka, ogon = nazwa.rpartition(".")
    for i in range(2, 60):
        cel = katalog / f"{trzon}-{i}{kropka}{ogon}"
        if not cel.exists():
            return cel
    raise RuntimeError(f"nie ma wolnej nazwy dla {nazwa}")


def plik_biblioteki(syg: str, data: str, sad: str, rodzaj: str, teza: str, tekst: str,
                    galaz: str, sad_typ: str) -> tuple[str, str]:
    instancja = instancja_z_sadu(sad, sad_typ, galaz)
    katalog = BIBLIOTEKA / instancja / data[:4]
    nazwa = re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż_.-]", "", re.sub(r"[\s/]+", "_", syg.strip()))
    cel = wolna_sciezka(katalog, f"{nazwa}_{data}.txt")
    czesci = [f"Sygnatura: {syg}", f"Sąd: {sad}", f"Rodzaj: {rodzaj}", f"Data: {data}",
              "Gałąź: ", "DanacoLex: ", f"Źródło: {galaz}", ""]
    if teza.strip():
        czesci += ["Teza:", teza.strip(), ""]
    czesci += ["Treść:", tekst.strip(), ""]
    if _WYKONAJ:
        katalog.mkdir(parents=True, exist_ok=True)
        cel.write_text("\n".join(czesci), encoding="utf-8")
    return "nowy", str(cel)


def przetworz_plik(zadanie: tuple[str, str]) -> tuple[Counter, list[str]]:
    galaz, sciezka_txt = zadanie
    czytnik = CZYTNIKI[PACZKI[galaz]]
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    for linia in _rekordy_pliku(Path(sciezka_txt)):
        linia = linia.strip()
        if not linia:
            continue
        try:
            d = json.loads(linia)
        except json.JSONDecodeError:
            liczby["rekord-nieczytelny"] += 1
            continue
        syg, data, sad, rodzaj, teza, tekst = czytnik(d)
        if syg and not poprawna_sygnatura(syg):
            liczby["sygnatura-nierozpoznana"] += 1
            continue
        if not syg or not W_DATA.fullmatch(data or "") or len(tekst.strip()) < 200:
            liczby["rekord-bez-metryki-albo-tresci"] += 1
            continue
        kl = klucz_sygnatury(syg)
        o = odcisk(f"{kl}|{data}")
        if o in _DUBLETY and o not in _GLOWNE:
            # Baza zna to orzeczenie jako dublet: plik niesie orzeczenie główne.
            liczby["pominiety-dublet"] += 1
            continue
        wpis = _INDEKS.get(f"{kl}|{data}")
        if wpis is None:
            # Data z paczki nie trafia: sprawdzamy treścią, czy to samo orzeczenie nie
            # stoi już w bibliotece pod inną datą.
            moje = gonty(tekst)
            pod_inna_data, pokrycie = "", 0.0
            for kandydat in _PO_SYGNATURZE.get(kl, [])[:8]:
                try:
                    wzor = Path(kandydat).read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                pok = len(moje & gonty(wzor)) / len(moje) if moje else 1.0
                if pok > pokrycie:
                    pod_inna_data, pokrycie = kandydat, pok
                if pokrycie >= 0.9:
                    break
            if pokrycie >= 0.9:
                liczby["pominiety-inna-data"] += 1
                wiersze.append(f"{galaz}\t{sciezka_txt}\t{syg}\t{data}\tpominiety-inna-data\t"
                               f"{pod_inna_data}\tta sama treść pod inną datą, pokrycie={pokrycie:.3f}")
                continue
            if odcisk(kl) in _BAZA_SYG or kl in _PO_SYGNATURZE:
                # Sygnatura jest znana, ale pod inną datą i z inną treścią: albo data
                # w paczce jest zła, albo to inne orzeczenie tej sprawy. Nie zakładamy
                # pliku na domysł — idzie do obejrzenia.
                liczby["do-obejrzenia"] += 1
                wiersze.append(f"{galaz}\t{sciezka_txt}\t{syg}\t{data}\tdo-obejrzenia\t"
                               f"{pod_inna_data}\tsygnatura znana pod inną datą, pokrycie={pokrycie:.3f}")
                continue
            klasa, cel = plik_biblioteki(syg, data, sad, rodzaj, teza, tekst, galaz,
                                         d.get("sad_typ") or "")
            liczby[klasa] += 1
            uwaga = (f"sygnatura w bibliotece pod inną datą, pokrycie={pokrycie:.3f}"
                     if pod_inna_data else "")
            wiersze.append(f"{galaz}\t{sciezka_txt}\t{syg}\t{data}\t{klasa}\t{cel}\t{uwaga}")
            continue
        sciezka_pliku, rozmiar = wpis
        if rozmiar >= PROG_KARTY:
            liczby["pominiety"] += 1
            continue
        stare = Path(sciezka_pliku).read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^Treść:\s*$", stare, re.MULTILINE)
        stara_tresc = stare[m.end():].strip() if m else ""
        if not m or not W_ZNAMIE_KARTY.search(stara_tresc) or len(tekst) <= len(stara_tresc):
            liczby["pominiety"] += 1
            continue
        if _WYKONAJ:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sciezka_pliku, wolna_sciezka(KWARANTANNA, Path(sciezka_pliku).name))
            Path(sciezka_pliku).write_text(stare[:m.end()] + "\n" + tekst.strip() + "\n",
                                           encoding="utf-8")
        liczby["uzupelniony"] += 1
        wiersze.append(f"{galaz}\t{sciezka_txt}\t{syg}\t{data}\tuzupelniony\t{sciezka_pliku}\t"
                       f"stara treść to karta portalu ({len(stara_tresc)} znaków)")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--paczka", action="append", choices=sorted(PACZKI))
    a.add_argument("--procesy", type=int, default=6)
    arg = a.parse_args()

    zadania: list[tuple[str, str]] = []
    for galaz in (arg.paczka or sorted(PACZKI)):
        korzen = BIBLIOTEKA / galaz
        if not korzen.is_dir():
            continue
        for wzor in ("*.jsonl", "*.jsonl.zst"):
            zadania += [(galaz, str(p)) for p in sorted(korzen.rglob(wzor))]
    print(f"paczek do przejścia: {len(zadania)}")
    print("buduję indeks biblioteki…")
    indeks, po_sygnaturze = indeks_biblioteki()
    print(f"  orzeczeń w bibliotece: {len(indeks)}, sygnatur: {len(po_sygnaturze)}")
    glowne, dublety, sygnatury = (wykaz_bazy(WYKAZ_BAZY) if WYKAZ_BAZY and WYKAZ_BAZY.is_file()
                                  else (set(), set(), set()))
    print(f"  wykaz bazy: głównych {len(glowne)}, dubletów {len(dublety)}, sygnatur {len(sygnatury)}")
    if not glowne:
        print("  ! bez wykazu bazy (DANACO_LEX_WYKAZ_BAZY) rekordy dubletów policzą się jako nowe")

    liczby: Counter[str] = Counter()
    nowy = not REJESTR.exists() or REJESTR.stat().st_size == 0
    with REJESTR.open("a", encoding="utf-8") as rejestr:
        if nowy:
            rejestr.write("paczka\tplik_paczki\tsygnatura\tdata\tco_zrobiono\tplik_biblioteki\tuwaga\n")
        with ProcessPoolExecutor(max_workers=arg.procesy, initializer=_przygotuj,
                                 initargs=(indeks, po_sygnaturze, glowne, dublety, sygnatury,
                                           arg.wykonaj)) as pula:
            for i, (czesc, wiersze) in enumerate(pula.map(przetworz_plik, zadania), 1):
                liczby.update(czesc)
                rejestr.writelines(w + "\n" for w in wiersze)
                if i % 20 == 0 or i == len(zadania):
                    print(f"  {i}/{len(zadania)} paczek; nowych {liczby['nowy']}, "
                          f"uzupełnionych {liczby['uzupelniony']}, pominiętych {liczby['pominiety']}")

    print("\nna sucho" if not arg.wykonaj else "\nwykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:34} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
