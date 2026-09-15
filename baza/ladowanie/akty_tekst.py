#!/usr/bin/env python3
"""Rozdz. 5.2 — pełny tekst aktu. Złączenie budowane od nowa, reguła doboru.

Wymóg Operatora: akt pokazuje się w pełnym brzmieniu, więc do bazy wchodzi
w pełnym brzmieniu. Żaden tekst nie jest tu skracany, streszczany ani cięty.

Reguła doboru postaci, stosowana w tej kolejności dla każdego aktu:

  1. `U`      — tekst ujednolicony, `zrodla/01-akty-prawne/eli-U`
  2. `T`      — tekst jednolity ogłoszony, `eli-T`, po odsianiu zanieczyszczeń S4
  3. `O`      — tekst ogłoszony wydobyty z PDF, `eli-O-tekst/{DU,MP}`,
                gdy akt nienowelizowany albo nowelizowany ze stanem nieustalonym
  4. `O-ocr`  — OCR skanu, `eli-O-ocr`, `eli-O-ocr-strony`, `mapa-zastapien.jsonl`,
                gdy jakość z metryki OCR nie niższa niż `dobra`
  —  brak     — akt bez tekstu z jawnym powodem w `akty.akt.brak_tekstu_powod`

Postać `H` (brzmienie z dnia ogłoszenia z rejestru HTML) nie jest przyjmowana
nigdy — baza zastana stała na `H` i pokazywała Kodeks cywilny w brzmieniu
z 1964 r. Pole `najlepszy_tekst` z wykazu wskazuje `H` dla 14 954 aktów
i `MD-CC0` dla 16 873, więc ładowacz go nie czyta: złączenie powstaje od nowa.

Filtr S4: `eli-T` to nie same teksty jednolite — leży w nim 1 121 orzeczeń
Trybunału Konstytucyjnego i 380 plików starej konwencji nazw. Nie wchodzą
do aktów.

Wynik: `bazy/robocze/akty/akty-tekst.jsonl` (wiersz na akt z tekstem) oraz
pamięć podręczna pełnych tekstów w `bazy/robocze/akty/tekst/`.
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import akty_wspolne as w

# Poniżej tylu znaków plik nie niesie brzmienia aktu, tylko stronę tytułową
# albo skan bez warstwy tekstowej. Próg z kontroli zbiorów (`wspolne_tresc.py`,
# `PROG_TRESCI_NIEPUSTEJ`). Plik poniżej progu nie kończy doboru — reguła
# schodzi do następnej postaci, zamiast wpisać do bazy pustkę.
PROG_TRESCI = 200

# Jakość OCR „dobra": udział wyrazów w słowniku polszczyzny nie niższy niż 0,80
# i tekst dłuższy niż kilkanaście wyrazów. Próg odczytany z produktu uzupełnień
# (`mapa-zastapien.jsonl`): najniższy udział przy `dobry: true` wynosi 0,8005,
# a wszystkie pozycje odrzucone mają albo niższy udział, albo poniżej 20 wyrazów.
PROG_OCR = 0.80
PROG_OCR_WYRAZOW = 20

# Wady z indeksu plików, przy których PDF nie ma z czego dać brzmienia.
# Nie dyskwalifikują aktu — kierują dobór do następnej postaci.
WADY_BEZ_TEKSTU = {"pdf-bez-warstwy-tekstowej", "tekst-praktycznie-pusty", "brak-tresci"}

POWODY_BRAKU = ("tylko-skan", "brak-w-eli", "ocr-nieuzyteczny")


# --------------------------------------------------------------- filtr S4


def wczytaj_filtr_s4() -> tuple[set[str], Counter]:
    """Nazwy plików `eli-T`, które nie są aktami: orzeczenia TK i stara konwencja.

    Pierwszym źródłem jest produkt kontroli zbiorów S4: wada
    `sufiks-postaci-nietypowy` przy sufiksie `TK` daje dokładnie 1 121 pozycji,
    wada `nazwa-poza-konwencja` — dokładnie 380, tak jak mówi manifest.

    Gdy produktu nie ma na dysku, ten sam podział odtwarzamy z nazw plików:
    orzeczenie TK ma sufiks `TK` (`D19940264TK.pdf`), a stara konwencja nie
    mieści się w postaci `D` + rocznik + czterocyfrowa pozycja
    (`D9500125.pdf`). Sprawdzone: oba sposoby dają te same 1 501 plików.
    """
    odsiane: set[str] = set()
    licznik: Counter = Counter()
    if w.S4_WADY.exists():
        for rekord in w.wiersze_jsonl(w.S4_WADY):
            wady = set(rekord.get("wady") or [])
            nazwa = rekord.get("nazwa")
            if not nazwa:
                continue
            if rekord.get("sufiks") == "TK" and "sufiks-postaci-nietypowy" in wady:
                odsiane.add(nazwa)
                licznik["orzeczenie-TK"] += 1
            elif "nazwa-poza-konwencja" in wady:
                odsiane.add(nazwa)
                licznik["stara-konwencja"] += 1
        licznik["zrodlo:produkt-S4"] = 1
        return odsiane, licznik

    for korzen, _, pliki in os.walk(w.ELI_T, followlinks=True):
        for nazwa in pliki:
            if nazwa.startswith("."):
                continue
            rdzen = re.sub(r"\.[A-Za-z0-9]+$", "", nazwa)
            dop = w.RE_NAZWA_ELI.match(rdzen)
            if dop is None:
                odsiane.add(nazwa)
                licznik["stara-konwencja"] += 1
            elif dop.group(4) == "TK":
                odsiane.add(nazwa)
                licznik["orzeczenie-TK"] += 1
    licznik["zrodlo:nazwy-plikow"] = 1
    return odsiane, licznik


# ----------------------------------------------- kandydaci postaci U i T


def mapa_nazw_rejestru() -> dict[tuple[str, str, str, str], str]:
    """(postać, publikator, rocznik, nazwa pliku) → ELI pozycji rejestru.

    Rejestr ELI jest źródłem, nie produktem pośrednim: indeksy z `weryfikacja/`
    bywają sprzątane między biegami, a ładowacz nie może od tego zależeć.
    Publikator i rocznik wchodzą do klucza, bo dwanaście nazw plików powtarza
    się między dwiema pozycjami rejestru i sama nazwa nie rozstrzyga.
    """
    w.wymagaj(w.REJESTR_ELI)
    rejestr = json.loads(w.REJESTR_ELI.read_text(encoding="utf-8"))
    mapa: dict[tuple[str, str, str, str], str] = {}
    for eli, pozycja in rejestr.items():
        publikator = pozycja.get("publisher") or ""
        rocznik = str(pozycja.get("year"))
        for tekst in pozycja.get("texts") or []:
            nazwa = (tekst.get("fileName") or "").strip()
            if nazwa:
                mapa.setdefault((tekst.get("type"), publikator, rocznik, nazwa), eli)
    return mapa


def kandydaci_u_i_t(lancuchy: w.Lancuchy, odsiane: set[str]) -> tuple[dict, dict, Counter]:
    """Akt → najnowszy plik postaci U oraz postaci T.

    Plik leży pod adresem pozycji rejestru (tekst jednolity Kodeksu rodzinnego
    ma adres `DU/2026/236`), a akt ma tożsamość głowy łańcucha — stąd złączenie
    przez `pozycje_lancucha`. Gdy akt ma kilka tekstów jednolitych, bierzemy
    najpóźniej ogłoszony: to on niesie pełne brzmienie.
    """
    nazwy = mapa_nazw_rejestru()
    data_pozycji: dict[str, str] = {}
    for rekord in lancuchy.akt.values():
        for pozycja in rekord.get("pozycje_lancucha") or []:
            if pozycja.get("eli"):
                data_pozycji[pozycja["eli"]] = pozycja.get("data_ogloszenia") or ""

    wybor: dict[str, dict[str, dict]] = {"U": {}, "T": {}}
    licznik: Counter = Counter()
    for postac, katalog in (("U", w.ELI_U), ("T", w.ELI_T)):
        w.wymagaj(katalog)
        for korzen, _, pliki in os.walk(katalog, followlinks=True):
            czesci = Path(korzen).parts
            publikator = czesci[-2] if len(czesci) >= 2 else ""
            rocznik = czesci[-1] if czesci else ""
            for nazwa in pliki:
                if nazwa.startswith("."):
                    continue
                licznik[f"{postac}:plikow"] += 1
                if postac == "T" and nazwa in odsiane:
                    licznik["T:odsiane-S4"] += 1
                    continue
                if not nazwa.lower().endswith(".pdf"):
                    # Plik Worda w zbiorze PDF — nie ma z niego brzmienia.
                    licznik[f"{postac}:nie-pdf"] += 1
                    continue
                eli_pozycji = nazwy.get(
                    (postac, publikator, rocznik, nazwa)
                ) or w.eli_z_nazwy_pliku(nazwa)
                glowa = lancuchy.do_glowy(eli_pozycji)
                if not glowa:
                    licznik[f"{postac}:pozycja-spoza-wykazu"] += 1
                    continue
                kandydat = {
                    "postac": postac,
                    "plik": os.path.join(korzen, nazwa),
                    "eli_pozycji": eli_pozycji,
                    "stan_na": data_pozycji.get(eli_pozycji) or "",
                }
                poprzedni = wybor[postac].get(glowa)
                if poprzedni is None or kandydat["stan_na"] > poprzedni["stan_na"]:
                    wybor[postac][glowa] = kandydat
    return wybor["U"], wybor["T"], licznik


# ---------------------------------------------------- kandydaci postaci O

RE_RDZEN_O = re.compile(r"^([DM])(\d{4})(\d{4})")


def _eli_z_nazwy_o(nazwa: str) -> tuple[str | None, str]:
    """Nazwa pliku `eli-O-tekst` → (ELI pozycji, przyrostek części).

    Poza konwencją `D19640093.txt` w zbiorze stoją części i załączniki
    (`M20200621-01.txt`, `D20042533_c.txt`) oraz postać adresu ISAP
    (`WMP19361590287.txt`). Część bez pliku głównego wchodzi jako materiał
    aktu, ale nie nadpisuje pliku głównego.
    """
    rdzen = nazwa[:-4] if nazwa.lower().endswith(".txt") else nazwa
    z_isap = w.eli_z_isap(rdzen)
    if z_isap:
        return z_isap, ""
    dop = RE_RDZEN_O.match(rdzen)
    if not dop:
        return None, ""
    publikator = "DU" if dop.group(1) == "D" else "MP"
    eli = f"{publikator}/{int(dop.group(2))}/{int(dop.group(3))}"
    return eli, rdzen[dop.end() :]


def kandydaci_o(lancuchy: w.Lancuchy) -> tuple[dict, Counter]:
    """Akt → pliki tekstu ogłoszonego, o ile akt spełnia warunek przyjęcia.

    Warunek z 5.2: akt nienowelizowany albo — gdy nowelizowany — oceniony
    w wykazie jako `stan-nieustalony`. Tekst ogłoszony aktu nowelizowanego
    o ustalonym stanie byłby brzmieniem sprzed nowelizacji podanym jako bieżące.
    """
    w.wymagaj(w.ELI_O_TEKST)
    glowne: dict[str, dict] = {}
    czesci: dict[str, list[str]] = {}
    licznik: Counter = Counter()
    for korzen, _, pliki in os.walk(w.ELI_O_TEKST, followlinks=True):
        for nazwa in pliki:
            if not nazwa.lower().endswith(".txt"):
                continue
            licznik["O:plikow"] += 1
            eli_pozycji, przyrostek = _eli_z_nazwy_o(nazwa)
            if not eli_pozycji:
                licznik["O:nazwa-nierozpoznana"] += 1
                continue
            glowa = lancuchy.do_glowy(eli_pozycji)
            if not glowa:
                licznik["O:pozycja-spoza-wykazu"] += 1
                continue
            akt = lancuchy.akt[glowa]
            if akt.get("czy_nowelizowany"):
                if akt.get("tekst_odpowiada_stanowi_biezacemu") != "nieustalone":
                    licznik["O:nowelizowany-stan-ustalony"] += 1
                    continue
            sciezka = os.path.join(korzen, nazwa)
            data = ""
            for pozycja in akt.get("pozycje_lancucha") or []:
                if pozycja.get("eli") == eli_pozycji:
                    data = pozycja.get("data_ogloszenia") or ""
            if przyrostek:
                czesci.setdefault(glowa, []).append(sciezka)
                continue
            poprzedni = glowne.get(glowa)
            if poprzedni is None or data > poprzedni["stan_na"]:
                glowne[glowa] = {
                    "postac": "O",
                    "plik": sciezka,
                    "eli_pozycji": eli_pozycji,
                    "stan_na": data,
                    "wady": [],
                }
    # Części bez pliku głównego: akt złożony wyłącznie z załączników i części.
    for glowa, pliki in czesci.items():
        if glowa in glowne:
            continue
        pliki = sorted(pliki)
        licznik["O:tylko-czesci"] += 1
        glowne[glowa] = {
            "postac": "O",
            "plik": pliki[0],
            "czesci": pliki,
            "eli_pozycji": None,
            "stan_na": "",
            "wady": [],
        }
    return glowne, licznik


# ------------------------------------------------ kandydaci postaci O-ocr


def jakosc_ocr() -> dict[str, dict]:
    """ELI → metryka OCR z wykazów dziesięciu agentów (2 245 aktów)."""
    metryki: dict[str, dict] = {}
    for wykaz in sorted(w.OCR_WYKAZY.glob("agent-*/wykaz.tsv")):
        with open(wykaz, encoding="utf-8") as plik:
            for wiersz in csv.DictReader(plik, delimiter="\t"):
                eli = (wiersz.get("eli") or "").strip()
                if not eli:
                    continue
                try:
                    udzial = float(wiersz.get("udzial_slownika") or 0)
                except ValueError:
                    udzial = 0.0
                metryki[eli] = {
                    "udzial_slownikowy": udzial,
                    "metoda": wiersz.get("metoda"),
                    "znakow_metryki": int(wiersz.get("znakow") or 0),
                }
    return metryki


def kandydaci_ocr(lancuchy: w.Lancuchy) -> tuple[dict, set, Counter]:
    """Akt → plik OCR, gdy jakość nie niższa niż `dobra`.

    Trzy źródła: całe pliki `eli-O-ocr`, strony `eli-O-ocr-strony` sklejane
    w kolejności numeru strony oraz uzupełnienia z `mapa-zastapien.jsonl`,
    które niosą własną ocenę `dobry` policzoną tą samą miarą.

    Drugą wartością są akty, dla których OCR jest, ale jakość nie sięga
    `dobrej`. Taki akt nie dostaje tekstu z powodem `ocr-nieuzyteczny`,
    a nie `tylko-skan`: skan mamy, to odczyt jest za słaby.
    """
    metryki = jakosc_ocr()
    wybor: dict[str, dict] = {}
    slaby_ocr: set[str] = set()
    licznik: Counter = Counter()

    def dopisz(glowa: str, kandydat: dict) -> None:
        wybor.setdefault(glowa, kandydat)

    if w.ELI_O_OCR.exists():
        for korzen, _, pliki in os.walk(w.ELI_O_OCR, followlinks=True):
            for nazwa in pliki:
                if not nazwa.lower().endswith(".txt"):
                    continue
                licznik["O-ocr:plikow"] += 1
                eli_pozycji = w.eli_z_nazwy_pliku(nazwa)
                glowa = lancuchy.do_glowy(eli_pozycji)
                if not glowa:
                    licznik["O-ocr:pozycja-spoza-wykazu"] += 1
                    continue
                metryka = metryki.get(eli_pozycji or "", {})
                udzial = metryka.get("udzial_slownikowy", 0.0)
                if udzial < PROG_OCR:
                    licznik["O-ocr:jakosc-ponizej-dobrej"] += 1
                    slaby_ocr.add(glowa)
                    continue
                dopisz(
                    glowa,
                    {
                        "postac": "O-ocr",
                        "plik": os.path.join(korzen, nazwa),
                        "eli_pozycji": eli_pozycji,
                        "stan_na": "",
                        "wady": [],
                        "jakosc_ocr": udzial,
                        "metoda_ocr": metryka.get("metoda"),
                    },
                )

    if w.ELI_O_OCR_STRONY.exists():
        strony: dict[str, list[tuple[int, str]]] = {}
        for korzen, _, pliki in os.walk(w.ELI_O_OCR_STRONY, followlinks=True):
            for nazwa in pliki:
                dop = re.match(r"^([DM]\d{8})\.p(\d+)\.txt$", nazwa)
                if not dop:
                    continue
                licznik["O-ocr-strony:plikow"] += 1
                eli_pozycji = w.eli_z_nazwy_pliku(dop.group(1))
                glowa = lancuchy.do_glowy(eli_pozycji)
                if not glowa or glowa in wybor:
                    continue
                strony.setdefault(glowa, []).append(
                    (int(dop.group(2)), os.path.join(korzen, nazwa))
                )
        for glowa, lista in strony.items():
            eli_pozycji = None
            for pozycja in lancuchy.akt[glowa].get("pozycje_lancucha") or []:
                eli_pozycji = pozycja.get("eli")
            metryka = metryki.get(glowa, {})
            udzial = metryka.get("udzial_slownikowy", 0.0)
            if udzial and udzial < PROG_OCR:
                licznik["O-ocr-strony:jakosc-ponizej-dobrej"] += 1
                slaby_ocr.add(glowa)
                continue
            licznik["O-ocr-strony:aktow"] += 1
            dopisz(
                glowa,
                {
                    "postac": "O-ocr",
                    "plik": None,
                    "czesci": [s for _, s in sorted(lista)],
                    "eli_pozycji": eli_pozycji,
                    "stan_na": "",
                    "wady": [],
                    "jakosc_ocr": udzial or None,
                    "metoda_ocr": "ocr-strony",
                },
            )

    if w.MAPA_ZASTAPIEN.exists():
        for rekord in w.wiersze_jsonl(w.MAPA_ZASTAPIEN):
            licznik["uzupelnienia:pozycji"] += 1
            glowa = lancuchy.do_glowy(rekord.get("eli"))
            if not glowa:
                licznik["uzupelnienia:pozycja-spoza-wykazu"] += 1
                continue
            if not rekord.get("dobry_tekst"):
                licznik["uzupelnienia:jakosc-ponizej-dobrej"] += 1
                slaby_ocr.add(glowa)
                continue
            plik = rekord.get("zastepuje_tekstem")
            if not plik or not os.path.exists(plik):
                licznik["uzupelnienia:brak-pliku"] += 1
                continue
            metoda = None
            udzial = None
            for pozycja in rekord.get("pliki") or []:
                if pozycja.get("txt") == plik:
                    metoda = pozycja.get("metoda")
                    udzial = pozycja.get("udzial_slownikowy")
            licznik["uzupelnienia:przyjete"] += 1
            wybor[glowa] = {
                "postac": "O-ocr",
                "plik": plik,
                "eli_pozycji": rekord.get("eli"),
                "stan_na": "",
                "wady": [],
                "jakosc_ocr": udzial,
                "metoda_ocr": metoda,
                "luka": rekord.get("luka"),
            }
    return wybor, slaby_ocr - set(wybor), licznik


# ------------------------------------------------------ wydobycie tekstu


def _z_pdf(sciezka: str) -> str:
    """Pełny tekst z PDF. Tryb `-raw` — pomiar projektu na składzie dwułamowym
    Dziennika Ustaw dał w nim 7 przestawień numeracji wobec 23 w domyślnym.
    Bez ograniczenia liczby stron: do bazy wchodzi całość, nie początek."""
    wynik = subprocess.run(
        ["pdftotext", "-raw", "-enc", "UTF-8", sciezka, "-"],
        capture_output=True,
        timeout=900,
        check=False,
    )
    return wynik.stdout.decode("utf-8", "replace")


def _z_txt(sciezka: str) -> str:
    with open(sciezka, encoding="utf-8", errors="replace") as plik:
        return plik.read()


def wydobadz(kandydat: dict) -> str:
    czesci = kandydat.get("czesci")
    if czesci:
        return "\f".join(_z_txt(s) for s in czesci)
    sciezka = kandydat["plik"]
    if sciezka.lower().endswith(".pdf"):
        return _z_pdf(sciezka)
    return _z_txt(sciezka)


# Nagłówek tekstu ujednoliconego Kancelarii Sejmu niesie datę, na którą tekst
# jest ujednolicony („©Kancelaria Sejmu s. 1/243” i pod spodem „2026-06-22”).
# Data pozycji łańcucha mówi tylko, kiedy ogłoszono tekst jednolity, na którym
# ujednolicenie stoi — dla Kodeksu cywilnego 2025-07-25 wobec 2026-06-22.
RE_DATA_UJEDNOLICENIA = re.compile(
    r"©\s*Kancelaria\s+Sejmu[^\n]*\n\s*(\d{4}-\d{2}-\d{2})"
)


def data_ujednolicenia(tekst: str) -> str | None:
    dop = RE_DATA_UJEDNOLICENIA.search(tekst[:4000])
    return dop.group(1) if dop else None


def _znormalizuj(tekst: str) -> str:
    """Końce wiersza do `\\n`, bez obcinania treści. Sprawdzenie z 5.4 porównuje
    długość z plikiem źródłowym po normalizacji końców wiersza — normalizacja
    musi być jedyną zmianą, jakiej tekst doznaje."""
    return tekst.replace("\r\n", "\n").replace("\r", "\n")


def sciezka_pamieci(eli: str, postac: str = "") -> Path:
    """Plik pamięci podręcznej. Postać wchodzi do nazwy, bo reguła doboru
    schodzi niżej, gdy plik wyższej postaci nie dał brzmienia — i oba teksty
    muszą dać się policzyć obok siebie."""
    publikator, rok, pozycja = eli.split("/")
    przyrostek = f".{postac}" if postac else ""
    return w.TEKSTY / publikator / rok / f"{pozycja}{przyrostek}.txt"


def _zadanie(zlecenie: tuple[str, dict]) -> tuple[str, int, str | None, str | None]:
    """Wydobywa tekst jednego aktu do pamięci podręcznej. Zwraca liczbę znaków.

    Zapis atomowy przez `.part`, więc przerwany bieg nie zostawia obciętego
    pliku podanego potem jako pełne brzmienie. Bieg powtórzony czyta gotowe.
    """
    eli, kandydat = zlecenie
    cel = sciezka_pamieci(eli, kandydat["postac"])
    try:
        if cel.exists():
            tekst = _z_txt(str(cel))
        else:
            tekst = _znormalizuj(wydobadz(kandydat))
            cel.parent.mkdir(parents=True, exist_ok=True)
            tymczasowy = cel.with_name(cel.name + ".part")
            tymczasowy.write_text(tekst, encoding="utf-8")
            os.replace(tymczasowy, cel)
        stan = data_ujednolicenia(tekst) if kandydat["postac"] == "U" else None
        return eli, len(tekst), None, stan
    except Exception as blad:  # noqa: BLE001 - powód musi trafić do metryki
        return eli, 0, f"{type(blad).__name__}: {blad}", None


# ---------------------------------------------------------------- złączenie


def ocena_stanu(akt: dict, stan_na: str, postac: str) -> tuple[bool, str]:
    """Czy tekst odpowiada stanowi bieżącemu i dlaczego — jawnie, nigdy pusto."""
    ostatnia = akt.get("data_ostatniej_nowelizacji")
    if not akt.get("czy_nowelizowany"):
        return True, (
            f"tekst postaci {postac}; rejestr nie wykazuje nowelizacji aktu"
        )
    if not ostatnia:
        return False, (
            f"tekst postaci {postac}; akt nowelizowany, rejestr nie podaje daty "
            "ostatniej nowelizacji"
        )
    if stan_na and stan_na >= ostatnia:
        return True, (
            f"tekst postaci {postac} ze stanu na {stan_na}; ostatnia nowelizacja "
            f"weszła w życie {ostatnia}, czyli nie później"
        )
    if stan_na:
        return False, (
            f"tekst postaci {postac} ze stanu na {stan_na}, ale po tej dacie weszły "
            f"w życie nowelizacje (ostatnia {ostatnia})"
        )
    return False, (
        f"tekst postaci {postac} bez daty stanu; akt nowelizowany, ostatnia "
        f"nowelizacja {ostatnia}"
    )


def powod_braku(akt: dict, slaby_ocr: set[str]) -> str:
    """Jawny powód braku tekstu — jedna z trzech wartości z 5.2.

    `ocr-nieuzyteczny` — skan przeszedł OCR, ale udział wyrazów słownikowych
    nie sięgnął progu jakości `dobrej`.
    `tylko-skan` — rejestr zna wyłącznie postać obrazową, OCR-u nie ma.
    `brak-w-eli` — rejestr nie wykazuje postaci tekstu, którą dałoby się wziąć.
    """
    if akt.get("eli") in slaby_ocr:
        return "ocr-nieuzyteczny"
    postacie = set(akt.get("postacie_w_rejestrze") or [])
    if not postacie:
        return "brak-w-eli"
    if postacie <= {"O"} or postacie <= {"O", "W"}:
        return "tylko-skan"
    return "brak-w-eli"


def zbuduj(lancuchy: w.Lancuchy, metryka: w.Metryka, procesow: int) -> dict:
    """Buduje złączenie akt → tekst i zwraca je jako słownik po ELI."""
    odsiane, s4 = wczytaj_filtr_s4()
    print(
        f"filtr S4: odsiane {len(odsiane)} plików eli-T "
        f"({s4['orzeczenie-TK']} orzeczeń TK, {s4['stara-konwencja']} stara konwencja)",
        file=sys.stderr,
    )
    kand_u, kand_t, licz_ut = kandydaci_u_i_t(lancuchy, odsiane)
    kand_o, licz_o = kandydaci_o(lancuchy)
    kand_ocr, slaby_ocr, licz_ocr = kandydaci_ocr(lancuchy)
    print(
        f"kandydaci: U {len(kand_u)}, T {len(kand_t)}, O {len(kand_o)}, "
        f"O-ocr {len(kand_ocr)}",
        file=sys.stderr,
    )

    kolejnosc = (("U", kand_u), ("T", kand_t), ("O", kand_o), ("O-ocr", kand_ocr))
    zlecenia: dict[str, dict] = {}
    poziom: dict[str, int] = {}
    proba: Counter = Counter()
    for eli in lancuchy.akt:
        for nr, (postac, mapa) in enumerate(kolejnosc):
            kandydat = mapa.get(eli)
            if kandydat is not None:
                zlecenia[eli] = kandydat
                poziom[eli] = nr
                proba[postac] += 1
                break

    # Wydobycie pełnych tekstów. Ciężar leży w PDF-ach postaci U i T.
    w.TEKSTY.mkdir(parents=True, exist_ok=True)
    dlugosci: dict[str, int] = {}
    bledy: dict[str, str] = {}
    stany: dict[str, str] = {}
    lista = list(zlecenia.items())
    print(f"wydobycie tekstu: {len(lista)} aktów, {procesow} procesów", file=sys.stderr)
    with ProcessPoolExecutor(max_workers=procesow) as pula:
        for i, (eli, znakow, blad, stan) in enumerate(
            pula.map(_zadanie, lista, chunksize=32), 1
        ):
            if blad:
                bledy[eli] = blad
            else:
                dlugosci[eli] = znakow
            if stan:
                stany[eli] = stan
            if i % 5000 == 0:
                print(f"  {i}/{len(lista)}", file=sys.stderr)

    # Postać przyjęta dopiero wtedy, gdy plik dał brzmienie. Poniżej progu
    # reguła schodzi niżej — do bazy nie wchodzi pustka podana jako tekst.
    zlaczenie: dict[str, dict] = {}
    zejscia: Counter = Counter()
    for eli, kandydat in zlecenia.items():
        znakow = dlugosci.get(eli, 0)
        if znakow >= PROG_TRESCI and eli not in bledy:
            zlaczenie[eli] = dict(kandydat, znakow=znakow)
            continue
        zejscia[f"{kandydat['postac']}:ponizej-progu-albo-blad"] += 1
        for nr in range(poziom[eli] + 1, len(kolejnosc)):
            postac, mapa = kolejnosc[nr]
            nastepny = mapa.get(eli)
            if nastepny is None:
                continue
            _, znakow_zapas, blad, stan_zapas = _zadanie((eli, nastepny))
            if blad or znakow_zapas < PROG_TRESCI:
                continue
            zlaczenie[eli] = dict(nastepny, znakow=znakow_zapas)
            if stan_zapas:
                stany[eli] = stan_zapas
            zejscia[f"{kandydat['postac']}->{postac}"] += 1
            break

    for eli, pozycja in zlaczenie.items():
        akt = lancuchy.akt[eli]
        # Tekst ujednolicony niesie własną datę ujednolicenia w nagłówku — jest
        # późniejsza niż ogłoszenie tekstu jednolitego, na którym stoi, więc
        # ocena stanu bieżącego liczy się z niej, gdy da się ją odczytać.
        if pozycja["postac"] == "U" and stany.get(eli):
            pozycja["stan_na"] = stany[eli]
            pozycja["stan_z"] = "nagłówek tekstu ujednoliconego"
        elif pozycja.get("stan_na"):
            pozycja["stan_z"] = "data ogłoszenia pozycji łańcucha"
        odpowiada, powod = ocena_stanu(akt, pozycja.get("stan_na") or "", pozycja["postac"])
        pozycja["odpowiada_stanowi_biezacemu"] = odpowiada
        pozycja["powod_oceny"] = powod
        pozycja["tekst_plik"] = str(sciezka_pamieci(eli, pozycja["postac"]))

    metryka.dane["filtr_S4"] = dict(s4)
    metryka.dane["kandydaci"] = {
        "U": len(kand_u),
        "T": len(kand_t),
        "O": len(kand_o),
        "O-ocr": len(kand_ocr),
    }
    metryka.dane["odrzuty_kandydatow"] = dict(licz_ut) | dict(licz_o) | dict(licz_ocr)
    metryka.dane["postac_probowana"] = dict(proba)
    metryka.dane["zejscia_reguly"] = dict(zejscia)
    metryka.dane["bledy_wydobycia"] = len(bledy)
    if bledy:
        metryka.dane["bledy_przyklady"] = dict(list(bledy.items())[:10])
    metryka.dane["ocr_ponizej_dobrej"] = len(slaby_ocr)
    return zlaczenie, slaby_ocr


def zlaczenie_sciezka() -> Path:
    return w.ROBOCZE / "akty-tekst.jsonl"


def zapisz_zlaczenie(zlaczenie: dict) -> Path:
    w.ROBOCZE.mkdir(parents=True, exist_ok=True)
    sciezka = zlaczenie_sciezka()
    with open(sciezka, "w", encoding="utf-8") as plik:
        for eli in sorted(zlaczenie):
            pozycja = dict(zlaczenie[eli], eli=eli)
            plik.write(json.dumps(pozycja, ensure_ascii=False) + "\n")
    return sciezka


def zapisz_braki(
    lancuchy: w.Lancuchy, zlaczenie: dict, slaby_ocr: set[str]
) -> tuple[Path, Counter]:
    sciezka = w.ROBOCZE / "akty-bez-tekstu.jsonl"
    licznik: Counter = Counter()
    with open(sciezka, "w", encoding="utf-8") as plik:
        for eli, akt in lancuchy.akt.items():
            if eli in zlaczenie:
                continue
            powod = powod_braku(akt, slaby_ocr)
            licznik[powod] += 1
            plik.write(
                json.dumps(
                    {"eli": eli, "brak_tekstu_powod": powod,
                     "postacie_w_rejestrze": akt.get("postacie_w_rejestrze")},
                    ensure_ascii=False,
                )
                + "\n"
            )
    return sciezka, licznik


def main() -> None:
    arg = w.parser(__doc__.splitlines()[0])
    arg.add_argument(
        "--procesow", type=int, default=max(1, min(12, (os.cpu_count() or 4))),
        help="ile procesów wydobywa tekst z PDF",
    )
    opcje = arg.parse_args()
    metryka = w.Metryka("akty", "akty_tekst.py", opcje.tryb)

    lancuchy = w.Lancuchy.wczytaj()
    metryka.wejscie = len(lancuchy.akt)
    zlaczenie, slaby_ocr = zbuduj(lancuchy, metryka, opcje.procesow)
    metryka.wyjscie = len(zlaczenie)

    sciezka = zapisz_zlaczenie(zlaczenie)
    sciezka_braki, braki = zapisz_braki(lancuchy, zlaczenie, slaby_ocr)
    metryka.odrzucone = sum(braki.values())

    wg_postaci = Counter(p["postac"] for p in zlaczenie.values())
    biezace = sum(1 for p in zlaczenie.values() if p["odpowiada_stanowi_biezacemu"])
    znakow = [p["znakow"] for p in zlaczenie.values()]
    metryka.dane["postac_przyjeta"] = dict(wg_postaci)
    metryka.dane["brak_tekstu_powod"] = dict(braki)
    metryka.dane["z_tekstem_biezacym"] = biezace
    metryka.dane["z_tekstem_nieaktualnym"] = len(zlaczenie) - biezace
    metryka.dane["znakow_razem"] = sum(znakow)
    metryka.dane["znakow_max"] = max(znakow) if znakow else 0
    metryka.dane["zlaczenie"] = str(sciezka)
    metryka.dane["braki"] = str(sciezka_braki)

    metryka.sprawdz(
        "postać H nie wchodzi",
        "H" not in wg_postaci,
        f"postacie przyjęte: {dict(wg_postaci)}",
    )
    metryka.sprawdz(
        "każdy akt ma tekst albo jawny powód braku",
        len(zlaczenie) + sum(braki.values()) == len(lancuchy.akt),
        f"{len(zlaczenie)} z tekstem + {sum(braki.values())} z powodem "
        f"= {len(lancuchy.akt)}",
    )
    metryka.sprawdz(
        "żaden tekst nie jest pusty",
        all(z >= PROG_TRESCI for z in znakow),
        f"najkrótszy {min(znakow) if znakow else 0} znaków, próg {PROG_TRESCI}",
    )
    metryka.sprawdz(
        "powody braku tylko z wykazu 5.2",
        set(braki) <= set(POWODY_BRAKU),
        f"powody: {sorted(braki)}",
    )
    w.zakoncz(metryka, "akty-tekst.json")


if __name__ == "__main__":
    main()
