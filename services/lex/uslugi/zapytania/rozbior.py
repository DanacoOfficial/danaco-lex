#!/usr/bin/env python3
"""Rozbiór zapytania bez modelu — rozdz. 13.1 planu, budżet poniżej 1 ms.

Rozbiór odpowiada na jedno pytanie: czy zapytanie jest **adresowane**, to znaczy
czy wskazuje konkretny byt (numer DanacoLex, przepis, sygnaturę, ELI). Gdy tak —
tor dosłowny zwiera obwód i wektor nie jest liczony. Gdy nie — zapytanie jest
opisowe i idzie równolegle torem pełnotekstowym i wektorowym.

Rozbiór nie pyta żadnego składu i nie ładuje modelu: same wyrażenia regularne
i wykaz repertoriów wygenerowany z góry (`repertoria.py`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

try:
    from uslugi.zapytania import repertoria as _repertoria
except ImportError:  # moduł wczytany wprost z pliku, bez pakietu na ścieżce
    import importlib.util
    from pathlib import Path

    _spec = importlib.util.spec_from_file_location(
        "repertoria", Path(__file__).resolve().with_name("repertoria.py"))
    _repertoria = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
    _spec.loader.exec_module(_repertoria)  # type: ignore[union-attr]

# Wyrażenia wprost z tabeli rozdz. 13.1.
# Numer z zerami wiodacymi albo bez — prawnik przepisujacy go do pisma
# procesowego zer nie pisze („DanacoLex 922791").
RX_DANACOLEX = re.compile(r"\[?DanacoLex(?:\s+nr)?\s*(\d{5,10})\]?", re.IGNORECASE)
RX_GOLY_NUMER = re.compile(r"^\s*(\d{5,10})\s*$")
RX_ELI = re.compile(r"\b(?:ELI\s+)?(DU|MP)/(\d{4})/(\d+)\b", re.IGNORECASE)
RX_PRZEPIS = re.compile(
    r"(?:^|\b)(?P<rodzaj>art\.?|§|ust\.?)\s*(?P<numer>\d+[a-z]*(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+|\^\d+|\[\d+\]|_\d+)?)"
    r"(?:\s*§\s*(?P<paragraf>\d+[a-z]*))?"
    r"(?:\s*ust\.?\s*(?P<ustep>\d+[a-z]*))?"
    r"(?:\s*pkt\s*(?P<punkt>\d+[a-z]*))?"
    r"(?:\s+(?P<akt>[^,;]+?))?\s*$",
    re.IGNORECASE,
)

# ───────────────────────────── sygnatura orzeczenia ─────────────────────────────
#
# Formaty zmierzone na `orzecznictwo.orzeczenie` (2 871 304 wiersze, 15.09.2026;
# udział według `sygnatura_norm`):
#
#   wydział + repertorium + miejsce  „II SA/Kr 291/10", „II SAB/Sz 103/13"     51,0 %
#   wydział + repertorium            „III CZP 34/20", „I ACa 249/09",
#                                    „VIII Kop 254/09", „IV P-Pm 100/12"      45,6 %
#   samo repertorium                 „K 43/05", „FSK 1952/04", „KIO 12/20"     2,3 %
#   TSUE                             „C-123/20", „C-16/06 P", „T-12/19"        0,6 %
#   ETPCz — numer skargi             „4420/08"                                 0,3 %
#
# Dopasowanie idzie po zapytaniu sprowadzonym do postaci `sygnatura_norm` —
# wersaliki bez polskich znaków, łączniki i cudzysłowy ujednolicone — więc
# „iii czp 34/20", „II SA/Łd 12/10" i „C‑311/18" (łącznik niełamliwy z EUR-Lex)
# rozbierają się jak postać kanoniczna. O tym, że człon przed numerem jest
# repertorium, a nie skrótem urzędu czy zbioru („WE 44/2001", „OSNC 2004/12/196",
# „ZUS 12/2020", „i ustawa 12/20"), rozstrzyga wykaz repertoriów z bazy
# (`repertoria.py`): zapytania o repertorium, którego baza nie zna, tor dosłowny
# i tak nie mógłby rozwiązać. Człon bez wydziału musi być w osobnym wykazie
# „bez wydziału" — „CSK 12/20" bez wydziału w bazie nie występuje.
#
# Rok dwucyfrowy; czterocyfrowy tylko 19xx/20xx („C-311/2018", „KIO 70/2011"),
# a klucz dostaje wtedy także postać dwucyfrową. Goły numer skargi ETPCz ma co
# najmniej trzy cyfry i rok dwucyfrowy — „93/13" (dyrektywa), „12/2019" (data)
# i „20/30" nie są sygnaturą; z ramą cytatu przed numerem tylko po „sygn.",
# „skarga" albo nazwie ETPC/KIO, bo „Uchwała nr 123/20" to akt rady gminy.
#
# Wokół sygnatury zapytanie może mieć ramę cytatu: „sygn. akt", rodzaj
# orzeczenia, nazwę albo skrót organu, miejscowość, datę, a po sygnaturze
# datę, zbiór urzędowy, dopisek w nawiasie („wyrok SN z dnia 6 lipca 2021 r.,
# III CZP 34/20, OSNC 2022, nr 1, poz. 2"). Rama nie wchodzi do klucza; data,
# organ i miejscowość idą jako wskazówki do porządku wyników, bo tę samą
# sygnaturę nosi czasem kilkadziesiąt spraw różnych sądów.

_ZNAKI_Z = "abcdefghijklmnopqrstuvwxyząćęłńóśźżĄĆĘŁŃÓŚŹŻ‐‑‒–—―−﹣－„”“«»‘’‚"
_ZNAKI_NA = "ABCDEFGHIJKLMNOPQRSTUVWXYZACELNOSZZACELNOSZZ---------\"\"\"\"\"\"\"\""
# Odwzorowanie znak na znak — pozycje w postaci dopasowania są pozycjami w zapytaniu.
_DO_DOPASOWANIA = str.maketrans(_ZNAKI_Z, _ZNAKI_NA)


def _wzor_wykazu(czlony) -> str:
    """Wykaz członów jako drzewo przedrostków — alternatywa 300 literałów byłaby wolna."""
    drzewo: dict = {}
    for czlon in czlony:
        wezel = drzewo
        for znak in czlon:
            wezel = wezel.setdefault(znak, {})
        wezel[""] = {}
    separator = {"/": r"\s*/\s*", " ": r"(?:\.\s*|\s+)", "-": r"\s*-\s*"}

    def wzor(wezel: dict) -> str:
        galezie = [separator.get(z, re.escape(z)) + wzor(dalej)
                   for z, dalej in sorted(wezel.items()) if z]
        if not galezie:
            return ""
        grupa = galezie[0] if len(galezie) == 1 else "(?:" + "|".join(galezie) + ")"
        if "" in wezel:
            return f"(?:{grupa})?"
        return grupa if len(galezie) == 1 and not grupa.startswith("(") else f"(?:{grupa})"

    return wzor(drzewo)


# Wydział rzymski, czasem z numerem sekcji („XI 1Ca 527/13", „I 1 C 1547/15")
# albo z kropką („I.Co 78/13").
_WYDZIAL = r"[IVXL]{1,6}(?:\s*\d{1,2}\s*|[\s.]\s*)"
_REP_Z_WYDZIALEM = _wzor_wykazu(_repertoria.Z_WYDZIALEM)
_REP_BEZ_WYDZIALU = _wzor_wykazu(_repertoria.BEZ_WYDZIALU)
# Postępowanie uproszczone albo elektroniczne w repertorium: „I C upr 11/13",
# „V GCupr 17/13", „II Ka-e 12/13".
_UPR = r"(?:[\s-]*UPR\b\.?|\s*-\s*E\b)?"
_ROK = r"(?:(?:19|20)\d{2}|0\d{2}|\d{2})(?!\d)"
_NUMER_ROK = rf"\d{{1,6}}(?:\s*-\s*\d{{1,6}})?\s*/\s*{_ROK}(?:\s*/\s*[A-Z0-9]{{1,3}}(?![A-Z0-9]))?"
_KRAJOWA = (rf"(?:{_WYDZIAL}{_REP_Z_WYDZIALEM}|{_REP_BEZ_WYDZIALU})\.?{_UPR}\s*{_NUMER_ROK}")
_PRZYROSTKI_TSUE = r"PPU|DEP|REC|INT|AJ|OP|SA|TO|RX|P|R"
_TSUE = rf"[CTF]\s*-\s*\d{{1,4}}\s*/\s*(?:(?:19|20)\d{{2}}|\d{{2}})(?!\d)(?:\s+(?:{_PRZYROSTKI_TSUE})\b)?"
_ETPCZ = r"\d{3,6}\s*/\s*\d{2}(?!\d)"
_CZLON = rf"(?:{_KRAJOWA}|{_TSUE}|{_ETPCZ})"
_LACZNIK = r"(?:\s*[|,;]\s*|\s+(?:I|ORAZ)\s+)"

RX_SYGNATURA = re.compile(
    # Sygnatura przeklejona ze zdania bywa w nawiasie, w cudzysłowie, z kropką
    # albo myślnikiem na końcu i z dopiskiem w nawiasie („(OSNC (2021) 3)").
    rf'^[\s(":]*(?P<rdzen>{_CZLON}(?:{_LACZNIK}{_CZLON})*)'
    rf'\s*(?:\((?:[^()]|\([^()]*\))*\))?[\s.,:;)"\-]*$'
)
RX_CZLON = re.compile(_CZLON)
RX_LACZNIK = re.compile(_LACZNIK)
RX_GOLY_NUMER_SKARGI = re.compile(r"^\d")
# Goły numer, który wygląda jak numer aktu unijnego „rok/numer" („2008/48",
# „2019/20") — w bazie 33 orzeczenia (ETPCz, KIO), a jako zapytanie to prawie
# zawsze dyrektywa albo rok szkolny. Sygnaturą jest dopiero po ramie cytatu.
RX_NUMER_JAK_ROK = re.compile(r"^(?:19|20)\d{2}\s*/\s*\d{2}$")
# Każda sygnatura ma „numer/rok" — bez tego nie ma czego rozbierać.
RX_NUMER_Z_ROKIEM = re.compile(r"\d\s*/\s*\d")

# — rama cytatu (na postaci dopasowania) —

_MIESIACE = {"STYCZNIA": 1, "LUTEGO": 2, "MARCA": 3, "KWIETNIA": 4, "MAJA": 5, "CZERWCA": 6,
             "LIPCA": 7, "SIERPNIA": 8, "WRZESNIA": 9, "PAZDZIERNIKA": 10, "LISTOPADA": 11,
             "GRUDNIA": 12}
_WSTEP_DATY = r"(?:Z\s+(?:DNIA|DN\.?)\s*|Z\s+|DNIA\s+|Z\s+D\.\s*)"
RX_DATA = re.compile(
    rf"(?:{_WSTEP_DATY}?(?P<d1>\d{{1,2}})\s*\.\s*(?P<m1>\d{{1,2}})\s*\.\s*(?P<r1>\d{{4}}|\d{{2}})"
    rf"|{_WSTEP_DATY}(?P<d2>\d{{1,2}})\s*[/-]\s*(?P<m2>\d{{1,2}})\s*[/-]\s*(?P<r2>\d{{4}})"
    rf"|{_WSTEP_DATY}?(?P<d3>\d{{1,2}})\s+(?P<m3>{'|'.join(_MIESIACE)})\s+(?P<r3>\d{{4}})"
    rf"|{_WSTEP_DATY}?(?P<r4>(?:19|20)\d{{2}})-(?P<m4>\d{{2}})-(?P<d4>\d{{2}})"
    rf"|{_WSTEP_DATY}(?P<r5>(?:19|20)\d{{2}})(?=\s*R\b|\s+ROKU\b))"
    rf"(?:\s*R\b\.?|\s+ROKU\b)?(?![\d/])"
)
_INFL = r"[A-Z]{0,4}\b"
# (wzór, organ) — organ jako w `orzecznictwo.orzeczenie.organ`.
_ORGANY = [
    (rf"SAD{_INFL}\s+NAJWYZSZ{_INFL}", "SN"),
    (rf"TRYBUNAL{_INFL}\s+KONSTYTUCYJN{_INFL}", "TK"),
    (rf"(?:EUROPEJSK{_INFL}\s+)?TRYBUNAL{_INFL}\s+PRAW\s+CZLOWIEKA", "ETPCz"),
    ((rf"TRYBUNAL{_INFL}\s+SPRAWIEDLIWOSCI(?:\s+UNII\s+EUROPEJSKIEJ|\s+WSPOLNOT\s+EUROPEJSKICH"
     rf"|\s+UE\b|\s+WE\b)?"), "TSUE"),
    (rf"SAD{_INFL}\s+(?:PIERWSZEJ\s+INSTANCJI|UNII\s+EUROPEJSKIEJ)", "TSUE"),
    (rf"KRAJOW{_INFL}\s+IZB{_INFL}\s+ODWOLAWCZ{_INFL}", "KIO"),
    (rf"NACZELN{_INFL}\s+SAD{_INFL}\s+ADMINISTRACYJN{_INFL}", "NSA"),
    (rf"WOJEWODZK{_INFL}\s+SAD{_INFL}\s+ADMINISTRACYJN{_INFL}", "WSA"),
    (rf"SAD{_INFL}\s+APELACYJN{_INFL}", "SA"),
    (rf"SAD{_INFL}\s+OKREGOW{_INFL}", "SO"),
    (rf"SAD{_INFL}\s+REJONOW{_INFL}", "SR"),
    ((rf"SAD{_INFL}(?:\s+(?:OCHRONY\s+)?KONKURENCJI\s+I\s+KONSUMENTOW|\s+GOSPODARCZ{_INFL}"
     rf"|\s+WOJSKOW{_INFL}|\s+DYSCYPLINARN{_INFL}|\s+PRACY\b)?"), None),
    (rf"TRYBUNAL{_INFL}", None),
    (r"SOKIK\b", None),
    (r"TSUE\b|TSWE\b|ETS\b|TS\b", "TSUE"),
    (r"ETPCZ\b|ETPC\b", "ETPCz"),
    (r"SN\b", "SN"), (r"TK\b", "TK"), (r"KIO\b", "KIO"), (r"NSA\b", "NSA"), (r"WSA\b", "WSA"),
    (r"SA\b", "SA"), (r"SO\b", "SO"), (r"SR\b", "SR"),
]
RX_ORGANY = [(re.compile(w), organ) for w, organ in _ORGANY]
_RODZAJE_ORZECZEN = (
    rf"(?:WYROK{_INFL}|UCHWAL{_INFL}|POSTANOWIENI{_INFL}|ZARZADZENI{_INFL}|DECYZJ{_INFL}"
    rf"|NAKAZ{_INFL}(?:\s+ZAPLAT{_INFL})?|ORZECZENI{_INFL}|OPINI{_INFL}|ROZSTRZYGNIECI{_INFL}"
    rf"|(?:PYTANI|ZASAD){_INFL}\s+PRAWN{_INFL}|W\s+SPRAWIE\b|SPRAW(?:A|Y|IE|ACH)?\b"
    rf"|POSTAN\.|POST\.|UCHW\.|WYR\.|ZARZ\.)"
)
_SKLAD = (rf"(?:W\s+)?(?:(?:SKLAD{_INFL}\s+)?(?:SIEDMIU|SIEDMIORGA|PIECIU|TRZECH|7|5|3)\s+SEDZI{_INFL}"
          rf"|PELN{_INFL}\s+SKLAD{_INFL}|SKLAD{_INFL})")
_IZBA = (rf"IZB{_INFL}\s+(?:CYWILN{_INFL}|KARN{_INFL}|WOJSKOW{_INFL}|DYSCYPLINARN{_INFL}"
         rf"|PRACY(?:,?\s+(?:I\s+)?UBEZPIECZEN\s+SPOLECZNYCH(?:\s+I\s+SPRAW\s+PUBLICZNYCH)?)?"
         rf"|KONTROLI\s+NADZWYCZAJNEJ(?:\s+I\s+SPRAW\s+PUBLICZNYCH)?"
         rf"|ODPOWIEDZIALNOSCI\s+ZAWODOWEJ|ADMINISTRACYJN{_INFL})")
# „sygn. akt", „o sygnaturze", „skarga nr" — po nich goły numer skargi jest sygnaturą.
_ZNACZNIK = (rf"(?:(?:O|POD)\s+)?SYGN(?:ATUR{_INFL})?(?![A-Z])\.?(?:\s*AKT\b\.?)?"
             rf"|SKARG{_INFL}(?:\s+NR\b\.?)?|APPLICATION\s+NO\b\.?")
RX_RAMA_Z_LEWA = [
    (re.compile(r'[("\[]+'), "znak"),
    (re.compile(_ZNACZNIK), "znacznik"),
    # Samo „nr" goły numer zostawia bez zmian — „Uchwała nr 123/20" to akt.
    (re.compile(rf"NR\b\.?|NUMER{_INFL}"), "nr"),
    (re.compile(_RODZAJE_ORZECZEN), "rodzaj"),
    (re.compile(_SKLAD), "sklad"),
    (re.compile(_IZBA), "izba"),
    (RX_DATA, "data"),
    (re.compile(r"(?:W|WE|DLA)\s+(?P<miejsce>[A-Z]{3,}(?:-[A-Z]+)*)(?![A-Z0-9/])"), "miejsce"),
    *[(rx, "organ") for rx, _ in RX_ORGANY],
]
RX_SEPARATOR = re.compile(r"[\s,.:;\-]*")
_KONIEC = r'[\s.,:;)"\-]*$'
RX_RAMA_Z_PRAWA = [
    (re.compile(r"\((?:[^()]|\([^()]*\))*\)" + _KONIEC), "nawias"),
    (re.compile(r"(?<![A-Z0-9])(?:OSN[A-Z]*|OTK[A-Z]*|OSP[A-Z]*|OSA[A-Z]*|OSG[A-Z]*|PIP|MOP|M\.\s*PR\.?"
                r"|LEX|LEGALIS|BIUL[A-Z]*|ZOTSIS|ZB\.?\s*ORZ\.?|PROK\.?\s*I\s*PR\.?|PR\.?\s*PRACY"
                r"|WOKANDA|ECLI|OPUBL[A-Z]*|PUBL\.|NIEPUBL[A-Z]*|DOSTEPN[A-Z]*|SIP)\b.*$"), "zbior"),
    (re.compile(RX_DATA.pattern + _KONIEC), "data"),
    (re.compile(rf"(?<![A-Z0-9])(?:{_RODZAJE_ORZECZEN}|{_SKLAD}){_KONIEC}"), "rodzaj"),
    (re.compile(r"(?<![A-Z0-9])UPR\.?" + _KONIEC), "upr"),
    # Dopisek po przecinku: jedno albo dwa słowa bez cyfr („II FZ 282/10,
    # oddalił"). Lista sygnatur ma cyfry w każdym członie, więc jej nie tnie;
    # dłuższy ciąg to już zdanie („…, sygn. akt I ACa 470/17, ustala, że…").
    (re.compile(r",\s*[^\d\s,;()]{1,20}(?:\s+[^\d\s,;()]{1,20})?\s*$"), "dopisek"),
    # Cyfra doklejona po roczniku przez ekstrakcję („IV SA/Wr 17/04 2").
    (re.compile(r"(?<=/\d\d)\s+\d{1,2}" + _KONIEC), "smiec"),
    *[(re.compile(rf"(?<![A-Z0-9])(?:{rx.pattern}){_KONIEC}"), "organ") for rx, _ in RX_ORGANY],
]
# Słowo doklejone przez ekstrakcję po roczniku („I C 206/12apelację") — tylko
# małymi literami w zapytaniu, bo wersaliki po roczniku to przyrostek sprawy.
RX_DOKLEJONE_SLOWO = re.compile(r"(?<=\d)[a-ząćęłńóśźż]{3,}[\s.,:;)\"”“»\-]*$")
_DLUGOSC_RAMY = 240  # dłuższe zapytanie z ramą to już opis sprawy, nie cytat


# Zapytanie o akt jako całość — idzie do kolekcji `lex_akty`.
RX_AKT = re.compile(
    r"^\s*(ustaw[ay]|rozporz[ąa]dzeni[ae]|dekret|obwieszczeni[ae]|uchwa[łl][ay]|"
    r"zarz[ąa]dzeni[ae]|kodeks|konstytucj[ai]|umow[ay]\s+mi[ęe]dzynarodow)",
    re.IGNORECASE,
)

# Potoczne skróty kodeksów — wspólne z torem dosłownym z `baza/segmentacja/`.
SKROTY = {
    "kc": "KC", "k.c.": "KC", "kpc": "KPC", "k.p.c.": "KPC", "kk": "KK", "k.k.": "KK",
    "kpk": "KPK", "k.p.k.": "KPK", "kp": "KP", "k.p.": "KP", "kro": "KRO",
    "k.r.o.": "KRO", "ksh": "KSH", "k.s.h.": "KSH", "kw": "KW", "k.w.": "KW",
    "kpa": "KPA", "k.p.a.": "KPA", "kkw": "KKW", "kks": "KKS", "kpw": "KPW",
    "kpsw": "KPSW", "op": "OP", "o.p.": "OP", "usp": "USP", "prbank": "PrBank",
    "prbud": "PrBud", "kodeksu cywilnego": "KC", "kodeks cywilny": "KC",
    "kodeksu karnego": "KK", "kodeks karny": "KK",
    "kodeksu pracy": "KP", "kodeks pracy": "KP",
    "kodeksu postępowania cywilnego": "KPC", "kodeks postępowania cywilnego": "KPC",
    "kodeksu postępowania karnego": "KPK", "kodeks postępowania karnego": "KPK",
    "kodeksu postępowania administracyjnego": "KPA",
    "kodeks postępowania administracyjnego": "KPA",
}


@dataclass
class Rozbior:
    """Wynik rozbioru. `adresowane` rozstrzyga, czy wektor w ogóle się liczy."""

    tekst: str
    rodzaj: str  # numer · przepis · sygnatura · eli · akt · opisowe
    adresowane: bool
    numer: int | None = None
    akt_skrot: str | None = None
    eli: str | None = None
    jednostka: str | None = None  # numer jednostki po normalizacji, np. „415", „178a"
    paragraf: str | None = None
    ustep: str | None = None
    punkt: str | None = None
    sygnatura: str | None = None
    # Wskazówki z ramy cytatu sygnatury: data, organ, miejscowość.
    wskazowki: dict = field(default_factory=dict)
    uwagi: list[str] = field(default_factory=list)

    def jako_json(self) -> dict:
        wynik = {
            "rodzaj": self.rodzaj,
            "adresowane": self.adresowane,
            "numer": self.numer,
            "akt_skrot": self.akt_skrot,
            "eli": self.eli,
            "jednostka": self.jednostka,
            "paragraf": self.paragraf,
            "ustep": self.ustep,
            "punkt": self.punkt,
            "sygnatura": self.sygnatura,
            "uwagi": self.uwagi,
        }
        if self.wskazowki:
            wynik["wskazowki"] = self.wskazowki
        return wynik


def norm_jednostka(surowy: str) -> str:
    """Numer jednostki do postaci `akty.jednostka.numer_kanon`: bez spacji, indeks górny na `^n`.

    Baza trzyma indeks górny jako `385^1` (a podział jako `385^3_pkt1`). Rozbiór
    zamieniał go na `385_1`, więc każde zapytanie adresowane z indeksem górnym
    („art. 385¹ kc”, „art. 22¹ kp”) mijało tor dosłowny i spadało na wektor,
    który oddawał cudzy przepis (art. 221 Prawa lotniczego) — 07.10.2026.
    Zapis `385_1` (dawny klucz) i `385[1]` są nadal przyjmowane.
    """
    s = (surowy or "").strip().lower().replace(" ", "")
    s = re.sub(r"\[(\d+)\]", r"^\1", s)
    s = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group(0).translate(_INDEKS_GORNY), s)
    s = re.sub(r"^(\d+[a-z]*)_(\d+)(?=$|_[a-z])", r"\1^\2", s)
    return re.sub(r"[.\s]+$", "", s)


_INDEKS_GORNY = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def norm_akt(surowy: str | None) -> str | None:
    """Skrót aktu z tego, czym prawnik kończy zapytanie („kc", „k.p.c.", „Kodeksu pracy")."""
    if not surowy:
        return None
    goly = " ".join(surowy.split()).strip(" .,;")
    klucz = goly.lower()
    if klucz in SKROTY:
        return SKROTY[klucz]
    bez_kropek = klucz.replace(".", "")
    if bez_kropek in SKROTY:
        return SKROTY[bez_kropek]
    # Nierozpoznany skrót zostaje, jaki jest — indeks dosłowny trzyma klucze
    # po skrócie aktu z bazy, więc „UDIP" albo „PrBud" trafi wprost.
    return goly


def norm_sygnatura(surowy: str) -> str:
    """Postać wyświetlana: pojedyncze spacje, ukośnik bez otoczenia spacjami."""
    s = " ".join((surowy or "").split())
    s = re.sub(r"\s*/\s*", "/", s)
    return s.strip()


_BEZ_OGONKOW = str.maketrans("ĄĆĘŁŃÓŚŹŻąćęłńóśźż", "ACELNOSZZacelnoszz")
_LACZNIKI = str.maketrans("‐‑‒–—―−﹣－", "---------")


def klucz_sygnatury(surowy: str) -> str:
    """Postać kolumny `orzecznictwo.orzeczenie.sygnatura_norm`.

    Baza trzyma sygnaturę wersalikami, bez polskich znaków („II SA/Łd" →
    „II SA/LD"), z kropkami i przecinkami zamienionymi na spację, pojedynczymi
    spacjami i ukośnikiem bez spacji. Porównanie idzie równością, żeby planista
    wziął indeks `orzeczenie_sygnatura_norm_idx`.
    """
    s = (surowy or "").translate(_BEZ_OGONKOW).translate(_LACZNIKI).upper()
    s = re.sub(r"[.,;:\"„”“]", " ", s)
    s = " ".join(s.split())
    # Łącznik bez spacji: zakres „491 - 502/04", TSUE „C - 311/18", „GC – upr".
    # W `sygnatura_norm` nie ma ani jednego łącznika otoczonego spacją.
    s = re.sub(r"\s*-\s*", "-", s)
    return re.sub(r"\s*/\s*", "/", s).strip()


@dataclass
class DopasowanieSygnatury:
    """Sygnatura znaleziona w zapytaniu: rdzeń (bez ramy cytatu) i wskazówki z ramy."""

    rdzen: str  # w pisowni zapytania
    czlony: list[str]  # pojedyncze sprawy rdzenia, w pisowni zapytania
    wskazowki: dict


def _data_z(m: re.Match) -> dict:
    g = m.groupdict()
    for i in "1234":
        if g.get(f"r{i}"):
            rok = int(g[f"r{i}"])
            rok += 2000 if rok < 50 else (1900 if rok < 100 else 0)
            miesiac = g[f"m{i}"]
            miesiac = _MIESIACE[miesiac] if miesiac in _MIESIACE else int(miesiac)
            dzien = int(g[f"d{i}"])
            if 1 <= miesiac <= 12 and 1 <= dzien <= 31:
                return {"data": f"{rok:04d}-{miesiac:02d}-{dzien:02d}"}
            return {"rok": rok}
    if g.get("r5"):
        return {"rok": int(g["r5"])}
    return {}


def _wskazowki_z(rodzaj: str, m: re.Match, tekst: str) -> dict:
    if rodzaj == "data":
        return _data_z(m)
    if rodzaj == "miejsce":
        return {"miejsce": m.group("miejsce")[:4]}
    if rodzaj == "organ":
        for rx, organ in RX_ORGANY:
            if organ and rx.fullmatch(tekst.strip(' \t.,:;)"-')):
                return {"organ": organ}
    if rodzaj == "znacznik":
        return {"znacznik": True}
    return {}


# Drugi człon nazwy miejscowości („w Zielonej Górze", „w Nowym Sączu") — tylko
# pisany jak nazwa własna; „ACa", „Ca", „Kop" po miejscowości to już repertorium.
RX_DRUGI_CZLON_MIEJSCA = re.compile(r"\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]{2,}(?:-[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?\b")


def _ramy_z_lewa(u: str, oryginal: str) -> list[tuple[int, dict]]:
    """Kolejne punkty cięcia ramy od lewej: (pozycja, wskazówki zebrane do niej)."""
    wynik = [(0, {})]
    pozycja, wskazowki = 0, {}
    for _ in range(12):
        for rx, rodzaj in RX_RAMA_Z_LEWA:
            m = rx.match(u, pozycja)
            if m and m.end() > pozycja:
                break
        else:
            break
        wskazowki = {**wskazowki, **_wskazowki_z(rodzaj, m, m.group(0))}
        koniec = m.end()
        if rodzaj == "miejsce":
            # Nazwa miejscowości pisana wielką literą — „w niniejszej sprawie",
            # „w wyroku" to zdanie, nie cytat. Zapytanie w całości małymi
            # literami tej wskazówki nie ma, więc je przepuszczamy.
            if not (oryginal[m.start("miejsce")].isupper() or oryginal == oryginal.lower()):
                break
            drugi = RX_DRUGI_CZLON_MIEJSCA.match(oryginal, koniec)
            if drugi:
                koniec = drugi.end()
        pozycja = RX_SEPARATOR.match(u, koniec).end()
        wynik.append((pozycja, wskazowki))
    return wynik


def _ramy_z_prawa(u: str, oryginal: str) -> list[tuple[int, dict]]:
    """Kolejne punkty cięcia ramy od prawej: (koniec, wskazówki zebrane za nim)."""
    wynik = [(len(u), {})]
    koniec, wskazowki = len(u), {}
    for _ in range(8):
        m = RX_DOKLEJONE_SLOWO.search(oryginal, 0, koniec)
        rodzaj = "smiec"
        if m is None:
            for rx, rodzaj in RX_RAMA_Z_PRAWA:
                if rodzaj == "dopisek" and koniec < len(u):
                    continue  # dopisek tylko na samym końcu — łańcuch dopisków to zdanie
                m = rx.search(u, 0, koniec)
                if m and m.start() > 0:
                    break
            else:
                break
        if m.start() == 0:
            break
        wskazowki = {**_wskazowki_z(rodzaj, m, m.group(0)), **wskazowki}
        koniec = m.start()
        wynik.append((koniec, wskazowki))
    return wynik


def _czlony_rdzenia(rdzen_u: str) -> list[tuple[int, int]]:
    """Granice pojedynczych spraw w rdzeniu (postać dopasowania)."""
    granice, pozycja = [], 0
    while pozycja < len(rdzen_u):
        m = RX_CZLON.match(rdzen_u, pozycja)
        if m is None:
            return [(0, len(rdzen_u))]
        granice.append((m.start(), m.end()))
        lacznik = RX_LACZNIK.match(rdzen_u, m.end())
        if lacznik is None:
            break
        pozycja = lacznik.end()
    return granice or [(0, len(rdzen_u))]


def dopasuj_sygnature(tekst: str) -> DopasowanieSygnatury | None:
    """Sygnatura w zapytaniu — sama albo w ramie cytatu; None, gdy jej nie ma."""
    oryginal = " ".join((tekst or "").split())
    if not oryginal or len(oryginal) > 2000 or not RX_NUMER_Z_ROKIEM.search(oryginal):
        return None
    u = oryginal.translate(_DO_DOPASOWANIA)
    z_lewa = [(0, {})]
    z_prawa = [(len(u), {})]
    if len(u) <= _DLUGOSC_RAMY:
        z_lewa = _ramy_z_lewa(u, oryginal)
        z_prawa = _ramy_z_prawa(u, oryginal)
    for poczatek, wsk_lewe in z_lewa:
        for koniec, wsk_prawe in z_prawa:
            if koniec - poczatek < 3:
                continue
            m = RX_SYGNATURA.match(u[poczatek:koniec])
            if m is None:
                continue
            rama = poczatek > 0 or koniec < len(u)
            wskazowki = {**wsk_prawe, **wsk_lewe}
            s, e = m.span("rdzen")
            rdzen_u = u[poczatek + s:poczatek + e]
            czlony = _czlony_rdzenia(rdzen_u)
            potwierdzone = bool(wskazowki.get("znacznik")
                                or wskazowki.get("organ") in ("ETPCz", "KIO"))
            gole = [rdzen_u[a:b] for a, b in czlony if RX_GOLY_NUMER_SKARGI.match(rdzen_u[a:b])]
            # Po samej sygnaturze może stać data albo zbiór („8923/12 z dnia …");
            # przed nią tylko „sygn.", „skarga" albo ETPC/KIO.
            if gole and not potwierdzone and (poczatek > 0
                                              or any(RX_NUMER_JAK_ROK.match(g) for g in gole)):
                continue
            wskazowki.pop("znacznik", None)
            rdzen = oryginal[poczatek + s:poczatek + e]
            return DopasowanieSygnatury(
                rdzen=rdzen, czlony=[rdzen[a:b] for a, b in czlony], wskazowki=wskazowki)
    return None


def _warianty_klucza(klucz: str) -> list[str]:
    """Postaci, pod którymi baza mogła zapisać tę samą sprawę."""
    warianty = [klucz]
    # „C-16/06 P" baza pisze jako „C-16/06", ale „C-204/21 R" z przyrostkiem.
    warianty.append(re.sub(rf"\s+(?:{_PRZYROSTKI_TSUE})$", "", klucz))
    # Rok czterocyfrowy („C-311/2018", „III CZP 34/2020") albo z zerem („74/013").
    warianty.append(re.sub(r"(?<=/)(?:19|20|0)(\d{2})(?=$|[\s|/])", r"\1", warianty[-1]))
    # Numer doklejony do repertorium („III CZP34/20").
    warianty.append(re.sub(r"(?<=[A-Z])(?=\d)", " ", warianty[-1]))
    return list(dict.fromkeys(w for w in warianty if w))


def klucze_sygnatury(tekst: str) -> list[str]:
    """Klucze do porównania z `sygnatura_norm`, najpewniejszy pierwszy.

    Pierwszy klucz to rdzeń sygnatury bez ramy cytatu i dopisku w nawiasie,
    dalej jego warianty: bez przyrostka TSUE, z rokiem dwucyfrowym, ze spacją
    przed numerem.
    """
    d = dopasuj_sygnature(tekst)
    if d is None:
        klucz = klucz_sygnatury(tekst)
        return [klucz] if klucz else []
    return _warianty_klucza(klucz_sygnatury(d.rdzen))


_PODZIAL_LISTY = re.compile(r"\s*[|,;]\s*|\s+i\s+|\s+I\s+(?=[CTF]-\d)")


def czlony_sygnatury(tekst: str, najwiecej: int = 20) -> list[str]:
    """Klucze pojedynczych spraw z listy sygnatur („II FSK 828/07, II FSK 916/07").

    Pusta lista, gdy zapytanie nie jest listą. Baza zapisuje sprawy łączone
    raz całą listą („KIO 1/19|KIO 2/19"), raz tylko pierwszą sygnaturą
    („SK 19/10") — tor dosłowny pyta o człony, gdy cała lista nie trafiła.
    """
    d = dopasuj_sygnature(tekst)
    if d is None or len(d.czlony) < 2:
        return []
    czlony = []
    for czlon in d.czlony:
        czlony.extend(_warianty_klucza(klucz_sygnatury(czlon))[:1])
    czlony = list(dict.fromkeys(c for c in czlony if c))
    return czlony[:najwiecej] if len(czlony) > 1 else []


def sygnatura_do_etykiety(sygnatura: str | None, sygnatura_norm: str | None) -> str:
    """Sygnatura do etykiety wyniku — bez śmieci ekstrakcji doklejonych po roczniku.

    Surowa kolumna `sygnatura` bywa zapisana z dopiskiem („I C 474/14apelację",
    „III Ca 948/15:", „I C 294/12 upr"), a `sygnatura_norm` jest wtedy jej
    początkiem. Etykieta pokazuje ten początek w pisowni surowej. Przyrostek
    sprawy TSUE („C-16/06 P") zostaje — to nie śmieć.
    """
    surowa = norm_sygnatura(sygnatura or "")
    if not surowa or not sygnatura_norm or klucz_sygnatury(surowa) == sygnatura_norm:
        return surowa or (sygnatura_norm or "")
    for koniec in range(len(surowa) - 1, 0, -1):
        poczatek = surowa[:koniec].rstrip(" .,:;)-")
        if klucz_sygnatury(poczatek) == sygnatura_norm:
            reszta = surowa[len(poczatek):].strip(" .,:;")
            if re.fullmatch(rf"(?:{_PRZYROSTKI_TSUE})", reszta.upper()):
                return surowa
            return poczatek
        if len(klucz_sygnatury(poczatek)) < len(sygnatura_norm):
            break
    return surowa


def rozbierz(tekst: str) -> Rozbior:
    """Jedno wejście rozbioru. Kolejność prób jest kolejnością pewności trafienia."""
    goly = " ".join((tekst or "").split())

    # 1. Numer DanacoLex — tożsamość bytu, rozstrzyga bez reszty.
    m = RX_DANACOLEX.search(goly) or RX_GOLY_NUMER.match(goly)
    if m:
        return Rozbior(goly, "numer", True, numer=int(m.group(1)))

    # 2. Sygnatura orzeczenia — sprawdzana przed przepisem, bo „I ACa 249/09"
    #    nie zawiera „art." i nie ma z czym się pomylić.
    d = dopasuj_sygnature(goly)
    if d:
        return Rozbior(goly, "sygnatura", True, sygnatura=norm_sygnatura(d.rdzen),
                       wskazowki=d.wskazowki)

    # 3. Adres ELI — sam albo z jednostką („DU/1964/93 art. 415").
    m_eli = RX_ELI.search(goly)
    m_przepis = RX_PRZEPIS.search(goly)
    if m_eli:
        eli = f"{m_eli.group(1).upper()}/{int(m_eli.group(2))}/{int(m_eli.group(3))}"
        if m_przepis:
            return Rozbior(
                goly, "przepis", True, eli=eli,
                jednostka=norm_jednostka(m_przepis.group("numer")),
                paragraf=m_przepis.group("paragraf"),
                ustep=m_przepis.group("ustep"),
                punkt=m_przepis.group("punkt"),
            )
        return Rozbior(goly, "eli", True, eli=eli)

    # 4. Przepis — „art. 415 kc", „art. 178a § 4 kk", „§ 12 RPSW".
    if m_przepis and re.match(r"^\s*(?:art\.?|§)\s*\d", goly, re.IGNORECASE):
        akt = norm_akt(m_przepis.group("akt"))
        rozbior = Rozbior(
            goly, "przepis", bool(akt),
            akt_skrot=akt,
            jednostka=norm_jednostka(m_przepis.group("numer")),
            paragraf=m_przepis.group("paragraf"),
            ustep=m_przepis.group("ustep"),
            punkt=m_przepis.group("punkt"),
        )
        if not akt:
            rozbior.rodzaj = "przepis"
            rozbior.adresowane = False
            rozbior.uwagi.append("numer jednostki bez aktu — sam numer nie adresuje bytu")
        return rozbior

    # 5. Zapytanie o akt jako całość.
    if RX_AKT.match(goly):
        return Rozbior(goly, "akt", False)

    # 6. Wszystko pozostałe — opisowe.
    return Rozbior(goly, "opisowe", False)


if __name__ == "__main__":
    import json
    import sys

    for zapytanie in sys.argv[1:] or [
        "art. 415 kc", "[DanacoLex nr 0000922791]", "III CZP 34/20",
        "II SA/Kr 291/10", "FSK 1952/04", "C-16/06 P", "iii czp 34/20",
        "sygn. akt III CZP 34/20", "wyrok SN z dnia 6 lipca 2021 r., III CZP 34/20",
        "ELI DU/1964/93", "ustawa o ochronie danych osobowych",
        "przedawnienie roszczeń majątkowych", "art. 178a § 4 kk",
    ]:
        wynik = rozbierz(zapytanie)
        print(f"{zapytanie!r:55s} → {json.dumps(wynik.jako_json(), ensure_ascii=False)}")
