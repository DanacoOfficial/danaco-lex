"""Rozbiór nagłówka aktu prawa miejscowego z dziennika urzędowego województwa.

Wejściem jest tekst pierwszej strony aktu (`pdftotext -layout`). Parser wydobywa
adres publikacyjny (województwo, rok, pozycja), datę ogłoszenia, typ i numer aktu,
organ wydający, datę podjęcia, przedmiot sprawy oraz powołane podstawy prawne
z adresami Dziennika Ustaw. Dla rozstrzygnięcia nadzorczego wojewody wskazuje akt,
którego rozstrzygnięcie dotyczy.

Kluczem aktu jest trójka województwo-rok-pozycja, nie nazwa pliku.
Czego parser nie rozpozna, zostawia puste — nic nie jest zgadywane.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import os
import re
import sys
import unicodedata

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4,
    "maja": 5, "czerwca": 6, "lipca": 7, "sierpnia": 8,
    "września": 9, "wrzesnia": 9, "października": 10, "pazdziernika": 10,
    "listopada": 11, "grudnia": 12,
}

# Dopełniacz przymiotnika z nagłówka publikatora -> nazwa województwa.
WOJEWODZTWA = {
    "dolnośląskiego": "dolnośląskie",
    "kujawsko-pomorskiego": "kujawsko-pomorskie",
    "lubelskiego": "lubelskie",
    "lubuskiego": "lubuskie",
    "łódzkiego": "łódzkie",
    "małopolskiego": "małopolskie",
    "mazowieckiego": "mazowieckie",
    "opolskiego": "opolskie",
    "podkarpackiego": "podkarpackie",
    "podlaskiego": "podlaskie",
    "pomorskiego": "pomorskie",
    "śląskiego": "śląskie",
    "świętokrzyskiego": "świętokrzyskie",
    "warmińsko-mazurskiego": "warmińsko-mazurskie",
    "wielkopolskiego": "wielkopolskie",
    "zachodniopomorskiego": "zachodniopomorskie",
}

# Kolejność ma znaczenie: dłuższe określenie przed krótszym.
TYPY = [
    ("rozstrzygnięcie-nadzorcze", r"ROZSTRZYGNIĘCIE\s+NADZORCZE"),
    ("rozporządzenie", r"ROZPORZĄDZENIE(?:\s+PORZĄDKOWE)?"),
    ("uchwała-budżetowa", r"UCHWAŁA\s+BUDŻETOWA"),
    ("porozumienie", r"POROZUMIENIE(?:\s+(?:MIĘDZYGMINNE|MIĘDZYPOWIATOWE|KOMUNALNE))?"),
    ("zarządzenie", r"ZARZĄDZENIE(?:\s+PORZĄDKOWE)?"),
    ("uchwała", r"UCHWAŁA"),
    ("obwieszczenie", r"OBWIESZCZENIE"),
    ("postanowienie", r"POSTANOWIENIE"),
    ("decyzja", r"DECYZJA"),
    ("informacja", r"INFORMACJA"),
    ("sprawozdanie", r"SPRAWOZDANIE"),
    ("ogłoszenie", r"OGŁOSZENIE"),
    ("komunikat", r"KOMUNIKAT"),
    ("aneks", r"ANEKS"),
    ("umowa", r"UMOWA"),
    ("zestawienie", r"ZESTAWIENIE"),
    ("taryfa", r"TARYFA"),
    ("wyrok", r"WYROK"),
    ("apel", r"APEL"),
    ("stanowisko", r"STANOWISKO"),
    ("protokół", r"PROTOKÓŁ"),
    ("zawiadomienie", r"ZAWIADOMIENIE"),
]

# Typy, przy których nagłówek nie musi nieść nazwy organu ani przedmiotu sprawy.
TYPY_BEZ_ORGANU = {"porozumienie", "aneks", "umowa", "ogłoszenie", "zestawienie", "taryfa"}
TYPY_BEZ_PRZEDMIOTU = {"rozstrzygnięcie-nadzorcze", "wyrok", "taryfa", "zestawienie"}

R_POZYCJA = re.compile(r"\bPoz\.\s*(\d+)", re.IGNORECASE)
R_DATA_OGL = re.compile(
    r"^(?P<miasto>[^,]{2,40}),\s*dnia\s+(?:\w+,\s*)?"
    r"(?P<d>\d{1,2})\s+(?P<m>[A-Za-zżźćńółęąśŻŹĆĄŚĘŁÓŃ]+)\s+(?P<r>\d{4})",
    re.IGNORECASE,
)
R_DATA_OGL_CYFRY = re.compile(
    r"^(?P<miasto>[^,]{2,40}),\s*dnia\s+(?:\w+,\s*)?(?P<d>\d{1,2})\.(?P<mc>\d{1,2})\.(?P<r>\d{4})",
    re.IGNORECASE,
)
R_DATA_PODJ = re.compile(
    r"^(?:z\s+dnia|[Dd]nia|zawart[eyaoą]\s+(?:w\s+dniu|dnia)|sporządzon[eyaoą]\s+(?:w\s+dniu|dnia)|"
    r"podpisan[eyaoą]\s+(?:w\s+dniu|dnia))\s+"
    r"(?P<d>\d{1,2})\s+(?P<m>[A-Za-zżźćńółęąśŻŹĆĄŚĘŁÓŃ]+)\s+(?P<r>\d{4})",
    re.IGNORECASE,
)
# Wiersz bloku tytułowego wskazujący organ postawiony przed nazwą typu aktu.
R_ORGAN_PRZED_TYPEM = re.compile(
    r"^(WOJEWODA|RADA|SEJMIK|ZARZĄD|PREZYDENT|BURMISTRZ|WÓJT|STAROSTA|KOMISARZ|"
    r"DYREKTOR|REGIONALNA\s+IZBA|PREZES)\b",
    re.IGNORECASE,
)
R_NUMER = re.compile(r"\b(?:NR|Nr|nr)\s*\.?\s*(?P<numer>\S.*?)\s*$")
R_PODSTAWA_START = re.compile(
    r"^\s*(?:\d+\.\s*)?(?:Na\s+podstawie|Działając\s+na\s+podstawie|Na\s+mocy)\b", re.IGNORECASE
)
R_KONIEC_BLOKU = re.compile(
    r"^\s*(?:§\s*1|Art\.\s*1|1\.|I\.|Uzasadnienie|Rozdział|stwierdzam|orzeka|"
    r"Na\s+podstawie|Działając|Na\s+mocy|Na\s+zasadzie)\b",
    re.IGNORECASE,
)
R_PRZEDMIOT = re.compile(r"^\s*w\s+sprawie\b\s*:?\s*", re.IGNORECASE)

R_AKT_POWOLANY = re.compile(
    r"(?P<rodzaj>ustaw[ayę]|rozporządzeni[aeu]|Rozporządzeni[aeu])\s+"
    r"(?P<wydawca>(?:Rady\s+Ministrów|Ministra\s+\S+(?:\s+\S+){0,4}?|Prezesa\s+Rady\s+Ministrów)\s+)?"
    r"z\s+dnia\s+(?P<d>\d{1,2})\s+(?P<m>[A-Za-zżźćńółęąśŻŹĆĄŚĘŁÓŃ]+)\s+(?P<r>\d{4})\s*"
    r"(?:r\.|roku)?\s*(?P<tytul>(?:o|w\s+sprawie|–|-)\s[^()]{3,300}?)\s*"
    r"\((?P<adres>[^()]{0,200}(?:\([^()]*\)[^()]{0,200})?)\)",
    re.IGNORECASE,
)
R_DZU = re.compile(r"Dz\.?\s*U\.?\s*(?:z\s*(?P<rok>\d{4})\s*r\.?)?[^)]*?poz\.\s*(?P<poz>\d+)", re.IGNORECASE)
R_DZU_POZ_KOLEJNA = re.compile(r"poz\.\s*(\d+)")

R_UCHYLANY = re.compile(
    r"uchwał[yę]\s+(?:Nr|nr|NR)\s*(?P<numer>\S+)\s+"
    r"(?P<organ>(?:Rady|Sejmiku|Zgromadzenia|Zarządu)\s+[^,]{3,80}?)\s+"
    r"z\s+dnia\s+(?P<d>\d{1,2})\s+(?P<m>[A-Za-zżźćńółęąśŻŹĆĄŚĘŁÓŃ]+)\s+(?P<r>\d{4})",
    re.IGNORECASE,
)
R_UCHYLANY_PRZEDMIOT = re.compile(r"\bw\s+sprawie\s+(?P<p>[^.]{5,300})", re.IGNORECASE)


@dataclasses.dataclass
class Naglowek:
    """Metadane wyjęte z nagłówka aktu. Pola nierozpoznane pozostają puste."""

    wojewodztwo: str | None = None
    publikator: str | None = None
    rok: int | None = None
    pozycja: int | None = None
    data_ogloszenia: str | None = None
    miasto_ogloszenia: str | None = None
    typ: str | None = None
    typ_surowy: str | None = None
    numer_aktu: str | None = None
    organ: str | None = None
    data_podjecia: str | None = None
    przedmiot: str | None = None
    podstawy_prawne: list[dict] = dataclasses.field(default_factory=list)
    akt_uchylany: dict | None = None
    braki: list[str] = dataclasses.field(default_factory=list)

    @property
    def klucz(self) -> str | None:
        """Adres publikacyjny: województwo-rok-pozycja."""
        if not (self.wojewodztwo and self.rok and self.pozycja):
            return None
        return f"{bez_znakow(self.wojewodztwo)}-{self.rok}-{self.pozycja}"

    @property
    def kompletny(self) -> bool:
        return not self.braki

    def jako_slownik(self) -> dict:
        d = dataclasses.asdict(self)
        d["klucz"] = self.klucz
        d["kompletny"] = self.kompletny
        return d


def bez_znakow(tekst: str) -> str:
    """Nazwa bez znaków diakrytycznych, małymi literami — do kluczy i porównań."""
    rozlozony = unicodedata.normalize("NFKD", tekst.replace("ł", "l").replace("Ł", "L"))
    return "".join(z for z in rozlozony if not unicodedata.combining(z)).lower().strip()


def _data_iso(dzien: str, miesiac: str, rok: str) -> str | None:
    numer = MIESIACE.get(miesiac.lower()) or MIESIACE.get(bez_znakow(miesiac))
    if not numer:
        return None
    return f"{int(rok):04d}-{numer:02d}-{int(dzien):02d}"


def _utnij_podpis(tekst: str) -> str:
    """Usuwa boczną kolumnę z podpisem elektronicznym, którą -layout wstawia w wiersze."""
    wiersze = tekst.split("\n")
    kolumna = None
    for i, w in enumerate(wiersze):
        if kolumna is None:
            trafienie = re.search(r"\s{2,}(Podpisany przez:|Elektronicznie podpisany)", w)
            if trafienie:
                kolumna = trafienie.start() + 1
                zasieg = range(i, min(i + 6, len(wiersze)))
                for j in zasieg:
                    wiersze[j] = wiersze[j][:kolumna]
                break
    return "\n".join(wiersze)


def _wiersze(tekst: str) -> list[str]:
    return [w.strip() for w in _utnij_podpis(tekst).split("\n")]


def _rozpoznaj_typ(wiersz: str) -> tuple[str | None, str | None]:
    """Zwraca (typ znormalizowany, dopasowany fragment surowy)."""
    znorm = re.sub(r"\s+", " ", wiersz).upper()
    # Tytuły rozstrzelone spacjami, np. „P O R O Z U M I E N I E”.
    if re.match(r"^(?:[A-ZŻŹĆŃÓŁĘĄŚ] ){4,}", znorm):
        znorm = re.sub(r"(?<=\b[A-ZŻŹĆŃÓŁĘĄŚ]) (?=[A-ZŻŹĆŃÓŁĘĄŚ]\b)", "", znorm)
    # Warianty sklejone przez pdftotext, np. „UCHWAŁANr XIX/264/25”.
    znorm = re.sub(r"([A-ZŻŹĆŃÓŁĘĄŚ]{4,})(NR)\b", r"\1 \2", znorm)
    for nazwa, wzorzec in TYPY:
        trafienie = re.match(rf"^{wzorzec}\b", znorm)
        if trafienie:
            return nazwa, trafienie.group(0)
    return None, None


def _numer_z_wiersza(wiersz: str) -> str | None:
    czysty = re.sub(r"\s+", " ", wiersz).strip()
    czysty = re.sub(r"([A-ZŻŹĆŃÓŁĘĄŚa-z]{4,})(Nr|NR|nr)\b", r"\1 \2", czysty)
    trafienie = R_NUMER.search(czysty)
    if trafienie:
        return trafienie.group("numer").rstrip(" .,")
    # Numer bez słowa „nr”, np. „ROZSTRZYGNIĘCIE NADZORCZE NPII.4131.1.59.2026”.
    trafienie = re.search(r"\b([A-ZĄĆĘŁŃÓŚŹŻ]{1,6}[-.][\w.\-/]*\d[\w.\-/]*)\s*$", czysty)
    if trafienie:
        return trafienie.group(1).rstrip(" .,")
    trafienie = re.search(r"\b([IVXLC]+/\d+/\d+|\d+/\d+)\s*$", czysty)
    return trafienie.group(1) if trafienie else None


def _podstawy_prawne(blok: str) -> list[dict]:
    """Powołane akty wraz z adresami Dziennika Ustaw z nawiasu."""
    wynik = []
    for t in R_AKT_POWOLANY.finditer(blok):
        adres = t.group("adres") or ""
        adresy = []
        pierwszy = R_DZU.search(adres)
        if pierwszy:
            rok_dzu = pierwszy.group("rok")
            for poz in R_DZU_POZ_KOLEJNA.findall(adres[pierwszy.start():]):
                adresy.append({"dziennik": "Dz.U.", "rok": int(rok_dzu) if rok_dzu else None,
                               "pozycja": int(poz)})
        rodzaj = "ustawa" if t.group("rodzaj").lower().startswith("ustaw") else "rozporządzenie"
        wynik.append({
            "rodzaj": rodzaj,
            "wydawca": (t.group("wydawca") or "").strip() or None,
            "data_aktu": _data_iso(t.group("d"), t.group("m"), t.group("r")),
            "tytul": re.sub(r"\s+", " ", t.group("tytul")).strip(" -–"),
            "adres_surowy": re.sub(r"\s+", " ", adres).strip(),
            "adresy": adresy,
        })
    return wynik


def _akt_uchylany(tekst: str) -> dict | None:
    """Akt, którego dotyczy rozstrzygnięcie nadzorcze wojewody."""
    plaski = re.sub(r"\s+", " ", tekst)
    trafienie = R_UCHYLANY.search(plaski)
    if not trafienie:
        return None
    ogon = plaski[trafienie.end():trafienie.end() + 400]
    przedmiot = R_UCHYLANY_PRZEDMIOT.match(ogon.strip())
    return {
        "typ": "uchwała",
        "numer_aktu": trafienie.group("numer").rstrip(".,"),
        "organ": re.sub(r"\s+", " ", trafienie.group("organ")).strip(),
        "data_podjecia": _data_iso(trafienie.group("d"), trafienie.group("m"), trafienie.group("r")),
        "przedmiot": przedmiot.group("p").strip() if przedmiot else None,
    }


def rozbierz(tekst: str) -> Naglowek:
    """Rozbiera nagłówek pierwszej strony aktu prawa miejscowego."""
    n = Naglowek()
    wiersze = _wiersze(tekst)
    gorne = wiersze[:80]
    polaczone = " ".join(gorne[:8])

    trafienie = re.search(r"WOJEWÓDZTWA\s+([A-ZŻŹĆŃÓŁĘĄŚ\-]+)", polaczone.upper())
    if trafienie:
        nazwa = WOJEWODZTWA.get(trafienie.group(1).lower())
        if nazwa:
            n.wojewodztwo = nazwa
            n.publikator = f"Dziennik Urzędowy Województwa {trafienie.group(1).capitalize()}"

    indeks_poz = None
    for i, w in enumerate(gorne):
        if n.data_ogloszenia is None:
            t = R_DATA_OGL.match(w)
            if t:
                n.data_ogloszenia = _data_iso(t.group("d"), t.group("m"), t.group("r"))
                n.miasto_ogloszenia = t.group("miasto").strip()
            else:
                t = R_DATA_OGL_CYFRY.match(w)
                if t:
                    n.data_ogloszenia = (
                        f"{int(t.group('r')):04d}-{int(t.group('mc')):02d}-{int(t.group('d')):02d}"
                    )
                    n.miasto_ogloszenia = t.group("miasto").strip()
        if n.pozycja is None:
            t = R_POZYCJA.search(w)
            if t:
                n.pozycja = int(t.group("poz") if "poz" in t.groupdict() else t.group(1))
                indeks_poz = i
    if n.data_ogloszenia:
        n.rok = int(n.data_ogloszenia[:4])

    # Blok tytułowy: od wiersza po „Poz. N” do pierwszego wiersza korpusu aktu.
    start = (indeks_poz + 1) if indeks_poz is not None else 0
    blok: list[str] = []
    for w in wiersze[start:start + 40]:
        if not w:
            continue
        if R_KONIEC_BLOKU.match(w) and blok:
            break
        blok.append(w)
        if len(blok) >= 16:
            break

    indeks_typu = None
    for i, w in enumerate(blok[:6]):
        typ, surowy = _rozpoznaj_typ(w)
        if typ:
            n.typ, n.typ_surowy, indeks_typu = typ, surowy, i
            n.numer_aktu = _numer_z_wiersza(w)
            break

    indeks_daty = None
    for i, w in enumerate(blok):
        if indeks_typu is not None and i <= indeks_typu:
            continue
        t = R_DATA_PODJ.match(w)
        if t:
            n.data_podjecia = _data_iso(t.group("d"), t.group("m"), t.group("r"))
            indeks_daty = i
            break

    organ = []
    if indeks_typu:
        organ += [w for w in blok[:indeks_typu] if R_ORGAN_PRZED_TYPEM.match(w)]
    if indeks_typu is not None and indeks_daty is not None:
        organ += [w for w in blok[indeks_typu + 1:indeks_daty] if not R_PRZEDMIOT.match(w)]
    if organ:
        n.organ = re.sub(r"\s+", " ", " ".join(organ)).strip()

    ogon = blok[indeks_daty + 1:] if indeks_daty is not None else (
        blok[indeks_typu + 1:] if indeks_typu is not None else [])
    ogon = [w for w in ogon if not R_ORGAN_PRZED_TYPEM.match(w) or R_PRZEDMIOT.match(w)]
    if ogon:
        przedmiot = re.sub(r"\s+", " ", " ".join(ogon)).strip()
        przedmiot = R_PRZEDMIOT.sub("", przedmiot, count=1)
        n.przedmiot = przedmiot.strip(" .:,")

    # Podstawy prawne: akapit „Na podstawie …” z pierwszej strony.
    trafienie = None
    for i, w in enumerate(wiersze):
        if R_PODSTAWA_START.match(w):
            trafienie = i
            break
    if trafienie is not None:
        akapit = " ".join(wiersze[trafienie:trafienie + 14])
        n.podstawy_prawne = _podstawy_prawne(akapit)

    if n.typ == "rozstrzygnięcie-nadzorcze":
        n.akt_uchylany = _akt_uchylany("\n".join(wiersze[:60]))

    n.braki = _braki(n)
    return n


def _braki(n: Naglowek) -> list[str]:
    """Pola wymagane do uznania nagłówka za rozebrany w komplecie."""
    braki = []
    for pole in ("wojewodztwo", "rok", "pozycja", "data_ogloszenia", "typ", "data_podjecia"):
        if getattr(n, pole) in (None, ""):
            braki.append(pole)
    if n.typ not in TYPY_BEZ_ORGANU and not n.organ:
        braki.append("organ")
    if n.typ not in TYPY_BEZ_PRZEDMIOTU and not n.przedmiot:
        braki.append("przedmiot")
    if n.typ == "rozstrzygnięcie-nadzorcze" and not n.akt_uchylany:
        braki.append("akt_uchylany")
    return braki


def rozbierz_plik(sciezka: str) -> Naglowek:
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        return rozbierz(f.read(30000))


def _bieg(katalog: str, metryka: str | None, wyjscie: str | None) -> int:
    pliki = []
    for korzen, _, nazwy in os.walk(katalog):
        pliki.extend(os.path.join(korzen, nz) for nz in nazwy if nz.endswith(".txt"))
    pliki.sort()

    licznik_brakow: dict[str, int] = {}
    typy: dict[str, int] = {}
    kompletne = 0
    with contextlib.ExitStack() as stos:
        strumien = stos.enter_context(open(wyjscie, "w", encoding="utf-8")) if wyjscie else None
        for sciezka in pliki:
            n = rozbierz_plik(sciezka)
            kompletne += 1 if n.kompletny else 0
            typy[n.typ or "?"] = typy.get(n.typ or "?", 0) + 1
            for b in n.braki:
                licznik_brakow[b] = licznik_brakow.get(b, 0) + 1
            if strumien:
                rekord = n.jako_slownik()
                rekord["plik"] = sciezka
                strumien.write(json.dumps(rekord, ensure_ascii=False) + "\n")

    wynik = {
        "probka": len(pliki),
        "kompletne": kompletne,
        "procent_kompletnych": round(100.0 * kompletne / len(pliki), 2) if pliki else 0.0,
        "braki_wg_pola": dict(sorted(licznik_brakow.items(), key=lambda p: -p[1])),
        "typy": dict(sorted(typy.items(), key=lambda p: -p[1])),
    }
    tekst = json.dumps(wynik, ensure_ascii=False, indent=2)
    if metryka:
        os.makedirs(os.path.dirname(metryka), exist_ok=True)
        with open(metryka, "w", encoding="utf-8") as f:
            f.write(tekst + "\n")
    print(tekst)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Rozbiór nagłówków aktów prawa miejscowego.")
    p.add_argument("katalog", help="katalog z plikami .txt")
    p.add_argument("--metryka", help="plik JSON z wynikiem pomiaru")
    p.add_argument("--wyjscie", help="plik JSONL z rozebranymi nagłówkami")
    a = p.parse_args(argv)
    return _bieg(a.katalog, a.metryka, a.wyjscie)


if __name__ == "__main__":
    sys.exit(main())
