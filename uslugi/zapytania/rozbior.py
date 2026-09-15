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
# Sygnatura wg `sygnatura_norm`: rzymski wydział, człon literowy repertorium,
# numer i rocznik. Obejmuje też postać KIO („KIO 12/20", „KIO/UZP 2/07")
# i TSUE („C-345/19").
RX_SYGNATURA = re.compile(
    r"^\s*(?:"
    r"(?P<rzym>[IVXL]{1,5})\s+(?P<rep>[A-ZĄĆĘŁŃÓŚŹŻ][A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{0,6})\s*"
    r"(?P<nr>\d+)\s*/\s*(?P<rok>\d{2,4})"
    r"|KIO(?:/UZP)?\s+(?P<kio_nr>\d+)\s*/\s*(?P<kio_rok>\d{2,4})"
    r"|(?P<tsue>[CTF]-\d+/\d{2,4})"
    r"|(?P<tk>[KPUSKp]{1,2}\s+\d+/\d{2,4})"
    r")\s*(?:\(.*\))?\s*$"
)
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
    """Postać `sygnatura_norm`: pojedyncze spacje, ukośnik bez otoczenia spacjami."""
    s = " ".join((surowy or "").split())
    s = re.sub(r"\s*/\s*", "/", s)
    return s.strip()


def rozbierz(tekst: str) -> Rozbior:
    """Jedno wejście rozbioru. Kolejność prób jest kolejnością pewności trafienia."""
    goly = " ".join((tekst or "").split())

    # 1. Numer DanacoLex — tożsamość bytu, rozstrzyga bez reszty.
    m = RX_DANACOLEX.search(goly) or RX_GOLY_NUMER.match(goly)
    if m:
        return Rozbior(goly, "numer", True, numer=int(m.group(1)))

    # 2. Sygnatura orzeczenia — sprawdzana przed przepisem, bo „I ACa 249/09"
    #    nie zawiera „art." i nie ma z czym się pomylić.
    m = RX_SYGNATURA.match(goly)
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
        "ELI DU/1964/93", "ustawa o ochronie danych osobowych",
        "przedawnienie roszczeń majątkowych", "art. 178a § 4 kk",
    ]:
        wynik = rozbierz(zapytanie)
        print(f"{zapytanie!r:55s} → {json.dumps(wynik.jako_json(), ensure_ascii=False)}")
