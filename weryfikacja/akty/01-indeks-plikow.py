"""Krok 1. Indeks wszystkich plików treści z kontrolą jakości.

Przechodzi sześć korpusów, dla każdego pliku liczy sumę kontrolną i miary
jakości tekstu, a wykryte usterki zapisuje jako listę kodów. Niczego nie
usuwa ani nie przenosi — wada jest oznaczeniem, nie wyrokiem.

Wynik: weryfikacja/akty/wynik/indeks-plikow.jsonl (po wierszu na plik).
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reguly import (  # noqa: E402
    KATALOG_WYNIKU,
    KORPUSY,
    PLIK_REJESTRU,
    PROG_PDF_BEZ_TEKSTU,
    PROG_ZASLEPKI_HTML,
    czy_zapora,
    ocen_tekst,
    tekst_z_html,
)

# Ile stron PDF poddajemy ekstrakcji. Pełne teksty jednolite mają setki stron,
# a do rozstrzygnięcia „czy jest warstwa tekstowa i czy to nie bełkot" w
# zupełności wystarczy początek dokumentu. Bez tego limitu skan kilkuset
# najgrubszych plików trwałby dłużej niż cały pozostały korpus.
STRON_DO_EKSTRAKCJI = 30
LIMIT_CZASU_PDFTOTEXT = 120

_NAZWA_SEJM_PDF = re.compile(r"^(DU|MP)_(\d+)_(\d+)\.pdf$")
_FRONT_ELI = re.compile(r"^eli:\s*(\S+)\s*$", re.MULTILINE)

# Mapa nazwa pliku -> lista identyfikatorów ELI, budowana z rejestru.
# Wypełniana w procesie nadrzędnym przed rozwidleniem puli roboczej, dzięki
# czemu procesy potomne dzielą ją bez kosztu serializacji.
MAPA_NAZW = {}
MAPA_ADRESOW = {}


def zbuduj_mapy():
    with open(PLIK_REJESTRU, encoding="utf-8") as plik:
        rejestr = json.load(plik)
    for eli, pozycja in rejestr.items():
        adres = pozycja.get("address")
        if adres:
            MAPA_ADRESOW.setdefault(adres, []).append(eli)
        for tekst in pozycja.get("texts") or []:
            nazwa = (tekst.get("fileName") or "").strip()
            if nazwa:
                MAPA_NAZW.setdefault(nazwa, set()).add(eli)
    for nazwa in MAPA_NAZW:
        MAPA_NAZW[nazwa] = sorted(MAPA_NAZW[nazwa])
    return len(rejestr)


def suma_kontrolna(sciezka):
    skrot = hashlib.sha256()
    rozmiar = 0
    with open(sciezka, "rb", buffering=0) as plik:
        while True:
            porcja = plik.read(1 << 20)
            if not porcja:
                break
            rozmiar += len(porcja)
            skrot.update(porcja)
    return skrot.hexdigest(), rozmiar


def tekst_z_pdf(sciezka):
    """Zwraca (tekst, powod_bledu). Pusty tekst bez błędu oznacza sam skan."""
    try:
        wynik = subprocess.run(
            [
                "pdftotext", "-q", "-enc", "UTF-8",
                "-f", "1", "-l", str(STRON_DO_EKSTRAKCJI),
                sciezka, "-",
            ],
            capture_output=True,
            timeout=LIMIT_CZASU_PDFTOTEXT,
        )
    except subprocess.TimeoutExpired:
        return "", "pdftotext-przekroczyl-czas"
    except OSError as blad:
        return "", f"pdftotext-nie-uruchomiony:{blad}"
    if wynik.returncode != 0 and not wynik.stdout:
        return "", "pdftotext-blad-odczytu"
    return wynik.stdout.decode("utf-8", "replace"), None


def rozpoznaj_format(naglowek):
    """Rzeczywisty format pliku po bajtach nagłówka, nie po rozszerzeniu."""
    if naglowek.startswith(b"%PDF"):
        return "pdf"
    if naglowek.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "ole2"  # dokument Worda w starym formacie binarnym
    if naglowek.startswith(b"PK\x03\x04"):
        return "docx"  # kontener ZIP: docx, xlsx lub odt
    if naglowek.startswith(b"{\\rtf"):
        return "rtf"
    probka = naglowek[:512].lstrip().lower()
    if probka.startswith(b"<!doctype html") or probka.startswith(b"<html"):
        return "html"
    return "nieznany"


def eli_dla_sciezki(korpus, sciezka, nazwa):
    """Ustala, do której pozycji rejestru należy plik."""
    if korpus in ("eli-U", "eli-T", "eli-W"):
        # Nazwa pliku jest kluczem: rejestr podaje ją wprost w texts[].fileName.
        return MAPA_NAZW.get(nazwa, []), "nazwa-pliku-z-rejestru"
    if korpus == "eli-sejm-html":
        czesci = sciezka.split(os.sep)
        try:
            publikator, rok = czesci[-3], czesci[-2]
            pozycja = int(nazwa[:-5])
            return [f"{publikator}/{int(rok)}/{pozycja}"], "sciezka-publikator-rok-pozycja"
        except (ValueError, IndexError):
            return [], "sciezka-nieczytelna"
    if korpus == "eli-sejm-pdf":
        dopasowanie = _NAZWA_SEJM_PDF.match(nazwa)
        if not dopasowanie:
            return [], "nazwa-nieczytelna"
        publikator, rok, pozycja = dopasowanie.groups()
        return [f"{publikator}/{int(rok)}/{int(pozycja)}"], "nazwa-publikator-rok-pozycja"
    if korpus == "nalegalu":
        adres = os.path.basename(os.path.dirname(sciezka))
        trafienia = MAPA_ADRESOW.get(adres)
        if trafienia:
            return trafienia, "adres-isap-z-rejestru"
        return [], "adres-isap-spoza-rejestru"
    return [], "korpus-nieobslugiwany"


def zbadaj(zadanie):
    korpus, sciezka = zadanie
    nazwa = os.path.basename(sciezka)
    wpis = {"korpus": korpus, "sciezka": sciezka, "nazwa": nazwa, "wady": []}
    try:
        stat = os.stat(sciezka)
    except OSError as blad:
        wpis["wady"].append("plik-nieodczytany")
        wpis["powod"] = str(blad)
        return wpis
    wpis["rozmiar"] = stat.st_size
    wpis["mtime"] = int(stat.st_mtime)

    elis, sposob = eli_dla_sciezki(korpus, sciezka, nazwa)
    wpis["eli"] = elis
    wpis["sposob_dopasowania"] = sposob
    if not elis:
        wpis["wady"].append("plik-bez-pozycji-w-rejestrze")

    if stat.st_size == 0:
        wpis["wady"].append("plik-pusty")
        wpis["sha256"] = None
        return wpis

    try:
        wpis["sha256"], _ = suma_kontrolna(sciezka)
    except OSError as blad:
        wpis["wady"].append("plik-nieodczytany")
        wpis["powod"] = str(blad)
        return wpis

    rozszerzenie = nazwa.rsplit(".", 1)[-1].lower()

    if rozszerzenie == "html":
        with open(sciezka, "rb") as plik:
            surowy = plik.read()
        if czy_zapora(surowy):
            wpis["wady"].append("strona-zapory")
        if stat.st_size < PROG_ZASLEPKI_HTML:
            wpis["wady"].append("zaslepka-html")
        tekst = tekst_z_html(surowy)
        miary = ocen_tekst(tekst)
        wpis.update({k: v for k, v in miary.items() if k != "wady"})
        wpis["wady"].extend(miary["wady"])
        if miary["znakow"] < PROG_PDF_BEZ_TEKSTU:
            wpis["wady"].append("brak-tresci")

    elif rozszerzenie == "pdf":
        with open(sciezka, "rb") as plik:
            naglowek = plik.read(4096)
        if czy_zapora(naglowek):
            wpis["wady"].append("strona-zapory")
        format_rzeczywisty = rozpoznaj_format(naglowek)
        if format_rzeczywisty != "pdf":
            # Serwer ELI oddaje część tekstów jednolitych jako dokument Worda
            # pod nazwą kończącą się na .pdf. To nie jest uszkodzenie pliku,
            # tylko niezgodność nazwy z treścią — i tak ją nazywamy, bo
            # „plik uszkodzony" skierowałoby naprawę w złą stronę.
            wpis["format_rzeczywisty"] = format_rzeczywisty
            wpis["wady"].append(f"format-niezgodny-z-nazwa:{format_rzeczywisty}")
            if format_rzeczywisty in ("ole2", "docx", "rtf"):
                wpis["wady"].append("tresc-nieoceniona-format-biurowy")
            wpis["znakow"] = None
            return wpis
        # Dla korpusu eli-sejm-pdf tekst wyekstrahowano już przy pobieraniu;
        # korzystamy z gotowego pliku, żeby nie mielić 14 GB po raz drugi.
        obok = sciezka[:-4] + ".tekst.txt"
        if korpus == "eli-sejm-pdf" and os.path.exists(obok):
            with open(obok, encoding="utf-8", errors="replace") as plik:
                tekst = plik.read()
            wpis["zrodlo_tekstu"] = "tekst.txt-z-pobierania"
        else:
            tekst, powod = tekst_z_pdf(sciezka)
            wpis["zrodlo_tekstu"] = "pdftotext"
            if powod:
                wpis["wady"].append(powod)
        miary = ocen_tekst(tekst)
        wpis.update({k: v for k, v in miary.items() if k != "wady"})
        wpis["wady"].extend(miary["wady"])
        if miary["znakow"] < PROG_PDF_BEZ_TEKSTU:
            wpis["wady"].append("pdf-bez-warstwy-tekstowej")

    elif rozszerzenie in ("rtf", "docx", "doc"):
        # Formatów biurowych nie rozbieramy: nie ma tu narzędzia, które
        # zrobiłoby to wiarygodnie, a zgadywanie dałoby fałszywe wady.
        wpis["znakow"] = None
        wpis["wady"].append("tresc-nieoceniona-format-biurowy")

    elif rozszerzenie == "md":
        with open(sciezka, "rb") as plik:
            surowy = plik.read()
        tekst = surowy.decode("utf-8", "replace")
        dopasowanie = _FRONT_ELI.search(tekst[:4000])
        if dopasowanie:
            wpis["eli_z_naglowka"] = dopasowanie.group(1)
            if not wpis["eli"]:
                wpis["eli"] = [dopasowanie.group(1)]
                wpis["sposob_dopasowania"] = "eli-z-naglowka-markdown"
                if "plik-bez-pozycji-w-rejestrze" in wpis["wady"]:
                    wpis["wady"].remove("plik-bez-pozycji-w-rejestrze")
        miary = ocen_tekst(tekst)
        wpis.update({k: v for k, v in miary.items() if k != "wady"})
        wpis["wady"].extend(miary["wady"])
        if miary["znakow"] < PROG_PDF_BEZ_TEKSTU:
            wpis["wady"].append("brak-tresci")
    else:
        wpis["wady"].append("rozszerzenie-nieobslugiwane")

    return wpis


def zbierz_pliki():
    """Lista (korpus, ścieżka) dla wszystkich plików treści."""
    zadania = []
    for korpus, opis in KORPUSY.items():
        katalog = opis["katalog"]
        if not os.path.isdir(katalog):
            print(f"UWAGA: brak katalogu {katalog} — korpus {korpus} pominięty")
            continue
        for sciezka_kat, _, pliki in os.walk(katalog):
            for nazwa in pliki:
                if nazwa.startswith("."):
                    continue
                niski = nazwa.lower()
                if korpus == "eli-sejm-pdf" and not niski.endswith(".pdf"):
                    # .json i .tekst.txt to materiał pomocniczy pobierania,
                    # nie osobne teksty aktu.
                    continue
                if korpus == "nalegalu" and niski != "index.md":
                    # orzecznictwo.md i README.md nie są tekstem aktu.
                    continue
                if niski.endswith((".log", ".txt")) and korpus != "nalegalu":
                    continue
                zadania.append((korpus, os.path.join(sciezka_kat, nazwa)))
    return zadania


def main():
    start = time.time()
    liczba_pozycji = zbuduj_mapy()
    print(f"rejestr: {liczba_pozycji} pozycji, {len(MAPA_NAZW)} nazw plików", flush=True)
    zadania = zbierz_pliki()
    print(f"plików do zbadania: {len(zadania)}", flush=True)
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    wyjscie = os.path.join(KATALOG_WYNIKU, "indeks-plikow.jsonl")
    zrobione = 0
    with open(wyjscie, "w", encoding="utf-8") as plik_wy:
        with Pool(processes=20) as pula:
            for wpis in pula.imap_unordered(zbadaj, zadania, chunksize=16):
                plik_wy.write(json.dumps(wpis, ensure_ascii=False) + "\n")
                zrobione += 1
                if zrobione % 5000 == 0:
                    print(
                        f"{zrobione}/{len(zadania)} "
                        f"({time.time() - start:.0f} s)",
                        flush=True,
                    )
    print(f"gotowe: {zrobione} wpisów w {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
