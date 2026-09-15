#!/usr/bin/env python3
"""Generator słownika aliasów skrótów aktów → `wspolne.alias_skrotu`.

Po co
-----
`akty.akt.skrot` trzyma najwyżej jedną postać skrótu na akt, a prawnik pisze
tę samą nazwę na wiele sposobów: „KC", „k.c.", „k. c.", „kc", „kodeks cywilny",
„kodeksu cywilnego", „kodeksie cywilnym". Rozbiór zapytania ma sprowadzać
wszystkie te formy do jednego `akt_id`. Ten generator rozwija skrót i nazwę
potoczną aktu w rodzinę wariantów pisowni i odmiany i wstawia je do
`wspolne.alias_skrotu`.

Zbiór docelowy
--------------
Akty niosące realny skrót prawniczy — skrót spoza wzorca adresu publikacyjnego
`DU…/MP…`. To wszystkie kodeksy, ordynacja, „Prawo …" i ważne ustawy ze
skrótem. Adresy publikacyjne w kolumnie `skrot` nie są nazwą i nie wchodzą.

Fleksja
-------
Środowisko lex nie ma pewnej biblioteki morfologicznej, więc odmianę robimy
regułami sufiksowymi dla rzeczowników rodzajowych aktu (kodeks, prawo, ustawa,
ordynacja, konstytucja, konwencja, regulamin, przepisy, traktat, dekret) wraz
ze zgodą przymiotnika w dopełniaczu i miejscowniku. Dla nazw złożonych, gdzie
ogon jest już w dopełniaczu („Kodeks postępowania cywilnego"), odmieniamy sam
wyraz główny — ogon zostaje.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata

import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"

# — normalizacja klucza, zgodna z uslugi.zapytania.skroty.klucz —
BEZ_OGONKOW = str.maketrans({"ł": "l", "Ł": "L"})
RX_NIEZNAK = re.compile(r"[^a-z0-9]+")


def klucz(tekst: str) -> str:
    """Klucz porównawczy: małe litery, bez diakrytyków, bez interpunkcji i spacji."""
    rozlozony = unicodedata.normalize("NFKD", tekst.translate(BEZ_OGONKOW))
    bez_znakow = "".join(z for z in rozlozony if not unicodedata.combining(z))
    return RX_NIEZNAK.sub("", bez_znakow.lower())


def warianty_skrotu(skrot: str) -> list[tuple[str, str]]:
    """Warianty pisowni skrótu: (wariant, rodzaj).

    Dla skrótu będącego ciągiem wielkich liter (klasyczny kod: KC, KPC, KPK)
    dokładamy postać kropkową „K.C.", „k.c.", „k. c." i małe litery. Dla skrótu
    mieszanego („PrBank", „Konst. RP") kropkowanie liter nie ma sensu — dajemy
    postać dosłowną i jej wersję małymi literami.
    """
    out: list[tuple[str, str]] = []

    def dodaj(w: str, rodzaj: str) -> None:
        if w and (w, rodzaj) not in out:
            out.append((w, rodzaj))

    dodaj(skrot, "skrot-wersalik")
    dodaj(skrot.lower(), "skrot-wersalik")
    dodaj(skrot.upper(), "skrot-wersalik")

    # Klasyczny kod literowy: same wielkie litery, 2–5 znaków (KC, KPC, KKW).
    if re.fullmatch(r"[A-ZĄĆĘŁŃÓŚŹŻ]{2,5}", skrot):
        litery = list(skrot)
        dodaj(".".join(litery) + ".", "skrot-kropki")          # K.P.C.
        dodaj(".".join(l.lower() for l in litery) + ".", "skrot-kropki")  # k.p.c.
        dodaj(". ".join(l.lower() for l in litery) + ".", "skrot-kropki")  # k. p. c.
        dodaj(". ".join(litery) + ".", "skrot-kropki")         # K. P. C.
    return out


# — reguły fleksji rzeczownika rodzajowego aktu —
# wyraz główny (mianownik) → (dopełniacz, miejscownik, rodzaj gramatyczny)
GLOWA = {
    "kodeks": ("kodeksu", "kodeksie", "m"),
    "prawo": ("prawa", "prawie", "n"),
    "ustawa": ("ustawy", "ustawie", "f"),
    "ordynacja": ("ordynacji", "ordynacji", "f"),
    "konstytucja": ("konstytucji", "konstytucji", "f"),
    "konwencja": ("konwencji", "konwencji", "f"),
    "regulamin": ("regulaminu", "regulaminie", "m"),
    "przepisy": ("przepisów", "przepisach", "pl"),
    "traktat": ("traktatu", "traktacie", "m"),
    "dekret": ("dekretu", "dekrecie", "m"),
    "rozporzadzenie": ("rozporządzenia", "rozporządzeniu", "n"),
}


def _odmien_przymiotnik(slowo: str, rodzaj: str, przypadek: str) -> str | None:
    """Odmiana pojedynczego przymiotnika w dopełniaczu/miejscowniku wg rodzaju.

    Zwraca None, gdy wyraz nie wygląda na przymiotnik odmienialny tą regułą.
    """
    low = slowo.lower()
    if rodzaj in ("m", "n"):
        # cywilny/cywilne → cywilnego (dop.), cywilnym (msc.);
        # morski → morskiego, morskim.
        if low.endswith(("y", "e")):
            rdzen = slowo[:-1]
            return rdzen + ("ego" if przypadek == "dop" else "ym")
        if low.endswith("i"):
            rdzen = slowo[:-1]
            return rdzen + ("ego" if przypadek == "dop" else "im")
    elif rodzaj == "f":
        # podatkowa → podatkowej (dop. i msc.)
        if low.endswith("a"):
            return slowo[:-1] + "ej"
    return None


def warianty_nazwy(nazwa: str) -> list[tuple[str, str]]:
    """Warianty pełnej nazwy: mianownik + odmiana (dopełniacz, miejscownik)."""
    out: list[tuple[str, str]] = []

    def dodaj(w: str, rodzaj: str) -> None:
        w = w.strip()
        if w and (w, rodzaj) not in out:
            out.append((w, rodzaj))

    dodaj(nazwa, "nazwa-mianownik")
    dodaj(nazwa.lower(), "nazwa-mianownik")

    slowa = nazwa.split()
    if not slowa:
        return out
    glowa_norm = klucz(slowa[0])
    reg = GLOWA.get(glowa_norm)
    if reg is None:
        # Nazwa nie zaczyna się od rzeczownika rodzajowego (np. „o prawie
        # autorskim…") — odmiany nie generujemy, mianownik wystarczy.
        return out
    dop_glowa, msc_glowa, rodzaj_g = reg
    # Zachowaj wielkość pierwszej litery jak w oryginale.
    if slowa[0][:1].isupper():
        dop_glowa = dop_glowa.capitalize()
        msc_glowa = msc_glowa.capitalize()
    ogon = slowa[1:]

    for przypadek, glowa_forma in (("dop", dop_glowa), ("msc", msc_glowa)):
        nowy_ogon = list(ogon)
        # Jeżeli ogon to dokładnie jeden przymiotnik („cywilny", „bankowe",
        # „podatkowa"), uzgadniamy go z przypadkiem. Ogon dłuższy lub będący
        # frazą dopełniaczową („postępowania cywilnego") zostaje bez zmian.
        if len(ogon) == 1:
            odm = _odmien_przymiotnik(ogon[0], rodzaj_g, przypadek)
            if odm is not None:
                nowy_ogon = [odm]
        fraza = " ".join([glowa_forma, *nowy_ogon]) if nowy_ogon else glowa_forma
        dodaj(fraza, "nazwa-odmiana")
        dodaj(fraza.lower(), "nazwa-odmiana")
    return out


def zbierz_akt(akt_id: int, skrot: str, nazwa: str | None) -> list[tuple]:
    """Wszystkie wiersze alias_skrotu dla jednego aktu, bez duplikatów po kluczu."""
    surowe: list[tuple[str, str, str]] = []
    for w, r in warianty_skrotu(skrot):
        surowe.append((w, r, "akt-skrot"))
    if nazwa:
        for w, r in warianty_nazwy(nazwa):
            zrod = "akt-nazwa-potoczna" if r == "nazwa-mianownik" else "generator-fleksja"
            surowe.append((w, r, zrod))

    wiersze: list[tuple] = []
    widziane: set[str] = set()
    for wariant, rodzaj, zrodlo in surowe:
        wn = klucz(wariant)
        if not wn or wn in widziane:
            continue
        widziane.add(wn)
        wiersze.append((akt_id, wariant, wn, rodzaj, zrodlo))
    return wiersze


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dsn", default=DSN)
    ap.add_argument("--sucho", action="store_true",
                    help="policz i wypisz, nic nie wstawiaj")
    a = ap.parse_args()

    with psycopg.connect(a.dsn, autocommit=False) as pol:
        with pol.cursor() as cur:
            cur.execute(
                "SELECT id, skrot, nazwa_potoczna FROM akty.akt "
                "WHERE skrot IS NOT NULL AND skrot !~ '^(DU|MP)' "
                "ORDER BY id"
            )
            akty = cur.fetchall()

        wszystkie: list[tuple] = []
        for akt_id, skrot, nazwa in akty:
            wszystkie.extend(zbierz_akt(akt_id, skrot, nazwa))

        objete = len({w[0] for w in wszystkie})
        print(f"aktów objętych: {objete}")
        print(f"wariantów łącznie: {len(wszystkie)}")
        if objete:
            print(f"średnio na akt: {len(wszystkie) / objete:.1f}")

        if a.sucho:
            return 0

        with pol.cursor() as cur:
            cur.execute("TRUNCATE wspolne.alias_skrotu RESTART IDENTITY")
            cur.executemany(
                "INSERT INTO wspolne.alias_skrotu "
                "(akt_id, wariant, wariant_norm, rodzaj, zrodlo) "
                "VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (akt_id, wariant_norm) DO NOTHING",
                wszystkie,
            )
        pol.commit()
        print("wstawiono, zatwierdzono")
    return 0


if __name__ == "__main__":
    sys.exit(main())
