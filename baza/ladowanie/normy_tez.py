#!/usr/bin/env python3
"""Rozbiór normy tezy do jednostek `akty.jednostka` — etap 1 projektu „orzeczenia po normie”.

Po co
-----
Wymaganie Operatora z 15.09.2026: na zapytanie o artykuł przychodzą orzeczenia, których
**norma tezy** (artykuł i akt stojące przed tezą) wskazuje ten artykuł. Liczy się norma,
nie treść tezy. Ten moduł zamienia napis normy („art. 481 § 1 i 2 oraz art. 482 § 1
Kodeksu cywilnego”) na listę przypięć do `akty.jednostka.id`, każde z metodą i dopiskiem.
Nic nie zapisuje do bazy — tylko czyta słowniki. Tabele norm tez to etap 2.

Reguły przeniesione z pomiarowego rozbioru R2
(`kontrola/orzeczenia-po-normie/normy/rozwiaz.py`) i uzupełnione:

* wszystkie człony normy, nie tylko pierwszy (podział przed „art” i po średniku);
* wyliczenia: „§ 1 i 2” zostaje dopiskiem jednego artykułu, a „art. 822 i 361 k.c.” daje
  dwie jednostki (metoda `wyliczenie`); zakres „art. 224–230” bierze pierwszy numer,
  koniec zakresu idzie do dopisku;
* dziedziczenie aktu z sąsiedniego członu (najpierw następne, potem poprzednie) — tylko
  dla członu bez własnego oznaczenia aktu, nigdy dla członu z nierozpoznanym skrótem
  („art. 9 u.x.y. w zw. z art. 6 k.c.” nie da art. 9 KC);
* dopełniacz „Kodeksu/Prawa/Konstytucji/Ordynacji” → mianownik;
* indeks górny „778[1]”, „417^1^”, „477 9 §”, „767⁴”, „(1)”;
* numer bez „art” (Portal: „415 kc”, „158§3 kk”, „24 kc,448kc”) — metoda `numer_bez_art`;
* dopisek „(Dz.U. Nr 88, poz. 553 ze zm.)” w `akt_prawny` → adres ISAP/ELI;
* indeks górny spłaszczony („3989” → 398^9) tylko wtedy, gdy w akcie jest dokładnie
  jedna jednostka o tej postaci spłaszczonej — metoda `splaszczony_indeks`;
* jawny rok aktu („k.k. z 1969 r.”, „ustawy z dnia 17 grudnia 1998 r.”) musi się zgadzać
  z rokiem aktu; akty historyczne tylko przy jawnym zapisie.

Metoda przypięcia
-----------------
Pole `metoda` to `dokladny` albo złączone znakiem „+” składowe heurystyczne, w stałym
porządku `METODY_HEURYSTYCZNE`: `dziedziczony_akt`, `akt_zastepczy` (numer jest dopiero
w drugim z kandydujących aktów), `tytul_z_rokiem`, `slownik_tytulow` (akt tylko
z wierszy `tytuly` słownika jawnego), `numer_bez_art`, `wyliczenie`, `splaszczony_indeks`. Metoda heurystyczna wchodzi do
warstwy 1 dopiero po weryfikacji (próg ≥ 98 % trafnych przypięć — DO POTWIERDZENIA przez
Operatora); rozstrzyga o tym `do_warstwy_1()`.

Po weryfikacji próbki 1 386 przypięć (15.09.2026):

* `obciecie_litery` **wycofana** — 0/118 trafnych, obcięcie litery zawsze wskazuje inny
  przepis niż norma;
* `dziedziczony_akt` (i każde złożenie z nią) — 92,1 % trafnych, poniżej progu: zostaje
  w tabeli z `do_warstwy_1 = false`;
* `wyliczenie` — 98,0 % na styk progu, po poprawce granicy numeru i paragrafu wchodzi;
* pozostałe metody próbki bez błędu.

Słowniki aktów, w jawnej kolejności
-----------------------------------
Dla każdej postaci oznaczenia aktu wyciętej z normy, po kolei:

1. `normy_tez_slownik.tsv`, warstwa `pierwsza` — przypięcia rozstrzygające konflikty
   (Konstytucja RP → DU/1997/483, a nie DU/1921/267 z `akty.akt_oznaczenie`);
2. `baza/dane-posrednie/akt_oznaczenie.tsv` — słownik 8.2 przepisu głównego;
3. `akty.akt_oznaczenie` — postać dokładna;
4. warstwa skrótów po kluczu porównawczym: `akty.akt.skrot` → wiersze `skroty` słownika
   jawnego (`skrot-eli`, `poprawka-v3`) → `akty.akt.nazwa_potoczna` aktów ze skrótem →
   aliasy (`alias-uslugi`). To ten sam porządek, co `uslugi/zapytania/skroty.py`
   z 15.09, zamrożony w pliku;

a gdy rok stoi w normie wprost i żaden kandydat go nie ma — tytuł aktu **z tym rokiem**
wprost z `akty.akt` (droga `tytul-z-rokiem`: „ustawy z dnia 29 grudnia 1993 r. o ochronie
roszczeń pracowniczych” to DU/1994/1, a nie ustawa o tym samym tytule z 2006 r.);
a dopiero gdy żadna postać nie dała aktu z tym numerem — warstwa `tytuly` słownika
jawnego (etap 4: FUS, skarga z 17.06.2004, Karta Nauczyciela, zaopatrzenie
funkcjonariuszy z 18.02.1994, u.o.k.k., u.s.m., kodeksy z 1969 r.). Każdy wiersz
słownika jawnego ma ELI sprawdzany przy wczytaniu w `akty.akt`; wiersz `tytuly`
wskazujący akt bez jednostek jest odrzucany.

Użycie
------
    from normy_tez import Slowniki, rozwiaz_norme
    s = Slowniki.z_bazy()
    w = rozwiaz_norme(s, "art. 822 i 361 k.c.")
    [(p.eli, p.numer_kanon, p.metoda) for p in w.przypiecia]

    python3 baza/ladowanie/normy_tez.py "art. 3989 § 1 k.p.c." "415 kc"
    python3 baza/ladowanie/normy_tez.py --sprawdz-slownik
"""

from __future__ import annotations

import collections
import csv
import html
import json
import os
import re
import sys
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wspolne_89 as W  # noqa: E402

KORZEN = W.KORZEN
SLOWNIK_JAWNY = Path(__file__).with_name("normy_tez_slownik.tsv")
PORTAL_TRESC = KORZEN / "zrodla_biblioteka" / "orzecznictwo" / "portal-ms-tresc"
POWIAZANIA = KORZEN / "zrodla_biblioteka" / "orzecznictwo" / "powiazania"
MAPA_ID = KORZEN / "zrodla_biblioteka" / "orzecznictwo" / "mapa-id-danaco.tsv"
DSN = os.environ.get("LEX_DSN", "host=127.0.0.1 dbname=lex user=lex_budowa")

# --------------------------------------------------------------------------------------
# Założenia robocze do czasu decyzji Operatora. Zapisane jawnie, bo od nich zależy, co
# wejdzie do warstwy 1 — kod etapu 2 i 5 ma je czytać stąd, nie przepisywać.
# --------------------------------------------------------------------------------------
ZALOZENIA_DO_POTWIERDZENIA = (
    "ROZSTRZYGNIĘTE 15.09 (decyzja Operatora „lepiej kiepska teza niż żadna”): do warstwy 1 "
    "wchodzą także tezy z bramka='nie-przeszla' (33 840 tez, 17 032 orzeczeń), z flagą "
    "`kontrola-cytatu` do odróżnienia w wyświetleniu. Zostaje warunek postac='teza' "
    "i duplikat_do IS NULL; autotezy z pismiennictwo.autoteza tylko do_publikacji. "
    "Tezy odfiltrowane zostają w tabelach norm z oznaczeniem.",
    "DO POTWIERDZENIA: norma z teza-yaml jest normą tezy bazy zastanej.",
    "DO POTWIERDZENIA: Portal <references> NIE jest normą tezy (to przepisy całego "
    "orzeczenia); normą tezy Portalu jest wyłącznie <legalBasis>.",
    "DO POTWIERDZENIA: akty historyczne („k.k. z 1969 r.”, „d.k.p.k.”) tylko przy jawnym "
    "zapisie; data orzeczenia nie wybiera aktu.",
    "DO POTWIERDZENIA: metoda heurystyczna rozbioru wchodzi do warstwy 1 tylko, gdy "
    "weryfikacja próby da ≥ 98 % trafnych przypięć.",
    "DO POTWIERDZENIA: warstwa 2 to orzeczenie.przepis_glowny_id; warstwa 3 to "
    "orzecznictwo.powolanie BEZ zrodlo='tekst'.",
    "DO POTWIERDZENIA: w warstwie 1 norma wiodąca (pierwszy człon normy) idzie przed "
    "poboczną.",
    "DO POTWIERDZENIA: skróty „u.o.k.k.”/„uokik” bez roku → ustawa z 16.02.2007 "
    "(DU/2007/331); „art. 8 uokik” w znaczeniu ustawy z 2000 r. da fałszywe przypięcie.",
)

PROG_METODY_HEURYSTYCZNEJ = 0.98

METODA_DOKLADNA = "dokladny"
METODY_HEURYSTYCZNE = (
    "dziedziczony_akt",
    "tytul_z_rokiem",
    "akt_zastepczy",
    "slownik_tytulow",
    "numer_bez_art",
    "wyliczenie",
    "splaszczony_indeks",
)

# Metody wycofane z rozbioru (zostają w opisie, żeby dało się czytać starsze biegi).
METODY_WYCOFANE = ("obciecie_litery",)

# Metody, które po weryfikacji próbki 1 386 przypięć (15.09.2026) NIE wchodzą do warstwy 1:
# trafność poniżej progu 98 %. Wiersze z tymi metodami są w tabeli, z do_warstwy_1 = false.
METODY_PONIZEJ_PROGU = frozenset({"dziedziczony_akt"})


def do_warstwy_1(metoda: str | None) -> bool:
    """Czy przypięcie tą metodą wchodzi do warstwy 1 wyniku.

    Złożenie metod jest tak dobre, jak jego najsłabsza składowa, więc wystarczy jedna
    składowa poniżej progu (`METODY_PONIZEJ_PROGU`), żeby całe przypięcie zostało poza
    warstwą 1. Wiersz i tak trafia do tabeli — z `do_warstwy_1 = false`."""
    if not metoda:
        return False
    skladowe = set(metoda.split("+"))
    if skladowe & set(METODY_WYCOFANE):
        return False
    return not (skladowe & METODY_PONIZEJ_PROGU)


def teza_publikowalna(postac: str | None, duplikat_do: str | None,
                      bramka: str | None = None) -> bool:
    """Filtr warstwy 1 dla `pismiennictwo.teza`.

    Bramka nie odsiewa: decyzją Operatora z 15.09 tezy z `bramka='nie-przeszla'` wchodzą do
    warstwy 1 na równi z pozostałymi, tylko z flagą `kontrola-cytatu` (patrz `flagi_tezy`).
    Odsiewane są fragmenty uzasadnienia (decyzja 43) i duplikaty Portalu.
    """
    return postac == "teza" and duplikat_do is None


def flagi_tezy(bramka: str | None) -> tuple[str, ...]:
    """Flagi tezy do wyświetlenia — dziś jedna: negatywna kontrola cytatu."""
    return ("kontrola-cytatu",) if bramka == "nie-przeszla" else ()


def autoteza_publikowalna(do_publikacji: bool | None) -> bool:
    """Filtr warstwy 1 dla `pismiennictwo.autoteza` — założenie DO POTWIERDZENIA."""
    return bool(do_publikacji)


# ------------------------------------------------------------------ klucz porównawczy

_BEZ_L = str.maketrans({"ł": "l", "Ł": "L"})
_RX_NIEZNAK = re.compile(r"[^a-z0-9]+")


def klucz(tekst: str | None) -> str:
    """Małe litery, bez diakrytyków i znaków spoza [a-z0-9] — jak `skroty.klucz`."""
    if not tekst:
        return ""
    rozl = unicodedata.normalize("NFKD", tekst.translate(_BEZ_L))
    bez = "".join(z for z in rozl if not unicodedata.combining(z))
    return _RX_NIEZNAK.sub("", bez.lower())


# ------------------------------------------------------------------ słowniki


@dataclass(frozen=True)
class Akt:
    id: int
    eli: str
    skrot: str | None
    nazwa: str | None
    tytul: str
    lata: frozenset[int]  # rok publikacji z ELI i rok z data_aktu
    jednostek: int


@dataclass(frozen=True)
class WierszSlownika:
    warstwa: str       # pierwsza | skroty | tytuly
    zrodlo: str        # reczny-etap1 | skrot-eli | poprawka-v3 | alias-uslugi | reczny-etap4
    rodzaj: str        # skrot | tytul | alias
    dopasowanie: str   # klucz | prefiks
    postac: str
    eli: str
    wymaga_roku: int | None
    uwaga: str


RE_ELI_SLOWNIKA = re.compile(r"^(DU|MP)/\d{4}/\d+$")


def wczytaj_slownik_jawny(sciezka: Path = SLOWNIK_JAWNY) -> list[WierszSlownika]:
    wiersze: list[WierszSlownika] = []
    with open(sciezka, encoding="utf-8", newline="") as plik:
        for r in csv.DictReader((w for w in plik if not w.startswith("#")), delimiter="\t"):
            wiersze.append(WierszSlownika(
                warstwa=r["warstwa"], zrodlo=r["zrodlo"], rodzaj=r["rodzaj"],
                dopasowanie=r["dopasowanie"], postac=r["postac"], eli=r["eli"],
                wymaga_roku=int(r["wymaga_roku"]) if r["wymaga_roku"] else None,
                uwaga=r.get("uwaga") or ""))
    return wiersze


class Slowniki:
    """Słowniki aktów i jednostek w pamięci. Wczytanie z bazy trwa kilkanaście sekund."""

    def __init__(self, akty: Iterable[tuple], jednostki: Iterable[tuple],
                 oznaczenia_db: Iterable[tuple], oznaczenia_82: dict[str, str],
                 slownik_jawny: list[WierszSlownika], z_tytulami: bool = True) -> None:
        self.akt: dict[int, Akt] = {}
        self.eli2id: dict[str, int] = {}
        for (aid, eli, skrot, nazwa, tytul, data_aktu, jednostek) in akty:
            lata = {int(eli.split("/")[1])}
            if data_aktu:
                lata.add(data_aktu.year if hasattr(data_aktu, "year") else int(str(data_aktu)[:4]))
            a = Akt(int(aid), eli, skrot or None, nazwa or None, tytul, frozenset(lata), int(jednostek))
            self.akt[a.id] = a
            self.eli2id[eli] = a.id
        self.jedn: dict[tuple[int, str], int] = {}
        self.jinfo: dict[int, tuple[int, str]] = {}
        self.plaski: dict[tuple[int, str], list[int]] = collections.defaultdict(list)
        for (jid, aid, nk) in jednostki:
            jid, aid = int(jid), int(aid)
            self.jedn[(aid, nk)] = jid
            self.jinfo[jid] = (aid, nk)
            self.plaski[(aid, nk.replace("^", "").replace("_", ""))].append(jid)
        self.ozn_db: dict[str, int] = {}
        for (ozn, aid) in oznaczenia_db:
            self.ozn_db.setdefault(ozn, int(aid))
        self.ozn_82 = oznaczenia_82
        self.tytul_rok: dict[tuple[str, int], int | None] = {}
        for a in self.akt.values():
            zmieniajaca = bool(RE_USTAWA_ZMIENIAJACA.search(a.tytul or ""))
            klucze = set()
            for wariant in W.warianty_tytulu(a.tytul):
                k = klucz(wariant)
                klucze.add(k)
                bez = re.sub(r"^(?:ustawa|rozporzadzenie|dekret|uchwala|obwieszczenie|konstytucja)", "", k)
                if bez:
                    klucze.add(bez)
            if zmieniajaca:
                # „u.KSSiP” nie może trafić w ustawę z 10.12.2020 o ZMIANIE ustawy o KSSiP
                # (weryfikacja 15.09). Akt nowelizujący zostaje pod kluczem, który sam mówi
                # o zmianie — pod skróconym tytułem ustawy nowelizowanej już nie.
                klucze = {k for k in klucze if "zmian" in k}
            for rok in a.lata:
                for k in klucze:
                    if k:
                        self.tytul_rok[(k, rok)] = None if (k, rok) in self.tytul_rok else a.id
        self.z_tytulami = z_tytulami
        self.ostrzezenia: list[str] = []
        self._buduj_slownik_jawny(slownik_jawny)

    # — słownik jawny i warstwa skrótów —

    def _eli_ok(self, w: WierszSlownika) -> bool:
        aid = self.eli2id.get(w.eli)
        if aid is None:
            self.ostrzezenia.append(f"ELI spoza akty.akt: {w.warstwa}/{w.postac} → {w.eli}")
            return False
        if w.warstwa == "tytuly" and self.akt[aid].jednostek == 0:
            self.ostrzezenia.append(f"akt bez jednostek: {w.warstwa}/{w.postac} → {w.eli}")
            return False
        return True

    def _buduj_slownik_jawny(self, wiersze: list[WierszSlownika]) -> None:
        self.slownik_jawny = wiersze
        self.pierwsza: dict[str, str] = {}
        self.tytuly_klucz: dict[str, list[tuple[str, int | None]]] = collections.defaultdict(list)
        self.tytuly_prefiks: list[tuple[str, str, int | None]] = []
        # warstwa skrótów w porządku `uslugi/zapytania/skroty.py` (15.09.2026)
        po_skrocie: dict[str, str] = {}
        nazwy: list[tuple[str, str]] = []
        for a in sorted(self.akt.values(), key=lambda a: a.id):
            if a.skrot:
                po_skrocie[a.skrot] = a.eli
                if a.nazwa:
                    nazwy.append((a.nazwa, a.skrot))
        for w in wiersze:
            if w.warstwa == "skroty" and w.zrodlo == "skrot-eli" and self._eli_ok(w):
                po_skrocie.setdefault(w.postac, w.eli)
        for w in wiersze:
            if w.warstwa == "skroty" and w.zrodlo == "poprawka-v3" and self._eli_ok(w):
                if po_skrocie.get(w.postac) not in (None, w.eli):
                    po_skrocie[w.postac] = w.eli
        self.po_kluczu: dict[str, str] = {}
        for s, e in po_skrocie.items():
            k = klucz(s)
            if k and k not in self.po_kluczu:
                self.po_kluczu[k] = e
        for n, kod in nazwy:
            k = klucz(n)
            if k and k not in self.po_kluczu and po_skrocie.get(kod):
                self.po_kluczu[k] = po_skrocie[kod]
        for w in wiersze:
            if not self._eli_ok(w):
                continue
            k = klucz(w.postac)
            if w.warstwa == "skroty" and w.zrodlo == "alias-uslugi":
                self.po_kluczu.setdefault(k, w.eli)
            elif w.warstwa == "pierwsza":
                self.pierwsza[k] = w.eli
            elif w.warstwa == "tytuly":
                if w.dopasowanie == "prefiks":
                    self.tytuly_prefiks.append((k, w.eli, w.wymaga_roku))
                else:
                    self.tytuly_klucz[k].append((w.eli, w.wymaga_roku))
        self.tytuly_prefiks.sort(key=lambda t: -len(t[0]))

    # — wczytanie —

    @classmethod
    def z_bazy(cls, dsn: str = DSN, z_tytulami: bool = True,
               slownik: Path = SLOWNIK_JAWNY) -> "Slowniki":
        import psycopg

        with psycopg.connect(dsn) as con:
            con.read_only = True
            cur = con.cursor()
            cur.execute(
                "SELECT a.id, a.eli, a.skrot, a.nazwa_potoczna, a.tytul, a.data_aktu, "
                "coalesce(j.n, 0) FROM akty.akt a LEFT JOIN "
                "(SELECT akt_id, count(*) n FROM akty.jednostka GROUP BY akt_id) j "
                "ON j.akt_id = a.id")
            akty = cur.fetchall()
            cur.execute("SELECT id, akt_id, numer_kanon FROM akty.jednostka")
            jednostki = cur.fetchall()
            cur.execute("SELECT oznaczenie, akt_id FROM akty.akt_oznaczenie")
            ozn = cur.fetchall()
        return cls(akty, jednostki, ozn, W.wczytaj_oznaczenia(), wczytaj_slownik_jawny(slownik),
                   z_tytulami=z_tytulami)

    def bez_tytulow(self) -> "Slowniki":
        """Ta sama pamięć, ale bez warstwy `tytuly` — do pomiaru „przed słownikami”."""
        kopia = object.__new__(Slowniki)
        kopia.__dict__.update(self.__dict__)
        kopia.z_tytulami = False
        return kopia

    # — rozwiązanie oznaczenia aktu —

    def akty_z_postaci(self, postacie: list[tuple[str, str]]) -> tuple[list[tuple[int, str, int | None, str]], bool]:
        """[(postać, źródło)] → [(akt_id, droga, wymagany_rok, źródło)] w porządku R2, czy_eli_spoza_bazy.

        Najpierw wszystkie postacie przez słowniki 1–4, dopiero potem warstwa `tytuly`.
        Powtórzenia aktu zostają — odsiewa je dopiero strażnik roku w `_akty_czlonu`."""
        wynik: list[tuple[int, str, int | None, str]] = []
        spoza = False

        def dodaj(eli: str | None, droga: str, zrodlo: str, rok: int | None = None) -> None:
            nonlocal spoza
            if not eli:
                return
            aid = self.eli2id.get(eli)
            if aid is None:
                spoza = True
            else:
                wynik.append((aid, droga, rok, zrodlo))

        for p, zrodlo in postacie:
            k = klucz(p)
            if k in self.pierwsza:
                dodaj(self.pierwsza[k], "slownik-jawny", zrodlo)
            dodaj(W.rozwiaz_akt(self.ozn_82, p), "oznaczenia-8.2", zrodlo)
            if p in self.ozn_db:
                aid = self.ozn_db[p]
                dodaj(self.akt[aid].eli if aid in self.akt else None, "akty.akt_oznaczenie", zrodlo)
            if k in self.po_kluczu:
                dodaj(self.po_kluczu[k], "skroty", zrodlo)
        if self.z_tytulami:
            for p, zrodlo in postacie:
                k = klucz(p)
                if not k:
                    continue
                for eli, rok in self.tytuly_klucz.get(k, ()):
                    dodaj(eli, "slownik-tytulow", zrodlo, rok)
                for pref, eli, rok in self.tytuly_prefiks:
                    if k.startswith(pref):
                        dodaj(eli, "slownik-tytulow", zrodlo, rok)
        return wynik, spoza


# ------------------------------------------------------------------ wyrażenia

GORNE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
RE_USTAWA_ZMIENIAJACA = re.compile(r"\bo\s+zmianie\s+(?:ustaw|niekt|rozporz|dekret|kodeks)"
                                   r"|\bzmieniaj[ąa]c\w*\s+ustaw", re.I)
RE_EU = re.compile(r"\b(UE|WE|EWG|Unii|Parlamentu Europejskiego|dyrektyw|Konwencji|Traktatu|TFUE"
                   r"|EKPC|EKPCz|Karty Praw|Paktu)\b|\bRady\s*\(", re.I)
RE_GOLY = re.compile(r"^(ustawy|ustawa|rozporządzenia|rozporządzenie|dekretu|kodeksu|uchwały|u\.?)"
                     r"\s*[.,;]?\s*$", re.I)
RE_ADR_STARY = re.compile(r"Dz\.?\s*U\.?\s*(?:z\s*)?(\d{4})\s*r?\.?\s*(?:Nr|nr)\s*(\d+)\s*,?\s*poz\.?\s*(\d+)")
RE_ADR_NOWY = re.compile(r"(Dz\.?\s*U\.?|M\.?\s*P\.?)\s*(?:z\s*)?(\d{4})\s*r?\.?\s*,?\s*poz\.?\s*(\d+)")
_MIESIAC = r"[a-ząćęłńóśżź]{4,12}"
RE_DATA_LUZNA = re.compile(
    r"\s*z\s+(?:dnia\s+|dn\.?\s*)?(?:\d{1,2}\s+" + _MIESIAC + r"\s+\d{4}|\d{1,2}\.\s?\d{1,2}\.\s?(?:\d{4}|\d{2}))"
    r"\s*(?:roku\b|r\.|r\b)?\s*", re.I)
RE_ROK_GOLY = re.compile(r"\s*\bz\s+(\d{4})\s*(?:roku\b|r\.|r\b)\.?\s*", re.I)
RE_ROK_AKTU = re.compile(
    r"(?:\b(?:ustaw\w*|rozporządz\w*|dekret\w*|kodeks\w*|konstytucj\w*|prawo|prawa|ordynacj\w*"
    r"|kart[ay]|k\.\s?[a-z]\.?(?:\s?[a-z]\.?){0,2}|d\.\s?k\.?\s?(?:p\.?\s?)?k\.?|u\.\s?[a-z]\.?(?:\s?[a-z]\.?){1,4}"
    r"|kk|kpk|kc|kpc|kp|kw|kks|dkk|dkpk|fus|uokik)"
    r"(?:\s+(?!w\b|z\b|brzmieni|po\b|przed\b|sprzed\b|od\b|do\b|zmian|noweliz)[a-ząćęłńóśźż]+){0,3})"
    r"\s*[-–—]?\s*z\s+(?:dnia\s+|dn\.?\s*)?"
    r"(?:\d{1,2}\s+" + _MIESIAC + r"\s+(\d{4})|\d{1,2}\.\s?\d{1,2}\.\s?(\d{4}|\d{2})(?!\d)|(\d{4})\s*(?:roku\b|r\.|r\b))",
    re.I)
RE_DZU_W_TEKSCIE = re.compile(r"\(?\s*(?:t\.?\s?j\.?\s*:?\s*)?(?:Dz\.?\s*U\.?|M\.?\s*P\.)[^)]*\)?", re.I)
RE_LACZNIK_KONIEC = re.compile(r"(?:\s*(?:[\[\]]|,|;|\bw\s+zw\.?\s*(?:z)?|\bw\s+związku\s+z|\bw\s+zb\.?\s*(?:z)?"
                               r"|\bw\s+zbiegu\s+z|\boraz|\bi|\blub|\ba\s+także|\bw|\bi\s+inne))+\s*$", re.I)
RE_WYLICZENIE = re.compile(
    r"^\s*(?:(?:i|oraz|lub|,|-|–)\s*)?(?:\d+[a-z]?(?:\^\d+)?(?:\s?[-–]\s?\d+[a-z]?)?(?=[\s,;]|$)|[a-z](?=\s))\s*"
    r"(?:(?:§+\s*\d+[a-z]?|ust\.?\s*\d+[a-z]?|pkt\.?\s*\d+[a-z]?|lit\.?\s*[a-z]+|zd\.?\s*\d+)\s*)*", re.I)
RE_WYLICZENIE_CZESCI = re.compile(
    r"^\s*(?:(i|oraz|lub|,|-|–)\s*)?(?:(\d+[a-z]?(?:\^\d+)?)((?:\s?[-–]\s?\d+[a-z]?)?)|([a-z]))\s*(.*)$", re.I | re.S)
RE_GORNY_SPACJA = re.compile(r"^\s*(\d{1,2})\s+(?=§|ust|pkt|k\.|kc\b|kpc\b|kk\b|kpk\b|kp\b|KC\b|KPC\b|KK\b"
                             r"|KPK\b|KP\b|ksh\b|KSH\b)")
RE_OGON_JEDNOSTKI = W.RE_OGON_JEDNOSTKI
RE_ART = W.RE_ART
RE_W_ZWIAZKU = W.RE_W_ZWIAZKU
RE_PODZIAL = re.compile(r"(?=\b[Aa]rt(?:ykuł|ykul|\.|\s+\d|\d))")
_SKROT_KODEKSU = r"(?:k\.\s?[a-zA-Z]|kc\b|kk\b|kp[a-z]{0,2}\b|ksh\b|kro\b|krio\b|kw\b|kks\b)"
RE_CZLON_BEZ_ART = re.compile(
    r"^\d+[a-z]?(?:\^\d+|\(\d+\)|\[\d+\]|[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?\s*(?:§|par|ust|pkt|k\.|kc|kk|kp|ksh|k\.s\.h|kro|krio|kw|kks)",
    re.I)
RE_NOWY_CZLON = re.compile(
    r"(?<=[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ.]{2})\s*(?:,|;|\bi\b|\boraz\b|\blub\b|\bw\s+zw\.?\s*z\.?|\bw\s+związku\s+z)\s*"
    r"(?=\d+[a-z]?(?:\^\d+|\(\d+\)|\[\d+\]|[⁰¹²³⁴⁵⁶⁷⁸⁹]+|\s\d{1,2}(?=\s*§))?\s*(?:(?:§+|par\.?|ust\.?|pkt\.?)\s*\d+[a-z]?\s*"
    r"(?:(?:i|,)\s*\d+[a-z]?\s*)*)*" + _SKROT_KODEKSU + ")", re.I)
RE_SKLEJENIE = re.compile(r"(?<=\d)(?=(?:par\.|par\b|§|ust\.|ust\b|pkt\b|pkt\.|" + _SKROT_KODEKSU[3:] + ")", re.I)
# Nawias kwadratowy bywa i kwalifikatorem („[uchylony]”), i oznaczeniem aktu („art. 386 § 1
# [kpc]”), więc zdejmujemy tylko znane kwalifikatory — nigdy dowolną treść nawiasu.
RE_KWALIFIKATOR = re.compile(
    r"\s*(?:\[\s*(?:uchylon\w*|w\s+dawnym\s+brzmieniu|dawne\w*|w\s+brzmieniu[^\]]*|nieobowiązując\w*"
    r"|obecnie[^\]]*|przed\s+nowelizacj\w*|sic!?)\s*\]"
    r"|\b(?:a\s+contrario|per\s+analogiam|i\s+in\.?|i\s+nast\.?|w\s+dawnym\s+brzmieniu)(?=[\s,;.)]|$))", re.I)


def odmiana(t: str) -> str:
    """Dopełniacz nazwy aktu → mianownik (Kodeksu cywilnego → Kodeks cywilny)."""
    def kod(m: re.Match) -> str:
        slowa = m.group(2).split()
        out: list[str] = []
        for i, w in enumerate(slowa):
            if w.endswith("ego"):
                out.append(w[:-3] + ("y" if m.group(1).lower().startswith("kodeks") else "e"))
            elif w == "i" and i + 1 < len(slowa) and slowa[i + 1].endswith("ego"):
                out.append(w)
            else:
                out.extend(slowa[i:])
                break
        return ("Kodeks " if m.group(1).lower().startswith("kodeks") else "Prawo ") + " ".join(out)

    t = re.sub(r"\b(Kodeksu|kodeksu|Prawa|prawa)\s+([^,;()]+)", kod, t)
    t = re.sub(r"\b[Oo]rdynacji\s+podatkowej", "Ordynacja podatkowa", t)
    t = re.sub(r"\b[Kk]onstytucj[ia]\b(\s+RP\b)?", "Konstytucja Rzeczypospolitej Polskiej", t)
    return t


def rok_jawny(tekst: str | None) -> int | None:
    """Rok aktu zapisany wprost przy oznaczeniu aktu („k.k. z 1969 r.”, „ustawy z dnia …”)."""
    if not tekst:
        return None
    t = RE_DZU_W_TEKSCIE.sub(" ", tekst)
    t = re.sub(r"\([^)]*\)", " ", t)
    m = RE_ROK_AKTU.search(t)
    if not m:
        return None
    r = m.group(1) or m.group(2) or m.group(3)
    rok = int(r)
    if rok < 100:
        rok += 1900 if rok > 30 else 2000
    return rok


def przyczyna_aktu(ogon: str, akt_prawny: str = "") -> str:
    t = (ogon or "") + " " + (akt_prawny or "")
    if not t.strip():
        return "bez-oznaczenia-aktu"
    if "[...]" in t or "[…]" in t:
        return "nazwa-aktu-ucieta-[...]"
    if RE_EU.search(t):
        return "akt-unijny-miedzynarodowy"
    if RE_GOLY.match((ogon or "").strip()) and not akt_prawny:
        return "akt-ogolnikowy(ustawy/dekretu)"
    if re.match(r"^\s*\d", ogon or ""):
        return "wyliczenie-lub-indeks-przed-aktem"
    if re.search(r"\bKonstytucj|Konst", t):
        return "konstytucja-nierozpoznana"
    if len((ogon or "").replace(".", "").replace(" ", "")) <= 10:
        return "skrot-nierozpoznany"
    return "tytul-nierozpoznany"


POWODY_DZIEDZICZENIA = {"bez-oznaczenia-aktu", "wyliczenie-lub-indeks-przed-aktem",
                        "akt-ogolnikowy(ustawy/dekretu)"}


# ------------------------------------------------------------------ wynik


@dataclass(frozen=True)
class Przypiecie:
    jednostka_id: int
    akt_id: int
    eli: str
    numer_kanon: str
    czlon: int              # numer członu w normie, od 0
    wiodaca: bool           # pierwszy człon normy (założenie DO POTWIERDZENIA)
    dopisek: str            # „§ 1 i 2”, „ust. 3 a”, „- 230”
    metoda: str             # `dokladny` albo składowe heurystyczne złączone „+”
    droga_aktu: str         # słownik, który dał akt
    numer_zapisany: str     # numer tak, jak stoi w normie (np. „3989”)
    tekst_czlonu: str


@dataclass
class Czlon:
    tekst: str
    przypiecia: list[Przypiecie] = field(default_factory=list)
    powod: str | None = None
    numery_poza_aktem: list[str] = field(default_factory=list)


@dataclass
class WynikNormy:
    norma: str
    akt_prawny: str
    czlony: list[Czlon]

    @property
    def przypiecia(self) -> list[Przypiecie]:
        """Unikalne po jednostce; pierwsze wystąpienie (człon wiodący) wygrywa."""
        widziane: set[int] = set()
        out: list[Przypiecie] = []
        for c in self.czlony:
            for p in c.przypiecia:
                if p.jednostka_id not in widziane:
                    widziane.add(p.jednostka_id)
                    out.append(p)
        return out

    @property
    def stan(self) -> str:
        if not self.czlony or not any(c.przypiecia for c in self.czlony):
            return "nierozwiazana"
        return "rozwiazana" if all(c.przypiecia for c in self.czlony) else "czesciowo"

    @property
    def powod(self) -> str | None:
        if not self.czlony:
            return "pusta" if not self.norma.strip() else (
                "bez-artykulu(§)" if "§" in self.norma else "bez-artykulu")
        for c in self.czlony:
            if not c.przypiecia:
                return c.powod
        return None


# ------------------------------------------------------------------ podział na człony


def _normalizuj(tekst: str) -> str:
    """Poprawki zapisu wspólne dla całej normy (bez zmiany znaczenia)."""
    t = html.unescape(tekst or "").replace(" ", " ")
    t = re.sub(r"(\d)\[(\d{1,3})\]", r"\1^\2", t)             # 778[1] → 778^1
    t = re.sub(r"(\^\d+)\^", r"\1 ", t)                       # 417^1^§2 → 417^1 §2
    t = re.sub(r"\^\s*§", " §", t)
    t = re.sub(r"\bart\s*[.,]\s*(?=\d)", "art. ", t, flags=re.I)   # art . 299, art,898
    t = re.sub(r"\bparagraf\w*\s*(?=\d)", "§ ", t, flags=re.I)
    t = RE_SKLEJENIE.sub(" ", t)                              # 386§1k.p.c. → 386 §1 k.p.c.
    t = re.sub(r"\bpar\.?\s*(\d)", r"§ \1", t)
    t = RE_KWALIFIKATOR.sub(" ", t)
    return t


def czlony(norma: str) -> list[tuple[str, bool]]:
    """Człony normy: [(tekst, bez_art)]. Człon zaczyna się od „art” albo od gołego numeru
    ze skrótem kodeksu lub jednostką (Portal)."""
    wynik: list[tuple[str, bool]] = []
    for kawalek in re.split(r"\s*;\s*", norma):
        for c in RE_PODZIAL.split(kawalek):
            for d in RE_NOWY_CZLON.split(c):
                d = d.strip(" ,;")
                if not d:
                    continue
                if re.match(r"(?i)art", d):
                    wynik.append((d, False))
                elif RE_CZLON_BEZ_ART.match(d):
                    wynik.append((d, True))
    return wynik


# ------------------------------------------------------------------ rozbiór członu


@dataclass
class _Numer:
    aliasy: list[str]
    zapis: str
    dopisek: list[str] = field(default_factory=list)
    wyliczony: bool = False


@dataclass
class _Rozbior:
    numery: list[_Numer]
    ogon: str
    sklejona: str | None


def _rozbierz(tekst: str) -> _Rozbior | None:
    """Numer(y) artykułu, dopiski i ogon z oznaczeniem aktu — reguły R2 z zapisem
    tego, co zdjęto z ogona (dopisek, wyliczenie)."""
    pierwszy = RE_W_ZWIAZKU.split(tekst, 1)[0].strip()
    m = RE_ART.search(pierwszy)
    if not m:
        return None
    podstawa = m.group(1)
    gorny = m.group(2) or m.group(3)
    if not gorny and m.group(4):
        gorny = m.group(4).translate(GORNE)
    litera = m.group(5)
    glowny = _Numer(W._aliasy_numeru(podstawa, gorny, litera), pierwszy[m.start(1):m.end()])
    ogon = pierwszy[m.end():]
    sklejona = litera.lower() if (litera and ogon[:1] not in ("", " ")) else None
    zdjete: list[tuple[str, str]] = []

    def zdejmij_ogon_jednostki() -> bool:
        nonlocal ogon
        d = RE_OGON_JEDNOSTKI.match(ogon)
        if not d or not d.group(0):
            return False
        zdjete.append(("jedn", d.group(0)))
        ogon = ogon[d.end():]
        return True

    # Litera numeru oddzielona spacją („art. 224 b k.k.”), ale NIE skrót aktu historycznego:
    # w „art. 4 d.kpk” / „art. 128 d.u.s.p.” po literze stoi kropka i dalszy ciąg skrótu,
    # a wzięcie jej za literę numeru dawało zły kodeks (weryfikacja 15.09).
    lm = re.match(r"^\s+([a-h])(?=\s|$|[,;])", ogon, re.I) if re.fullmatch(r"\d+", glowny.aliasy[0]) else None
    if lm:
        # „art. 224 b k.k.” — litera numeru oddzielona spacją, jak sklejone „224b”
        glowny.aliasy = W._aliasy_numeru(glowny.aliasy[0], None, lm.group(1).lower())
        glowny.zapis += " " + lm.group(1)
        ogon = ogon[lm.end():]
    while zdejmij_ogon_jednostki():
        pass
    ogon = ogon.strip(" .,;[]")
    numery = [glowny]
    g = RE_GORNY_SPACJA.match(ogon)
    if (g and len(glowny.aliasy) == 1 and glowny.aliasy[0].isdigit()
            and re.search(r"(?i)art\.?\s*" + glowny.aliasy[0] + r"\s+" + g.group(1) + r"\s", tekst)):
        glowny.aliasy = [f"{glowny.aliasy[0]}^{g.group(1)}", f"{glowny.aliasy[0]}{g.group(1)}"]
        glowny.zapis += " " + g.group(1)
        ogon = ogon[g.end():]
    while True:
        zmiana = False
        d = RE_WYLICZENIE.match(ogon)
        if d and d.group(0):
            zdjete.append(("wyl", d.group(0)))
            ogon = ogon[d.end():]
            zmiana = True
        if zdejmij_ogon_jednostki():
            zmiana = True
        if not zmiana:
            break
    ogon = re.sub(r"\s*\((?:w\s+brzmieniu|t\.\s*j\.|tekst\s+jedn)[^)]*\)", "", ogon).strip(" .,;[]")
    # „art. 361 § 1 k.c. k” (ogon bazy zastanej) → „k.c.”; „627 k. c.” zostaje bez zmian,
    # bo po odjęciu luźnej litery zostałaby jedna litera skrótu
    lm2 = re.match(r"(?i)^(.*\.)\s+[a-z]\.?$", ogon)
    if lm2 and len(re.findall(r"(?i)[a-ząćęłńóśźż]", lm2.group(1))) >= 2:
        ogon = lm2.group(1)

    # co zdjęto: łączniki, jednostki niższe (dopisek) i numery (wyliczenie albo dopisek)
    biezacy = glowny
    znacznik = False          # po numerze stanęła już jednostka niższa (§, ust., pkt …)
    lacznik: str | None = None

    def dopisz(tekst: str) -> None:
        if lacznik in ("-", "–") or (biezacy.dopisek and lacznik in ("i", "oraz", "lub", ",")):
            biezacy.dopisek.append(lacznik)
        biezacy.dopisek.append(tekst)

    for rodzaj, t in zdjete:
        if rodzaj == "jedn":
            st = t.strip()
            if st.lower() in ("i", "oraz", ",", ";", ".", ""):
                if st:
                    lacznik = st.lower()
                continue
            dopisz(st)
            znacznik, lacznik = True, None
            continue
        cz = RE_WYLICZENIE_CZESCI.match(t)
        if not cz:
            continue
        lacznik = (cz.group(1) or lacznik or "").lower() or None
        numer, zakres, lit, reszta = cz.group(2), (cz.group(3) or "").strip(), cz.group(4), cz.group(5).strip()
        if lit:
            dopisz(lit)
        elif numer and not znacznik and lacznik in ("i", "oraz", "lub", ","):
            biezacy = _Numer(W._aliasy_numeru(*_podziel_numer(numer)), numer, wyliczony=True)
            numery.append(biezacy)
        elif numer and not znacznik and not lacznik and biezacy.wyliczony:
            biezacy = _Numer(W._aliasy_numeru(*_podziel_numer(numer)), numer, wyliczony=True)
            numery.append(biezacy)
        elif numer:
            # „art. 58 1 i 3 k.c.” — brak „§” w źródle; pierwsza liczba po numerze artykułu
            # jest paragrafem, więc i następne liczby wyliczenia są paragrafami, nie
            # artykułami (weryfikacja 15.09: „art. 58 1 i 3 k.c.” trafiało w art. 3 k.c.).
            dopisz(numer + re.sub(r"\s+", "", zakres))
            znacznik = True
        elif zakres:
            lacznik = None
            dopisz(re.sub(r"\s+", "", zakres))
        lacznik = None
        if reszta:
            dopisz(reszta)
            znacznik = True
    return _Rozbior(numery, ogon, sklejona)


def _podziel_numer(numer: str) -> tuple[str, str | None, str | None]:
    m = re.match(r"^(\d+)(?:\^(\d+))?([a-z])?$", numer, re.I)
    if not m:
        return numer, None, None
    return m.group(1), m.group(2), m.group(3)


def _postacie_aktu(ogon: str, sklejona: str | None, akt_prawny: str) -> list[tuple[str, str]]:
    """[(postać, źródło)] — źródło to „ogon” albo „akt_prawny” (do sprawdzenia roku)."""
    postacie: list[tuple[str, str]] = [(p, "ogon") for p in W.oznaczenia_aktu_z_normy(ogon, sklejona)]
    if akt_prawny:
        postacie += [(p, "akt_prawny") for p in W.oznaczenia_aktu_z_normy(akt_prawny)]
    for zrodlo, src in (("ogon", ogon), ("akt_prawny", akt_prawny)):
        if not src:
            continue
        t = RE_DATA_LUZNA.sub(" ", src)
        t = re.sub(r"\([^)]*\)", " ", t)
        t = re.sub(r"\b(ze?\s+zm\.?|z\s+późn\.?\s*zm\.?)", " ", t)
        t = odmiana(t)
        t2 = re.sub(r"^\s*(ustawy|ustawa|rozporządzenia|rozporządzenie|dekretu|dekret|kodeksu)\b\s*", "",
                    t, flags=re.I)
        t2 = re.sub(r"^\s*[-–—]\s*", "", t2).strip(" .,;")
        t3 = RE_ROK_GOLY.sub(" ", t2)              # „kk z 1969 r.” → „kk” (rok sprawdza strażnik)
        for x in (t, t2, t3):
            x = re.sub(r"\s+", " ", x).strip(" .,;")
            if x:
                postacie += [(p, zrodlo) for p in W.oznaczenia_aktu_z_normy(x)] + [(x, zrodlo)]
    for zrodlo, src in (("ogon", ogon), ("akt_prawny", akt_prawny)):
        m = RE_ADR_STARY.search(src or "")
        if m:
            postacie.append((f"WDU{int(m.group(1)):04d}{int(m.group(2)):03d}{int(m.group(3)):04d}", zrodlo))
        elif (m := RE_ADR_NOWY.search(src or "")):
            postacie.append((("MP" if m.group(1).upper().startswith("M") else "DU")
                             + f"/{m.group(2)}/{m.group(3)}", zrodlo))
    widziane: set[tuple[str, str]] = set()
    return [p for p in postacie if p[0] and not (p in widziane or widziane.add(p))]


@dataclass
class _Akty:
    kandydaci: list[tuple[int, str]]    # (akt_id, droga)
    powod: str | None


def _akty_czlonu(s: Slowniki, ogon: str, sklejona: str | None, akt_prawny: str) -> _Akty:
    postacie = _postacie_aktu(ogon, sklejona, akt_prawny)
    lata = {"ogon": rok_jawny(ogon), "akt_prawny": rok_jawny(akt_prawny)}
    lista, spoza = s.akty_z_postaci(postacie)
    kandydaci: list[tuple[int, str]] = []
    widziane: set[int] = set()
    odrzucone_rokiem = False
    for aid, droga, wymaga, zrodlo in lista:
        rok = lata[zrodlo]
        lata_aktu = s.akt[aid].lata
        if wymaga is not None and (rok is None or wymaga != rok or rok not in lata_aktu):
            odrzucone_rokiem = odrzucone_rokiem or rok is not None
            continue
        if rok is not None and rok not in lata_aktu:
            odrzucone_rokiem = True
            continue
        if aid not in widziane:
            widziane.add(aid)
            kandydaci.append((aid, droga))
    if kandydaci:
        return _Akty(kandydaci, None)
    if odrzucone_rokiem:
        # Słownik wskazał akt z innego rocznika (imiennik albo późniejsza ustawa o tym samym
        # tytule). Skoro rok stoi w normie wprost, szukamy aktu po tytule **i** roku.
        for p, zrodlo in postacie:
            rok = lata[zrodlo]
            if rok is None:
                continue
            aid = s.tytul_rok.get((klucz(p), rok))
            if aid is not None and aid not in widziane:
                widziane.add(aid)
                kandydaci.append((aid, "tytul-z-rokiem"))
        if kandydaci:
            return _Akty(kandydaci, None)
        return _Akty([], "rok-aktu-niezgodny")
    return _Akty([], "akt-spoza-bazy(eli)" if spoza else przyczyna_aktu(ogon, akt_prawny))


def _znajdz_numer(s: Slowniki, aid: int, aliasy: list[str]) -> tuple[int, str] | None:
    """(jednostka_id, tryb): tryb pusty dla numeru dokładnego, `splaszczony_indeks` dla
    jednoznacznej postaci spłaszczonej.

    Metody `obciecie_litery` już nie ma: weryfikacja z 15.09.2026 dała jej 0/118 trafnych
    przypięć (obcięcie litery zawsze prowadzi do INNEGO przepisu niż wskazany w normie:
    „art. 183a KP” → art. 183, „art. 209a § 1 k.k.” → art. 209). Numer z literą, którego
    nie ma w akcie, zostaje nierozwiązany — tak jak każdy numer spoza aktu."""
    litera = bool(aliasy) and aliasy[0][-1:].isalpha()
    for a in aliasy:
        if litera and a == aliasy[0][:-1]:
            continue          # nigdy nie podmieniamy „183a” na „183”
        for nk in (a, a.replace("_", "^")):
            if (aid, nk) in s.jedn:
                return s.jedn[(aid, nk)], ""
    for a in aliasy:
        if litera and a == aliasy[0][:-1]:
            continue
        f = s.plaski.get((aid, a.replace("^", "").replace("_", "")))
        if f and len(f) == 1:
            return f[0], "splaszczony_indeks"
    return None


def _metoda(skladowe: Iterable[str]) -> str:
    zbior = {x for x in skladowe if x}
    return "+".join(m for m in METODY_HEURYSTYCZNE if m in zbior) or METODA_DOKLADNA


def _przypnij(s: Slowniki, rb: _Rozbior, akty: _Akty, nr_czlonu: int, tekst: str,
              skladowe_czlonu: list[str]) -> Czlon:
    czl = Czlon(tekst)
    glowny = rb.numery[0]
    # akt: pierwszy kandydat, w którym jest numer główny (porządek R2)
    wybrany: tuple[int, str, int] | None = None
    for poz, (aid, droga) in enumerate(akty.kandydaci):
        if _znajdz_numer(s, aid, glowny.aliasy):
            wybrany = (aid, droga, poz)
            break
    if wybrany is None:
        if akty.kandydaci and all(s.akt[a].jednostek == 0 for a, _ in akty.kandydaci):
            czl.powod = "akt-w-bazie-bez-jednostek"
        else:
            czl.powod = "numer-poza-aktem"
        czl.numery_poza_aktem = [glowny.zapis]
        return czl
    aid, droga, poz = wybrany
    wspolne = list(skladowe_czlonu)
    if poz > 0 and any(a != aid for a, _ in akty.kandydaci[:poz]):
        wspolne.append("akt_zastepczy")
    if droga == "slownik-tytulow":
        wspolne.append("slownik_tytulow")
    elif droga == "tytul-z-rokiem":
        wspolne.append("tytul_z_rokiem")
    for n in rb.numery:
        tr = _znajdz_numer(s, aid, n.aliasy)
        if tr is None:
            czl.numery_poza_aktem.append(n.zapis)
            continue
        jid, tryb = tr
        dop = re.sub(r"\s+,", ",", re.sub(r"\s+", " ", " ".join(n.dopisek))).strip(" ,;.")
        czl.przypiecia.append(Przypiecie(
            jednostka_id=jid, akt_id=aid, eli=s.akt[aid].eli, numer_kanon=s.jinfo[jid][1],
            czlon=nr_czlonu, wiodaca=nr_czlonu == 0, dopisek=dop,
            metoda=_metoda(wspolne + [tryb] + (["wyliczenie"] if n.wyliczony else [])),
            droga_aktu=droga, numer_zapisany=n.zapis, tekst_czlonu=tekst))
    return czl


def rozwiaz_norme(s: Slowniki, norma: str | None, akt_prawny: str | None = None,
                  od_czlonu: int = 0) -> WynikNormy:
    """Norma tezy (i opcjonalnie osobny `akt_prawny` autotezy) → przypięcia do jednostek."""
    norma = (norma or "").strip()
    akt_prawny = _normalizuj(akt_prawny or "").strip()
    wynik = WynikNormy(norma, akt_prawny, [])
    if not norma:
        return wynik
    cz = czlony(_normalizuj(norma))
    rozbiory: list[_Rozbior | None] = []
    teksty: list[str] = []
    for tekst, bez_art in cz:
        t = ("art. " + tekst.strip()) if bez_art else tekst
        t = RE_LACZNIK_KONIEC.sub("", t)
        teksty.append(t)
        rozbiory.append(_rozbierz(t))
    akty_cache: dict[int, _Akty] = {}

    def akty(i: int) -> _Akty:
        if i not in akty_cache:
            rb = rozbiory[i]
            akty_cache[i] = _akty_czlonu(s, rb.ogon, rb.sklejona, akt_prawny) if rb else _Akty([], "bez-artykulu")
        return akty_cache[i]

    for i, (tekst, bez_art) in enumerate(cz):
        rb = rozbiory[i]
        nr = od_czlonu + i
        if rb is None:
            wynik.czlony.append(Czlon(tekst, powod="bez-artykulu" + ("(§)" if "§" in tekst else "")))
            continue
        skl = ["numer_bez_art"] if bez_art else []
        a = akty(i)
        czl = _przypnij(s, rb, a, nr, tekst, skl) if a.kandydaci else Czlon(tekst, powod=a.powod)
        if not czl.przypiecia and (a.powod in POWODY_DZIEDZICZENIA):
            kolejnosc = list(range(i + 1, len(cz))) + list(range(i - 1, -1, -1))
            for j in kolejnosc:
                rbj = rozbiory[j]
                if not rbj or not rbj.ogon:
                    continue
                aj = akty(j)
                if not aj.kandydaci:
                    continue
                c2 = _przypnij(s, rb, aj, nr, tekst, skl + ["dziedziczony_akt"])
                if c2.przypiecia:
                    czl = c2
                    break
        wynik.czlony.append(czl)
    return wynik


def rozwiaz_normy_portalu(s: Slowniki, legal_bases: list[str]) -> WynikNormy:
    """Kilka <legalBasis> jednej tezy Portalu: każdy rozbierany osobno (bez dziedziczenia
    aktu między elementami), człony numerowane w jednym ciągu."""
    lista = [x for x in legal_bases if x and x.strip()]
    razem = WynikNormy(" ; ".join(lista), "", [])
    for lb in lista:
        w = rozwiaz_norme(s, lb, od_czlonu=len(razem.czlony))
        razem.czlony.extend(w.czlony)
    return razem


# ------------------------------------------------------------------ źródła norm


RE_LEGAL_BASIS = re.compile(r"<legalBasis>(.*?)</legalBasis>", re.S)


def _legal_basis_pliku(argumenty: tuple[str, frozenset[str] | None]) -> list[dict]:
    sciezka, ids = argumenty
    wynik: list[dict] = []
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            m = re.match(r'\{"id": "([^"]+)"', wiersz)
            if not m or (ids is not None and m.group(1) not in ids):
                continue
            if ids is None and "<thesis>" not in wiersz:
                continue
            r = json.loads(wiersz)
            s = r.get("szczegoly") or ""
            wynik.append({"id": m.group(1),
                          "legalBases": [html.unescape(x.strip()) for x in RE_LEGAL_BASIS.findall(s)
                                         if x.strip()]})
    return wynik


def legal_basis_portalu(identyfikatory: Iterable[str] | None = None, procesy: int = 4,
                        katalog: Path = PORTAL_TRESC) -> Iterator[dict]:
    """Podstawa prawna tez Portalu z XML pola `szczegoly` (portal-ms-tresc).

    Przeniesione z `kontrola/orzeczenia-po-normie/normy/portal_ref.py`. Zwraca tylko
    `<legalBasis>` — `<references>` to przepisy całego orzeczenia i normą tezy nie są.
    Pliki idą w porządku nazw, więc przy powtórzonym id wygrywa wcześniejszy plik.
    """
    from multiprocessing import Pool

    ids = frozenset(identyfikatory) if identyfikatory is not None else None
    pliki = sorted(str(p) for p in katalog.glob("*.jsonl"))
    widziane: set[str] = set()
    with Pool(procesy) as pula:
        for lista in pula.imap(_legal_basis_pliku, [(p, ids) for p in pliki]):
            for r in lista:
                if r["id"] not in widziane:
                    widziane.add(r["id"])
                    yield r


def normy_teza_yaml(katalog: Path = POWIAZANIA) -> Iterator[dict]:
    """Wiersze `zrodlo=teza-yaml` z orzeczenie_przepisy.*.jsonl.zst (stare id orzeczenia)."""
    for sciezka in sorted(katalog.glob("orzeczenie_przepisy.*.jsonl.zst")):
        for wiersz in W.czytaj_zst(sciezka):
            if '"teza-yaml"' in wiersz:
                r = json.loads(wiersz)
                if r.get("zrodlo") == "teza-yaml":
                    yield r


# ------------------------------------------------------------------ wiersz poleceń


def _opis(w: WynikNormy) -> dict:
    return {"norma": w.norma, "akt_prawny": w.akt_prawny, "stan": w.stan, "powod": w.powod,
            "czlony": [{"tekst": c.tekst, "powod": c.powod, "poza_aktem": c.numery_poza_aktem,
                        "przypiecia": [{"eli": p.eli, "numer_kanon": p.numer_kanon,
                                        "jednostka_id": p.jednostka_id, "dopisek": p.dopisek,
                                        "metoda": p.metoda, "droga_aktu": p.droga_aktu,
                                        "wiodaca": p.wiodaca} for p in c.przypiecia]}
                       for c in w.czlony]}


def main(argv: list[str]) -> int:
    s = Slowniki.z_bazy()
    if "--sprawdz-slownik" in argv:
        print(json.dumps({"wierszy": len(s.slownik_jawny), "ostrzezenia": s.ostrzezenia,
                          "kluczy_skrotow": len(s.po_kluczu)}, ensure_ascii=False, indent=1))
        return 1 if s.ostrzezenia else 0
    akt_prawny = ""
    if "--akt" in argv:
        i = argv.index("--akt")
        akt_prawny = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    for n in argv:
        print(json.dumps(_opis(rozwiaz_norme(s, n, akt_prawny)), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
