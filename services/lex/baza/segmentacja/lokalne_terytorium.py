"""Przypięcie aktu prawa miejscowego do jednostki podziału terytorialnego.

Źródłem drzewa jest rejestr TERC z GUS (`TERC_Urzedowy_*.csv` w katalogu biegów).
Z nazwy organu wydającego wyprowadzana jest jednostka samorządu: gmina, powiat albo
województwo. Nazwy odmienione dopasowywane są porównaniem przedrostków wyraz po wyrazie.

Niejednoznaczność rozstrzygana jest województwem publikatora oraz rodzajem gminy
wynikającym z nazwy organu. Czego nie da się rozstrzygnąć, trafia do kolejki ręcznej —
nic nie jest zgadywane.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import dataclasses
import glob
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lokalne_naglowek import bez_znakow

KORZEN_PROJEKTU = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN_PROJEKTU / "baza" / "miejsca.py")
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)
# Rejestry GUS to dane odniesienia, nie dokumenty prawa — w bibliotece nie stoją.
# Leżą w katalogu biegów; gdy ich nie ma, pobiera się je od nowa z GUS.
KATALOG_TERYT = str(_miejsca.roboczy("teryt"))

RODZAJE_GMIN = {"1": "gmina miejska", "2": "gmina wiejska", "3": "gmina miejsko-wiejska"}

# Rodzaje gminy, na które wskazuje nazwa organu. Zawężenie, nie rozstrzygnięcie.
WSKAZANIE_RODZAJU = {
    "gminy": {"2", "3"},
    "miejskiej": {"1", "3"},
    "miasta": {"1", "3"},
    "miasta i gminy": {"3"},
    "gminy i miasta": {"3"},
    "miejskiej w": {"1", "3"},
}

# Wzorce nazwy organu. Grupa „nazwa” niesie nazwę jednostki, grupa „okr” określenie rodzaju.
WZORCE_GMINA = [
    re.compile(r"^RAD[YA]\s+(?P<okr>MIASTA\s+I\s+GMINY|GMINY\s+I\s+MIASTA|MIEJSKIEJ|MIASTA|GMINY)"
               r"\s+(?:W(?:E)?\s+)?(?P<nazwa>.+)$", re.IGNORECASE),
    re.compile(r"^(?:WÓJT[A]?|BURMISTRZ[A]?|PREZYDENT[A]?)\s+"
               r"(?P<okr>MIASTA\s+I\s+GMINY|GMINY\s+I\s+MIASTA|MIASTA|GMINY)?"
               r"\s*(?:W(?:E)?\s+)?(?P<nazwa>.+)$", re.IGNORECASE),
    re.compile(r"^ZARZĄD[U]?\s+(?P<okr>MIASTA|GMINY)\s+(?:W(?:E)?\s+)?(?P<nazwa>.+)$", re.IGNORECASE),
]
WZORCE_POWIAT = [
    re.compile(r"^(?:RAD[YA]|ZARZĄD[U]?|STAROSTA)\s+POWIATU\s+(?:W(?:E)?\s+)?(?P<nazwa>.+)$", re.IGNORECASE),
    re.compile(r"^STAROST[YA]\s+(?P<nazwa>.+)$", re.IGNORECASE),
]
WZORCE_WOJEWODZTWO = [
    re.compile(r"^WOJEWOD[YA]\s+(?P<nazwa>.+)$", re.IGNORECASE),
    re.compile(r"^MARSZAŁ(?:KA|EK)\s+WOJEWÓDZTWA\s+(?P<nazwa>.+)$", re.IGNORECASE),
    re.compile(r"^(?:SEJMIK[U]?|ZARZĄD[U]?)\s+WOJEWÓDZTWA\s+(?P<nazwa>.+)$", re.IGNORECASE),
]

# Organy bez własnego obszaru w podziale terytorialnym — od razu do kolejki ręcznej.
ORGANY_POZA_SAMORZADEM = re.compile(
    r"^(?:KOMISARZA\s+WYBORCZEGO|DYREKTORA|PREZESA|REGIONALNEJ\s+IZBY|"
    r"PAŃSTWOWEGO|NACZELNIKA|KOMENDANTA|MINISTRA)\b",
    re.IGNORECASE,
)

ZBEDNE_KONCOWKI = re.compile(r"\s+(?:I|II|III|IV|V)$")
# Wtręty w nazwie jednostki, których rejestr TERC nie zna.
ZBEDNE_WYRAZY = re.compile(
    r"\b(?:UZDROWISKOWEJ|UZDROWISKOWEGO|STOŁECZNEGO|STOŁECZNEJ|STOŁECZNE|STOLECZNEGO)\b",
    re.IGNORECASE)
# Nazwa powiatu bywa podana siedzibą („RADY POWIATU W PIŃCZOWIE”), a rejestr zna
# przymiotnik („pińczowski”). Porównywane są rdzenie po odcięciu tych końcówek.
KONCOWKA_PRZYMIOTNIKA = re.compile(r"(?:owsk|sk|ck|dzk)i$")
# „e” ruchome: Połaniec -> Połańcu, Bolesławiec -> Bolesławcu.
E_RUCHOME = re.compile(r"(i?)e([ckł])$")
# Odmiana nieregularna, ktorej porownanie przedrostkiem nie zniesie: miejscownik
# „w Nowym MIEŚCIE nad Pilica" wobec mianownika rejestru „Nowe MIASTO nad Pilica"
# ma wspolny przedrostek dlugosci 2 przy progu 4.
ODMIANA_NIEREGULARNA = {
    "miescie": "miasto",
    "miescia": "miasto",
    "miastem": "miasto",
    "wsi": "wies",
}


@dataclasses.dataclass
class Jednostka:
    """Węzeł drzewa terytorialnego z rejestru TERC."""

    teryt: str
    poziom: str            # wojewodztwo | powiat | gmina
    nazwa: str
    rodzaj_kod: str | None
    rodzaj: str | None
    woj: str
    pow: str | None
    gmi: str | None
    rodzic_teryt: str | None


@dataclasses.dataclass
class Przypiecie:
    """Wynik przypięcia aktu do terytorium."""

    poziom: str | None = None
    teryt: str | None = None
    nazwa: str | None = None
    wojewodztwo_teryt: str | None = None
    powiat_teryt: str | None = None
    powod_kolejki: str | None = None

    @property
    def przypiety(self) -> bool:
        return self.teryt is not None


def _warianty(nazwa: str) -> list[tuple[str, ...]]:
    """Klucz nazwy, jego odmiana z „e” ruchomym i postać po odmianie nieregularnej."""
    podstawa = _klucz(nazwa)
    wyn = [podstawa]
    ruchome = tuple(E_RUCHOME.sub(r"\1\2", w) for w in podstawa)
    if ruchome != podstawa:
        wyn.append(ruchome)
    for wariant in list(wyn):
        mianownik = tuple(ODMIANA_NIEREGULARNA.get(w, w) for w in wariant)
        if mianownik != wariant:
            wyn.append(mianownik)
    return wyn


def _klucz(nazwa: str) -> tuple[str, ...]:
    """Ciąg wyrazów nazwy bez znaków diakrytycznych, do porównania przedrostkami."""
    czysty = bez_znakow(nazwa)
    czysty = re.sub(r"[^\w\s-]", " ", czysty)
    return tuple(w for w in re.split(r"[\s-]+", czysty) if w)


def _zgodne(pytanie: tuple[str, ...], wzorzec: tuple[str, ...]) -> int | None:
    """Miara zgodności odmienionej nazwy z nazwą z rejestru; None, gdy niezgodne.

    Porównanie wyraz po wyrazie: wspólny przedrostek musi objąć nazwę z rejestru
    bez dwóch końcowych liter. Zwraca łączną długość wspólnych przedrostków.
    """
    if len(pytanie) != len(wzorzec):
        return None
    suma = 0
    for p, w in zip(pytanie, wzorzec, strict=True):
        wspolny = 0
        for a, b in zip(p, w, strict=False):
            if a != b:
                break
            wspolny += 1
        prog = max(3, len(w) - 2)
        if wspolny < prog or abs(len(p) - len(w)) > 4:
            return None
        suma += wspolny + (10 if p == w else 0)
    return suma


class DrzewoTerytorialne:
    """Drzewo jednostek podziału terytorialnego wczytane z rejestru TERC."""

    def __init__(self, sciezka_terc: str):
        self.sciezka = sciezka_terc
        self.jednostki: dict[str, Jednostka] = {}
        self.wojewodztwa: dict[str, Jednostka] = {}
        self._wg_woj: dict[str, dict[str, list[Jednostka]]] = {}
        self._wczytaj()

    def _wczytaj(self) -> None:
        with open(self.sciezka, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                woj, pw, gm = r["WOJ"].strip(), r["POW"].strip(), r["GMI"].strip()
                rodz, nazwa = r["RODZ"].strip(), r["NAZWA"].strip()
                dodatek = r["NAZWA_DOD"].strip()
                if not woj:
                    continue
                if not pw:
                    poziom, teryt, rodzic = "wojewodztwo", woj, None
                elif not gm:
                    poziom, teryt, rodzic = "powiat", woj + pw, woj
                elif rodz in RODZAJE_GMIN:
                    poziom, teryt, rodzic = "gmina", woj + pw + gm + rodz, woj + pw
                else:
                    continue  # miasto i obszar wiejski w gminie miejsko-wiejskiej
                j = Jednostka(teryt, poziom, nazwa, rodz or None, dodatek or None,
                              woj, pw or None, gm or None, rodzic)
                self.jednostki[teryt] = j
                if poziom == "wojewodztwo":
                    self.wojewodztwa[bez_znakow(nazwa)] = j
                self._wg_woj.setdefault(woj, {}).setdefault(poziom, []).append(j)

    def _szukaj(self, woj: str, poziom: str, nazwa: str,
                rodzaje: set[str] | None = None) -> tuple[Jednostka | None, str | None]:
        klucze = _warianty(nazwa)
        trafienia: list[tuple[int, Jednostka]] = []
        for j in self._wg_woj.get(woj, {}).get(poziom, []):
            if rodzaje and j.rodzaj_kod not in rodzaje:
                continue
            miary = [_zgodne(k, w) for k in klucze for w in _warianty(j.nazwa)]
            miary = [m for m in miary if m is not None]
            if miary:
                trafienia.append((max(miary), j))
        if not trafienia:
            return None, "nazwa nieznaleziona w rejestrze TERC"
        najlepsza = max(m for m, _ in trafienia)
        czolo = [j for m, j in trafienia if m == najlepsza]
        if len({j.teryt for j in czolo}) > 1:
            return None, "nazwa niejednoznaczna w województwie: " + ", ".join(
                f"{j.nazwa} ({j.teryt})" for j in czolo)
        return czolo[0], None

    def _szukaj_po_siedzibie(self, woj: str, nazwa: str) -> tuple[Jednostka | None, str | None]:
        """Powiat wskazany nazwą siedziby: porównanie rdzeni nazwy i przymiotnika."""
        rdzen_pyt = "".join(_klucz(nazwa))
        trafienia = []
        for j in self._wg_woj.get(woj, {}).get("powiat", []):
            rdzen = KONCOWKA_PRZYMIOTNIKA.sub("", "".join(_klucz(j.nazwa)))
            if len(rdzen) < 4:
                continue
            wspolny = 0
            for a, b in zip(rdzen_pyt, rdzen, strict=False):
                if a != b:
                    break
                wspolny += 1
            if wspolny >= max(4, len(rdzen) - 1):
                trafienia.append((wspolny, j))
        if not trafienia:
            return None, "nazwa nieznaleziona w rejestrze TERC"
        najlepsza = max(m for m, _ in trafienia)
        czolo = [j for m, j in trafienia if m == najlepsza]
        if len({j.teryt for j in czolo}) > 1:
            return None, "siedziba niejednoznaczna w województwie"
        return czolo[0], None

    def przypnij(self, organ: str | None, wojewodztwo: str | None) -> Przypiecie:
        """Przypina akt do jednostki terytorialnej na podstawie nazwy organu."""
        if not organ:
            return Przypiecie(powod_kolejki="brak nazwy organu")
        if not wojewodztwo:
            return Przypiecie(powod_kolejki="brak województwa publikatora")
        woj_jedn = self.wojewodztwa.get(bez_znakow(wojewodztwo))
        if not woj_jedn:
            return Przypiecie(powod_kolejki=f"nieznane województwo: {wojewodztwo}")

        czysty = re.sub(r"\s+", " ", ZBEDNE_WYRAZY.sub(" ", organ)).strip(" .,")
        czysty = ZBEDNE_KONCOWKI.sub("", czysty)
        if ORGANY_POZA_SAMORZADEM.match(czysty):
            return Przypiecie(powod_kolejki="organ spoza samorządu terytorialnego")

        for wzorzec in WZORCE_WOJEWODZTWO:
            if wzorzec.match(czysty):
                return Przypiecie("wojewodztwo", woj_jedn.teryt, woj_jedn.nazwa,
                                  woj_jedn.teryt)

        for wzorzec in WZORCE_GMINA:
            t = wzorzec.match(czysty)
            if not t:
                continue
            okr = (t.group("okr") or "gminy").lower()
            rodzaje = WSKAZANIE_RODZAJU.get(re.sub(r"\s+", " ", okr))
            j, powod = self._szukaj(woj_jedn.woj, "gmina", t.group("nazwa"), rodzaje)
            if j is None and rodzaje:
                j, powod = self._szukaj(woj_jedn.woj, "gmina", t.group("nazwa"))
            if j is None:
                return Przypiecie(powod_kolejki=f"gmina: {powod}")
            return Przypiecie("gmina", j.teryt, j.nazwa, woj_jedn.teryt, j.rodzic_teryt)

        for wzorzec in WZORCE_POWIAT:
            t = wzorzec.match(czysty)
            if not t:
                continue
            nazwa = re.sub(r"^POWIATU\s+(?:W(?:E)?\s+)?", "", t.group("nazwa"), flags=re.IGNORECASE)
            j, powod = self._szukaj(woj_jedn.woj, "powiat", nazwa)
            if j is None:
                j, powod = self._szukaj_po_siedzibie(woj_jedn.woj, nazwa)
            if j is None:
                return Przypiecie(powod_kolejki=f"powiat: {powod}")
            return Przypiecie("powiat", j.teryt, j.nazwa, woj_jedn.teryt, j.teryt)

        return Przypiecie(powod_kolejki="nazwa organu nierozpoznana")


def domyslny_terc() -> str:
    pliki = sorted(glob.glob(os.path.join(KATALOG_TERYT, "TERC_Urzedowy_*.csv")))
    if not pliki:
        raise FileNotFoundError(f"brak rejestru TERC w {KATALOG_TERYT}")
    return pliki[-1]


def _bieg(naglowki: str, terc: str, metryka: str | None, kolejka: str | None) -> int:
    drzewo = DrzewoTerytorialne(terc)
    licznik = {"akty": 0, "przypiete": 0}
    wg_poziomu: dict[str, int] = {}
    powody: dict[str, int] = {}
    with contextlib.ExitStack() as stos:
        strumien = stos.enter_context(open(kolejka, "w", encoding="utf-8")) if kolejka else None
        for wiersz in stos.enter_context(open(naglowki, encoding="utf-8")):
            rekord = json.loads(wiersz)
            p = drzewo.przypnij(rekord.get("organ"), rekord.get("wojewodztwo"))
            licznik["akty"] += 1
            if p.przypiety:
                licznik["przypiete"] += 1
                wg_poziomu[p.poziom] = wg_poziomu.get(p.poziom, 0) + 1
            else:
                haslo = (p.powod_kolejki or "?").split(":")[0]
                powody[haslo] = powody.get(haslo, 0) + 1
                if strumien:
                    strumien.write(json.dumps({
                        "klucz": rekord.get("klucz"),
                        "wojewodztwo": rekord.get("wojewodztwo"),
                        "organ": rekord.get("organ"),
                        "powod": p.powod_kolejki,
                    }, ensure_ascii=False) + "\n")

    gminy = wg_poziomu.get("gmina", 0)
    wynik = {
        "pomiar": "przypięcie aktu prawa miejscowego do terytorium",
        "rejestr_teryt": os.path.basename(terc),
        "akty": licznik["akty"],
        "przypiete": licznik["przypiete"],
        "procent_przypietych": round(100.0 * licznik["przypiete"] / licznik["akty"], 2)
        if licznik["akty"] else 0.0,
        "procent_z_gmina": round(100.0 * gminy / licznik["akty"], 2) if licznik["akty"] else 0.0,
        "wg_poziomu": wg_poziomu,
        "kolejka_reczna_wg_powodu": dict(sorted(powody.items(), key=lambda p: -p[1])),
    }
    tekst = json.dumps(wynik, ensure_ascii=False, indent=2)
    if metryka:
        os.makedirs(os.path.dirname(metryka), exist_ok=True)
        with open(metryka, "w", encoding="utf-8") as f:
            f.write(tekst + "\n")
    print(tekst)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Przypięcie aktów prawa miejscowego do terytorium.")
    p.add_argument("naglowki", help="plik JSONL z rozebranymi nagłówkami")
    p.add_argument("--terc", default=None, help="plik CSV rejestru TERC")
    p.add_argument("--metryka", help="plik JSON z wynikiem pomiaru")
    p.add_argument("--kolejka", help="plik JSONL z aktami do rozstrzygnięcia ręcznego")
    a = p.parse_args(argv)
    return _bieg(a.naglowki, a.terc or domyslny_terc(), a.metryka, a.kolejka)


if __name__ == "__main__":
    sys.exit(main())
