"""Zadanie 4: sonda CELLAR po lukach we wspolnej numeracji rocznej UE.

Luki liczy sie lacznie dla wszystkich sektorow (numeracja UE jest wspolna),
wzorzec CELEX-a `^[0-9][0-9]{4}[A-Z][0-9]{4}$`. Kazdy brakujacy numer odpytuje
sie w wariantach sektor 2/3/4 x R/D/L. Kalibracja: numer istniejacy oddaje
przekierowanie (303), nieistniejacy 404.
"""
import concurrent.futures as cf
import os
import pathlib
import urllib.error
import urllib.request

BAZA = pathlib.Path("/danaco/projekty/danaco-lex")
WYNIK = BAZA / "kontrola/dociag-20260917/luki-ue-znalezione.tsv"
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
CELLAR = "http://publications.europa.eu/resource/celex/"
SEKTORY = ("2", "3", "4")
LITERY = ("R", "D", "L")
ROCZNIKI_OD = 2015


def luki():
    import psycopg
    with psycopg.connect(DSN) as polaczenie:
        wiersze = polaczenie.execute("""
            select substring(celex from 2 for 4)::int rok,
                   substring(celex from 7 for 4)::int numer
            from prawo_ue_budowa.akt_ue
            where celex ~ '^[0-9][0-9]{4}[A-Z][0-9]{4}$'
        """).fetchall()
    po_latach = {}
    for rok, numer in wiersze:
        po_latach.setdefault(rok, set()).add(numer)
    brak = []
    for rok, uzyte in sorted(po_latach.items()):
        if rok < ROCZNIKI_OD:
            continue
        for numer in range(1, max(uzyte) + 1):
            if numer not in uzyte:
                brak.append((rok, numer))
    return brak


def istnieje(celex):
    zad = urllib.request.Request(CELLAR + celex, method="HEAD",
                                 headers={"User-Agent": "danaco-lex/1.0"})
    klasa = urllib.request.HTTPRedirectHandler
    otwieracz = urllib.request.build_opener(type("Bez", (klasa,), {
        "redirect_request": lambda *a, **k: None})())
    try:
        with otwieracz.open(zad, timeout=60) as odp:
            return odp.status != 404
    except urllib.error.HTTPError as blad:
        return blad.code != 404
    except Exception:
        return False


def zbadaj(zadanie):
    rok, numer = zadanie
    znalezione = []
    for sektor in SEKTORY:
        for litera in LITERY:
            celex = f"{sektor}{rok}{litera}{numer:04d}"
            if istnieje(celex):
                znalezione.append(celex)
    return (rok, numer, znalezione)


def main():
    brak = luki()
    print(f"luk do zbadania: {len(brak)}", flush=True)
    with WYNIK.open("w", encoding="utf-8") as wy, cf.ThreadPoolExecutor(max_workers=12) as pula:
        for n, (rok, numer, znalezione) in enumerate(pula.map(zbadaj, brak), 1):
            for celex in znalezione:
                wy.write(f"{rok}\t{numer}\t{celex}\n")
                wy.flush()
            if n % 50 == 0:
                print(f"{n}/{len(brak)}", flush=True)
    print("KONIEC", flush=True)


main()
