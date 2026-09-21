# -*- coding: utf-8 -*-
"""
Danaco LEX v3 — fundament wspólny (jedno źródło prawdy logiki domenowej)
========================================================================

Moduł współdzielony przez: builder (`zbuduj_lex_db.py`), importer orzeczeń
(`importuj_orzeczenia.py`), warstwę wektorową (`lex_wektory.py`) i nawigator
(`lex_query.py`). Zgodnie z zasadą integralności architektonicznej: aliasy
aktów, parsowanie odwołań, dziedzina z sygnatury, konwersja RTF, parsowanie
nazw plików lexlege, chunking i skan przepisów żyją TYLKO tutaj — bez kopii.

Zależności: wyłącznie biblioteka standardowa (offline, deterministyczne).
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

# ──────────────────────────────────────────────────────────────────────────
#  1. ALIASY AKTÓW (k.k. → KK) — przeniesione z buildera 2026-07-05 (runda 2)
#     UWAGA: słownik jest źródłem prawdy również dla buildera (import stąd).
# ──────────────────────────────────────────────────────────────────────────
ALIASY_AKTOW = {
    "k.c.": "KC", "kc": "KC",
    "k.k.": "KK", "kk": "KK",
    "k.p.c.": "KPC", "kpc": "KPC",
    "k.p.k.": "KPK", "kpk": "KPK",
    "k.p.a.": "KPA", "kpa": "KPA",
    "k.k.s.": "KKS", "kks": "KKS",
    "k.k.w.": "KKW", "kkw": "KKW",
    "k.w.": "KW", "kw": "KW",
    "k.p.": "KP", "kp": "KP",
    "k.s.h.": "KSH", "ksh": "KSH",
    "k.r.o.": "KRO", "kro": "KRO",
    "p.p.s.a.": "PPSA", "ppsa": "PPSA",
    "o.p.": "OP", "op": "OP",
    "u.k.s.c.": "UKSC", "uksc": "UKSC",
    "k.p.s.w.": "KPSW", "k.p.w.": "KPSW",
    "u.k.w.h.": "UKWH", "u.s.p.": "USP", "p.u.s.p.": "USP",
    "k.r.": "KRO",
    # akty obecne w bazie pod innym skrótem (domknięcie cross-ref)
    "u.s.u.s.": "UoSUS", "u.e.r.f.u.s.": "UoEmRent", "u.p.s.": "UPS",
    "u.s.d.g.": "PrPrzed",
    # energetyka
    "pr.en.": "PrEn", "pr. en.": "PrEn",
    # akty dodane w aktualizacji LEX 2026-07-05 (teksty jednolite / lexlege)
    "kpp": "KPPUE",
    "k.m.": "KM",
    "k.wyb.": "KWyb",
    "ekpc": "EKPC", "e.k.p.c.": "EKPC",
    "pr.atom.": "PrAtom",
    "pr.bud.": "PrBud", "p.b.": "PrBud",
    "pr.cel.": "PrCel",
    "pr.czek.": "PrCzek",
    "pr.dew.": "PrDew",
    "pr.farm.": "PrFarm",
    "p.g.k.": "PrGeod", "pr.geod.": "PrGeod",
    "p.g.g.": "PrGeol",
    "p.k.e.": "PrKomEl",
    "pr.lot.": "PrLot",
    "pr.low.": "PrLow",
    "p.a.s.c.": "PrASC",
    "pr.not.": "PrNot",
    "pr.stow.": "PrStow",
    "p.s.w.n.": "PSWN",
    "p.u.s.w.": "USWojsk",
    "pr.zgrom.": "PrZgrom",
    "p.o.s.": "POS",
    "pr.osw.": "PrOsw",
    "pr.pras.": "PrPras",
    "p.p.m.": "PPM",
    "pr.przew.": "PrPrzew",
    "pr.restr.": "PrRestr", "p.r.": "PrRestr",
    "pr.spold.": "PrSpoldz",
    "p.t.": "PrTel",
    "pr.weksl.": "PrWeksl",
    "pr.wod.": "PrWod",
    "p.z.p.": "PZP",
    "u.b.i.m.": "UBIM",
    "u.b.a.": "UBA",
    "u.cudz.": "UCudz",
    "u.d.r.g.": "UDRG",
    # UWAGA (odziedziczone po rundzie 2): klucz "u.d.p." był w źródle podany
    # dwukrotnie (UDorPod, potem UDrPub) — w słowniku Pythona wygrywa ostatni.
    # Zachowujemy zachowanie rundy 2 (UDrPub), rozbieżność odnotowana w GAPACH.
    "u.d.p.": "UDrPub",
    "u.d.e.": "UDorEl",
    "u.dz.l.": "UDzLecz",
    "u.d.p.p.w.": "UDPPW",
    "u.f.p.": "UFP",
    "u.fund.": "UFund",
    "u.f.r.": "UFundRodz",
    "u.f.i.": "UFI",
    "u.g.k.": "UGospKom",
    "u.g.n.": "UGN",
    "u.g.h.": "UGH",
    "u.o.p.": "UOP",
    "u.o.z.o.z.": "UOZOZ",
    "u.o.z.": "UOZ",
    "u.o.": "UOdp",
    "u.o.s.": "UOplSkarb",
    "u.o.s.k.": "UOplKarn",
    "u.p.p.p.": "UPPP",
    "u.p.o.l.": "UPOL",
    "u.p.a.": "UAkc",
    "u.p.d.o.f.": "UPDOF", "pdof": "UPDOF",
    "u.p.d.o.p.": "UPDOP", "pdop": "UPDOP",
    "u.p.c.c.": "UPCC", "pcc": "UPCC",
    "u.p.s.d.": "UPSD",
    "u.p.t.u.": "UPTU", "vat": "UPTU",
    "u.p.r.": "UPodRol",
    "u.pol.": "UPol",
    "u.p.p.": "UPP",
    "u.p.n.": "UPN",
    "u.p.p.d.": "UPPD",
    "u.r.t.": "URTV",
    "u.sn": "USN",
    "u.s.g.": "USG",
    "u.s.pow.": "USamPow",
    "u.s.w.": "USamWoj",
    "u.sport.": "USport",
    "u.s.u.d.e.": "USUDE",
    "u.s.o.": "USO",
    "u.u.p.": "UUP",
    "u.w.l.": "UWL",
    "u.z.p.d.": "UZPD",
    "u.z.n.k.": "UZNK",
    "k.c": "KC",  # wariant bez kropki końcowej (spotykany w korpusie orzeczeń)
}

# regex wszystkich aliasów (najdłuższe najpierw) — wykrywa akt GDZIEKOLWIEK w odwołaniu
_RE_AKT = re.compile(
    "|".join(re.escape(a) for a in sorted(ALIASY_AKTOW, key=len, reverse=True)),
    re.IGNORECASE)

# jednostki redakcyjne aktów (builder): art. wieloliterowe (119zzk OP itd.)
_RE_ART = re.compile(r"^Art\.\s+(\d+[a-z]{0,8})\.?\s*(\[[^\]]*\])?", re.MULTILINE)
_RE_PAR = re.compile(r"^§\s+(\d+[a-z]{0,8})\.\s*(\[[^\]]*\])?", re.MULTILINE)


def normalizuj_skrot(surowy: str) -> str | None:
    """k.p.k. → KPK; None gdy nieznany (zgodne z builderem rundy 2)."""
    klucz = surowy.strip().lower().rstrip(".").replace(" ", "")
    klucz_z_kropkami = surowy.strip().lower()
    return ALIASY_AKTOW.get(klucz_z_kropkami) or ALIASY_AKTOW.get(klucz)


def parsuj_odwolanie(surowy: str) -> tuple[str | None, str | None, str | None]:
    """'art. 100 § 2 pkt 4 k.p.' → ('KP', '100', '2'). Akt wykrywany GDZIEKOLWIEK,
    odpornie na wtrącenia (pkt/ust/lit/zd)."""
    mnum = re.search(r"art\.?\s*(\d+[a-z]{0,8})", surowy, re.IGNORECASE)
    numer = mnum.group(1) if mnum else None
    mpar = re.search(r"§\s*(\d+[a-z]?)", surowy)
    paragraf = mpar.group(1) if mpar else None
    trafienia = list(_RE_AKT.finditer(surowy))
    skrot = None
    if trafienia:  # akt to zwykle ostatni token odwołania
        skrot = normalizuj_skrot(trafienia[-1].group(0))
    return skrot, numer, paragraf


# ──────────────────────────────────────────────────────────────────────────
#  1a. INDEKS GÓRNY JEDNOSTKI — kanon `385^1` (audyt bazy etap 3, 05.09.2026)
#      Baza spłaszczała indeks do cyfr (art. 22¹ = `221`); od etapu 3 kolumna
#      `artykuly.numer_kanon` niesie postać `22^1`, a wejścia użytkownika
#      (`385¹`, `385^1`, `385(1)`, `385_1`, `385[1]`, „385 z indeksem 1")
#      sprowadza się tu do tej samej postaci. Funkcje są czyste (bez bazy).
# ──────────────────────────────────────────────────────────────────────────
_INDEKS_GORNY_NA_ASCII = str.maketrans({"⁰": "0", "¹": "1", "²": "2", "³": "3",
                                        "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7",
                                        "⁸": "8", "⁹": "9"})
_ASCII_NA_INDEKS_GORNY = str.maketrans({"0": "⁰", "1": "¹", "2": "²", "3": "³",
                                        "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷",
                                        "8": "⁸", "9": "⁹"})
_RE_KANON_NUMERU = re.compile(
    r"^(\d+[a-z]{0,8})\s*(?:\^|_|\(|\[|\s+z\s+indeksem\s+|\s+ze?\s+zn(?:ak(?:iem)?|\.)\s*)"
    r"\s*(\d{1,3})[\)\]]?_?([a-z]{0,8})$")   # `130_1_a` → 130^1a (07.09.2026)
_RE_KANON_UNICODE = re.compile(r"^(\d+[a-z]{0,8})([⁰¹²³⁴⁵⁶⁷⁸⁹]+)([a-z]{0,8})$")


def kanon_numeru(numer) -> str:
    """Numer jednostki w dowolnym zapisie → kanon `385^1` (`22^1a`, `300^134`);
    bez indeksu górnego → bez zmian (`415`, `119zzk`). Małe litery, bez
    otaczających białych znaków. Nie rozstrzyga spłaszczonego `3851`
    (to robi nawigator po pozycji w akcie)."""
    n = str(numer or "").strip().lower()
    if not n:
        return n
    m = _RE_KANON_UNICODE.match(n)
    if m:
        return f"{m.group(1)}^{int(m.group(2).translate(_INDEKS_GORNY_NA_ASCII))}{m.group(3)}"
    m = _RE_KANON_NUMERU.match(n)
    if m:
        return f"{m.group(1)}^{int(m.group(2))}{m.group(3)}"
    return n


def numer_druk(kanon) -> str:
    """Kanon `385^1` → postać drukowana `385¹` (`22^1a` → `22¹a`)."""
    k = str(kanon or "")
    if "^" not in k:
        return k
    baza, reszta = k.split("^", 1)
    m = re.match(r"^(\d+)([a-z]*)$", reszta)
    if not m:
        return k
    return f"{baza}{m.group(1).translate(_ASCII_NA_INDEKS_GORNY)}{m.group(2)}"


def numer_splaszczony(kanon) -> str:
    """Kanon `385^1` → `3851` (zapis spłaszczony, jak w `orzeczenie_przepisy`)."""
    return str(kanon or "").replace("^", "")


def warianty_numeru(kanon) -> list[str]:
    """Wszystkie zapisy tej samej jednostki spotykane w bazie (klucz
    `orzeczenie_przepisy.numer`, stare `artykuly.numer`): dla `385^1` →
    [`3851`, `385^1`, `385_1`, `385(1)`, `385[1]`, `385¹`]; bez indeksu → [numer]."""
    k = str(kanon or "")
    if "^" not in k:
        return [k]
    baza, reszta = k.split("^", 1)
    return [f"{baza}{reszta}", k, f"{baza}_{reszta}", f"{baza}({reszta})",
            f"{baza}[{reszta}]", numer_druk(k)]


def rozbij_splaszczony(numer) -> list[str]:
    """Kandydaci kanonu dla zapisu spłaszczonego: `3851` → [`385^1`, `38^51`];
    `1011` → [`101^1`, `10^11`]; kolejność: krótszy indeks pierwszy. Wybiera
    nawigator — istnienie kandydata w akcie rozstrzyga. Numer z literami na
    końcu (`221a`) → [`22^1a`]."""
    m = re.match(r"^(\d+)([a-z]{0,8})$", str(numer or "").strip().lower())
    if not m or len(m.group(1)) < 2:
        return []
    cyfry, litery = m.group(1), m.group(2)
    out = []
    for dl in (1, 2, 3):
        if len(cyfry) - dl >= 1 and cyfry[-dl] != "0":
            out.append(f"{cyfry[:-dl]}^{int(cyfry[-dl:])}{litery}")
    return out


# Skróty aktów jak w `_RE_AKT`, ale z granicami słowa: dawny wzorzec bez
# granic dopasowywał „kro" w „przekroczenie" i kierował „obrona konieczna
# przekroczenie granic art 25" do KRO (zestaw kontrolny NA08). Używany przez
# nawigator (`parsuj_odwolanie_kanon`); `parsuj_odwolanie` zostaje bez zmian
# dla buildera i importerów (ich wynik trafia do bazy — zmiana byłaby
# zmianą danych zasilania).
_RE_AKT_GRANICE = re.compile(
    r"(?<![a-ząćęłńóśźż0-9])(?:"
    + "|".join(re.escape(a) for a in sorted(ALIASY_AKTOW, key=len, reverse=True))
    + r")(?![a-ząćęłńóśźż0-9])", re.IGNORECASE)
_RE_ART_KANON = re.compile(
    r"art\.?\s*(\d+[a-z]{0,8})"
    r"(?:\s*(?:\^|_)\s*(\d{1,3})([a-z]{0,8})"
    r"|\s*\(\s*(\d{1,3})\s*\)"
    r"|\s*\[\s*(\d{1,3})\s*\]"
    r"|([⁰¹²³⁴⁵⁶⁷⁸⁹]+)([a-z]{0,8})"
    r"|\s+z\s+indeksem\s+(\d{1,3})"
    r"|\s+ze?\s+zn(?:ak(?:iem)?|\.)\s*(\d{1,3}))?",
    re.IGNORECASE)


def parsuj_odwolanie_kanon(surowy: str) -> tuple[str | None, str | None, str | None]:
    """Jak `parsuj_odwolanie`, ale numer wraca w KANONIE indeksu górnego
    („art. 385¹ k.c." / „art. 385^1 k.c." / „art. 385(1) k.c." → ('KC',
    '385^1', None)), a skrót aktu jest dopasowywany z granicami słowa.
    Zapis spłaszczony („art. 3851 k.c.") zostaje spłaszczony — rozstrzyga
    nawigator po pozycji w akcie."""
    m = _RE_ART_KANON.search(surowy)
    numer = None
    if m:
        numer = m.group(1).lower()
        if m.group(2):
            numer = f"{numer}^{int(m.group(2))}{m.group(3) or ''}"
        elif m.group(4):
            numer = f"{numer}^{int(m.group(4))}"
        elif m.group(5):
            numer = f"{numer}^{int(m.group(5))}"
        elif m.group(6):
            numer = f"{numer}^{int(m.group(6).translate(_INDEKS_GORNY_NA_ASCII))}{m.group(7) or ''}"
        elif m.group(8):
            numer = f"{numer}^{int(m.group(8))}"
        elif m.group(9):
            numer = f"{numer}^{int(m.group(9))}"
    mpar = re.search(r"§\s*(\d+[a-z]?)", surowy)
    paragraf = mpar.group(1) if mpar else None
    trafienia = list(_RE_AKT_GRANICE.finditer(surowy))
    skrot = normalizuj_skrot(trafienia[-1].group(0)) if trafienia else None
    return skrot, numer, paragraf


# ──────────────────────────────────────────────────────────────────────────
#  2. DZIEDZINA I TYP SĄDU z kodu sygnatury (rozszerzenie v3: sądy adm.)
# ──────────────────────────────────────────────────────────────────────────
KODY_DZIEDZINA = {
    # apelacja — druga litera rozróżnia izbę
    "ACa": "cywilne", "ACz": "cywilne",
    "AKa": "karne", "AKz": "karne", "AKo": "karne",
    "AUa": "ubezpieczen", "APa": "pracy",
    "AGa": "gospodarcze", "Amz": "gospodarcze",
}
# NSA/WSA — repertoria administracyjne (rozszerzenie v3; wcześniej sądów
# administracyjnych w bazie prawie nie było, w zrzucie lexlege są liczne)
_KODY_ADMINISTRACYJNE = {"OSK", "FSK", "GSK", "OW", "OZ", "ONP", "OPS", "FPS",
                         "GPS", "NSA", "SAB"}


def dziedzina_z_sygnatury(syg: str | None) -> str | None:
    """II USKP 107/24 → 'ubezpieczen'; I SA/Gl 843/14 → 'administracyjne';
    None gdy kod nieznany. Rozszerza (zgodnie w dół) wersję z buildera r.2."""
    if not syg:
        return None
    czesci = syg.split()
    if len(czesci) < 2:
        return None
    kod = czesci[1]
    if kod in KODY_DZIEDZINA:
        return KODY_DZIEDZINA[kod]
    # WSA: repertoria z ukośnikiem (SA/Gl, SAB/Wa) oraz kody NSA
    if "/" in kod or kod.upper() in _KODY_ADMINISTRACYJNE:
        return "administracyjne"
    if kod.startswith("NSN"):
        if kod.endswith("c"):
            return "cywilne"
        if kod.endswith("k"):
            return "karne"
        return "kontrola-nadzwyczajna"
    p = kod[0]
    return {"C": "cywilne", "K": "karne", "P": "pracy", "U": "ubezpieczen",
            "G": "gospodarcze", "F": "administracyjne", "D": "dyscyplinarne",
            "N": "kontrola-nadzwyczajna"}.get(p)


# typ sądu z pełnej nazwy (nagłówek orzeczenia lub tokeny nazwy pliku)
_SADY_TYP = [
    ("sąd najwyższy", "SN"), ("sad najwyzszy", "SN"),
    ("naczelny sąd administracyjny", "NSA"), ("naczelny sad administracyjny", "NSA"),
    ("wojewódzki sąd administracyjny", "WSA"), ("wojewodzki sad administracyjny", "WSA"),
    ("sąd apelacyjny", "SA"), ("sad apelacyjny", "SA"),
    ("sąd okręgowy", "SO"), ("sad okregowy", "SO"),
    ("sąd rejonowy", "SR"), ("sad rejonowy", "SR"),
    ("trybunał konstytucyjny", "TK"), ("trybunal konstytucyjny", "TK"),
    ("trybunał sprawiedliwości", "TSUE"), ("trybunal sprawiedliwosci", "TSUE"),
    ("europejski trybunał praw człowieka", "ETPC"),
    ("krajowa izba odwoławcza", "KIO"), ("krajowa izba odwolawcza", "KIO"),
]


def sad_typ_z_nazwy(nazwa_sadu: str | None) -> str | None:
    """'Sąd Apelacyjny w Białymstoku' → 'SA'."""
    if not nazwa_sadu:
        return None
    n = nazwa_sadu.lower()
    for wzor, typ in _SADY_TYP:
        if wzor in n:
            return typ
    return None


# ──────────────────────────────────────────────────────────────────────────
#  3. KONWERSJA RTF → TEKST (własna, stdlib; dialekt eksportów lexlege)
# ──────────────────────────────────────────────────────────────────────────
# grupy-przeznaczenia pomijane w całości (metadane/format, nie treść)
_RTF_POMIJANE = {
    "fonttbl", "colortbl", "stylesheet", "info", "pict", "object", "header",
    "footer", "headerl", "headerr", "headerf", "footerl", "footerr", "footerf",
    "themedata", "colorschememapping", "listtable", "listoverridetable",
    "latentstyles", "datastore", "generator", "xmlnstbl", "filetbl",
    "revtbl", "rsidtbl", "mmathpr", "docvar", "operator",
}
# słowa sterujące wnoszące znak/łamanie
_RTF_ZNAKI = {
    "par": "\n", "line": "\n", "row": "\n", "sect": "\n", "page": "\n",
    "cell": " ", "tab": " ", "emdash": "—", "endash": "–", "bullet": "•",
    "lquote": "‘", "rquote": "’", "ldblquote": "“",
    "rdblquote": "”", "emspace": " ", "enspace": " ", "qmspace": " ",
    "~": " ", "-": "", "_": "-", "{": "{", "}": "}", "\\": "\\",
}
_RE_RTF_TOKEN = re.compile(
    rb"\\([a-z]{1,32})(-?\d{1,10})? ?"   # słowo sterujące (+opcjonalny parametr)
    rb"|\\'([0-9a-fA-F]{2})"             # bajt strony kodowej \'xx
    rb"|\\([^a-z])"                       # symbol sterujący (\~ \- \\ \{ \})
    rb"|([{}])"                           # granice grup
    rb"|(\r\n|\r|\n)"                     # łamania w źródle (ignorowane)
    rb"|([^\\{}\r\n]+)"                   # tekst dosłowny
)


def konwertuj_rtf(dane: bytes) -> str:
    """Konwersja RTF→tekst bez zależności. Obsługuje: grupy i przeznaczenia,
    \\'xx (strona kodowa z \\ansicpgN, domyślnie cp1250 — eksporty lexlege),
    \\uN (z \\ucN), \\binN, znaki specjalne i łamania. Tabele spłaszczane
    do wierszy tekstu. Wynik: czysty tekst z pojedynczymi pustymi liniami."""
    # strona kodowa dokumentu (lexlege: \ansicpg1250; brak → 1250 dla polszczyzny)
    m = re.search(rb"\\ansicpg(\d+)", dane[:512])
    kodowanie = f"cp{m.group(1).decode()}" if m else "cp1250"

    wynik: list[str] = []
    bajty: list[int] = []          # bufor bajtów \'xx (dekodowane seriami)
    stos: list[tuple[bool, int]] = []   # (pomijaj, uc) per grupa
    pomijaj = False                # czy jesteśmy w grupie-przeznaczeniu
    uc = 1                         # ile bajtów zastępczych pomijać po \uN
    pomin_nastepne = 0             # licznik zastępników po \uN

    def zrzuc_bajty() -> None:
        if bajty:
            try:
                wynik.append(bytes(bajty).decode(kodowanie, errors="replace"))
            except LookupError:  # nieznana strona kodowa — bezpieczny fallback
                wynik.append(bytes(bajty).decode("cp1250", errors="replace"))
            bajty.clear()

    i, n = 0, len(dane)
    for m in _RE_RTF_TOKEN.finditer(dane):
        slowo, param, hexb, symbol, nawias, _lam, tekst = m.groups()

        if nawias is not None:                       # ── granice grup ──
            zrzuc_bajty()
            if nawias == b"{":
                stos.append((pomijaj, uc))
            else:
                if stos:
                    pomijaj, uc = stos.pop()
            continue
        if pomijaj and slowo != b"bin":              # w grupie pomijanej liczy się
            continue                                 # tylko \binN (przeskok danych)

        if hexb is not None:                         # ── \'xx ──
            if pomin_nastepne:                       # bajt zastępczy po \uN
                pomin_nastepne -= 1
                continue
            bajty.append(int(hexb, 16))
            continue

        if slowo is not None:                        # ── słowo sterujące ──
            s = slowo.decode()
            if s == "u" and param is not None:       # \uN — znak Unicode
                zrzuc_bajty()
                kod = int(param)
                if kod < 0:
                    kod += 65536
                wynik.append(chr(kod))
                pomin_nastepne = uc                  # pomiń zastępniki (\ucN)
                continue
            if s == "uc" and param is not None:
                uc = int(param)
                continue
            if s == "bin" and param is not None:     # dane binarne — przeskocz
                continue                             # (regex i tak nie wejdzie w środek)
            if s in _RTF_POMIJANE:                   # grupa-przeznaczenie
                pomijaj = True
                continue
            if s in _RTF_ZNAKI:
                zrzuc_bajty()
                if pomin_nastepne:
                    pomin_nastepne = 0
                wynik.append(_RTF_ZNAKI[s])
            continue                                 # inne słowa formatu — ignoruj

        if symbol is not None:                       # ── symbol \x ──
            zrzuc_bajty()
            z = symbol.decode(errors="replace")
            if z == "*":                             # \* — przeznaczenie opcjonalne
                pomijaj = True
            else:
                wynik.append(_RTF_ZNAKI.get(z, ""))
            continue

        if tekst is not None:                        # ── tekst dosłowny ──
            if pomin_nastepne:                       # zastępnik ASCII po \uN
                t = tekst[pomin_nastepne:]
                pomin_nastepne = 0
                if not t:
                    continue
                tekst = t
            zrzuc_bajty()
            wynik.append(tekst.decode("ascii", errors="replace"))

    zrzuc_bajty()
    tekst = "".join(wynik)
    tekst = tekst.replace("\r", "\n").replace("\x00", "")
    tekst = re.sub(r"[ \t]+\n", "\n", tekst)         # spacje na końcach linii
    tekst = re.sub(r"\n{3,}", "\n\n", tekst)         # maks. jedna pusta linia
    return tekst.strip()


# ──────────────────────────────────────────────────────────────────────────
#  4. NAZWY PLIKÓW LEXLEGE  →  metadane
#     wzorce zaobserwowane: [akt[-art-N]-]rodzaj-sad…-RRRR-MM-DD-sygn…-ID.rtf
# ──────────────────────────────────────────────────────────────────────────
RODZAJE_ORZECZEN = {"wyrok", "postanowienie", "uchwala", "decyzja",
                    "zarzadzenie", "nakaz", "orzeczenie", "opinia"}
_RZYMSKIE = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
             "xi", "xii", "xiii", "xiv", "xv"}
# kasowanie liter repertoriów SN/SA/SO (tokeny nazwy pliku są małymi literami)
_KODY_REPERTORIUM = {
    "aca": "ACa", "acz": "ACz", "aka": "AKa", "ako": "AKo", "akz": "AKz",
    "akzw": "AKzw", "aua": "AUa", "auz": "AUz", "apa": "APa", "apz": "APz",
    "aga": "AGa", "agz": "AGz", "amz": "Amz",
    "csk": "CSK", "cskp": "CSKP", "ckn": "CKN", "cnp": "CNP", "czp": "CZP",
    "cz": "Cz", "co": "CO", "cnpp": "CNPP",
    "kk": "KK", "kkn": "KKN", "kzp": "KZP", "kz": "KZ", "ko": "KO",
    "pk": "PK", "pzp": "PZP", "psk": "PSK", "pskp": "PSKP",
    "uk": "UK", "uzp": "UZP", "usk": "USK", "uskp": "USKP",
    "nsnc": "NSNc", "nsnk": "NSNk", "nsnp": "NSNp", "nsnu": "NSNu",
    "gsk": "GSK", "fsk": "FSK", "osk": "OSK", "ow": "OW", "oz": "OZ",
    "onp": "ONP", "ops": "OPS", "fps": "FPS", "gps": "GPS",
    "ns": "Ns", "nc": "Nc", "gc": "GC", "ga": "Ga", "gz": "Gz",
    "ca": "Ca", "cgg": "CGg",
    "dsk": "DSK", "kio": "KIO", "bhp": "BHP", "sw": "SW",
}
_RE_DATA_ISO = re.compile(r"^(19|20)\d{2}$")


def _zloz_sygnature(tokeny: list[str]) -> str | None:
    """['i','aca','450','16'] → 'I ACa 450/16'; ['i','sa','gl','843','14'] →
    'I SA/Gl 843/14'. Rekonstrukcja najlepszego wysiłku — treść pliku jest
    autorytatywna, nazwa pomocnicza (importer porównuje i raportuje różnice)."""
    if len(tokeny) < 2:
        return None
    t = list(tokeny)
    # końcowe „numer/rok" — dwa ostatnie tokeny liczbowe
    rok = t.pop() if t and t[-1].isdigit() else None
    numer = t.pop() if t and t[-1].isdigit() else None
    if rok is None or numer is None:
        return None
    czlony: list[str] = []
    i = 0
    while i < len(t):
        tok = t[i]
        if i == 0 and tok in _RZYMSKIE:
            czlony.append(tok.upper())
        elif tok in ("sa", "sab") and i + 1 < len(t) and len(t[i + 1]) in (2, 3) \
                and t[i + 1].isalpha():
            # WSA: SA/Gl, SAB/Wa — miasto po ukośniku, pierwsza litera wielka
            czlony.append(("SA/" if tok == "sa" else "SAB/") + t[i + 1].capitalize())
            i += 1
        elif tok in _KODY_REPERTORIUM:
            czlony.append(_KODY_REPERTORIUM[tok])
        else:
            czlony.append(tok.upper())
        i += 1
    if not czlony:
        return None
    return f"{' '.join(czlony)} {numer}/{rok}"


def parsuj_nazwe_pliku(nazwa: str) -> dict:
    """Rozkłada nazwę pliku lexlege na metadane. Zwraca słownik z polami:
    lexlege_id, rodzaj, sad, data, sygnatura, akt_slug, artykul_numer —
    każde może być None (parser najlepszego wysiłku; treść jest autorytatywna).
    Obsługiwane warianty: tryb hurtowy (rodzaj-sąd-data-sygn-id) oraz tryb
    per-artykuł (akt[-art-N]-rodzaj-sąd-data-sygn-id)."""
    stem = re.sub(r"\.rtf$", "", nazwa.strip(), flags=re.IGNORECASE)
    tokeny = [t for t in stem.split("-") if t != ""]
    wynik = {"lexlege_id": None, "rodzaj": None, "sad": None, "data": None,
             "sygnatura": None, "akt_slug": None, "artykul_numer": None}
    if not tokeny:
        return wynik
    # identyfikator lexlege — ostatni token w całości liczbowy
    if tokeny[-1].isdigit():
        wynik["lexlege_id"] = int(tokeny[-1])
        tokeny = tokeny[:-1]
    # data — trzy kolejne tokeny RRRR, MM, DD
    idx_daty = None
    for i in range(len(tokeny) - 2):
        if (_RE_DATA_ISO.match(tokeny[i]) and tokeny[i + 1].isdigit()
                and tokeny[i + 2].isdigit() and 1 <= int(tokeny[i + 1]) <= 12
                and 1 <= int(tokeny[i + 2]) <= 31):
            idx_daty = i
            break
    # rodzaj — pierwsze wystąpienie słowa-rodzaju PRZED datą
    idx_rodzaju = None
    zakres = tokeny[:idx_daty] if idx_daty is not None else tokeny
    for i, tok in enumerate(zakres):
        if tok in RODZAJE_ORZECZEN:
            idx_rodzaju = i
            break
    if idx_rodzaju is not None:
        wynik["rodzaj"] = tokeny[idx_rodzaju]
        # prefiks przed rodzajem = slug aktu (tryb per-artykuł), opcjonalnie z „art-N"
        prefiks = tokeny[:idx_rodzaju]
        if prefiks:
            if "art" in prefiks:
                ia = prefiks.index("art")
                if ia + 1 < len(prefiks):
                    wynik["artykul_numer"] = prefiks[ia + 1]
                prefiks = prefiks[:ia]
            if prefiks:
                wynik["akt_slug"] = "-".join(prefiks)
    if idx_daty is not None:
        wynik["data"] = f"{tokeny[idx_daty]}-{int(tokeny[idx_daty+1]):02d}-" \
                        f"{int(tokeny[idx_daty+2]):02d}"
        start_sadu = (idx_rodzaju + 1) if idx_rodzaju is not None else 0
        sad_tok = tokeny[start_sadu:idx_daty]
        if sad_tok:
            wynik["sad"] = " ".join(sad_tok).replace(" w ", " w ").strip()
            # rekonstrukcja czytelnej nazwy: pierwsza litera zdań wielka
            wynik["sad"] = wynik["sad"].capitalize()
        wynik["sygnatura"] = _zloz_sygnature(tokeny[idx_daty + 3:])
    return wynik


# ──────────────────────────────────────────────────────────────────────────
#  5. METADANE I TEZA Z TREŚCI ORZECZENIA (tekst po konwersji RTF)
# ──────────────────────────────────────────────────────────────────────────
_RE_SYGN_TEKST = re.compile(
    r"Sygn\.?\s*akt[:.]?\s*([^\n]{3,60})", re.IGNORECASE)
_RE_SYGN_WZOR = re.compile(
    r"\b([IVXLCM]{1,5}\s+[A-ZŁŚŻ][A-Za-ząćęłńóśźż]{0,4}(?:/[A-Za-z]{1,3})?\s+\d{1,6}/\d{2,4})\b")
_RE_UZASADNIENIE = re.compile(r"^\s*UZASADNIENIE\s*$|^\s*Uzasadnienie\s*[:.]?\s*$", re.MULTILINE)
_RE_TEZA_SEKCJA = re.compile(r"^\s*Tezy?\s*[:.]?\s*$", re.MULTILINE | re.IGNORECASE)
_MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5,
             "czerwca": 6, "lipca": 7, "sierpnia": 8, "września": 9,
             "wrzesnia": 9, "października": 10, "pazdziernika": 10,
             "listopada": 11, "grudnia": 12}
_RE_DATA_SLOWNA = re.compile(
    r"(?:z\s+)?dnia\s+(\d{1,2})\s+([a-ząćęłńóśźż]+)\s+(\d{4})", re.IGNORECASE)
# linie nagłówkowe składu/protokołu — nie wchodzą do tezy pochodnej
_RE_LINIA_NAGLOWKA = re.compile(
    r"^(sygn|dnia|data|sąd|sad|naczelny|wojewódzki|wojewodzki|trybunał|trybunal"
    r"|ss[aonr]\b|sędzi|sedzi|przewodnicz|protokolant|ławnic|lawnic|po rozpoznaniu"
    r"|w składzie|w skladzie|sprawy? z|przeciwko|z udziałem|z udzialem"
    r"|na (?:posiedzeniu|rozprawie)|wyrok|postanowienie|uchwała|uchwala"
    r"|w imieniu rzeczypospolitej)", re.IGNORECASE)


def metadane_z_tekstu(tekst: str) -> dict:
    """Wyciąga z treści orzeczenia: sygnaturę, sąd, datę, rodzaj, pozycję
    UZASADNIENIA oraz tezę (sekcja jawna albo pochodna z początku uzasadnienia).
    Treść jest źródłem autorytatywnym względem nazwy pliku."""
    naglowek = tekst[:2500]
    wynik = {"sygnatura": None, "sad": None, "data": None, "rodzaj": None,
             "teza": None, "teza_pochodna": 0, "poz_uzasadnienia": None}

    m = _RE_SYGN_TEKST.search(naglowek)
    if m:
        wynik["sygnatura"] = re.sub(r"\s+", " ", m.group(1)).strip(" .;,")
    else:
        m = _RE_SYGN_WZOR.search(naglowek)
        if m:
            wynik["sygnatura"] = m.group(1)

    for wzor, typ in _SADY_TYP:
        mm = re.search(re.escape(wzor), naglowek, re.IGNORECASE)
        if mm:
            linia = naglowek[mm.start():].split("\n", 1)[0]
            wynik["sad"] = re.sub(r"\s+", " ", linia).strip(" .;,")[:120]
            break

    m = _RE_DATA_SLOWNA.search(naglowek)
    if m and m.group(2).lower() in _MIESIACE:
        wynik["data"] = f"{int(m.group(3)):04d}-{_MIESIACE[m.group(2).lower()]:02d}-" \
                        f"{int(m.group(1)):02d}"

    m = re.search(r"\b(WYROK|POSTANOWIENIE|UCHWAŁA|UCHWALA|DECYZJA|ZARZĄDZENIE"
                  r"|ZARZADZENIE|NAKAZ|OPINIA)\b", naglowek[:600], re.IGNORECASE)
    if m:
        wynik["rodzaj"] = (m.group(1).lower()
                           .replace("uchwała", "uchwala")
                           .replace("zarządzenie", "zarzadzenie"))

    mu = _RE_UZASADNIENIE.search(tekst)
    if mu:
        wynik["poz_uzasadnienia"] = mu.start()

    # teza: (a) jawna sekcja „Teza/Tezy", (b) pochodna z początku uzasadnienia
    mt = _RE_TEZA_SEKCJA.search(tekst[:mu.start()] if mu else naglowek)
    if mt:
        koniec = mu.start() if mu else min(len(tekst), mt.end() + 3000)
        kand = tekst[mt.end():koniec].strip()
        if 40 <= len(kand) <= 4000:
            wynik["teza"] = kand
    if wynik["teza"] is None:
        start = mu.end() if mu else 0
        fragment = tekst[start:start + 4000]
        # odetnij linie nagłówkowe, zbierz pierwsze zdania „myśli" orzeczenia
        linie = [l for l in fragment.split("\n") if l.strip()
                 and not _RE_LINIA_NAGLOWKA.match(l.strip())]
        zlepek = re.sub(r"\s+", " ", " ".join(linie)).strip()
        if len(zlepek) > 600:  # przytnij na granicy zdania w okolicy 600 znaków
            ciecie = zlepek.rfind(". ", 300, 700)
            zlepek = zlepek[:ciecie + 1] if ciecie != -1 else zlepek[:600]
        if zlepek:
            wynik["teza"] = zlepek
            wynik["teza_pochodna"] = 1
    return wynik


# ──────────────────────────────────────────────────────────────────────────
#  6. SKAN PRZEPISÓW POWOŁANYCH W TREŚCI (cross-ref dla 200 tys.+ orzeczeń)
# ──────────────────────────────────────────────────────────────────────────
_RE_ODWOLANIE = re.compile(
    r"art\.?\s*(\d+[a-z]{0,8})"                 # numer artykułu
    r"((?:\s*(?:§|ust\.?)\s*\d+[a-z]?)?)"       # opcjonalny § / ust.
    , re.IGNORECASE)


def skanuj_przepisy(tekst: str, maks: int = 400) -> list[tuple[str, str, str | None, str]]:
    """Znajduje w treści odwołania „art. N [§ m] <alias aktu>" i zwraca listę
    (akt_skrot, numer, paragraf, surowy_kontekst). Alias szukany w oknie 80
    znaków ZA numerem (typowa postać: „art. 415 k.c."). Wyniki deduplikowane;
    limit `maks` chroni przed patologicznymi dokumentami."""
    znalezione: dict[tuple, str] = {}
    for m in _RE_ODWOLANIE.finditer(tekst):
        okno = tekst[m.end():m.end() + 80]
        ma = _RE_AKT.search(okno)
        if not ma:
            continue
        # granice słowa: przed aliasem nie może stać litera/cyfra (np. „ukc")
        przed = okno[ma.start() - 1] if ma.start() > 0 else " "
        po = okno[ma.end()] if ma.end() < len(okno) else " "
        if przed.isalnum() or po.isalnum():
            continue
        skrot = normalizuj_skrot(ma.group(0))
        if not skrot:
            continue
        numer = m.group(1).lower()
        mpar = re.search(r"§\s*(\d+[a-z]?)", m.group(2) or "")
        paragraf = mpar.group(1) if mpar else None
        klucz = (skrot, numer, paragraf)
        if klucz not in znalezione:
            surowy = re.sub(r"\s+", " ", tekst[m.start():m.end() + ma.end()]).strip()
            znalezione[klucz] = surowy[:120]
            if len(znalezione) >= maks:
                break
    return [(k[0], k[1], k[2], s) for k, s in znalezione.items()]


# ──────────────────────────────────────────────────────────────────────────
#  7. CHUNKING (jednostka indeksacji znaczeniowej) + nagłówek kontekstowy
# ──────────────────────────────────────────────────────────────────────────
CHUNK_CEL = 1600        # docelowa długość fragmentu (znaki ≈ 380–450 tokenów)
CHUNK_ZAKLADKA = 200    # zakładka między fragmentami (ciągłość myśli)
CHUNK_MINIMUM = 250     # krótsze ogony doklejane do poprzednika


def tnij_na_chunki(tekst: str, cel: int = CHUNK_CEL, zakladka: int = CHUNK_ZAKLADKA,
                   minimum: int = CHUNK_MINIMUM) -> list[tuple[int, int]]:
    """Dzieli tekst na fragmenty [od, do) o długości ~cel, z zakładką, tnąc
    na granicach akapitów/zdań (nigdy w środku wyrazu). Deterministyczne."""
    n = len(tekst)
    if n == 0:
        return []
    if n <= cel + minimum:
        return [(0, n)]
    fragmenty: list[tuple[int, int]] = []
    od = 0
    while od < n:
        do = min(od + cel, n)
        if do < n:
            # preferuj granicę akapitu, potem zdania, potem spacji
            g = tekst.rfind("\n\n", od + cel // 2, do)
            if g == -1:
                g = tekst.rfind(". ", od + cel // 2, do)
                g = (g + 1) if g != -1 else -1
            if g == -1:
                g = tekst.rfind(" ", od + cel // 2, do)
            if g != -1 and g > od:
                do = g
        if n - do <= minimum:       # ogon krótszy niż minimum — dołącz do bieżącego
            do = n
        fragmenty.append((od, do))
        if do >= n:
            break
        # następny fragment cofnięty o zakładkę (wyrównaną do początku wyrazu)
        nowy_od = max(do - zakladka, od + 1)
        sp = tekst.find(" ", nowy_od, do)
        od = (sp + 1) if sp != -1 else nowy_od
    return fragmenty


def naglowek_orzeczenia(rodzaj: str | None, sad: str | None, sygnatura: str | None,
                        data: str | None, dziedzina: str | None) -> str:
    """Nagłówek kontekstowy chunka (technika contextual retrieval): stała,
    krótka rama „co to za dokument", poprawiająca trafność wektorów fragmentów."""
    czesci = [w for w in ((rodzaj or "orzeczenie").upper(), sad, sygnatura,
                          data, dziedzina) if w]
    return " | ".join(czesci)


def hash_tekstu(*czesci: str | None) -> str:
    """SHA-256 połączonych części (separator jednostkowy) — klucz idempotencji
    chunków i wznawialności embeddingu."""
    h = hashlib.sha256()
    for c in czesci:
        h.update((c or "").encode("utf-8", errors="replace"))
        h.update(b"\x1f")
    return h.hexdigest()


# ──────────────────────────────────────────────────────────────────────────
#  8. NORMALIZACJA POMOCNICZA
# ──────────────────────────────────────────────────────────────────────────
def bez_diakrytykow(s: str) -> str:
    """'Sąd Apelacyjny' → 'Sad Apelacyjny' (porównania odporne na diakrytyki).
    Uwaga: 'ł' nie rozkłada się w NFD — mapowane jawnie."""
    s = s.replace("ł", "l").replace("Ł", "L")
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def normalizuj_sygnature(syg: str | None) -> str | None:
    """Klucz porównawczy sygnatur (scalanie lexlege ↔ korpus .md):
    wielkie litery, pojedyncze spacje, bez kropek/przecinków na końcach."""
    if not syg:
        return None
    return re.sub(r"\s+", " ", syg).strip(" .;,").upper()


# ──────────────────────────────────────────────────────────────────────────
#  9. ZAKRESY WYSZUKIWANIA — jedna tabela dla API (api_lex.py), mostów MCP
#     (pan-paragraf/most_lex.py) i witryny (lex-web/app.py); naprawy po
#     audycie 05.09.2026, poz. 4.4 (były trzy słowniki tego samego pojęcia:
#     ZAKRES_NA_TYP, _TYP_NA_ZAKRES, _ZAKRES_NA_KLUCZ/_TYP_SZABLONU).
#     Kolumny: typ silnika (LexNavigator), klucz sekcji pakietu
#     (/szukaj_pakiet), nazwa zakresu (/szukaj, lex-web, most), pole limitu
#     w /szukaj_pakiet, karta szablonu lex-web, obsługa w LexNavigator.szukaj.
# ──────────────────────────────────────────────────────────────────────────
ZAKRESY = (
    {"typ": "artykul", "sekcja": "przepisy", "zakres": "artykuly",
     "limit": "limit_przepisy", "szablon": "artykuly", "w_szukaj": True},
    {"typ": "orzeczenie", "sekcja": "orzecznictwo", "zakres": "orzeczenia",
     "limit": "limit_orzeczenia", "szablon": "orzeczenia", "w_szukaj": True},
    {"typ": "komentarz", "sekcja": "komentarze", "zakres": "komentarze",
     "limit": "limit_komentarze", "szablon": "komentarze", "w_szukaj": True},
    {"typ": "linia", "sekcja": "linie", "zakres": "linie",
     "limit": "limit_linie", "szablon": "komentarze", "w_szukaj": True},
    # w_szukaj dla linii: od etapu 3 audytu bazy (05.09.2026) `/szukaj
    # zakres=linie` zwraca listę (FTS linii + warstwa znaczeniowa, RRF);
    # dotąd 400 z odesłaniem do /szukaj_pakiet (4.4) — U18 audytu.
)
TYPY_PAKIETU = tuple(z["typ"] for z in ZAKRESY)
TYPY_SZUKAJ = tuple(z["typ"] for z in ZAKRESY if z["w_szukaj"])
TYP_NA_SEKCJE = {z["typ"]: z["sekcja"] for z in ZAKRESY}
TYP_NA_ZAKRES = {z["typ"]: z["zakres"] for z in ZAKRESY}
SEKCJA_NA_TYP = {z["sekcja"]: z["typ"] for z in ZAKRESY}
SEKCJA_NA_LIMIT = {z["sekcja"]: z["limit"] for z in ZAKRESY}
SEKCJA_NA_SZABLON = {z["sekcja"]: z["szablon"] for z in ZAKRESY}
ZAKRES_NA_SEKCJE = {z["zakres"]: z["sekcja"] for z in ZAKRESY}
NAZWY_ZAKRESOW = "przepisy, orzecznictwo, komentarze, linie"

_NAZWA_NA_TYP: dict[str, str] = {}
for _z in ZAKRESY:
    for _n in (_z["typ"], _z["sekcja"], _z["zakres"]):
        _NAZWA_NA_TYP[_n] = _z["typ"]
_NAZWA_NA_TYP.update({"przepis": "artykul", "artykuł": "artykul",
                      "artykuły": "artykul", "orzeczenia": "orzeczenie"})


def typ_zakresu(nazwa) -> str | None:
    """Nazwa zakresu, sekcji albo typu (dowolna wielkość liter) → typ silnika:
    'orzeczenia' / 'orzecznictwo' / 'orzeczenie' → 'orzeczenie'. None dla
    nieznanej nazwy albo wartości nie będącej tekstem."""
    if not isinstance(nazwa, str):
        return None
    return _NAZWA_NA_TYP.get(nazwa.strip().lower())
