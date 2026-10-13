#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Walidator U2 — reguła „tylko ze zbioru zwróconego z bazy”.

Wejście publiczne (kontrakt § 6, `kontrakt.json` → `walidator_u2`):

    sprawdz(analiza: dict, rejestr: dict, dopusc_wtorne: bool = True) -> dict

`analiza`  — sekcje omówienia modelu wg `schemat_analizy` (sześć sekcji).
`rejestr`  — zbiór trafień TEJ sesji, zbudowany PO STRONIE SERWERA z ramek
             `lex.trafienia_czastkowe`. Nigdy z deklaracji modelu.

Rejestr ma postać:

    {
      "ID":   {"orzeczenie:2530071", "przepis:KC:118", ...},
      "SYG":  {"III CZP 29/16", ...},          # znormalizowane
      "ART":  {("kodeks cywilny", "118"), ...},# (akt_norm, numer_norm)
      "tekst_zrodlowy": "…",                   # tezy i fragmenty z tej sesji
      "material_niepelny": False,
    }

Moduł nie ma zależności poza biblioteką standardową i nie dotyka bazy —
dzięki temu jest testowalny bez serwera i bez `lex.db`.

Danaco Core CRS v1.0.0 / © Danaco Holding Group
"""

import re
import unicodedata

WERSJA = "1.0.0"

# ── Wzorce z kontraktu (kontrakt.json -> walidator_u2.wzorce) ────────────────
# Przepisane znak w znak; zmiana wzorca bez zmiany kontraktu jest wadą.

WZ_SYGNATURA_PL = re.compile(
    r"(?<![\w/–-])(?:[IVXLC]{1,4}[  ]+)?"
    r"[A-ZĄĆĘŁŃÓŚŹŻ]"
    r"[A-Za-zĄĆĘŁŃÓŚŹŻ"
    r"ąćęłńóśźż]{0,4}"
    r"(?:[  ]*/[  ]*"
    r"[A-ZĄĆĘŁŃÓŚŹŻ]"
    r"[A-Za-ząćęłńóśźż]{0,3})?"
    r"[  ]+\d{1,5}/\d{2,4}(?![\w/])")

WZ_SYGNATURA_UE = re.compile(r"\bC[-‑–]\d{1,4}/\d{2}\b")

WZ_ARTYKUL = re.compile(
    r"art(?:\.|yku[łl](?:u|em|owi|ach|y|e|ów)?)?[  ]*(\d{1,4})"
    r"(?:[  ]*(?:\((\d{1,2})\)|\^(\d{1,2})|"
    r"([¹²³⁴⁵⁶⁷⁸⁹⁰]+)))?"
    r"([a-z](?![a-ząćęłńóśźż]))?")

OKNO_AKTU_ZNAKOW = 60
PARAFRAZA_PROG = 0.6

ZWROTY_ASEKURACYJNE = (
    "zalezy od okolicznosci",
    "warto skonsultowac",
    "zaleca sie konsultacje",
    "kazdy przypadek jest inny",
    "trudno jednoznacznie",
    "moze sie okazac",
    "w zaleznosci od sytuacji",
    "nalezy rozwazyc",
    "wskazane jest zasiegniecie",
)

NARUSZENIA = (
    "sygnatura_spoza_zbioru",
    "artykul_spoza_zbioru",
    "artykul_bez_aktu",
    "przypis_spoza_rejestru",
    "brak_przypisu",
    "zwrot_asekuracyjny",
    "parafraza",
    "brak_wartosci_liczbowej",
    "usrednienie_rozbieznosci",
    "budzet_nieoznaczony",
    "teza_spoza_zbioru",
)

SEKCJE_OBOWIAZKOWE = ("ustalenie", "podstawa", "warunek", "orzecznictwo")
SEKCJE_WARUNKOWE = ("luka", "kierunek")
SEKCJE_WSZYSTKIE = SEKCJE_OBOWIAZKOWE + SEKCJE_WARUNKOWE

# Indeksy górne w postaci znakowej -> cyfra.
_INDEKSY = {"¹": "1", "²": "2", "³": "3", "⁴": "4",
            "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8",
            "⁹": "9", "⁰": "0"}

# Słowa, po których zdanie mówi o terminie, kwocie albo dacie.
# Uwaga: dopasowujemy do tekstu POZBAWIONEGO znaków diakrytycznych.
_SLOWA_LICZBOWE = re.compile(
    r"(termin\w*|przedawni\w*|zawit\w*|kwot\w*|odsetk\w*|"
    r"oplat\w*|grzywn\w*|dni\b|dzien\b|dnia\b|miesiec\w*|miesiac\w*|lat\b|"
    r"lata\b|roku\b|rok\b|latach\b|zlotych\b|zl\b|procent\w*|"
    r"data\b|daty\b|dacie\b)", re.IGNORECASE)

# Nośniki wartości: rzeczowniki, które SAME W SOBIE mają wielkość. Gdy zdanie
# je niesie, tablica `wartosci_liczbowe` musi być wypełniona — inaczej termin
# albo kwota jedzie do użytkownika opisem („krótki termin ustawowy") zamiast
# liczbą, czego zabrania § 3 specyfikacji.
# Świadomie NIE ma tu „dnia" ani „roku": „od dnia oddania dzieła" wskazuje
# moment, nie wielkość, i nie ma czego podawać liczbowo.
_NOSNIKI_WARTOSCI = re.compile(
    r"(termin\w*|przedawni\w*|zawit\w*|kwot\w*|odsetk\w*|oplat\w*|"
    r"grzywn\w*|zadatk\w*|kar\w+ umown\w+|wysokosc\w*)", re.IGNORECASE)

_SLOWA_ROZBIEZNOSCI = re.compile(
    r"(rozbiezn\w*|odmienn\w*|spor\w*|sporn\w*|niejednolit\w*|"
    r"dwie linie|dwa stanowiska|czesc sadow|inne sady|"
    r"nie jest jednolit\w*)", re.IGNORECASE)

_CUDZYSLOW = re.compile(r"[„“”\"«]([^”“\"»]{25,})"
                        r"[”“\"»]")

_STOP = frozenset("""
i a o w z na do od za po nie tak ten ta to te tego tej tym ktory ktora ktore
ktorego ktorej jest sa byl byla bylo jak ze sie oraz albo lub ale przy bez
pod nad przed miedzy jego jej ich sie tez tylko juz wiec gdy jesli jezeli
""".split())


# ── Normalizacja ────────────────────────────────────────────────────────────

def bez_znakow_diakrytycznych(tekst: str) -> str:
    """Zdejmuje polskie znaki diakrytyczne, zachowując litery."""
    rozlozone = unicodedata.normalize("NFD", tekst or "")
    zlozone = "".join(z for z in rozlozone if unicodedata.category(z) != "Mn")
    return zlozone.replace("ł", "l").replace("Ł", "L")


def normalizuj_sygnature(syg: str) -> str:
    """Kontrakt § 6: `re.sub(r'\\s+', ' ', syg).strip(' .;,').upper()`.

    Świadomie NIE używamy luźniejszej normalizacji z `pobierz_orzeczenia_sp.py`
    — ta zlepiałaby różne sygnatury w jedną i przepuszczała zmyślone.
    """
    return re.sub(r"\s+", " ", syg or "").strip(" .;,").upper()


def normalizuj_akt(nazwa: str) -> str:
    """Nazwa aktu do porównania: bez diakrytyków, małymi literami, bez ogona
    fleksyjnego („Kodeksu cywilnego” = „Kodeks cywilny”)."""
    t = bez_znakow_diakrytycznych(nazwa or "").lower()
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    slowa = []
    for s in t.split():
        for koncowka in ("ego", "emu", "ych", "ymi", "iej", "ej", "go", "u",
                         "a", "y", "e", "i", "ie", "im", "ym", "om", "ach"):
            if len(s) > 4 and s.endswith(koncowka):
                s = s[:-len(koncowka)]
                break
        slowa.append(s)
    return " ".join(slowa)


def normalizuj_numer(numer: str) -> str:
    """Numer jednostki do postaci kanonicznej `118`, `1029^1`, `385^1a`.

    Baza trzyma dwie postacie: `artykuly.numer` = `10291` (sklejona) i
    `artykuly.numer_kanon` = `1029^1` (z daszkiem). Kluczem jest kanon.
    """
    t = (numer or "").strip().lower()
    for znak, cyfra in _INDEKSY.items():
        t = t.replace(znak, "^" + cyfra)
    t = t.replace("(", "^").replace(")", "")
    t = re.sub(r"\s+", "", t)
    return t


def _zlozony_numer(dopasowanie) -> str:
    """Buduje numer kanoniczny z grup wzorca `artykul`."""
    baza = dopasowanie.group(1)
    indeks = dopasowanie.group(2) or dopasowanie.group(3)
    gorny = dopasowanie.group(4)
    if gorny:
        indeks = "".join(_INDEKSY.get(z, z) for z in gorny)
    litera = dopasowanie.group(5) or ""
    return baza + (("^" + indeks) if indeks else "") + litera


def _tokeny(tekst: str):
    t = bez_znakow_diakrytycznych(tekst or "").lower()
    return [s for s in re.findall(r"[a-z0-9]+", t) if s not in _STOP and len(s) > 2]


# ── Rejestr ─────────────────────────────────────────────────────────────────

def pusty_rejestr() -> dict:
    return {"ID": set(), "SYG": set(), "ART": set(),
            "tekst_zrodlowy": "", "material_niepelny": False}


def _zbior(rejestr: dict, klucz: str) -> set:
    wartosc = (rejestr or {}).get(klucz) or set()
    if isinstance(wartosc, set):
        return wartosc
    if isinstance(wartosc, (list, tuple)):
        return set(tuple(w) if isinstance(w, list) else w for w in wartosc)
    return set()


# ── Zbieranie zdań z analizy ────────────────────────────────────────────────

def _zdania_analizy(analiza: dict):
    """Zwraca listę (sekcja, zdanie, przypisy, wartosci_liczbowe, obecna)."""
    wynik = []
    for nazwa in SEKCJE_WSZYSTKIE:
        sekcja = (analiza or {}).get(nazwa)
        if not isinstance(sekcja, dict):
            continue
        zdanie = sekcja.get("zdanie")
        obecna = sekcja.get("obecna", True)
        if zdanie == "brak" or (nazwa in SEKCJE_WARUNKOWE and obecna is False):
            wynik.append((nazwa, "", sekcja.get("przypisy") or [],
                          sekcja.get("wartosci_liczbowe") or [], False))
            continue
        wynik.append((nazwa, zdanie or "", sekcja.get("przypisy") or [],
                      sekcja.get("wartosci_liczbowe") or [], True))
        if nazwa == "orzecznictwo":
            for i, st in enumerate(sekcja.get("stanowiska") or []):
                wynik.append(("orzecznictwo.stanowiska[%d]" % i,
                              (st or {}).get("opis") or "",
                              (st or {}).get("przypisy") or [], [], True))
    return wynik


# ── Kontrole ────────────────────────────────────────────────────────────────

def _k_sygnatury(zdania, rejestr, dopusc_wtorne, naruszenia, uwagi):
    syg_dozwolone = _zbior(rejestr, "SYG")
    zrodlo = rejestr.get("tekst_zrodlowy") or ""
    zrodlo_norm = normalizuj_sygnature(zrodlo)
    for sekcja, zdanie, _, _, obecna in zdania:
        if not obecna or not zdanie:
            continue
        znalezione = [m.group(0) for m in WZ_SYGNATURA_PL.finditer(zdanie)]
        znalezione += [m.group(0) for m in WZ_SYGNATURA_UE.finditer(zdanie)]
        for surowa in znalezione:
            norma = normalizuj_sygnature(surowa)
            if norma in syg_dozwolone:
                continue
            # Przypadek graniczny: sygnatura powołana WEWNĄTRZ treści orzeczenia
            # zwróconego przez bazę. To nie jest halucynacja modelu, tylko
            # przepisana treść źródłowa — zdejmowanie jej byłoby przerobieniem
            # dokumentu urzędowego (zob. E8 § 4.2).
            if norma and norma in zrodlo_norm:
                uwagi.append({
                    "kod": "sygnatura_wtorna_ze_zrodla",
                    "sekcja": sekcja, "szczegol": surowa,
                    "opis": "sygnatura nie jest trafieniem sesji, ale wystepuje "
                            "doslownie w tresci zrodlowej pobranej w tym biegu",
                })
                if dopusc_wtorne:
                    continue
            naruszenia.append({
                "kod": "sygnatura_spoza_zbioru", "sekcja": sekcja,
                "szczegol": surowa,
                "opis": "sygnatury nie ma w zbiorze trafien zwroconym z bazy "
                        "w tej sesji",
            })


def _k_artykuly(zdania, rejestr, naruszenia):
    art_dozwolone = _zbior(rejestr, "ART")
    akty_znane = {a for a, _ in art_dozwolone}
    for sekcja, zdanie, _, _, obecna in zdania:
        if not obecna or not zdanie:
            continue
        for m in WZ_ARTYKUL.finditer(zdanie):
            numer = normalizuj_numer(_zlozony_numer(m))
            okno = zdanie[m.end():m.end() + OKNO_AKTU_ZNAKOW]
            akt = _akt_z_okna(okno, akty_znane)
            if akt is None:
                naruszenia.append({
                    "kod": "artykul_bez_aktu", "sekcja": sekcja,
                    "szczegol": m.group(0).strip(),
                    "opis": "artykul powolany bez wskazania aktu w oknie %d "
                            "znakow" % OKNO_AKTU_ZNAKOW,
                })
                continue
            if (akt, numer) not in art_dozwolone:
                naruszenia.append({
                    "kod": "artykul_spoza_zbioru", "sekcja": sekcja,
                    "szczegol": "%s (%s)" % (m.group(0).strip(), akt),
                    "opis": "jednostki nie ma w zbiorze przepisow zwroconym "
                            "z bazy w tej sesji",
                })


def _akt_z_okna(okno: str, akty_znane) -> str:
    """Szuka w oknie za numerem nazwy aktu znanej z rejestru.

    Porównanie po normalizacji, więc „Kodeksu cywilnego” trafia w
    „kodeks cywilny”. Zwraca None, gdy w oknie nie ma żadnej znanej nazwy.
    """
    okno_norm = normalizuj_akt(okno)
    if not okno_norm:
        return None
    najlepszy = None
    for akt in akty_znane:
        if akt and akt in okno_norm:
            if najlepszy is None or len(akt) > len(najlepszy):
                najlepszy = akt
    if najlepszy:
        return najlepszy
    # Nazwa aktu jest, ale nieznana rejestrowi — traktujemy jak artykuł spoza
    # zbioru, nie jak brak aktu. Rozpoznajemy po słowach nośnych.
    if re.search(r"\b(kodeks|ustaw|rozporzadzen|konstytucj|prawo|ordynacj)",
                 okno_norm):
        return okno_norm.split()[0] if okno_norm.split() else "?"
    return None


def _k_przypisy(zdania, rejestr, naruszenia):
    id_dozwolone = _zbior(rejestr, "ID")
    for sekcja, zdanie, przypisy, _, obecna in zdania:
        czysta = sekcja.split(".")[0]
        if czysta in SEKCJE_OBOWIAZKOWE and obecna and not przypisy:
            naruszenia.append({
                "kod": "brak_przypisu", "sekcja": sekcja, "szczegol": zdanie[:80],
                "opis": "sekcja obowiazkowa bez przypisu do konkretnego trafienia",
            })
        if czysta == "luka" and przypisy:
            naruszenia.append({
                "kod": "przypis_spoza_rejestru", "sekcja": sekcja,
                "szczegol": "luka z przypisem",
                "opis": "sekcja luki mowi o tym, czego w bazie NIE MA — "
                        "przypis jest tu sprzecznoscia",
            })
        for p in przypisy or []:
            traf = (p or {}).get("trafienie") or ""
            if traf not in id_dozwolone:
                naruszenia.append({
                    "kod": "przypis_spoza_rejestru", "sekcja": sekcja,
                    "szczegol": traf,
                    "opis": "identyfikatora nie ma w rejestrze trafien sesji",
                })


def _k_asekuracja(zdania, naruszenia):
    for sekcja, zdanie, _, _, obecna in zdania:
        if not obecna or not zdanie:
            continue
        plaskie = bez_znakow_diakrytycznych(zdanie).lower()
        for zwrot in ZWROTY_ASEKURACYJNE:
            if zwrot in plaskie:
                naruszenia.append({
                    "kod": "zwrot_asekuracyjny", "sekcja": sekcja,
                    "szczegol": zwrot,
                    "opis": "zwrot asekuracyjny w miejscu ustalenia",
                })


def _k_wartosci_liczbowe(zdania, naruszenia):
    for sekcja, zdanie, _, wartosci, obecna in zdania:
        if not obecna or not zdanie:
            continue
        if sekcja.split(".")[0] not in ("ustalenie", "warunek",
                                        "podstawa", "orzecznictwo"):
            continue
        plaskie = bez_znakow_diakrytycznych(zdanie)
        # Cyfry z oznaczeń jednostek redakcyjnych („art. 646") nie są
        # wartością liczbową zdania — zdejmujemy je przed testem.
        bez_artykulow = WZ_ARTYKUL.sub(" ", plaskie)
        nosnik = bool(_NOSNIKI_WARTOSCI.search(plaskie))
        wielkosc = bool(re.search(r"\d", bez_artykulow)) and \
            bool(_SLOWA_LICZBOWE.search(plaskie))
        if not nosnik and not wielkosc:
            continue
        if not wartosci:
            naruszenia.append({
                "kod": "brak_wartosci_liczbowej", "sekcja": sekcja,
                "szczegol": zdanie[:90],
                "opis": "zdanie mowi o terminie, kwocie albo dacie, a pole "
                        "wartosci_liczbowe jest puste",
            })


def _k_rozbieznosc(analiza, naruszenia):
    sekcja = (analiza or {}).get("orzecznictwo")
    if not isinstance(sekcja, dict):
        return
    stanowisko = sekcja.get("stanowisko")
    stanowiska = sekcja.get("stanowiska") or []
    # Bez zdjecia znakow diakrytycznych wzorzec `rozbiezn\w*` nie trafia
    # w „rozbieznosci" pisane przez ż — to ta sama pulapka co klasa znakow
    # bez wielkich liter polskich z § 7 specyfikacji.
    zdanie = bez_znakow_diakrytycznych(sekcja.get("zdanie") or "")
    if stanowisko == "rozbiezne" and len(stanowiska) < 2:
        naruszenia.append({
            "kod": "usrednienie_rozbieznosci", "sekcja": "orzecznictwo",
            "szczegol": "stanowisk: %d" % len(stanowiska),
            "opis": "rozbieznosc wymaga co najmniej dwoch nazwanych stanowisk",
        })
    if stanowisko in ("jednolite", "dominujace") and \
            _SLOWA_ROZBIEZNOSCI.search(zdanie) and len(stanowiska) < 2:
        naruszenia.append({
            "kod": "usrednienie_rozbieznosci", "sekcja": "orzecznictwo",
            "szczegol": stanowisko,
            "opis": "zdanie nazywa rozbieznosc, a pole stanowisko usrednia ja "
                    "do jednego glosu",
        })


def _k_parafraza(zdania, rejestr, naruszenia):
    zrodlo = rejestr.get("tekst_zrodlowy") or ""
    if not zrodlo:
        return
    zrodlo_tokeny = _tokeny(zrodlo)
    if not zrodlo_tokeny:
        return
    zbior_zrodla = set(zrodlo_tokeny)
    for sekcja, zdanie, _, _, obecna in zdania:
        if not obecna or not zdanie:
            continue
        if sekcja.split(".")[0] not in ("ustalenie", "podstawa", "warunek"):
            continue
        tok = _tokeny(zdanie)
        if len(tok) < 8:
            continue
        pokrycie = sum(1 for t in tok if t in zbior_zrodla) / float(len(tok))
        if pokrycie < PARAFRAZA_PROG:
            continue
        # Pokrycie słownikowe to za mało — sprawdzamy najdłuższy wspólny ciąg
        # tokenów. Parafraza przepisuje kolejność, wniosek jej nie zachowuje.
        if _najdluzszy_wspolny(tok, zrodlo_tokeny) >= max(6, int(0.6 * len(tok))):
            naruszenia.append({
                "kod": "parafraza", "sekcja": sekcja,
                "szczegol": zdanie[:90],
                "opis": "zdanie odtwarza brzmienie zrodla zamiast podawac "
                        "wniosek z niego (pokrycie %.2f)" % pokrycie,
            })


def _najdluzszy_wspolny(a, b) -> int:
    """Najdłuższy wspólny podciąg ciągły dwóch list tokenów."""
    if not a or not b:
        return 0
    pozycje = {}
    for i, t in enumerate(b):
        pozycje.setdefault(t, []).append(i)
    best = 0
    poprzedni = {}
    for t in a:
        biezacy = {}
        for j in pozycje.get(t, ()):
            dl = poprzedni.get(j - 1, 0) + 1
            biezacy[j] = dl
            if dl > best:
                best = dl
        poprzedni = biezacy
    return best


def _k_cytaty(zdania, rejestr, naruszenia):
    zrodlo = rejestr.get("tekst_zrodlowy") or ""
    if not zrodlo:
        return
    zrodlo_plaskie = re.sub(r"\s+", " ",
                            bez_znakow_diakrytycznych(zrodlo).lower())
    for sekcja, zdanie, _, _, obecna in zdania:
        if not obecna or not zdanie:
            continue
        for m in _CUDZYSLOW.finditer(zdanie):
            cytat = re.sub(r"\s+", " ",
                           bez_znakow_diakrytycznych(m.group(1)).lower()).strip()
            if cytat and cytat not in zrodlo_plaskie:
                naruszenia.append({
                    "kod": "teza_spoza_zbioru", "sekcja": sekcja,
                    "szczegol": m.group(1)[:80],
                    "opis": "cytat w cudzyslowie nie wystepuje w materiale "
                            "pobranym w tym biegu",
                })


def _k_budzet(analiza, rejestr, naruszenia):
    if not rejestr.get("material_niepelny"):
        return
    if (analiza or {}).get("budzet_niepelny") is True:
        return
    luka = (analiza or {}).get("luka") or {}
    if luka.get("obecna") is True and (luka.get("zdanie") or "") != "brak":
        return
    naruszenia.append({
        "kod": "budzet_nieoznaczony", "sekcja": "luka",
        "szczegol": "material_niepelny=true",
        "opis": "budzet nie objal calego materialu, a omowienie tego nie "
                "oznacza (budzet_niepelny ani sekcja luki)",
    })


def _k_sekcje_obowiazkowe(analiza, naruszenia):
    """F10: sekcja 5 (luki bazy) jest obowiązkowa i nie może po prostu zniknąć.
    Pusta jest dopuszczalna wyłącznie jako jawne `brak` przy `obecna: false`."""
    for nazwa in SEKCJE_OBOWIAZKOWE:
        if not isinstance((analiza or {}).get(nazwa), dict):
            naruszenia.append({
                "kod": "brak_przypisu", "sekcja": nazwa, "szczegol": "brak sekcji",
                "opis": "sekcja obowiazkowa nie zostala zwrocona",
            })
    luka = (analiza or {}).get("luka")
    if not isinstance(luka, dict):
        naruszenia.append({
            "kod": "budzet_nieoznaczony", "sekcja": "luka",
            "szczegol": "brak sekcji",
            "opis": "sekcja luk bazy jest obowiazkowa; pusta wolno oddac "
                    "wylacznie jako jawne 'brak'",
        })
        return
    zdanie = luka.get("zdanie")
    if zdanie in (None, ""):
        naruszenia.append({
            "kod": "budzet_nieoznaczony", "sekcja": "luka",
            "szczegol": "puste zdanie",
            "opis": "sekcja luk bazy pusta bez jawnego 'brak'",
        })


# ── Wejście publiczne ───────────────────────────────────────────────────────

def sprawdz(analiza: dict, rejestr: dict, dopusc_wtorne: bool = True) -> dict:
    """Sprawdza omówienie modelu wobec rejestru trafień sesji.

    Zwraca:
        {"ok": bool, "naruszenia": [...], "uwagi": [...],
         "kody": [...], "podsumowanie": str}

    Wszystkie naruszenia są twarde (kontrakt § 6): jedno wystarczy, żeby
    odpowiedź została odrzucona. Wyniki repozytoriów nigdy nie są kasowane —
    pochodzą z bazy, nie z modelu.
    """
    naruszenia: list = []
    uwagi: list = []
    rejestr = rejestr or pusty_rejestr()

    _k_sekcje_obowiazkowe(analiza, naruszenia)
    zdania = _zdania_analizy(analiza)
    _k_sygnatury(zdania, rejestr, dopusc_wtorne, naruszenia, uwagi)
    _k_artykuly(zdania, rejestr, naruszenia)
    _k_przypisy(zdania, rejestr, naruszenia)
    _k_asekuracja(zdania, naruszenia)
    _k_wartosci_liczbowe(zdania, naruszenia)
    _k_rozbieznosc(analiza, naruszenia)
    _k_parafraza(zdania, rejestr, naruszenia)
    _k_cytaty(zdania, rejestr, naruszenia)
    _k_budzet(analiza, rejestr, naruszenia)

    kody = sorted({n["kod"] for n in naruszenia})
    ok = not naruszenia
    if ok:
        opis = "Omowienie przeszlo walidator U2 (%d zdan sprawdzonych)." % \
               sum(1 for _, z, _, _, o in zdania if o and z)
    else:
        opis = "Walidator U2 odrzucil omowienie: %d naruszen (%s)." % (
            len(naruszenia), ", ".join(kody))
    return {"ok": ok, "naruszenia": naruszenia, "uwagi": uwagi,
            "kody": kody, "podsumowanie": opis, "wersja": WERSJA}


def rejestr_z_trafien(trafienia) -> dict:
    """Buduje rejestr z listy rekordów zebranych z ramek
    `lex.trafienia_czastkowe`. Używane przez pętlę silnika."""
    rej = pusty_rejestr()
    czesci = []
    for rec in trafienia or []:
        rep = rec.get("repozytorium")
        ident = rec.get("identyfikator_stabilny")
        if ident:
            rej["ID"].add(ident)
        if rep == "orzecznictwo":
            syg = normalizuj_sygnature(rec.get("sygnatura") or "")
            if syg:
                rej["SYG"].add(syg)
            for pole in ("teza", "teza_pelna", "fragment", "tekst"):
                if rec.get(pole):
                    czesci.append(str(rec[pole]))
        elif rep in ("przepisy", "komentarze"):
            akt = normalizuj_akt(rec.get("akt") or rec.get("kodeks") or "")
            numer = normalizuj_numer(rec.get("numer_kanon") or
                                     rec.get("numer") or
                                     rec.get("numer_artykulu") or "")
            if akt and numer:
                rej["ART"].add((akt, numer))
            for pole in ("tekst", "tresc_pelna", "fragment", "tresc"):
                if rec.get(pole):
                    czesci.append(str(rec[pole]))
        elif rep == "linie":
            for syg in rec.get("sygnatury") or []:
                n = normalizuj_sygnature(syg)
                if n:
                    rej["SYG"].add(n)
            for pole in ("omowienie_pelne", "tresc"):
                if rec.get(pole):
                    czesci.append(str(rec[pole]))
    rej["tekst_zrodlowy"] = "\n".join(czesci)
    return rej
