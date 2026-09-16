"""Reguly dopasowania nazwy organu do rejestru TERC: postac nazwy, odmiana, rodzaj organu.

Rejestr TERC jest aktualny (wydanie 2026-09-16). Pomiar na probce losowej 600 pozycji
grupy `gmina: nazwa nieznaleziona` pokazal, ze nazwy historyczne to margines, a gros
nietrafien bierze sie z postaci napisu i z odmiany:

* ogon doklejony do nazwy organu przy wydobyciu naglowka (`Public key:`, `Data:`,
  dalszy ciag zdania) - 54,1 pkt odzysku,
* miejscownik i dopelniacz nazwy (`W UJEZDZIE` -> Ujazd, `BIALEGOSTOKU` -> Bialystok),
  nazwa dwuczlonowa (`DOBRYM MIESCIE` -> Dobre Miasto) - 13,9 pkt,
* wtrety, ktorych rejestr nie zna (`RADY MIEJSKIEJ GMINY X`), skroty (`WLKP.`) - w tym
  samym biegu co ogon.

Odmiana dopasowywana jest szkieletem spolgloskowym: nazwa sprowadzana jest do samych
spolglosek po uzgodnieniu polskich wymian (st/sc, d/dz, t/c, zd/zdz), co zrownuje
`Miescie` z `Miasto`, a `Ujezdzie` z `Ujazd`. Przyjmowane jest wylacznie trafienie
jednoznaczne w obrebie wojewodztwa publikatora.

Powiat wskazany siedziba (`RADY POWIATU W NOWYM MIESCIE LUBAWSKIM`) odszukiwany jest
przez gmine o tej nazwie i jej rodzica w rejestrze - nazwa powiatu jest przymiotnikowa
i nie da sie jej porownac z nazwa miasta wprost.

Organy spoza samorzadu terytorialnego (RIO, sady administracyjne, RDOS, inspekcja
weterynaryjna, zwiazki miedzygminne) dostaja wlasny rodzaj organu. To rozstrzygniecie,
nie odrzucenie - takie organy tez ogłaszaja akty w dzienniku wojewodzkim, tyle ze nie
maja wlasnej jednostki w podziale terytorialnym.
"""
from __future__ import annotations

import re

import lokalne_terytorium as lt
from lokalne_naglowek import bez_znakow

# --- postac napisu ---------------------------------------------------------------

# Ogon doklejony do nazwy organu przy wydobyciu naglowka.
WZ_OGON = re.compile(
    r"\s*(?:Public\s*key\b|Data\s*:|\bz\s+dnia\b|\bw\s+sprawie\b|\bDz\.?\s*Urz|"
    r"\bNr\s|\bnr\s|\d{4}-\d{2}-\d{2}|\bokreślon\w*\b).*$", re.IGNORECASE)
# Nazwa organu konczy sie tam, gdzie zaczyna sie zdanie pisane mala litera.
WZ_OGON_ZDANIOWY = re.compile(
    r"(?<=[a-ząćęłńóśźż]{2}|[A-ZĄĆĘŁŃÓŚŹŻ]{2})\s+(?:[a-ząćęłńóśźż]{2,}|[a-z]\)|§).*$")
# Wtrety, ktorych rejestr TERC nie zna.
WZ_WTRET = [(re.compile(r"^(RAD[YA]\s+MIEJSKIEJ)\s+GMINY\b", re.IGNORECASE), r"\1"),
            (re.compile(r"^(RAD[YA]\s+(?:MIASTA|GMINY))\s+STOŁECZNEGO\b", re.IGNORECASE), r"\1")]
# Skroty czlonu odrozniajacego w nazwie jednostki.
WZ_SKROT = [(re.compile(r"\bWLKP\.?$", re.IGNORECASE), "Wielkopolski"),
            (re.compile(r"\bMAZ\.?$", re.IGNORECASE), "Mazowiecki"),
            (re.compile(r"\bŚL\.?$", re.IGNORECASE), "Śląski"),
            (re.compile(r"\bZDR\.?$", re.IGNORECASE), "Zdrój"),
            (re.compile(r"\bKUJ\.?$", re.IGNORECASE), "Kujawski"),
            (re.compile(r"\bPOM\.?$", re.IGNORECASE), "Pomorski"),
            (re.compile(r"\bLUB\.?$", re.IGNORECASE), "Lubelski")]
# Dopiski za nazwa jednostki.
WZ_SIEDZIBA = re.compile(r"\s+Z\s*/\s*S\.?\s+W(?:E)?\s+.*$|\s+z\s+siedzibą\s+w\s+.*$", re.IGNORECASE)
WZ_NAWIAS = re.compile(r"\s*\([^)]*\)\s*$")
# Tekst wczytany w zlym kodowaniu: cp1250 odczytane jako latin-1.
MOJIBAKE = str.maketrans({"³": "ł", "ñ": "ń", "¹": "ą", "ê": "ę", "æ": "ć", "œ": "ś",
                          "¿": "ż", "£": "Ł", "Ñ": "Ń", "¥": "Ą", "Ê": "Ę", "Æ": "Ć",
                          "Œ": "Ś", "¯": "Ż"})


def _powtorzony(napis: str) -> str:
    """Nazwa organu powielona dwa razy pod rzad."""
    w = napis.split()
    for k in range(2, len(w) // 2 + 1):
        if len(w) == 2 * k and w[:k] == w[k:2 * k]:
            return " ".join(w[:k])
    return napis


def oczysc(organ: str) -> str:
    """Nazwa organu sprowadzona do postaci, ktora da sie porownac z rejestrem."""
    napis = organ.translate(MOJIBAKE)
    napis = WZ_OGON.sub("", napis).strip(" .,:;-")
    krotszy = WZ_OGON_ZDANIOWY.sub("", napis).strip(" .,:;-")
    if len(lt._klucz(krotszy)) >= 2:
        napis = krotszy
    napis = _powtorzony(napis)
    for wzorzec, zamiana in WZ_WTRET + WZ_SKROT:
        napis = wzorzec.sub(zamiana, napis)
    return WZ_NAWIAS.sub("", WZ_SIEDZIBA.sub("", napis)).strip(" .,")


def pierwszy_organ(organ: str) -> str:
    return organ.split(";")[0].strip()


# Kilka organow w jednym napisie: srednikiem albo przecinkiem, np.
# "WOJTA GMINY JODLOWNIK, WOJTA GMINY LAPANOW, WOJTA GMINY RACIECHOWICE".
WZ_ORGAN_POWTORZONY = re.compile(
    r"(?i)\b(?:RAD[YA]|SEJMIKU?|ZARZĄD[U]?|WÓJT[AU]?|BURMISTRZ[AU]?|PREZYDENT[AU]?|"
    r"STAROST[YA]|MARSZAŁK[AU]?|WOJEWOD[YA])\b")


def kilka_organow(organ: str) -> bool:
    return ";" in organ or len(WZ_ORGAN_POWTORZONY.findall(organ)) > 1


# --- odmiana ---------------------------------------------------------------------

_SAMOGLOSKI = "aeouy"
# Polskie wymiany spolgloskowe: postac miekka sprowadzana do twardej.
_WYMIANY = [(re.compile("szcz"), "\x01"), (re.compile("zdz"), "zd"), (re.compile("ndz"), "nd"),
            (re.compile(f"dzi(?=[{_SAMOGLOSKI}])"), "d"), (re.compile("dz"), "d"),
            (re.compile("sci"), "st"), (re.compile("sc"), "st"),
            (re.compile(f"ci(?=[{_SAMOGLOSKI}])"), "t"), (re.compile("cie"), "te"),
            (re.compile(f"si(?=[{_SAMOGLOSKI}])"), "s"), (re.compile(f"zi(?=[{_SAMOGLOSKI}])"), "z"),
            (re.compile(f"ni(?=[{_SAMOGLOSKI}])"), "n"),
            (re.compile("rze"), "re"), (re.compile("sie"), "se"), (re.compile("zie"), "ze"),
            (re.compile("nie"), "ne"), (re.compile("mie"), "me"), (re.compile("wie"), "we"),
            (re.compile("bie"), "be"), (re.compile("pie"), "pe"), (re.compile("gie"), "ge"),
            (re.compile("kie"), "ke")]
# Dopelniacz przymiotnikowy wewnatrz nazwy zlozonej: Bialegostoku -> Bialystok.
_WEWN_EGO = re.compile(r"(?<=.{3})ego(?=.{2})")
# Koncowki fleksyjne zdejmowane przed porownaniem.
_KONCOWKA = re.compile(r"(?<=.{3})(?:iego|iemu|ego|emu|ich|ych|iej|ach|ami|om|im|ym|ej)$")
_BEZ_SAMOGLOSEK = str.maketrans("", "", "aeiouy")


def szkielet(wyraz: str) -> str:
    """Wyraz sprowadzony do spolglosek po uzgodnieniu polskich wymian."""
    s = _KONCOWKA.sub("", _WEWN_EGO.sub("", bez_znakow(wyraz).lower()))
    for wzorzec, zamiana in _WYMIANY:
        s = wzorzec.sub(zamiana, s)
    return s.translate(_BEZ_SAMOGLOSEK).replace("\x01", "szcz").rstrip("mh")


def szkielet_nazwy(nazwa: str) -> tuple[str, ...]:
    return tuple(szkielet(w) for w in lt._klucz(nazwa))


class Odmiana:
    """Wyszukanie jednostki TERC po szkielecie spolgloskowym, w obrebie wojewodztwa."""

    def __init__(self, drzewo: lt.DrzewoTerytorialne):
        self.drzewo = drzewo
        self.indeks: dict[tuple, list] = {}
        for j in drzewo.jednostki.values():
            if j.poziom in ("gmina", "powiat"):
                self.indeks.setdefault((j.woj, j.poziom, szkielet_nazwy(j.nazwa)), []).append(j)

    def szukaj(self, woj: str, poziom: str, nazwa: str, rodzaje: set[str] | None = None):
        """Jednostka, NIEJEDNOZNACZNA przy kilku kandydatach, None gdy rejestr nie zna nazwy."""
        kandydaci = self.indeks.get((woj, poziom, szkielet_nazwy(nazwa)))
        if not kandydaci:
            return None
        if rodzaje:
            zawezeni = [j for j in kandydaci if j.rodzaj_kod in rodzaje]
            if zawezeni:
                kandydaci = zawezeni
        return kandydaci[0] if len({j.teryt for j in kandydaci}) == 1 else NIEJEDNOZNACZNA

    def powiat_po_siedzibie(self, woj: str, nazwa: str):
        """Siedziba powiatu to gmina o tej nazwie; powiat jest jej rodzicem w rejestrze."""
        kandydaci = self.indeks.get((woj, "gmina", szkielet_nazwy(nazwa)))
        if not kandydaci:
            return None
        rodzice = {j.rodzic_teryt for j in kandydaci if j.rodzic_teryt}
        return self.drzewo.jednostki.get(rodzice.pop()) if len(rodzice) == 1 else NIEJEDNOZNACZNA


# Powody, dla ktorych przypiecie nie zapada. Rozrozniane, bo prowadza do innej pracy.
BRAK_WZORCA = "brak-wzorca-organu"
BRAK_JEDNOSTKI = "nazwa-poza-rejestrem"
NIEJEDNOZNACZNA = "nazwa-niejednoznaczna"


def przypnij(drzewo: lt.DrzewoTerytorialne, odmiana: Odmiana,
             organ: str, wojewodztwo: str):
    """Przypiecie aktu albo napis z powodem, dla ktorego nie zapadlo."""
    czysty = oczysc(organ)
    wynik = drzewo.przypnij(czysty, wojewodztwo)
    if wynik.przypiety:
        return wynik
    woj = drzewo.wojewodztwa.get(bez_znakow(wojewodztwo))
    if not woj:
        return BRAK_WZORCA
    napis = lt.ZBEDNE_KONCOWKI.sub("", re.sub(r"\s+", " ", lt.ZBEDNE_WYRAZY.sub(" ", czysty)).strip(" .,"))
    for wzorzec in lt.WZORCE_GMINA:
        trafienie = wzorzec.match(napis)
        if not trafienie:
            continue
        okreslenie = re.sub(r"\s+", " ", (trafienie.group("okr") or "gminy").lower())
        nazwa = trafienie.group("nazwa")
        j = odmiana.szukaj(woj.woj, "gmina", nazwa, lt.WSKAZANIE_RODZAJU.get(okreslenie))
        if j is None or j is NIEJEDNOZNACZNA:
            j = odmiana.szukaj(woj.woj, "gmina", nazwa) or j
        if j is None:
            return BRAK_JEDNOSTKI
        if j is NIEJEDNOZNACZNA:
            return NIEJEDNOZNACZNA
        return lt.Przypiecie("gmina", j.teryt, j.nazwa, woj.teryt, j.rodzic_teryt)
    for wzorzec in lt.WZORCE_POWIAT:
        trafienie = wzorzec.match(napis)
        if not trafienie:
            continue
        nazwa = re.sub(r"^POWIATU\s+(?:W(?:E)?\s+)?", "", trafienie.group("nazwa"), flags=re.IGNORECASE)
        j = odmiana.szukaj(woj.woj, "powiat", nazwa)
        if j is None or j is NIEJEDNOZNACZNA:
            j = odmiana.powiat_po_siedzibie(woj.woj, nazwa) or j
        if j is None:
            return BRAK_JEDNOSTKI
        if j is NIEJEDNOZNACZNA:
            return NIEJEDNOZNACZNA
        return lt.Przypiecie("powiat", j.teryt, j.nazwa, woj.teryt, j.teryt)
    return BRAK_WZORCA


# --- rodzaj organu spoza samorzadu -----------------------------------------------

RODZAJE_ORGANU = [
    ("regionalna-izba-obrachunkowa",
     r"REGIONALN\w*\s+IZB\w*\s+OBRACHUNKOW|\bKOLEGIUM\s+REGIONALNEJ\s+IZBY"),
    ("sad-administracyjny",
     (r"W\s+IMIENIU\s+RZECZYPOSPOLITEJ|WOJEWÓDZKIEGO\s+SĄDU\s+ADMINISTRACYJNEGO|"
      r"NACZELNEGO\s+SĄDU\s+ADMINISTRACYJNEGO")),
    ("regionalny-dyrektor-ochrony-srodowiska", r"REGIONALN\w*\s+DYREKTOR\w*\s+OCHRONY\s+ŚRODOWISKA"),
    ("zarzad-gospodarki-wodnej", r"ZARZĄDU\s+GOSPODARKI\s+WODNEJ|\bRZGW\b|WÓD\s+POLSKICH"),
    ("inspekcja-weterynaryjna", r"LEKARZA\s+WETERYNARII"),
    ("inspekcja-sanitarna", r"INSPEKTORA\s+SANITARNEGO"),
    ("izba-rolnicza", r"IZB\w*\s+ROLNICZ"),
    ("zwiazek-jst",
     (r"ZGROMADZENIA\s+(?:ZWIĄZKU|EKOLOGICZNEGO|KOMUNALNEGO|MIĘDZYGMINNEGO)|"
      r"ZWIĄZKU\s+(?:GMIN|MIĘDZYGMINNEGO|KOMUNALNEGO|POWIATÓW|MIAST)")),
    ("komisarz-wyborczy", r"KOMISARZA\s+WYBORCZEGO"),
    ("wojewoda", r"^WOJEWOD[YA]\b"),
    ("organ-administracji-rzadowej",
     r"^(?:DYREKTORA|PREZESA|MINISTRA|NACZELNIKA|KOMENDANTA|PAŃSTWOWEGO|SZEFA|GŁÓWNEGO)\b"),
]
RODZAJE_ORGANU = [(n, re.compile(w, re.IGNORECASE)) for n, w in RODZAJE_ORGANU]

# Napis, ktory w ogole nie jest nazwa organu - ogon tresci wziety za naglowek.
# Rodzaj aktu na poczatku napisu albo slowo wiazace; wielkosc liter bez znaczenia.
WZ_NIE_ORGAN = re.compile(
    r"^(?:DO\s+POROZUMIENIA|ZAWART\w*\s|ANEKS|POROZUMIENIE|UCHWAŁA|ZARZĄDZENIE|OBWIESZCZENIE|"
    r"ZAŁĄCZNIK|SPRAWOZDANIE)\b|^\w{2,6}\s+W\s+DZIENNIKU", re.IGNORECASE)
# Napis zaczynajacy sie mala litera, cyfra albo znakiem przestankowym nie jest nazwa
# organu - to urwany ciag dalszy tresci. Tu wielkosc liter rozstrzyga, wiec bez IGNORECASE.
WZ_NIE_NAGLOWEK = re.compile(r"^(?:[a-ząćęłńóśźż]|\d|[.,;:§)\-–—])")


def rodzaj_organu(organ: str | None) -> str | None:
    """Rodzaj organu spoza samorzadu terytorialnego albo wskazanie wady naglowka."""
    if not organ:
        return None
    for nazwa, wzorzec in RODZAJE_ORGANU:
        if wzorzec.search(organ):
            return nazwa
    napis = organ.strip()
    if WZ_NIE_ORGAN.match(napis) or WZ_NIE_NAGLOWEK.match(napis):
        return "naglowek-nie-jest-organem"
    return None
