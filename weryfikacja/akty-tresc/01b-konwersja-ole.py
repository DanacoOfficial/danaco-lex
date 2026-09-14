"""Krok 1b. Konwersja plików w formatach biurowych na tekst.

W korpusie eli-T część pozycji ma rozszerzenie .pdf, a w środku dokument Worda
w formacie OLE (sygnatura D0 CF 11 E0) — pdftotext odrzuca je z kodem 1, więc bez
tej konwersji ich treść przepadłaby jako „ekstrakcja nieudana". Do tego dochodzą
pliki .doc i .rtf z korpusów eli-T i eli-W, dla których nie ma ekstraktora w Pythonie.

Konwersja idzie przez LibreOffice w trybie bezobsługowym. Każdy proces roboczy
dostaje własny katalog profilu, bo soffice uruchomiony równolegle na wspólnym
profilu przerywa pracę na blokadzie pliku.

Wynik: katalog pamięci podręcznej z plikami .txt nazwanymi sumą kontrolną ścieżki.
"""

import hashlib
import os
import subprocess
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_tresc import KORPUSY  # noqa: E402

KATALOG_PAMIECI = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "wynik", "konwersja-biurowa"
)
KATALOG_PROFILI = os.path.join(KATALOG_PAMIECI, "_profile")
SOFFICE = "/danaco/programy/bin/soffice"
LIMIT_CZASU = 180
PROCESOW = 4

ROZSZERZENIA_BIUROWE = (".doc", ".rtf", ".docx")


def nazwa_w_pamieci(sciezka):
    """Nazwa pliku wynikowego: suma kontrolna ścieżki źródłowej. Nazwy oryginalne
    powtarzają się między rocznikami, a LibreOffice zapisuje wynik pod nazwą
    bazową — bez sumy kontrolnej pliki nadpisywałyby się nawzajem."""
    return hashlib.sha1(sciezka.encode("utf-8")).hexdigest() + ".txt"


def do_konwersji():
    zadania = []
    for korpus in ("eli-T", "eli-W", "eli-U"):
        katalog = KORPUSY[korpus]
        for korzen, katalogi, pliki in os.walk(katalog):
            katalogi[:] = [k for k in katalogi if not k.startswith(".")]
            for nazwa in pliki:
                if nazwa.startswith("."):
                    continue
                sciezka = os.path.join(korzen, nazwa)
                niski = nazwa.lower()
                if not niski.endswith(ROZSZERZENIA_BIUROWE + (".pdf",)):
                    continue
                # O formacie rozstrzyga sygnatura pliku, nie rozszerzenie. W eli-T
                # rozminięcie idzie w obie strony: dokumenty Worda leżą pod nazwą
                # .pdf, a orzeczenia Trybunału w formacie PDF pod nazwą .doc.
                # LibreOffice na PDF-ie nazwanym .doc nie zwraca nic, więc taki plik
                # ma iść do pdftotext, a nie do konwersji.
                try:
                    with open(sciezka, "rb") as plik:
                        sygnatura = plik.read(4)
                except OSError:
                    continue
                if sygnatura != b"%PDF":
                    zadania.append(sciezka)
    return zadania


def konwertuj(sciezka):
    docelowy = os.path.join(KATALOG_PAMIECI, nazwa_w_pamieci(sciezka))
    if os.path.exists(docelowy):
        return ("pominiete", sciezka)
    profil = os.path.join(KATALOG_PROFILI, str(os.getpid()))
    os.makedirs(profil, exist_ok=True)
    roboczy = os.path.join(KATALOG_PAMIECI, "_robocze", str(os.getpid()))
    os.makedirs(roboczy, exist_ok=True)
    try:
        subprocess.run(
            [
                SOFFICE,
                "--headless",
                "--norestore",
                f"-env:UserInstallation=file://{profil}",
                "--convert-to",
                "txt:Text",
                "--outdir",
                roboczy,
                sciezka,
            ],
            capture_output=True,
            timeout=LIMIT_CZASU,
        )
    except (subprocess.TimeoutExpired, OSError):
        return ("blad", sciezka)
    baza = os.path.splitext(os.path.basename(sciezka))[0] + ".txt"
    wynikowy = os.path.join(roboczy, baza)
    if not os.path.exists(wynikowy):
        return ("brak-wyniku", sciezka)
    os.replace(wynikowy, docelowy)
    return ("gotowe", sciezka)


def main():
    os.makedirs(KATALOG_PAMIECI, exist_ok=True)
    os.makedirs(KATALOG_PROFILI, exist_ok=True)
    zadania = do_konwersji()
    print(f"do konwersji: {len(zadania)} plikow", flush=True)
    start = time.time()
    licznik = {}
    with Pool(processes=PROCESOW) as pula:
        for stan, sciezka in pula.imap_unordered(konwertuj, zadania, chunksize=1):
            licznik[stan] = licznik.get(stan, 0) + 1
            suma = sum(licznik.values())
            if suma % 50 == 0:
                print(f"  {suma}/{len(zadania)}, {time.time() - start:.0f} s, {licznik}", flush=True)
    print(f"gotowe: {licznik} w {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
