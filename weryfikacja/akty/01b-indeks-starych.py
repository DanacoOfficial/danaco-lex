"""Krok 1b. Indeks materiału ze starego systemu Danaco.

Trzy zbiory, których nie obejmuje krok 1, bo nie są pobraniem z ELI:

* `przepisane/DU_rok_poz.json` — teksty przepisane ręcznie ze skanu ogłoszenia.
  To najlepsza postać tekstu dla przedwojennych roczników, gdzie PDF jest
  wyłącznie obrazem i żadna ekstrakcja maszynowa nie da czytelnej treści.
* `wersje-tekstow/DU_rok_poz/DU_rok_poz-T.txt.zst` — wyciągnięte teksty
  jednolite ułożone katalogiem według aktu macierzystego. Katalog nadrzędny
  jest niezależnym świadectwem łańcucha tekstów jednolitych, więc porównujemy
  go z łańcuchem odczytanym z rejestru.
* `wyciag/akty-segregacja/jednostki/DUrok.poz.jsonl` — jednostki redakcyjne
  ze starej bazy; liczymy je, bo obecność treści w starej bazie jest osobnym
  źródłem, nawet gdy nie jest najlepszym tekstem.

Wynik: wynik/indeks-starych.jsonl
"""

import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reguly import (  # noqa: E402
    KATALOG_WYCIAGU,
    KATALOG_WYNIKU,
    KATALOG_ZRODEL,
    ocen_tekst,
)

_NAZWA_DU = re.compile(r"^(DU|MP)_(\d+)_(\d+)")
# Katalog jednostek ze starej bazy używa trzech konwencji nazw naraz:
# "DU_1918_17.jsonl", "DU2026.100.jsonl" oraz skrótu własnego ("KC.jsonl").
# Dwie pierwsze rozbieramy wyrażeniem, trzecią mapujemy przez akty_zrodlo.
_NAZWA_JEDNOSTKI = re.compile(r"^(DU|MP)[_]?(\d{4})[_.](\d+)\.jsonl$")
_NAZWA_WERSJI = re.compile(r"^(DU|MP)_(\d+)_(\d+)-([A-Z])\.txt\.zst$")


def suma_kontrolna(sciezka):
    """Suma kontrolna pliku. Liczona także tutaj, bo wykrywanie duplikatów
    bajtowych ma obejmować materiał ze starego systemu na równi z pobranym
    z ELI — inaczej kopia tego samego tekstu pod dwoma nazwami umknęłaby."""
    skrot = hashlib.sha256()
    with open(sciezka, "rb", buffering=0) as plik:
        while True:
            porcja = plik.read(1 << 20)
            if not porcja:
                break
            skrot.update(porcja)
    return skrot.hexdigest()


def eli_z_nazwy(nazwa):
    dopasowanie = _NAZWA_DU.match(nazwa)
    if not dopasowanie:
        return None
    publikator, rok, pozycja = dopasowanie.groups()
    return f"{publikator}/{int(rok)}/{int(pozycja)}"


def przejdz_przepisane(zapisz):
    katalog = os.path.join(KATALOG_ZRODEL, "przepisane")
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".json"):
            continue
        eli = eli_z_nazwy(nazwa)
        sciezka = os.path.join(katalog, nazwa)
        wpis = {
            "korpus": "przepisane",
            "sciezka": sciezka,
            "eli": [eli] if eli else [],
            "wady": [] if eli else ["plik-bez-pozycji-w-rejestrze"],
            "rozmiar": os.path.getsize(sciezka),
            "sha256": suma_kontrolna(sciezka),
        }
        try:
            with open(sciezka, encoding="utf-8") as plik:
                dane = json.load(plik)
        except (OSError, ValueError) as blad:
            wpis["wady"].append("json-nieczytelny")
            wpis["powod"] = str(blad)
            zapisz(wpis)
            continue
        # Treść bierzemy z wszystkich pól tekstowych rekordu: układ pliku
        # różni się między rocznikami, a do oceny jakości liczy się sam tekst.
        tekst = json.dumps(dane, ensure_ascii=False)
        miary = ocen_tekst(tekst)
        wpis.update({k: v for k, v in miary.items() if k != "wady"})
        wpis["wady"].extend(miary["wady"])
        # Część plików przepisanych trzyma listę fragmentów zamiast obiektu;
        # tytuł odczytujemy tylko wtedy, gdy struktura na to pozwala.
        wpis["tytul_zrodlowy"] = dane.get("nazwa") if isinstance(dane, dict) else None
        zapisz(wpis)


def przejdz_wersje_tekstow(zapisz):
    katalog = os.path.join(KATALOG_ZRODEL, "wersje-tekstow")
    if not os.path.isdir(katalog):
        return
    for nazwa_kat in sorted(os.listdir(katalog)):
        sciezka_kat = os.path.join(katalog, nazwa_kat)
        if not os.path.isdir(sciezka_kat):
            continue
        eli_macierzysty = eli_z_nazwy(nazwa_kat)
        for nazwa in sorted(os.listdir(sciezka_kat)):
            dopasowanie = _NAZWA_WERSJI.match(nazwa)
            if not dopasowanie:
                continue
            publikator, rok, pozycja, typ = dopasowanie.groups()
            eli = f"{publikator}/{int(rok)}/{int(pozycja)}"
            sciezka = os.path.join(sciezka_kat, nazwa)
            wpis = {
                "korpus": "wersje-tekstow",
                "sciezka": sciezka,
                "eli": [eli],
                "eli_macierzysty": eli_macierzysty,
                "typ_tekstu": typ,
                "rozmiar": os.path.getsize(sciezka),
                "sha256": suma_kontrolna(sciezka),
                "wady": [],
            }
            try:
                wynik = subprocess.run(
                    ["zstd", "-dc", sciezka], capture_output=True, timeout=120
                )
                tekst = wynik.stdout.decode("utf-8", "replace")
            except Exception as blad:  # noqa: BLE001
                wpis["wady"].append("zstd-nieodczytany")
                wpis["powod"] = str(blad)
                zapisz(wpis)
                continue
            miary = ocen_tekst(tekst)
            wpis.update({k: v for k, v in miary.items() if k != "wady"})
            wpis["wady"].extend(miary["wady"])
            if miary["znakow"] < 200:
                wpis["wady"].append("brak-tresci")
            zapisz(wpis)


def mapa_skrotow_na_eli():
    """Skrót własny starej bazy -> identyfikator ELI.

    Stara baza nazywa część aktów skrótem ("KC", "EKPC"), a nie adresem
    publikacyjnym. Bez tej mapy 552 pliki jednostek — w tym wszystkie kodeksy —
    wypadłyby z wykazu, a to są akty najczęściej używane."""
    mapa = {}
    sciezka = os.path.join(KATALOG_WYCIAGU, "akty", "akty_zrodlo.0001.jsonl.zst")
    if not os.path.exists(sciezka):
        return mapa
    wynik = subprocess.run(["zstd", "-dc", sciezka], capture_output=True)
    for wiersz in wynik.stdout.decode("utf-8", "replace").splitlines():
        if not wiersz.strip():
            continue
        rekord = json.loads(wiersz)
        skrot, eli = rekord.get("skrot"), rekord.get("eli")
        if skrot and eli:
            mapa[skrot] = eli
    return mapa


def przejdz_jednostki(zapisz):
    katalog = os.path.join(KATALOG_WYCIAGU, "akty-segregacja", "jednostki")
    if not os.path.isdir(katalog):
        return
    mapa = mapa_skrotow_na_eli()
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".jsonl"):
            continue
        dopasowanie = _NAZWA_JEDNOSTKI.match(nazwa)
        if dopasowanie:
            publikator, rok, pozycja = dopasowanie.groups()
            eli = f"{publikator}/{int(rok)}/{int(pozycja)}"
            sposob = "nazwa-pliku"
        else:
            skrot = nazwa[:-6]
            eli = mapa.get(skrot)
            sposob = "skrot-przez-akty-zrodlo"
        sciezka = os.path.join(katalog, nazwa)
        jednostek = 0
        znakow = 0
        with open(sciezka, "rb") as plik:
            for wiersz in plik:
                if wiersz.strip():
                    jednostek += 1
                    znakow += len(wiersz)
        zapisz(
            {
                "korpus": "stara-baza-jednostki",
                "sciezka": sciezka,
                "eli": [eli] if eli else [],
                "sposob_dopasowania": sposob,
                "jednostek": jednostek,
                "znakow": znakow,
                "rozmiar": os.path.getsize(sciezka),
                "sha256": suma_kontrolna(sciezka),
                "wady": ([] if jednostek else ["brak-tresci"])
                + ([] if eli else ["plik-bez-pozycji-w-rejestrze"]),
            }
        )


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    wyjscie = os.path.join(KATALOG_WYNIKU, "indeks-starych.jsonl")
    licznik = {"n": 0}
    with open(wyjscie, "w", encoding="utf-8") as plik_wy:

        def zapisz(wpis):
            plik_wy.write(json.dumps(wpis, ensure_ascii=False) + "\n")
            licznik["n"] += 1

        przejdz_przepisane(zapisz)
        print(f"przepisane: {licznik['n']}", flush=True)
        poprzednio = licznik["n"]
        przejdz_wersje_tekstow(zapisz)
        print(f"wersje-tekstow: {licznik['n'] - poprzednio}", flush=True)
        poprzednio = licznik["n"]
        przejdz_jednostki(zapisz)
        print(f"stara-baza-jednostki: {licznik['n'] - poprzednio}", flush=True)
    print(f"razem: {licznik['n']}", flush=True)


if __name__ == "__main__":
    main()
