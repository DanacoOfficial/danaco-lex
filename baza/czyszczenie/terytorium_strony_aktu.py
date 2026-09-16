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
# Nazwa powiatu i wojewodztwa bywa w komparycji pisana mala litera ("powiatem goldapskim").
PRZYMIOTNIK_MALA = r"[A-Za-zŁŚŻŹĆÓĄĘŃ][\w-]*(?:\s+[A-Za-zŁŚŻŹĆÓĄĘŃ][\w-]*(?:skim|skiego|ski|nim|nie))?"


def _obie_wielkosci(rdzen: str) -> str:
    """Wzorzec dopuszczajacy zapis wersalikami - w komparycji strony bywaja pisane duza."""
    return f"(?:{rdzen}|{rdzen.upper()})"


G = _obie_wielkosci("Gmin") + r"[ąayęĄAYĘ]"
WZORCE = [
    ("wojewodztwo", re.compile(r"(?i)\bwojewódz(?:twem|twa|twu|two)\s+(" + PRZYMIOTNIK_MALA + r")")),
    ("powiat", re.compile(r"(?i)\bpowiat(?:em|u|owi|a|)\s+(?:ziemskim\s+)?(" + PRZYMIOTNIK_MALA + r")")),
    ("powiat_organ", re.compile(r"(?i)\bstarost[ąa]\s+(" + PRZYMIOTNIK_MALA + r")")),
    ("gmina_organ", re.compile(
        r"(?i)\b(?:wójtem|burmistrzem|prezydentem)\s+(?:miasta\s+i\s+gminy\s+|gminy\s+i\s+miasta\s+"
        r"|gminy\s+|miasta\s+)?(" + NAZWA + r")")),
    ("powiat_siedziba", re.compile(_obie_wielkosci("Powiat")
                                   + r"(?:em|u|owi|a|EM|U|OWI|A|)\s+[Ww](?:e)?\s+(" + NAZWA + r")")),
    ("gmina_miejska", re.compile(
        G + r"(?:\s*[-–]\s*|\s+)(?:" + _obie_wielkosci("Miast") + r"(?:em|a|o|EM|A|O)|"
        + _obie_wielkosci("Miejsk") + r"[ąaĄA])\s+(" + NAZWA + r")")),
    ("gmina_wiejska", re.compile(G + r"\s+" + _obie_wielkosci("Wiejsk") + r"[ąaĄA]\s+(" + NAZWA + r")")),
    ("miasto_gmina", re.compile(
        r"(?:" + _obie_wielkosci("Miast") + r"(?:em|o|EM|O)\s+i\s+" + G
        + r"|" + G + r"(?:\s+i\s+" + _obie_wielkosci("Miast") + r"(?:em|o|EM|O)"
        r"|\s+" + _obie_wielkosci("Miejsko-Wiejsk") + r"[ąaĄA])" + r")\s+(" + NAZWA + r")")),
    ("miasto", re.compile(_obie_wielkosci("Miast")
                          + r"(?:em|a|u|o|EM|A|U|O)\s+(?:na\s+prawach\s+powiatu\s+)?"
                          r"(?:st\.\s+)?(" + NAZWA + r")")),
    ("gmina", re.compile(G + r"\s+(" + NAZWA + r")")),
]
# Strona bez wlasnej jednostki w podziale terytorialnym. Rozstrzygniecie, nie odrzucenie:
# takie strony zawieraja porozumienia z samorzadem, ale terytorium nie maja.
INSTYTUCJE = [
    ("wojewoda", re.compile(r"(?i)\bWojewod[ąay]\b")),
    ("zwiazek-jst", re.compile(r"(?i)\bZwiązk(?:iem|u|a)\b|\bZGROMADZENIEM\b")),
    ("nadlesnictwo", re.compile(r"(?i)\bNadleśnict|\bNadleśnicz|\bLas[óo]w\s+Państwowych")),
    ("policja", re.compile(r"(?i)\bKomend|\bPolicji\b")),
    ("straz-pozarna", re.compile(r"(?i)\bStraż\w*\s+Pożarn")),
    ("skarb-panstwa", re.compile(r"(?i)\bSkarb\w*\s+Państwa")),
    ("uczelnia", re.compile(r"(?i)\bUniwersytet|\bPolitechnik|\bAkademi[ąa]\b|\bUczelni")),
    ("sluzba-zdrowia", re.compile(r"(?i)\bSzpital|\bZakład\w*\s+Opieki\s+Zdrowotnej|\bNarodow\w*\s+Fundusz")),
    ("urzad-pracy", re.compile(r"(?i)\bUrzęd\w*\s+Pracy")),
    ("minister", re.compile(r"(?i)\bMinistr|\bMinisterstw|\bGeneraln\w*\s+Dyrekcj|\bDyrektor\w*\s+Generaln")),
]
# Wyraz wielka litera, ktory zaczyna dalszy ciag zdania, nie nazwe jednostki.
STOP = re.compile(
    r"^(?:Miejsk|Wiejsk|Reprezent|NIP|REGON|Pan|Prezydent|Burmistrz|Wójt|Starost|Marszał"
    r"|Zarząd|Rad[ay]|Urzęd|Skarbnik|Sekretar|Przewodnicz|Zastęp|Wice|Plac|Rynek|Aleja|Osiedl"
    r"|Dalej|Strona|Stron|Lider|Partner|Ul|Nr|Województw|Powiat|Gmin|Miast)", re.IGNORECASE)

WZ_POMIEDZY = re.compile(r"\b(?:pomiędzy|pomiedzy|między|miedzy)\b", re.IGNORECASE)
# Slowo wiazace strony musi stac przy zawarciu aktu dwustronnego. W sprawozdaniu budzetowym
# "pomiedzy" tez pada, a stojace za nim nazwy stronami porozumienia nie sa.
WZ_ZAWARCIE = re.compile(r"(?i)\bzawart|\bzawiera|\bporozumieni|\baneks|\bumow[ayę]\b|\bstronami\b")
# Plik niosacy cala strone dziennika z kilkoma pozycjami: wada rozciecia stron, cudza dzialka.
WZ_STRONA_ZBIORCZA = re.compile(r"Poz\.\s*\d+\s*,\s*\d+")
# Komparycja konczy sie przed czescia normatywna albo przed formula zamykajaca strony.
WZ_KONIEC = re.compile(r"§\s*1\b|\bNa\s+podstawie\b|\bo\s+następującej\s+treści\b")
OKNO = 3000
# Komparycja dzieli sie na bloki stron rozdzielone samotnym "a" albo numeracja.
WZ_ROZDZIAL = re.compile(r"\s+a\s+|\s+oraz\s+|\s\d\.\s+")
# W bloku nazwa strony stoi na poczatku; dalej ida dane rejestrowe i reprezentanci.
# Nazwisko reprezentanta bierze sie za nazwe jednostki, wiec blok jest tu ucinany.
WZ_OGON_BLOKU = re.compile(
    r"\breprezentowan|\bw\s+imieniu\b|\bw\s+osobach\b|\bprzy\s+kontrasygnacie\b"
    r"|\bzwan\w+\b|\bdziałając|\bNIP\b|\bREGON\b|\bw\s+której\b|\bw\s+którego\b"
    r"|\bktór[aey]\w*\s+reprezentuje\b")

POZIOM_JEDNOSTKI = {"wojewodztwo": "wojewodztwo", "powiat": "powiat", "powiat_siedziba": "powiat",
                    "powiat_organ": "powiat", "gmina_organ": "gmina",
                    "miasto": "gmina", "miasto_gmina": "gmina", "gmina": "gmina",
                    "gmina_miejska": "gmina", "gmina_wiejska": "gmina"}
# Rodzaj gminy wskazany postacia wzmianki. Rejestr rozroznia gmine miejska (1), wiejska (2)
# i miejsko-wiejska (3), a "Miastem Gostyninem" i "Gmina Gostynin" to dwie rozne jednostki.
RODZAJ_GMINY = {"miasto": {"1", "3"}, "gmina": {"2", "3"}, "miasto_gmina": {"3"},
                "gmina_miejska": {"1"}, "gmina_wiejska": {"2"}}
# Nazwa powiatu i wojewodztwa jest przymiotnikiem; napis o innej koncowce to nie nazwa.
WZ_PRZYMIOTNIK = re.compile(r"(?:sk|ck|dzk|n)(?:i|im|iego|iemu|ie|ich)$", re.IGNORECASE)


def komparycja(tekst: str) -> str:
    """Fragment aktu wymieniajacy strony: od slowa 'pomiedzy' do czesci normatywnej."""
    t = re.sub(r"\s+", " ", tekst)
    # Nazwa dwuczlonowa bywa rozstrzelona spacjami wokol lacznika ("Czechowice - Dziedzice").
    t = re.sub(r"(?<=[a-ząćęłńóśźż])\s*[-–]\s*(?=[A-ZŁŚŻŹĆÓĄĘŃ])", "-", t)
    if WZ_STRONA_ZBIORCZA.search(t[:3000]):
        return ""
    # Bez slowa wiazacego strony nie ma komparycji. Poczatek pliku to naglowek dziennika,
    # a nazwa wojewodztwa z winiety nie jest strona aktu.
    m = next((m for m in WZ_POMIEDZY.finditer(t)
              if WZ_ZAWARCIE.search(t[max(0, m.start() - 400):m.start()])), None)
    if not m:
        return ""
    okno = t[m.end():m.end() + OKNO]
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


def wzmianki(blok: str) -> list[tuple[str, str]]:
    """Wzmianki o jednostce w glowie bloku, w kolejnosci wystapienia."""
    trafienia = []
    for rodzaj, wz in WZORCE:
        for m in wz.finditer(blok):
            nazwa = m.group(1).strip(" .,;-–—")
            if not nazwa or STOP.match(nazwa):
                continue
            if (rodzaj in ("powiat", "powiat_organ", "wojewodztwo")
                    and not WZ_PRZYMIOTNIK.search(nazwa.split()[0])):
                continue
            trafienia.append((m.start(), rodzaj, nazwa))
    trafienia.sort()
    wynik = [(r, n) for _, r, n in trafienia]
    # Wojewodztwo bywa czescia adresu strony ("Plac Wolnosci 17, wojewodztwo dolnoslaskie").
    # Strona aktu stoi na poczatku bloku, adres dalej, wiec wojewodztwo liczy sie tylko
    # jako wzmianka pierwsza.
    return [wynik[0]] + [(r, n) for r, n in wynik[1:] if r != "wojewodztwo"] if wynik else []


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

    def w_wojewodztwie(self, woj: str, poziom: str, nazwa: str, rodzaje=None):
        """Jednostka, NIEJEDNOZNACZNA albo None - wylacznie w wojewodztwie publikatora."""
        j = self.odmiana.szukaj(woj, poziom, nazwa, rodzaje)
        if j is None and rodzaje:
            j = self.odmiana.szukaj(woj, poziom, nazwa)
        return j

    def po_siedzibie(self, woj: str, nazwa: str):
        """Powiat wskazany siedziba: siedziba jest gmina, a powiat jej rodzicem w rejestrze."""
        return self.odmiana.powiat_po_siedzibie(woj, nazwa) if woj else None

    def w_kraju(self, poziom: str, nazwa: str):
        """Trafienie jednoznaczne w calym kraju albo None. Strona bywa spoza wojewodztwa."""
        kandydaci = self.kraj.get((poziom, tno.szkielet_nazwy(nazwa)))
        if not kandydaci or len({j.teryt for j in kandydaci}) != 1:
            return None
        return kandydaci[0]


def _wojewodztwo(drzewo, napis: str):
    """Wojewodztwo po szkielecie nazwy - we wzmiance stoi przymiotnik odmieniony."""
    szkielet = tno.szkielet_nazwy(napis)
    trafienia = [j for j in drzewo.wojewodztwa.values() if tno.szkielet_nazwy(j.nazwa) == szkielet]
    return trafienia[0] if len(trafienia) == 1 else None


def _jednostka(rejestr: Rejestr, drzewo, woj: str | None, rodzaj: str, napis: str):
    """Jednostka rejestru dla jednej wzmianki albo None."""
    poziom = POZIOM_JEDNOSTKI[rodzaj]
    if poziom == "wojewodztwo":
        return drzewo.wojewodztwa.get(tno.bez_znakow(napis)) or _wojewodztwo(drzewo, napis)
    if rodzaj == "powiat_siedziba":
        j = rejestr.po_siedzibie(woj, napis) if woj else None
        return None if j is tno.NIEJEDNOZNACZNA else j
    rodzaje = RODZAJ_GMINY.get(rodzaj) if poziom == "gmina" else None
    niejednoznaczna = False
    for postac in _skroc(napis):
        j = rejestr.w_wojewodztwie(woj, poziom, postac, rodzaje) if woj else None
        if j is tno.NIEJEDNOZNACZNA:
            niejednoznaczna = True
            break
        if j is not None:
            return j
        if poziom == "powiat":
            j = rejestr.po_siedzibie(woj, postac)
            if j is not None and j is not tno.NIEJEDNOZNACZNA:
                return j
    # Nazwa nieznana w wojewodztwie publikatora: strona bywa spoza niego. Skracania nazwy
    # nie laczy sie z szukaniem w kraju - skrot trafia w obca jednostke zbyt latwo.
    if not niejednoznaczna and len(napis) >= 3:
        return rejestr.w_kraju(poziom, napis)
    return None


def rozstrzygnij(rejestr: Rejestr, drzewo, tekst: str, wojewodztwo: str | None):
    """Strony aktu przypiete do rejestru, blok po bloku komparycji.

    Zwraca (przypiete, nierozstrzygniete, poza_podzialem): lista (teryt, poziom, nazwa),
    lista glow blokow bez rozstrzygniecia, lista rodzajow stron bez wlasnego terytorium.
    """
    woj_jedn = drzewo.wojewodztwa.get(tno.bez_znakow(wojewodztwo or ""))
    woj = woj_jedn.woj if woj_jedn else None
    przypiete: dict[str, tuple] = {}
    nierozstrzygniete: list[str] = []
    poza: list[str] = []
    for blok in bloki(komparycja(tekst)):
        trafione = False
        for rodzaj, napis in wzmianki(blok):
            j = _jednostka(rejestr, drzewo, woj, rodzaj, napis)
            if j is None:
                continue
            poziom = POZIOM_JEDNOSTKI[rodzaj]
            przypiete.setdefault(j.teryt, (j.teryt, poziom, j.nazwa))
            trafione = True
            break
        if trafione:
            continue
        rodzaj_instytucji = next((n for n, wz in INSTYTUCJE if wz.search(blok)), None)
        if rodzaj_instytucji:
            if rodzaj_instytucji not in poza:
                poza.append(rodzaj_instytucji)
        elif wzmianki(blok):
            nierozstrzygniete.append(blok.strip()[:120])
    return list(przypiete.values()), nierozstrzygniete, poza
