#!/usr/bin/env python
"""Pomiar rozjazdu skład ↔ baza dla aktów centralnych.

Sprawdzianem biegu naprawczego jest zestawienie liczb, nie brak komunikatu
o błędzie. Skrypt liczy na całości `akty.akt_tekst`, w trzech klasach:
zgodność bajtowa, różnica wyłącznie w białych znakach, rozjazd treści.

Odciski liczy baza (`md5`), żeby nie przesyłać treści 164 tys. aktów przez
połączenie. Postać znormalizowana to ciągi białych znaków ściśnięte do spacji.

Czego się spodziewać po 21.09.2026: biblioteka jest nowsza od bazy. Naprawa 133 zdjęła
z 31 886 plików napis „Pokaż całość" (ogon zrzutu strony wydawcy), a naprawa 135 dołożyła
metryczkę 1 028 aktom — metryczka nie wchodzi do porównania (odcinana przed odciskiem),
ale zdjęty napis już tak. Te pozycje wyjdą jako rozjazd i **to jest poprawny wynik**:
baza niesie starszą treść i zostanie zbudowana od nowa z biblioteki.

Użycie: python-lex kontrola/rozjazd_sklad_baza.py [plik_wyniku.tsv]
"""
import hashlib
import os
import re
import sys

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla_biblioteka/akty"
BIALE = re.compile(r"\s+")

ZAPYTANIE = """
SELECT a.eli,
       md5(t.tekst),
       md5(btrim(regexp_replace(t.tekst, '\\s+', ' ', 'g'))),
       length(t.tekst)
  FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
"""


KATALOG_PUBLIKATORA = {"DU": ("dziennik-ustaw", "DzU"), "MP": ("monitor-polski", "MP")}


def sciezka_skladu(eli: str) -> str:
    """Adres ELI → plik biblioteki: katalog pełną nazwą, w nazwie pliku skrót wydawcy."""
    pub, rok, poz = eli.split("/")
    katalog, skrot = KATALOG_PUBLIKATORA.get(pub, (pub, pub))
    return f"{SKLAD}/{katalog}/{rok}/{skrot}_{rok}_{poz}.txt"


def tresc_pliku(tekst: str) -> str:
    """Sam dokument, bez metryczki biblioteki.

    Plik biblioteki zaczyna się metryczką, a baza niesie goły tekst ogłoszony — bez
    odcięcia metryczki każde porównanie odcisków wychodziłoby na rozjazd.
    """
    znacznik = "\nTreść:\n"
    i = tekst.find(znacznik)
    return tekst[i + len(znacznik):] if i >= 0 else tekst


def odciski(tekst: str) -> tuple[str, str]:
    surowy = hashlib.md5(tekst.encode("utf-8")).hexdigest()
    zwarty = BIALE.sub(" ", tekst).strip()
    return surowy, hashlib.md5(zwarty.encode("utf-8")).hexdigest()


def main() -> None:
    # Pierwszy argument: plik wyniku. Drugi: ile aktów sprawdzić (próba zamiast całości —
    # pełny bieg czyta 164 tys. plików i trwa kilkanaście minut).
    wynik = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else None
    ile = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    con = psycopg.connect(os.environ.get("DANACO_LEX_DSN",
                                        "host=127.0.0.1 dbname=lex user=lex_budowa"))
    licznik = {"zgodny": 0, "biale": 0, "rozjazd": 0, "brak-pliku": 0}
    wiersze = []
    zapytanie = ZAPYTANIE + (f" LIMIT {ile}" if ile else "")
    for eli, md5_baza, md5_baza_zwarty, dl_baza in con.execute(zapytanie):
        plik = sciezka_skladu(eli)
        if not os.path.exists(plik):
            licznik["brak-pliku"] += 1
            continue
        with open(plik, encoding="utf-8", errors="replace") as f:
            tekst = f.read()
        md5_sklad, md5_sklad_zwarty = odciski(tresc_pliku(tekst))
        if md5_sklad == md5_baza:
            licznik["zgodny"] += 1
            continue
        klasa = "biale" if md5_sklad_zwarty == md5_baza_zwarty else "rozjazd"
        licznik[klasa] += 1
        wiersze.append((eli, klasa, dl_baza, len(tekst)))

    razem = sum(licznik.values())
    for nazwa in ("zgodny", "biale", "rozjazd", "brak-pliku"):
        udzial = 100.0 * licznik[nazwa] / razem if razem else 0.0
        print(f"{nazwa:12s} {licznik[nazwa]:>7d}  {udzial:5.1f} %")
    print(f"{'razem':12s} {razem:>7d}")

    if wynik:
        with open(wynik, "w", encoding="utf-8") as f:
            f.write("eli\tklasa\tznakow_baza\tznakow_sklad\n")
            f.writelines("\t".join(str(x) for x in w) + "\n" for w in wiersze)
        print(f"wykaz niezgodnych: {wynik} ({len(wiersze)} wierszy)")


if __name__ == "__main__":
    main()
