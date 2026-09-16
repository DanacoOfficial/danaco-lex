"""Reguła dat dla organów innych niż WSA/NSA: nagłówek dokumentu + reguła WSA/NSA + głosy sn.pl i Portalu (warstwy 3/6)."""
import re, sys, datetime
sys.path.insert(0, "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/daty-agent")
from regula_daty import glosy, dopuszczalna, rozstrzygnij, _d, _MIES, MIESIACE

RE_DATA = re.compile(r"(\d{1,2})\s*(" + _MIES + r")\s+((?:19|20)\d{2})|\b(\d{1,2})[.\-](\d{1,2})[.\-]((?:19|20)\d{2})\b", re.I)
RE_STOP = re.compile(r"rozpoznani|posiedzeni|w\s+składzie|Przewodnicz|Uzasadnienie", re.I)
RE_OBCA = re.compile(r"(\bod\b|ustaw|decyzj|pism|wniesion|Wyrokiem|Postanowieniem|zaskarż|rozporz|wnios|skarg|uchwał[ąy]|Dz\.\s*U)", re.I)
DZIS = datetime.date(2026, 9, 14)


def _data(m):
    try:
        if m.group(1):
            return datetime.date(int(m.group(3)), MIESIACE[m.group(2).lower()], int(m.group(1)))
        return datetime.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
    except (ValueError, KeyError):
        return None


def naglowek_dokumentu(tekst, zrodlo):
    """Data wydania z nagłówka dokumentu (przed składem i datą rozpoznania); None, gdy brak lub niejednoznaczna."""
    t = tekst or ""
    if zrodlo == "archiwum-danaco":
        i = t.find("Sentencja")
        if i < 0:
            return None
        t = t[i:i + 700]
    else:
        t = t[:900]
    ms = RE_STOP.search(t)
    reg = t[:ms.start()] if ms else t[:500]
    if re.search(r"(pozw|orzeczeni|Uzupełn|U\s?Z\s?A\s?S\s?A\s?D\s?N|ZAPISEK|Sporządzi|sprostow|Klauzul)", reg, re.I) and not re.search(r"(WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE)\b", reg[:300]):
        return None
    for m in RE_DATA.finditer(reg):
        przed = reg[max(0, m.start() - 70):m.start()]
        if RE_OBCA.search(przed) and not re.match(r"\s*(WYROK|POSTANOWIENIE|UCHWAŁA|ZARZĄDZENIE|Wyrok|Postanowienie|Uchwała|Zarządzenie)\w*\s+z\s+dnia\s*$", przed[-40:]):
            continue
        if re.search(r"(nadano|sprostow|w\s+dniu|dorę?cz|prawomoc)", przed, re.I) or re.search(r"^\W{0,5}r?\.?\s*(Kierownik|UZASADNIENIE|Za\s+zgodno)", reg[m.end():m.end() + 40], re.I):
            continue
        return _data(m)
    return None


def rozstrzygnij_inne(rekord, t, sn_daty, portal):
    tekst, zrodlo = t["tekst"], t["zrodlo"]
    g = glosy(rekord, tekst, t.get("sciezka"))
    kol, ty, rz = g["kolumna"], g["tytul"], g["rozpoznanie"]
    h = naglowek_dokumentu(tekst, zrodlo)
    sn = _d(sorted(sn_daty)[0]) if sn_daty and len(sn_daty) == 1 else None
    p = _d(portal.get("data_portal")) if portal and portal.get("warstwa_dopasowania") in ("3-sygnatura-sad-bez-daty", "6-rdzen-sygnatury-sad") else None
    gl = {k: (v.isoformat() if isinstance(v, datetime.date) else v) for k, v in g.items()}
    gl.update({"naglowek_dokumentu": h.isoformat() if h else None, "sn_pl": sn.isoformat() if sn else (sorted(sn_daty) if sn_daty else None),
               "portal_niezalezny": p.isoformat() if p else None, "portal_warstwa": portal.get("warstwa_dopasowania") if portal else None,
               "portal_data_okrezna": portal.get("data_portal") if portal and not p else None})
    W = lambda dec, d, powod: {"decyzja": dec, "data": d.isoformat() if d else None, "powod": powod, "glosy": gl}
    h_ok = h is not None and h <= DZIS and not (g["rok_syg"] and h.year < g["rok_syg"]) and not (rz and h < rz)
    if sn:
        if h_ok and h != sn:
            return W("nierozstrzygniete", None, "sn-pl-sprzeczne-z-naglowkiem")
        return W("zachowaj" if sn == kol else "popraw", sn, "metryka-sn-pl" + ("-zgodna-z-naglowkiem" if h_ok else ""))
    if h_ok:
        if ty and ty != h:
            return W("nierozstrzygniete", None, "tytul-zrzutu-sprzeczny-z-naglowkiem-sentencji")
        if kol == h:
            return W("zachowaj", h, "naglowek-zgodny-z-kolumna-rozbieznosc-pozorna-data-rozpoznania")
        return W("popraw", h, "naglowek-dokumentu" + ("-i-tytul-zrzutu" if ty == h else ""))
    if h is not None and not h_ok:
        gl["naglowek_niedopuszczalny"] = True
        if h == kol:
            return W("nierozstrzygniete", None, "naglowek-zgodny-z-kolumna-lecz-sprzeczny-z-rozpoznaniem-lub-sygnatura")
    r = rozstrzygnij(rekord, tekst, t.get("sciezka"))
    if r["decyzja"] == "popraw" and p and _d(r["data"]) != p:
        gl["portal_rozny"] = True
    return W(r["decyzja"], _d(r["data"]), "regula-WSA-NSA:" + r["powod"])
