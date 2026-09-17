"""Krok 2. Jakość treści aktów w naszym wyciągu.

Dla każdego aktu z wyciągu liczy objętość treści i te same miary jakości, którymi
krok 1 mierzy pliki źródłowe. Bez tej miary nie da się rozstrzygnąć, czy tekst
w wyciągu jest gorszy od tego, co leży w plikach — a to jest warunek wskazania
aktu do ponownego wczytania.

Źródło: zrodla/90-poza-baza/akty-segregacja/jednostki/<skrot>.jsonl — po jednym pliku
na akt, wiersz na jednostkę redakcyjną.

Wynik: weryfikacja/akty-tresc/wynik/jakosc-wyciagu.jsonl — wiersz na akt.
"""

import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_tresc import (  # noqa: E402
    KATALOG_WYCIAGU,
    KATALOG_WYNIKU,
    ocen_tekst,
)

KATALOG_JEDNOSTEK = os.path.join(KATALOG_WYCIAGU, "akty-segregacja", "jednostki")
PLIK_WYNIKU = os.path.join(KATALOG_WYNIKU, "jakosc-wyciagu.jsonl")

# Ile znaków treści aktu bierzemy do miar jakości. Udział złej diakrytyki i bełkotu
# jest stabilny po kilkudziesięciu tysiącach znaków, a Kodeks cywilny ma ich milion
# — pełny przebieg po korpusie kosztowałby godziny bez zmiany rozstrzygnięcia.
PROBKA_ZNAKOW = 120000


def przetworz(nazwa):
    sciezka = os.path.join(KATALOG_JEDNOSTEK, nazwa)
    skrot = nazwa[:-6] if nazwa.endswith(".jsonl") else nazwa
    jednostek = 0
    znakow = 0
    uszkodzonych_wierszy = 0
    probka = []
    dlugosc_probki = 0
    try:
        with open(sciezka, "rb") as plik:
            surowy = plik.read()
    except OSError as wyjatek:
        return {
            "skrot_wyciagu": skrot,
            "wady_wyciagu": ["plik-jednostek-nieczytelny"],
            "blad": type(wyjatek).__name__,
        }

    # Dzielimy po bajcie nowej linii, nigdy przez str.splitlines(). splitlines()
    # łamie także na U+0085 i U+2028, które występują w treści przepisów, i rozrywa
    # wiersz JSON w połowie — dałoby ciche uszkodzenie rekordu zamiast błędu.
    for wiersz in surowy.split(b"\n"):
        if not wiersz.strip():
            continue
        try:
            dane = json.loads(wiersz.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            uszkodzonych_wierszy += 1
            continue
        jednostek += 1
        tekst = str(dane.get("tekst") or "")
        znakow += len(tekst)
        if dlugosc_probki < PROBKA_ZNAKOW and tekst:
            probka.append(tekst)
            dlugosc_probki += len(tekst)

    ocena = ocen_tekst("\n".join(probka))
    wady = list(ocena.pop("wady"))
    if uszkodzonych_wierszy:
        wady.append("wiersze-nieparsowalne")
    if jednostek == 0:
        wady.append("brak-jednostek")
    if znakow == 0:
        wady.append("pusta-tresc")
    elif "pusta-tresc" in wady:
        # Miary liczone są na próbce; pustka w próbce przy niezerowej sumie znaków
        # znaczy tylko, że pierwsze jednostki są puste, a nie że akt jest pusty.
        wady.remove("pusta-tresc")

    return {
        "skrot_wyciagu": skrot,
        "jednostek": jednostek,
        "znakow_wyciagu": znakow,
        "znakow_probki": ocena["znakow"],
        "udzial_zlej_diakrytyki": ocena["udzial_zlej_diakrytyki"],
        "znakow_zlej_diakrytyki": ocena["znakow_zlej_diakrytyki"],
        "udzial_wyrazow_obcych": ocena["udzial_wyrazow_obcych"],
        "wierszy_nieparsowalnych": uszkodzonych_wierszy,
        "wady_wyciagu": sorted(set(wady)),
    }


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    start = time.time()
    nazwy = sorted(
        n for n in os.listdir(KATALOG_JEDNOSTEK) if n.endswith(".jsonl")
    )
    print(f"plikow jednostek: {len(nazwy)}", flush=True)
    zapisanych = 0
    with open(PLIK_WYNIKU, "w", encoding="utf-8") as wyjscie:
        with Pool(processes=5) as pula:
            for wiersz in pula.imap_unordered(przetworz, nazwy, chunksize=64):
                wyjscie.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
                zapisanych += 1
                if zapisanych % 5000 == 0:
                    print(f"  {zapisanych}, {time.time() - start:.0f} s", flush=True)
    print(f"gotowe: {zapisanych} aktow w {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
