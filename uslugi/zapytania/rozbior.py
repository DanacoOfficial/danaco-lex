#!/usr/bin/env python3
"""Rozbiór zapytania bez modelu — rozdz. 13.1 planu, budżet poniżej 1 ms.

Rozbiór odpowiada na jedno pytanie: czy zapytanie jest **adresowane**, to znaczy
czy wskazuje konkretny byt (numer DanacoLex, przepis, sygnaturę, ELI). Gdy tak —
tor dosłowny zwiera obwód i wektor nie jest liczony. Gdy nie — zapytanie jest
opisowe i idzie równolegle torem pełnotekstowym i wektorowym.

Rozbiór nie pyta żadnego składu i nie ładuje modelu: same wyrażenia regularne.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Wyrażenia wprost z tabeli rozdz. 13.1.
RX_DANACOLEX = re.compile(r"\[?DanacoLex nr (\d{10})\]?", re.IGNORECASE)
RX_GOLY_NUMER = re.compile(r"^\s*(\d{10})\s*$")
RX_ELI = re.compile(r"\b(?:ELI\s+)?(DU|MP)/(\d{4})/(\d+)\b", re.IGNORECASE)
RX_PRZEPIS = re.compile(
    r"(?:^|\b)(?P<rodzaj>art\.?|§|ust\.?)\s*(?P<numer>\d+[a-z]*(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]|\^\d+|_\d+)?)"
    r"(?:\s*§\s*(?P<paragraf>\d+[a-z]*))?"
    r"(?:\s*ust\.?\s*(?P<ustep>\d+[a-z]*))?"
    r"(?:\s*pkt\s*(?P<punkt>\d+[a-z]*))?"
    r"(?:\s+(?P<akt>[^,;]+?))?\s*$",
    re.IGNORECASE,
)
# Sygnatura orzeczenia. Formaty zmierzone na `orzecznictwo.orzeczenie`
# (2 871 304 wiersze, 15.09.2026; udział według `sygnatura_norm`):
#
#   wydział + repertorium + miejsce  „II SA/Kr 291/10", „II SAB/Sz 103/13",
#                                    „KIO/UZP 1405/07"                       51,0 %
#   wydział + repertorium            „III CZP 34/20", „I ACa 249/09",
#                                    „VIII Kop 254/09", „IV P-Pm 100/12"      45,6 %
#   samo repertorium                 „K 43/05", „FSK 1952/04", „KIO 12/20"     2,3 %
#   TSUE                             „C-123/20", „C-16/06 P", „T-12/19"        0,6 %
#   ETPCz — numer skargi             „442/08"                                  0,3 %
#
# Razem 99,87 % orzeczeń rozpoznanych po surowej `sygnatura`; reszta to śmieci
# ekstrakcji („I C 206/12apelację", „IV SA/Wr 17/04 2") i puste sygnatury.
#
# Człon repertorium to wersaliki z co najwyżej trzema małymi literami
# („Ca", „AUa", „Nc-e", „AKzw", „AmE"). Ograniczenie jest celowe: słowo
# z opisu („Ustawa 12/20", „Uchwała 3/19") ma dłuższy ogon małych liter
# i nie zostanie wzięte za repertorium. Łączone sprawy („KIO 1/19|KIO 2/19",
# „C-101/11 i C-102/11") są listą takich członów.
# Wydział rzymski, czasem z numerem sekcji („XI 1Ca 527/13", „I 1 C 1547/15").
_WYDZIAL = r"(?:[IVXL]{1,6}(?:\s*\d{1,2}\s*|\s+))"
_REPERTORIUM = r"[A-Z]{1,7}(?:[a-z]{1,3}[A-Z]?)?(?:-[A-Za-z]{1,2})?"
# Miejsce po ukośniku („SA/Kr") albo drugi krótki człon po spacji („A Ca",
# „SO LD" — tak zapisane bywają starsze sygnatury sądów apelacyjnych i WSA).
_MIEJSCE = r"(?:(?:\s*/\s*|\s+)[A-ZĄĆĘŁŃÓŚŹŻ][A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ]{0,3})"
_NUMER_ROK = r"\d{1,6}(?:\s*-\s*\d{1,6})?\s*/\s*\d{2}(?:\d{2})?(?:/[A-Za-z0-9]{1,3})?"
_TSUE = r"[CTF]-\d{1,4}/\d{2}(?:\s+(?:P|PPU|R|DEP|AJ|OP|SA|REC|INT|TO))?"
_ETPCZ = r"\d{1,6}/\d{2}(?:\d{2})?"
_LACZNIK = r"(?:\s*[|,;]\s*|\s+[iI]\s+)"


def _wzor_sygnatury(wydzial: str) -> re.Pattern:
    czlon = (f"(?:{wydzial}{_REPERTORIUM}{_MIEJSCE}?\\s+{_NUMER_ROK}"
             f"|{_TSUE}|{_ETPCZ})")
    return re.compile(
        # Sygnatura przeklejona ze zdania bywa w nawiasie albo z kropką na końcu.
        rf"^[\s(„\"]*(?P<rdzen>{czlon}(?:{_LACZNIK}{czlon})*)\s*(?:\([^()]*\))?[\s.,:;)”\"]*$"
    )


RX_SYGNATURA = _wzor_sygnatury(_WYDZIAL + "?")
# Zapytanie wpisane w całości małymi literami („iii czp 34/20", „kio 12/20",
# „c-123/20") rozbieramy po podniesieniu do wersalików, ale tylko z wydziałem
# rzymskim albo „KIO" na czele: bez tego „ustawa 12/20" po podniesieniu
# wyglądałaby jak repertorium „USTAWA".
RX_SYGNATURA_Z_WYDZIALEM = _wzor_sygnatury(rf"(?:{_WYDZIAL}|(?=KIO[\s/]))")
# Zapytanie o akt jako całość — idzie do kolekcji `lex_akty`.
RX_AKT = re.compile(
    r"^\s*(ustaw[ay]|rozporz[ąa]dzeni[ae]|dekret|obwieszczeni[ae]|uchwa[łl][ay]|"
    r"zarz[ąa]dzeni[ae]|kodeks|konstytucj[ai]|umow[ay]\s+mi[ęe]dzynarodow)",
    re.IGNORECASE,
)

# Potoczne skróty kodeksów — wspólne z torem dosłownym z `katalogowanie/`.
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
    uwagi: list[str] = field(default_factory=list)

    def jako_json(self) -> dict:
        return {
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


def norm_jednostka(surowy: str) -> str:
    """Numer jednostki do postaci porównywalnej: bez spacji, indeks górny na `_n`."""
    s = (surowy or "").strip().lower().replace(" ", "")
    for znak, cyfra in zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"):
        s = s.replace(znak, "_" + cyfra)
    s = s.replace("^", "_")
    return re.sub(r"[.\s]+$", "", s)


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


def klucz_sygnatury(surowy: str) -> str:
    """Postać kolumny `orzecznictwo.orzeczenie.sygnatura_norm`.

    Baza trzyma sygnaturę wersalikami, bez polskich znaków („II SA/Łd" →
    „II SA/LD"), z kropkami i przecinkami zamienionymi na spację, pojedynczymi
    spacjami i ukośnikiem bez spacji. Porównanie idzie równością, żeby planista
    wziął indeks `orzeczenie_sygnatura_norm_idx`.
    """
    s = (surowy or "").translate(_BEZ_OGONKOW).upper()
    s = re.sub(r"[.,;:\"]", " ", s)
    s = " ".join(s.split())
    s = re.sub(r"(?<=\d) ?- ?(?=\d)", "-", s)  # zakres numerów „491 - 502/04"
    return re.sub(r"\s*/\s*", "/", s).strip()


def dopasuj_sygnature(tekst: str) -> re.Match | None:
    """Dopasowanie RX_SYGNATURA; zapytanie pisane małymi literami — po podniesieniu."""
    goly = " ".join((tekst or "").split())
    m = RX_SYGNATURA.match(goly)
    if m is None and goly and goly == goly.lower():
        m = RX_SYGNATURA_Z_WYDZIALEM.match(goly.upper())
    return m


def klucze_sygnatury(tekst: str) -> list[str]:
    """Klucze do porównania z `sygnatura_norm`, najpewniejszy pierwszy.

    Pierwszy klucz to całe zapytanie bez dopisku w nawiasie, drugi — sam rdzeń
    sygnatury bez przyrostka po numerze: baza pisze „C-16/06 P" jako „C-16/06",
    ale „C-204/21 R" zostawia z przyrostkiem, więc pytamy o obie postacie.
    """
    m = dopasuj_sygnature(tekst)
    if m is None:
        klucz = klucz_sygnatury(tekst)
        return [klucz] if klucz else []
    klucze = [klucz_sygnatury(m.group("rdzen"))]
    bez_przyrostka = re.sub(r"\s+(?:P|PPU|R|DEP|AJ|OP|SA|REC|INT|TO)$", "", klucze[0])
    if bez_przyrostka != klucze[0]:
        klucze.append(bez_przyrostka)
    return klucze


_PODZIAL_LISTY = re.compile(r"\s*[|,;]\s*|\s+i\s+|\s+I\s+(?=[CTF]-\d)")


def czlony_sygnatury(tekst: str, najwiecej: int = 20) -> list[str]:
    """Klucze pojedynczych spraw z listy sygnatur („II FSK 828/07, II FSK 916/07").

    Pusta lista, gdy zapytanie nie jest listą. Baza zapisuje sprawy łączone
    raz całą listą („KIO 1/19|KIO 2/19"), raz tylko pierwszą sygnaturą
    („SK 19/10") — tor dosłowny pyta o człony, gdy cała lista nie trafiła.
    """
    m = dopasuj_sygnature(tekst)
    if m is None:
        return []
    czlony = [klucz_sygnatury(c) for c in _PODZIAL_LISTY.split(m.group("rdzen"))]
    czlony = list(dict.fromkeys(c for c in czlony if c))
    return czlony[:najwiecej] if len(czlony) > 1 else []


def rozbierz(tekst: str) -> Rozbior:
    """Jedno wejście rozbioru. Kolejność prób jest kolejnością pewności trafienia."""
    goly = " ".join((tekst or "").split())

    # 1. Numer DanacoLex — tożsamość bytu, rozstrzyga bez reszty.
    m = RX_DANACOLEX.search(goly) or RX_GOLY_NUMER.match(goly)
    if m:
        return Rozbior(goly, "numer", True, numer=int(m.group(1)))

    # 2. Sygnatura orzeczenia — sprawdzana przed przepisem, bo „I ACa 249/09"
    #    nie zawiera „art." i nie ma z czym się pomylić.
    m = dopasuj_sygnature(goly)
    if m:
        return Rozbior(goly, "sygnatura", True, sygnatura=norm_sygnatura(goly))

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
        "ELI DU/1964/93", "ustawa o ochronie danych osobowych",
        "przedawnienie roszczeń majątkowych", "art. 178a § 4 kk",
    ]:
        wynik = rozbierz(zapytanie)
        print(f"{zapytanie!r:55s} → {json.dumps(wynik.jako_json(), ensure_ascii=False)}")
