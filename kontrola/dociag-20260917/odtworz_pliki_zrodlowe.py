"""Zadanie 2: odtworzenie plikow zrodlowych wskazanych przez akty.akt_tekst.zrodlo_plik.

Nazwa pliku w bazie jest nazwa nadana przez wydawce, wiec plik pobiera sie
z punktu /eli/acts/{pub}/{rok}/{poz}/text/{typ}/{nazwa}. Typ ustala sie z wykazu
tekstow aktu. Wynik: plik pod sciezka z bazy albo wpis w wykazie brakow.
"""
import concurrent.futures as cf
import os
import pathlib
import sys
import time
import urllib.request

BAZA = pathlib.Path("/danaco/projekty/danaco-lex")
WEJSCIE = BAZA / "kontrola/dociag-20260917/brak-pliku.tsv"
WYNIK = BAZA / "kontrola/dociag-20260917/wynik-zadanie2.tsv"
API = "https://api.sejm.gov.pl/eli/acts"


def pobierz(adres, limit=180):
    zad = urllib.request.Request(adres, headers={"User-Agent": "danaco-lex/1.0"})
    with urllib.request.urlopen(zad, timeout=limit) as odp:
        return odp.read()


def wykaz_tekstow(eli):
    import json
    return json.loads(pobierz(f"{API}/{eli}").decode("utf-8")).get("texts", [])


def zrob(wiersz):
    akt_id, eli, _postac, sciezka = wiersz
    cel = BAZA / sciezka
    if cel.exists() and cel.stat().st_size > 0:
        return (akt_id, eli, "juz-jest", sciezka)
    nazwa = cel.name
    for proba in range(3):
        try:
            typy = [t["type"] for t in wykaz_tekstow(eli) if t.get("fileName") == nazwa]
            break
        except Exception as blad:
            if proba == 2:
                return (akt_id, eli, "blad-metadanych", str(blad)[:120])
            time.sleep(2 * (proba + 1))
    if not typy:
        return (akt_id, eli, "brak-u-wydawcy", nazwa)
    for typ in typy:
        for proba in range(3):
            try:
                dane = pobierz(f"{API}/{eli}/text/{typ}/{nazwa}")
                if not dane:
                    break
                cel.parent.mkdir(parents=True, exist_ok=True)
                tymczas = cel.with_suffix(cel.suffix + ".czesc")
                tymczas.write_bytes(dane)
                os.replace(tymczas, cel)
                return (akt_id, eli, f"odtworzono-{typ}", f"{len(dane)}")
            except Exception as blad:
                if proba == 2:
                    ostatni = str(blad)[:120]
                    break
                time.sleep(2 * (proba + 1))
    return (akt_id, eli, "blad-pobrania", ostatni)


def main():
    wiersze = []
    for linia in WEJSCIE.read_text(encoding="utf-8").splitlines():
        if linia.strip():
            wiersze.append(linia.split("\t"))
    with WYNIK.open("w", encoding="utf-8") as wy, cf.ThreadPoolExecutor(max_workers=6) as pula:
        for n, wynik in enumerate(pula.map(zrob, wiersze), 1):
            wy.write("\t".join(str(p) for p in wynik) + "\n")
            wy.flush()
            if n % 50 == 0:
                print(f"{n}/{len(wiersze)}", flush=True)
    print("KONIEC", flush=True)


if __name__ == "__main__":
    sys.exit(main())
