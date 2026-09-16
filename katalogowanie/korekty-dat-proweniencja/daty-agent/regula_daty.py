"""Reguła wyboru daty i sygnatury orzeczenia z wadą `data-rozna-od-tresci`.

Głosy: kolumna bazy zastanej, wiersz tytułowy zrzutu (archiwum-danaco), data rozpoznania,
rocznik sygnatury (dolna granica), daty cytowane w sentencji (dolna granica: zaskarżone
orzeczenie, decyzja, wniosek poprzedzają orzeczenie). Nagłówek „Dnia X” jest tu celowo
pominięty — służy jako wzorzec do pomiaru trafności.
"""
import re, sys, datetime
sys.path.insert(0, "/danaco/projekty/danaco-lex/weryfikacja")
from wspolne import RE_WIERSZ_ZRZUTU, RE_DATA_ROZPOZNANIA, normalizuj_sygnature, MIESIACE

_MIES = "|".join(sorted(MIESIACE, key=len, reverse=True))
RE_SLOWNA = re.compile(r"\b(\d{1,2})\s+(" + _MIES + r")\s+((?:19|20)\d{2})", re.I)
RE_CYTAT = re.compile(r"(wyrok|postanowieni|decyzj|uchwa[łl]|zarz[ąa]dzeni|interpretacj|wnios|pism|skarg|orzeczeni|nakaz|protok|ustaw|rozporz)\w*[^;]{0,150}$", re.I)
RE_KONIEC_SENTENCJI = re.compile(r"\b(postanawia|orzeka|oddala|uchyla|odrzuca|umarza|stwierdza|zasądza|zawiesza|podejmuje)\b")
RE_NAGLOWEK_DNIA = re.compile(r"(?:WYROK|POSTANOWIENIE|UCHWA[ŁL]A|ZARZ[ĄA]DZENIE|Sentencja)\s*(?:\n\s*)*Dnia\s+(\d{1,2})\s+(" + _MIES + r")\s+((?:19|20)\d{2})")
RE_ROK_SYG = re.compile(r"/\s*(\d{2,4})\s*$")
RE_SCIEZKA = re.compile(r"-((?:19|20)\d{2})-(\d{2})-(\d{2})-")
MAKS_DNI_OGLOSZENIA = 60


def _d(s):
    try:
        return datetime.date.fromisoformat(s) if s else None
    except ValueError:
        return None


def _iso(m):
    d, mi, r = int(m.group(1)), MIESIACE[m.group(2).lower()], int(m.group(3))
    try:
        return datetime.date(r, mi, d)
    except ValueError:
        return None


def rok_sygnatury(syg):
    m = RE_ROK_SYG.search((syg or "").strip())
    if not m:
        return None
    y = int(m.group(1))
    return y + (2000 if y < 50 else 1900) if y < 100 else y


def naglowek_dnia(tekst):
    m = RE_NAGLOWEK_DNIA.search(tekst or "")
    return _iso(m) if m else None


def glosy(rekord, tekst, sciezka=None):
    tekst = tekst or ""
    fr = tekst[:6000]
    g = {"kolumna": _d(rekord.get("data_wyroku"))}
    m = RE_WIERSZ_ZRZUTU.search(fr.split("\n", 1)[0])
    g["tytul"] = _d(f"{m.group(1)}-{m.group(2)}-{m.group(3)}") if m else None
    g["tytul_syg"] = re.sub(r"\s+", " ", m.group(4)).strip() if m else None
    ms = RE_SCIEZKA.search(sciezka or "")
    g["sciezka"] = _d(f"{ms.group(1)}-{ms.group(2)}-{ms.group(3)}") if ms else None
    mr = RE_DATA_ROZPOZNANIA.search(fr)
    g["rozpoznanie"], g["tryb"] = None, None
    if mr:
        g["rozpoznanie"] = _iso(re.match(r"(\d{1,2})\s+(\S+)\s+(\d{4})", f"{mr.group('d')} {mr.group('m')} {mr.group('r')}"))
        po = fr[mr.end():mr.end() + 120]
        g["tryb"] = "niejawne" if re.search(r"niejawn", po) else ("rozprawa" if re.search(r"rozpraw", po) else None)
    # Sentencja: od „po rozpoznaniu” do czasownika rozstrzygnięcia; daty tam cytowane są wcześniejsze.
    pocz = mr.start() if mr else 0
    mk = RE_KONIEC_SENTENCJI.search(fr, mr.end() if mr else 0)
    sent = fr[pocz:mk.start() if mk else pocz + 2500]
    cyt = []
    for x in RE_SLOWNA.finditer(sent):
        if mr and x.start() < 200 and re.search(r"rozpoznaniu[^.]{0,120}$", sent[:x.start()]):
            continue
        if RE_CYTAT.search(sent[max(0, x.start() - 170):x.start()]):
            dd = _iso(x)
            if dd:
                cyt.append(dd)
    g["cytowane_max"] = max(cyt) if cyt else None
    kol = g["kolumna"]
    g["kolumna_cytowana"] = bool(kol) and any(
        _iso(x) == kol and RE_CYTAT.search(fr[max(0, x.start() - 170):x.start()])
        and not re.search(r"(rozpoznaniu[^.]{0,120}|Dnia\s*)$", fr[max(0, x.start() - 170):x.start()])
        for x in RE_SLOWNA.finditer(fr))
    g["rok_syg"] = rok_sygnatury(g["tytul_syg"] or rekord.get("sygnatura"))
    return g


def dopuszczalna(d, g, dolna_rozpoznanie=True):
    if d is None or d > datetime.date(2026, 9, 14):
        return False
    if g["rok_syg"] and d.year < g["rok_syg"]:
        return False
    if g["cytowane_max"] and d < g["cytowane_max"]:
        return False
    if dolna_rozpoznanie and g["rozpoznanie"] and d < g["rozpoznanie"]:
        return False
    return True


def jedna_skladowa(a, b):
    """Daty różne tylko rokiem albo tylko miesiącem — typowa literówka, nie wiadomo w którym zapisie."""
    if a is None or b is None or a == b:
        return False
    return (a.day == b.day) and ((a.month == b.month) != (a.year == b.year))


def rozstrzygnij(rekord, tekst, sciezka=None):
    """Zwraca dict: decyzja (popraw|zachowaj|nierozstrzygniete), data, sygnatura, powod, glosy."""
    g = glosy(rekord, tekst, sciezka)
    kol, ty, rz = g["kolumna"], g["tytul"], g["rozpoznanie"]
    syg = rekord.get("sygnatura")
    if g["tytul_syg"] and normalizuj_sygnature(g["tytul_syg"]) != rekord.get("sygnatura_norm"):
        syg = g["tytul_syg"]
    kol_ok = dopuszczalna(kol, g) and not g["kolumna_cytowana"]
    wynik = lambda dec, data, powod: {"decyzja": dec, "data": data.isoformat() if data else None,
                                      "sygnatura": syg, "powod": powod, "glosy": {k: (v.isoformat() if isinstance(v, datetime.date) else v) for k, v in g.items()}}
    if ty and rz and ty == rz and dopuszczalna(ty, g):
        return wynik("popraw" if ty != kol else "zachowaj", ty, "tytul-zrodla-i-rozpoznanie-zgodne")
    tylko_rozpoznanie = kol is not None and not g["kolumna_cytowana"] and dopuszczalna(kol, g, dolna_rozpoznanie=False)
    if ty and dopuszczalna(ty, g) and not kol_ok:
        if tylko_rozpoznanie and jedna_skladowa(kol, ty):
            return wynik("nierozstrzygniete", None, "roznica-jednej-skladowej-literowka-niepewna")
        return wynik("popraw", ty, "kolumna-niedopuszczalna-tytul-zrodla-dopuszczalny")
    if kol_ok and (rz is None or 0 <= (kol - rz).days <= MAKS_DNI_OGLOSZENIA):
        return wynik("zachowaj", kol, "sprzecznosc-pozorna-ogloszenie-po-rozpoznaniu" if rz else "kolumna-dopuszczalna")
    if kol and dopuszczalna(kol, g, dolna_rozpoznanie=False) and not g["kolumna_cytowana"] and rz and not dopuszczalna(rz, g):
        return wynik("zachowaj", kol, "literowka-w-dacie-rozpoznania")
    if not kol_ok and rz and g["tryb"] == "niejawne" and dopuszczalna(rz, g):
        if tylko_rozpoznanie and jedna_skladowa(kol, rz):
            return wynik("nierozstrzygniete", None, "roznica-jednej-skladowej-literowka-niepewna")
        if ty and ty == kol:
            return wynik("nierozstrzygniete", None, "tytul-zrodla-zgodny-z-kolumna-rozpoznanie-inne")
        return wynik("popraw", rz, "kolumna-niedopuszczalna-posiedzenie-niejawne")
    if not kol_ok:
        return wynik("nierozstrzygniete", None, "kolumna-bledna-brak-pewnej-daty-wydania")
    return wynik("nierozstrzygniete", None, "glosy-sprzeczne")
