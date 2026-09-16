"""Strony aktu dwustronnego: porozumienie i aneks wiaza kilka jednostek samorzadu.

Model danych dopuszczal jedna jednostke na akt (`akt_miejscowy.jednostka_teryt`), wiec
porozumienie gminy z powiatem nie mialo gdzie stanac i cala pozycja zostawala w kolejce.
Tu wydobywane sa wszystkie strony aktu z komparycji ("zawarte pomiedzy X a Y") i kazda
przypinana jest osobno do rejestru TERC.

Rozstrzyga rejestr, nie slownik wlasny. Nazwa strony bywa doklejona do nazwiska
reprezentanta ("Skarbnika Gminy Wasosz Pani Jadwigi Rodzewicz"), wiec brana jest
najdluzsza postac nazwy, ktora rejestr zna - od pelnej ku krotszej. Strona bywa spoza
wojewodztwa publikatora (gmina Wasosz z dolnoslaskiego w dzienniku wielkopolskim),
wiec po nietrafieniu w wojewodztwie publikatora szukane jest trafienie jednoznaczne
w calym kraju.
"""
from __future__ import annotations

import re

import terytorium_nazwy_odmiana as tno

# Nazwa wlasna: wyraz wielka litera, z lacznikiem i przyimkiem w srodku ("Ruda Slaska",
# "Nowy Dwor Mazowiecki", "Ostrow nad Warta"). Dlugosc ograniczona do czterech wyrazow;
# nadmiar obcina rejestr, nie wzorzec.
NAZWA = (r"[A-ZŁŚŻŹĆÓĄĘŃ][\w-]*"
         r"(?:\s+(?:nad|na|pod|przy|n\.|-)\s*[A-ZŁŚŻŹĆÓĄĘŃ][\w-]*"
         r"|\s+[A-ZŁŚŻŹĆÓĄĘŃ][\w-]*){0,3}")
# Nazwa powiatu i wojewodztwa jest przymiotnikowa, bywa dwuczlonowa ("warszawskim zachodnim").
PRZYMIOTNIK = r"[A-ZŁŚŻŹĆÓĄĘŃ][\w-]*(?:\s+[A-Za-zŁŚŻŹĆÓĄĘŃ][\w-]*(?:skim|skiego|ski|nim|nie))?"

WZORCE = [
    ("wojewoda", re.compile(r"\bWojewod[ąayę]\s+(" + PRZYMIOTNIK + r")")),
    ("zwiazek", re.compile(r"\bZwiązk(?:iem|u|a)\s+[A-ZŁŚŻŹĆÓĄĘŃ]")),
    ("wojewodztwo", re.compile(r"\bWojewódz(?:twem|twa|twu|two)\s+(" + PRZYMIOTNIK + r")")),
    ("powiat", re.compile(r"\bPowiat(?:em|u|owi|a|)\s+(?:[Zz]iemskim\s+)?(" + PRZYMIOTNIK + r")")),
    # nazwa powiatu jest przymiotnikowa - inna postac to nie nazwa jednostki
    ("miasto_gmina", re.compile(r"\b(?:Miastem\s+i\s+Gminą|Gminą\s+i\s+Miastem)\s+(" + NAZWA + r")")),
    ("miasto", re.compile(r"\bMiast(?:em|a|u|o)\s+(?:na\s+prawach\s+powiatu\s+)?"
                          r"(?:st\.\s+)?(" + NAZWA + r")")),
    ("gmina", re.compile(r"\bGmin[ąayę]\s+(?:Miejsk\w+\s+|Wiejsk\w+\s+|Miejsko-Wiejsk\w+\s+"
                         r"|Miasta\s+|Miasto\s+)?(" + NAZWA + r")")),
]
# Wyraz wielka litera, ktory zaczyna dalszy ciag zdania, nie nazwe jednostki.
STOP = re.compile(
    r"^(?:Miejsk|Wiejsk|Reprezent|NIP|REGON|Pan|Prezydent|Burmistrz|Wójt|Starost|Marszał"
    r"|Zarząd|Rad[ay]|Urzęd|Skarbnik|Sekretar|Przewodnicz|Zastęp|Wice|Plac|Rynek|Aleja|Osiedl"
    r"|Dalej|Strona|Stron|Lider|Partner|Ul|Nr|Województw|Powiat|Gmin|Miast)", re.IGNORECASE)

WZ_POMIEDZY = re.compile(r"\b(?:pomiędzy|pomiedzy|między|miedzy)\b", re.IGNORECASE)
# Komparycja konczy sie przed czescia normatywna albo przed formula zamykajaca strony.
WZ_KONIEC = re.compile(r"§\s*1\b|\bNa\s+podstawie\b|\bo\s+następującej\s+treści\b")
OKNO = 3000
# Komparycja dzieli sie na bloki stron rozdzielone samotnym "a" albo numeracja.
WZ_ROZDZIAL = re.compile(r"\s+a\s+|\s\d\.\s+")
# W bloku nazwa strony stoi na poczatku; dalej ida dane rejestrowe i reprezentanci.
# Nazwisko reprezentanta bierze sie za nazwe jednostki, wiec blok jest tu ucinany.
WZ_OGON_BLOKU = re.compile(
    r"\breprezentowan|\bw\s+imieniu\b|\bw\s+osobach\b|\bprzy\s+kontrasygnacie\b"
    r"|\bzwan\w+\b|\bdziałając|\bNIP\b|\bREGON\b|\bw\s+której\b|\bw\s+którego\b")

POD_ORGAN = {
    "wojewodztwo": "SEJMIKU WOJEWÓDZTWA {}",
    "powiat": "RADY POWIATU {}",
    "miasto": "RADY MIASTA {}",
    "miasto_gmina": "RADY MIASTA I GMINY {}",
    "gmina": "RADY GMINY {}",
}
POZIOM_JEDNOSTKI = {"wojewodztwo": "wojewodztwo", "powiat": "powiat",
                    "miasto": "gmina", "miasto_gmina": "gmina", "gmina": "gmina"}
# Rodzaj gminy wskazany postacia wzmianki. Rejestr rozroznia gmine miejska (1), wiejska (2)
# i miejsko-wiejska (3), a "Miastem Gostyninem" i "Gmina Gostynin" to dwie rozne jednostki.
RODZAJ_GMINY = {"miasto": {"1", "3"}, "gmina": {"2", "3"}, "miasto_gmina": {"3"}}
# Strona bez wlasnej jednostki w podziale terytorialnym: rozstrzygniecie, nie odrzucenie.
POZA_PODZIALEM = {"wojewoda": "wojewoda", "zwiazek": "zwiazek-jst"}


def komparycja(tekst: str) -> str:
    """Fragment aktu wymieniajacy strony: od slowa 'pomiedzy' do czesci normatywnej."""
    t = re.sub(r"\s+", " ", tekst)
    # Nazwa dwuczlonowa bywa rozstrzelona spacjami wokol lacznika ("Czechowice - Dziedzice").
    t = re.sub(r"(?<=[a-ząćęłńóśźż])\s*[-–]\s*(?=[A-ZŁŚŻŹĆÓĄĘŃ])", "-", t)
    m = WZ_POMIEDZY.search(t)
    okno = t[m.end():m.end() + OKNO] if m else t[:OKNO]
    k = WZ_KONIEC.search(okno)
    return okno[:k.start()] if k else okno


def bloki(obszar: str) -> list[str]:
    """Glowy blokow stron: sam poczatek kazdego bloku, bez danych reprezentanta."""
    wynik = []
    for blok in WZ_ROZDZIAL.split(obszar):
        k = WZ_OGON_BLOKU.search(blok)
        glowa = blok[:k.start()] if k else blok
        if glowa.strip():
            wynik.append(glowa)
    return wynik


def wzmianki(tekst: str) -> list[tuple[str, str]]:
    """Strony aktu w kolejnosci wystapienia: (rodzaj wzmianki, napis nazwy)."""
    obszar = " § ".join(bloki(komparycja(tekst)))
    trafienia = []
    for rodzaj, wz in WZORCE:
        for m in wz.finditer(obszar):
            nazwa = m.group(1).strip(" .,;-–—") if m.lastindex else ""
            if m.lastindex and (not nazwa or STOP.match(nazwa)):
                continue
            trafienia.append((m.start(), rodzaj, nazwa))
    trafienia.sort()
    return [(r, n) for _, r, n in trafienia]


# Nazwa powiatu i wojewodztwa jest przymiotnikiem; napis o innej koncowce to nie nazwa.
WZ_PRZYMIOTNIK = re.compile(r"(?:sk|ck|dzk|n)(?:i|im|iego|iemu|ie|ich)$|ski$|cki$", re.IGNORECASE)


def _skroc(nazwa: str) -> list[str]:
    """Postacie nazwy od najdluzszej ku najkrotszej - rejestr obcina nadmiar.

    Skracane sa zarowno wyrazy, jak i czlony po laczniku: lacznik bywa prawdziwy
    ("Czechowice-Dziedzice"), a bywa doklejeniem nazwiska ("Krzeszowice-Wacława").
    """
    postacie, widziane = [], set()
    w = nazwa.split()
    for k in range(len(w), 0, -1):
        czlon = " ".join(w[:k])
        while True:
            if czlon not in widziane:
                widziane.add(czlon)
                postacie.append(czlon)
            if "-" not in czlon:
                break
            czlon = czlon.rsplit("-", 1)[0]
    return postacie


class Rejestr:
    """Wyszukanie jednostki w wojewodztwie publikatora, a po nietrafieniu w calym kraju."""

    def __init__(self, drzewo, odmiana: tno.Odmiana):
        self.drzewo = drzewo
        self.odmiana = odmiana
        self.kraj: dict[tuple, list] = {}
        for (_woj, poziom, szkielet), lista in odmiana.indeks.items():
            self.kraj.setdefault((poziom, szkielet), []).extend(lista)

    def _kraj(self, poziom: str, nazwa: str):
        kandydaci = self.kraj.get((poziom, tno.szkielet_nazwy(nazwa)))
        if not kandydaci:
            return None
        return kandydaci[0] if len({j.teryt for j in kandydaci}) == 1 else tno.NIEJEDNOZNACZNA

    def w_wojewodztwie(self, woj: str, poziom: str, nazwa: str, rodzaje=None):
        """Jednostka, NIEJEDNOZNACZNA albo None - wylacznie w wojewodztwie publikatora."""
        j = self.odmiana.szukaj(woj, poziom, nazwa, rodzaje)
        if j is None and rodzaje:
            j = self.odmiana.szukaj(woj, poziom, nazwa)
        if j is None and poziom == "powiat":
            j = self.odmiana.powiat_po_siedzibie(woj, nazwa)
        return j

    def w_kraju(self, poziom: str, nazwa: str):
        """Trafienie jednoznaczne w calym kraju albo None. Strona bywa spoza wojewodztwa."""
        j = self._kraj(poziom, nazwa)
        return None if j is tno.NIEJEDNOZNACZNA else j


def _wojewodztwo(drzewo, napis: str):
    """Wojewodztwo po szkielecie nazwy - we wzmiance stoi przymiotnik odmieniony."""
    szkielet = tno.szkielet_nazwy(napis)
    trafienia = [j for j in drzewo.wojewodztwa.values() if tno.szkielet_nazwy(j.nazwa) == szkielet]
    return trafienia[0] if len(trafienia) == 1 else None


def rozstrzygnij(rejestr: Rejestr, drzewo, tekst: str, wojewodztwo: str | None):
    """Strony aktu przypiete do rejestru.

    Zwraca (przypiete, nierozstrzygniete, poza_podzialem): lista (teryt, poziom, nazwa,
    rola), lista napisow bez trafienia w rejestrze, lista rodzajow organow bez jednostki.
    """
    woj_jedn = drzewo.wojewodztwa.get(tno.bez_znakow(wojewodztwo or ""))
    woj = woj_jedn.woj if woj_jedn else None
    przypiete: dict[str, tuple] = {}
    nierozstrzygniete: list[str] = []
    poza: list[str] = []
    for rodzaj, napis in wzmianki(tekst):
        if rodzaj in POZA_PODZIALEM:
            if POZA_PODZIALEM[rodzaj] not in poza:
                poza.append(POZA_PODZIALEM[rodzaj])
            continue
        if rodzaj in ("powiat", "wojewodztwo") and not WZ_PRZYMIOTNIK.search(napis.split()[0]):
            continue
        poziom = POZIOM_JEDNOSTKI[rodzaj]
        if poziom == "wojewodztwo":
            j = drzewo.wojewodztwa.get(tno.bez_znakow(napis)) or _wojewodztwo(drzewo, napis)
            if j is None:
                nierozstrzygniete.append(f"{rodzaj}: {napis}")
                continue
            przypiete.setdefault(j.teryt, (j.teryt, "wojewodztwo", j.nazwa))
            continue
        trafienie, niejednoznaczna = None, False
        rodzaje = RODZAJ_GMINY.get(rodzaj) if poziom == "gmina" else None
        for postac in _skroc(napis):
            j = rejestr.w_wojewodztwie(woj, poziom, postac, rodzaje) if woj else None
            if j is tno.NIEJEDNOZNACZNA:
                niejednoznaczna = True
                break
            if j is not None:
                trafienie = j
                break
        # Nazwa nieznana w wojewodztwie publikatora: strona bywa spoza niego. Skracania
        # nazwy nie laczy sie z szukaniem w kraju - skrot trafia w obca jednostke zbyt latwo.
        if trafienie is None and not niejednoznaczna and len(napis) >= 3:
            trafienie = rejestr.w_kraju(poziom, napis)
        if trafienie is None:
            nierozstrzygniete.append(f"{rodzaj}: {napis}")
            continue
        przypiete.setdefault(trafienie.teryt, (trafienie.teryt, poziom, trafienie.nazwa))
    return list(przypiete.values()), nierozstrzygniete, poza
