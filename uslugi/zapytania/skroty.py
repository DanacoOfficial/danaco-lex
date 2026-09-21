#!/usr/bin/env python3
"""Rozwiązywanie skrótu aktu z zapytania prawnika — „ppsa" → `DU/2002/1270`.

Po co
-----
Tor dosłowny pytał wprost `akty.akt.skrot = %(skrot)s`, a rozbiór podawał mu to,
co prawnik napisał — czyli zwykle małymi literami. `akty.akt` trzyma **964**
skróty w postaci kodowej (`PPSA`, `KRIO`, `PrUpadł`), więc porównanie
rozstrzygało się na wielkości liter: małymi literami rozwiązywało się **15**
skrótów — dokładnie te, które `rozbior.SKROTY` miał wpisane na sztywno.
Pozostałe **949** nie rozwiązywały się w ogóle, a zapytanie adresowane spadało
po cichu na tor wektorowy i oddawało cudzy przepis: „art. 145 ppsa" wracało jako
„art. 145 ustawy o pomocy społecznej". Dla prawnika to nie jest gorszy wynik,
tylko wynik wprowadzający w błąd.

Reguła
------
Skrót z zapytania sprowadzamy do **klucza porównawczego** (`klucz`): małe litery,
bez znaków diakrytycznych, bez kropek, spacji i łączników. „PrSpółdz",
„prspoldz" i „Pr. Spółdz." dają ten sam klucz. Na 964 skrótach `akty.akt`
normalizacja nie daje ani jednej kolizji (sprawdzone 15.09.2026), więc klucz
jest tożsamością.

Rozwiązanie zwraca **ELI**, nie skrót: dopiero ELI jednoznacznie wskazuje akt
w bazie. Tor dosłowny pyta potem po `a.eli`, a nie po `a.skrot` — inaczej
poprawka imienników (niżej) nie miałaby jak zadziałać, bo poprawiony akt skrótu
w kolumnie `skrot` w ogóle nie nosi.

Źródła, w kolejności pierwszeństwa
----------------------------------
1. `baza/dane-posrednie/skroty-v3/poprawka-skrotow.jsonl` — warstwa poprawki imienników
   z `baza/segmentacja/rozwiazywanie_skrotow_v3.py`. Prostuje skróty przypięte do
   aktu-imiennika ze złego roku: `KKW` do Kodeksu karnego wykonawczego
   z **1969 r.** (uchylonego w 1998 r.) zamiast z 1997 r., `PrTel` i `RegSN`
   podobnie. Poprawka wygrywa z `akty.akt`, bo `akty.akt` niesie właśnie ten
   błąd.
2. `akty.akt.skrot` — 964 skróty aktów wczytanych do bazy. Skład rozstrzyga,
   co w ogóle jest do pokazania.
3. plik `skrot-eli.json` z katalogu roboczego — 287 par ze skróconego wykazu;
   dokłada 137 kluczy, których `akty.akt` nie ma: alias `KRO` obok kodowego
   `KRIO` oraz wersalikowe postaci pełnych nazw
   (`PRAWO-O-POSTEPOWANIU-PRZED-SADAMI-ADMINISTRACYJNYMI`), dzięki czemu
   rozwiązuje się też „art. 145 prawo o postępowaniu przed sądami
   administracyjnymi".
4. `akty.akt.nazwa_potoczna` **aktów mających skrót** — „Kodeks cywilny",
   „Prawo bankowe". Tylko tych 964, nie całych 144 776: nazwa potoczna aktu bez
   skrótu nie jest tożsamością i zlewałaby się z setkami imienników.
5. `ALIASY` — ręczna tablica postaci, którymi prawnik posługuje się w piśmie,
   a które nie są kodem z bazy (`OrdPod` wobec `OP`, `UoDO` wobec `UoODO`).
   Każda pozycja wskazuje **skrót kodowy z bazy**, nie ELI, żeby przy zmianie
   składu alias nie osierociał cichym wskazaniem na nieistniejący akt.

`POZA_KORPUSEM` to osobna rzecz: skróty, które prawnik pisze, a których w
korpusie DU/MP nie ma i być nie może (RODO jest rozporządzeniem unijnym).
Usługa mówi o tym wprost, zamiast oddawać przypadkowy akt z toru wektorowego.
"""
from __future__ import annotations

import json
import re
import sys
import threading
import unicodedata
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne

# Warstwa wersjonowana w repozytorium jest źródłem pierwszego wyboru: od tego pliku
# zależy, czy `KKW` rozwiąże się na kodeks z 1997 r., czy na uchylony z 1969 r. Gdy go
# brak, usługa działa dalej i cicho podaje akt-imiennik — dlatego nie może leżeć poza
# repozytorium. Kopia robocza zostaje jako zapas dla biegów, które ją odtwarzają.
POPRAWKA_SKROTOW_REPO = (wspolne.KORZEN / "baza" / "segmentacja" / "skroty"
                         / "poprawka-skrotow.jsonl")
POPRAWKA_SKROTOW_ROBOCZA = (wspolne.KORZEN / "baza" / "dane-posrednie" / "skroty-v3"
                            / "poprawka-skrotow.jsonl")
POPRAWKA_SKROTOW = (POPRAWKA_SKROTOW_REPO if POPRAWKA_SKROTOW_REPO.exists()
                    else POPRAWKA_SKROTOW_ROBOCZA)

# Postaci z pism procesowych, których `akty.akt.skrot` nie zna pod tą nazwą.
# Wartością jest skrót kodowy z bazy — sprawdzany przy wczytaniu, więc alias
# wskazujący na skrót, którego w składzie nie ma, sam się wyłącza.
ALIASY = {
    "kro": "KRIO",            # Kodeks rodzinny i opiekuńczy
    "krio": "KRIO",
    "ordpod": "OP",           # Ordynacja podatkowa
    "ordynacjapodatkowa": "OP",
    "uodo": "UoODO",          # ustawa o ochronie danych osobowych z 2018 r.
    "uoodo": "UoODO",
    "prupad": "PrUpadł",      # Prawo upadłościowe
    "prupadl": "PrUpadł",
    "prspoldz": "PrSpoldz",   # Prawo spółdzielcze
    "kpw": "KPSW",            # Kodeks postępowania w sprawach o wykroczenia
    "kpsw": "KPSW",
    "ppsa": "PPSA",
    "prbank": "PrBank",
    "prbud": "PrBud",
    "pzp": "PZP",             # Prawo zamówień publicznych
    "prd": "PrRD",            # Prawo o ruchu drogowym
    "prrd": "PrRD",
    "usp": "USP",             # Prawo o ustroju sądów powszechnych
    "psa": "USA",             # Prawo o ustroju sądów administracyjnych
    "konstytucjarp": "Konst. RP",
    "konstytucja": "Konst. RP",
    "konstytucjarzeczypospolitejpolskiej": "Konst. RP",
    "ustawazasadnicza": "Konst. RP",
}

# Skróty, które prawnik pisze, a których korpus DU/MP nie zawiera. Zapytanie
# nimi adresowane nie ma prawa wrócić z innym aktem bez ostrzeżenia.
POZA_KORPUSEM = {
    "rodo": "rozporządzenie (UE) 2016/679 — akt prawa Unii, poza korpusem DU/MP",
    "gdpr": "rozporządzenie (UE) 2016/679 — akt prawa Unii, poza korpusem DU/MP",
    "tfue": "Traktat o funkcjonowaniu Unii Europejskiej — poza korpusem DU/MP",
    "tue": "Traktat o Unii Europejskiej — poza korpusem DU/MP",
}

# `ł` jako jedyna polska litera nie rozkłada się w NFKD na literę i znak łączony.
BEZ_OGONKOW = str.maketrans({"ł": "l", "Ł": "L"})
RX_NIEZNAK = re.compile(r"[^a-z0-9]+")
RX_SLOWA = re.compile(r"[a-z0-9]+")

# Rozbiór podaje słownikowi frazę tak, jak napisał ją prawnik — w przypadku
# zależnym („art. 1 ustawy o Policji", „art. 32 Konstytucji RP"). Klucz sam z
# siebie tego nie znosi: `ustawyopolicji` nie jest `opolicji`, więc zapytanie
# adresowane spadało na tor wektorowy. Warstwa rdzeni sprowadza odmienione
# słowa do mianownika, zanim powstanie klucz.
RDZENIE = {
    "ustawy": "ustawa", "ustawie": "ustawa", "ustawe": "ustawa",
    "ustawa": "ustawa", "ustawy_": "ustawa", "ustaw": "ustawa",
    "kodeksu": "kodeks", "kodeksie": "kodeks", "kodeksem": "kodeks",
    "konstytucji": "konstytucja", "konstytucje": "konstytucja",
    "konstytucja": "konstytucja",
    "rozporzadzenia": "rozporzadzenie", "rozporzadzeniu": "rozporzadzenie",
    "rozporzadzeniem": "rozporzadzenie",
    "prawa": "prawo", "prawie": "prawo", "prawem": "prawo",
    "ordynacji": "ordynacja", "ordynacje": "ordynacja",
    "dekretu": "dekret", "dekretem": "dekret",
    "uchwaly": "uchwala", "uchwale": "uchwala",
    "postepowania": "postepowanie", "postepowaniu": "postepowanie",
}

# Wyrazy rodzajowe, które prawnik dopisuje przed nazwą własną aktu, a których
# nazwa potoczna w składzie nie nosi: „ustawy o Policji" wobec „o Policji".
RODZAJOWE = {"ustawa", "rozporzadzenie", "dekret", "uchwala", "obwieszczenie"}

# Końcówki odmiany, odcinane przy budowie postaci obciętej. Odcięcie jest
# pewniejsze od sprowadzania do mianownika: „prawo bankowe" i „prawa bankowego"
# różnią się rodzajem przymiotnika, więc żadna jedna postać mianownikowa obu nie
# obejmie, a wspólny trzon `prawobankow` obejmuje.
KONCOWKI = ("iego", "ego", "emu", "ymi", "imi", "ych", "ich", "iej", "ej",
            "ym", "im", "ie", "ach", "om", "a", "e", "y", "i", "u")
DL_TRZONU = 4


def klucz(skrot: str | None) -> str:
    """Klucz porównawczy skrótu: małe litery, bez diakrytyków i bez interpunkcji.

    „k.p.c.", „KPC", „kpc" → `kpc`; „PrSpółdz", „Pr. Spoldz." → `prspoldz`.
    """
    if not skrot:
        return ""
    rozlozony = unicodedata.normalize("NFKD", skrot.translate(BEZ_OGONKOW))
    bez_znakow = "".join(z for z in rozlozony if not unicodedata.combining(z))
    return RX_NIEZNAK.sub("", bez_znakow.lower())


def _rdzen_slowa(slowo: str) -> str:
    return RDZENIE.get(slowo, slowo)


def _trzon_slowa(slowo: str) -> str:
    slowo = RDZENIE.get(slowo, slowo)
    for koncowka in KONCOWKI:
        if len(slowo) - len(koncowka) >= DL_TRZONU and slowo.endswith(koncowka):
            return slowo[: -len(koncowka)]
    return slowo


def warianty(fraza: str | None) -> list[str]:
    """Klucze, pod którymi warto szukać frazy: dosłowny, rdzeniowy, bez rodzajowego.

    „ustawy o Policji" → `ustawyopolicji`, `ustawaopolicji`, `ustawopolicj`,
    `opolicji`, `opolicj`.
    Kolejność jest kolejnością pewności — pierwszy trafiony rozstrzyga.
    """
    if not fraza:
        return []
    rozlozony = unicodedata.normalize("NFKD", fraza.translate(BEZ_OGONKOW))
    bez_znakow = "".join(z for z in rozlozony if not unicodedata.combining(z))
    slowa = RX_SLOWA.findall(bez_znakow.lower())
    if not slowa:
        return []
    rdzenie = [_rdzen_slowa(s) for s in slowa]
    trzony = [_trzon_slowa(s) for s in slowa]
    kolejne = ["".join(slowa), "".join(rdzenie), "".join(trzony)]
    if len(rdzenie) > 1 and rdzenie[0] in RODZAJOWE:
        kolejne.append("".join(rdzenie[1:]))
        kolejne.append("".join(trzony[1:]))
    wynik = []
    for k in kolejne:
        if k and k not in wynik:
            wynik.append(k)
    return wynik


@dataclass(frozen=True)
class Rozwiazanie:
    """Do czego rozwiązał się skrót z zapytania."""

    eli: str | None
    skrot: str | None          # postać kodowa z `akty.akt.skrot`, gdy akt ją nosi
    droga: str                 # którym źródłem — do dziennika i do uwag odpowiedzi
    powod: str | None = None   # gdy `eli` jest puste: dlaczego


class Slownik:
    """Skrót → ELI. Wczytywany leniwie, raz na proces usługi.

    Rozmiar całości to 964 wiersze z bazy i dwa pliki po kilkanaście kilobajtów,
    więc wczytanie mieści się w rozgrzewce i nie dotyka budżetu rozdz. 13.1 —
    samo rozwiązanie jest odczytem ze słownika w pamięci.
    """

    def __init__(self) -> None:
        self._po_kluczu: dict[str, tuple[str, str | None]] = {}
        self._po_rdzeniu: dict[str, tuple[str, str | None]] = {}
        self._w_mocy: dict[str, bool] = {}
        self._alias_klucza: dict[str, str] = {}
        self._poprawionych = 0
        self._zrodla: dict[str, int] = {}
        self._zamek = threading.Lock()
        self._wczytany = False

    # — wczytanie —

    def _wczytaj(self) -> None:
        if self._wczytany:
            return
        with self._zamek:
            if self._wczytany:
                return
            po_skrocie: dict[str, str] = {}       # skrót kodowy → ELI
            nazwy: list[tuple[str, str]] = []     # nazwa potoczna → skrót kodowy
            bez_skrotu: list[tuple[str, str]] = []  # nazwa potoczna → ELI, akt bez skrótu
            zrodla: dict[str, int] = {}

            if wspolne.tryb() == "postgresql":
                w = wspolne.schemat
                for x in wspolne.postgres().pytaj(
                    f"SELECT skrot, eli, nazwa_potoczna, w_mocy FROM {w('akty')}.akt "
                    f"WHERE skrot IS NOT NULL OR nazwa_potoczna IS NOT NULL"
                ):
                    self._w_mocy[x["eli"]] = bool(x["w_mocy"])
                    if x["skrot"]:
                        po_skrocie[x["skrot"]] = x["eli"]
                        if x["nazwa_potoczna"]:
                            nazwy.append((x["nazwa_potoczna"], x["skrot"]))
                    elif x["nazwa_potoczna"]:
                        bez_skrotu.append((x["nazwa_potoczna"], x["eli"]))
                zrodla["akty.akt"] = len(po_skrocie)

            # Wykaz skrócony dokłada aliasy i wersalikowe postaci pełnych nazw.
            z_wykazu = 0
            if wspolne.P_SKROT_ELI.exists():
                for skrot, eli in (wspolne.wczytaj_json(wspolne.P_SKROT_ELI, {}) or {}).items():
                    if eli and skrot not in po_skrocie:
                        po_skrocie[skrot] = eli
                        z_wykazu += 1
            zrodla["skrot-eli"] = z_wykazu

            # Warstwa poprawki imienników v3 — prostuje ELI, nie dokłada skrótów.
            poprawionych = 0
            if POPRAWKA_SKROTOW.exists():
                for linia in POPRAWKA_SKROTOW.read_text(encoding="utf-8").splitlines():
                    if not linia.strip():
                        continue
                    try:
                        r = json.loads(linia)
                    except ValueError:
                        continue
                    s, e = r.get("skrot"), r.get("eli")
                    if s and e and po_skrocie.get(s) not in (None, e):
                        po_skrocie[s] = e
                        poprawionych += 1
            self._poprawionych = poprawionych
            zrodla["poprawka-v3"] = poprawionych

            for skrot, eli in po_skrocie.items():
                k = klucz(skrot)
                if k and k not in self._po_kluczu:
                    self._po_kluczu[k] = (eli, skrot)

            # Nazwa potoczna tylko aktów ze skrótem i tylko wtedy, gdy klucz
            # jest wolny — skrót ma pierwszeństwo przed nazwą. ELI bierzemy
            # **po poprawce**, inaczej „kodeks karny wykonawczy" prowadziłby do
            # aktu z 1969 r., którego poprawka właśnie odsunęła.
            z_nazw = 0
            for nazwa, kod in nazwy:
                k = klucz(nazwa)
                eli = po_skrocie.get(kod)
                if k and eli and k not in self._po_kluczu:
                    self._po_kluczu[k] = (eli, kod)
                    z_nazw += 1
            zrodla["nazwa-potoczna"] = z_nazw

            # Skrót nosi 995 aktów ze 155 039. Pozostałe prawnik powołuje nazwą
            # („ustawa o świadczeniach rodzinnych"), a tor dosłowny ich nie znał:
            # w aktach w mocy bez skrótu leży 343 647 jednostek. Nazwa potoczna
            # aktu bez skrótu wchodzi więc do słownika, ale na najniższym
            # pierwszeństwie i tylko wtedy, gdy wskazuje jeden akt — spór
            # rozstrzyga moc obowiązująca, a spór nierozstrzygnięty odpada.
            kandydaci: dict[str, set[str]] = {}
            for nazwa, eli in bez_skrotu:
                k = klucz(nazwa)
                if k and k not in self._po_kluczu:
                    kandydaci.setdefault(k, set()).add(eli)
            z_nazw_bez_skrotu = 0
            for k, elie in kandydaci.items():
                if len(elie) > 1:
                    elie = {e for e in elie if self._w_mocy.get(e)}
                if len(elie) != 1:
                    continue
                self._po_kluczu[k] = (next(iter(elie)), None)
                z_nazw_bez_skrotu += 1
            zrodla["nazwa-bez-skrotu"] = z_nazw_bez_skrotu

            frazy_bez_skrotu = [
                (nazwa, (eli, None)) for nazwa, eli in bez_skrotu
                if klucz(nazwa) in self._po_kluczu
                and self._po_kluczu[klucz(nazwa)][0] == eli
            ]

            # Indeks rdzeniowy powstaje z gotowego `_po_kluczu`, więc dziedziczy
            # jego pierwszeństwo źródeł. Klucz rdzeniowy wskazujący na dwa różne
            # akty jest odrzucany: lepiej nie rozwiązać, niż rozwiązać na chybił
            # trafił.
            sporne: set[str] = set()
            frazy: list[tuple[str, tuple[str, str | None]]] = [
                (skrot, (eli, skrot)) for skrot, eli in po_skrocie.items()
            ]
            frazy += [
                (nazwa, (po_skrocie[kod], kod))
                for nazwa, kod in nazwy
                if kod in po_skrocie
            ]
            frazy += frazy_bez_skrotu
            for fraza, wpis in frazy:
                for r in warianty(fraza)[1:]:
                    if r in self._po_kluczu or r in sporne:
                        continue
                    stary = self._po_rdzeniu.get(r)
                    if stary is None:
                        self._po_rdzeniu[r] = wpis
                    elif stary[0] != wpis[0]:
                        # Spór dwóch imienników rozstrzyga moc obowiązująca:
                        # „ordynacji podatkowej" to ta z 1997 r., nie uchylona
                        # z 1934 r. Gdy obie są w mocy albo żadna nie jest,
                        # klucz odpada.
                        nowy_w_mocy = self._w_mocy.get(wpis[0], False)
                        stary_w_mocy = self._w_mocy.get(stary[0], False)
                        if nowy_w_mocy and not stary_w_mocy:
                            self._po_rdzeniu[r] = wpis
                        elif stary_w_mocy and not nowy_w_mocy:
                            pass
                        else:
                            del self._po_rdzeniu[r]
                            sporne.add(r)
            zrodla["rdzenie"] = len(self._po_rdzeniu)

            for alias, kod in ALIASY.items():
                cel = klucz(kod)
                if cel in self._po_kluczu:
                    self._alias_klucza[klucz(alias)] = cel
            zrodla["aliasy"] = len(self._alias_klucza)

            self._zrodla = zrodla
            self._wczytany = True

    # — rozwiązanie —

    def rozwiaz(self, skrot: str | None) -> Rozwiazanie | None:
        """Skrót z zapytania → ELI. `None`, gdy nie ma czego rozwiązywać."""
        if not skrot:
            return None
        k = klucz(skrot)
        if not k:
            return None
        if skrot.upper().startswith(("DU/", "MP/")):
            return None  # adres publikacyjny rozstrzyga rozbiór, nie słownik
        self._wczytaj()
        cel = self._alias_klucza.get(k, k)
        wpis = self._po_kluczu.get(cel)
        if wpis:
            eli, kod = wpis
            droga = "alias" if cel != k else "słownik"
            return Rozwiazanie(eli, kod, droga)
        for r in warianty(skrot):
            cel = self._alias_klucza.get(r, r)
            wpis = self._po_kluczu.get(cel) or self._po_rdzeniu.get(cel)
            if wpis:
                return Rozwiazanie(wpis[0], wpis[1], "rdzeń")
        if k in POZA_KORPUSEM:
            return Rozwiazanie(None, None, "poza-korpusem", POZA_KORPUSEM[k])
        return Rozwiazanie(None, None, "nierozpoznany",
                           f"skrót „{skrot}” nie rozwiązuje się do aktu w składzie")

    def stan(self) -> dict:
        self._wczytaj()
        return {
            "kluczy": len(self._po_kluczu),
            "rdzeni": len(self._po_rdzeniu),
            "aliasow": len(self._alias_klucza),
            "poprawek_v3": self._poprawionych,
            # Warstwa poprawki leży w `baza/dane-posrednie/`, poza repozytorium.
            # Gdy jej nie ma, słownik działa dalej, ale trzy skróty (`KKW`,
            # `PrTel`, `RegSN`) wracają do aktu-imiennika ze złego rocznika —
            # i to musi być widać, a nie tylko domyślać się z liczby poprawek.
            "poprawka_dostepna": POPRAWKA_SKROTOW.exists(),
            "zrodla_biblioteka": dict(self._zrodla),
        }


SLOWNIK = Slownik()


def rozwiaz(skrot: str | None) -> Rozwiazanie | None:
    """Skrót aktu → ELI przez słownik procesu."""
    return SLOWNIK.rozwiaz(skrot)


if __name__ == "__main__":
    proby = sys.argv[1:] or [
        "kc", "kpc", "kk", "kpk", "kpa", "ppsa", "ksh", "kro", "kp", "OrdPod",
        "PrBank", "kkw", "kw", "kks", "PrUpad", "PrSpółdz", "UoDO", "RODO",
        "prawo o postępowaniu przed sądami administracyjnymi", "kodeks cywilny",
    ]
    print(json.dumps(SLOWNIK.stan(), ensure_ascii=False))
    for p in proby:
        w = rozwiaz(p)
        print(f"{p!r:58s} → {w}")
