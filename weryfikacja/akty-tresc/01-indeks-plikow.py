"""Krok 1. Indeks wszystkich plików treści aktów prawnych z oceną jakości.

Dla każdego pliku ustala, którego aktu dotyczy, wydobywa tekst i liczy miary
jakości. Wady zapisuje jako listę kodów. Niczego nie usuwa ani nie przenosi.

Wynik: weryfikacja/akty-tresc/wynik/indeks-plikow.jsonl — wiersz na plik.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_tresc import (  # noqa: E402
    KATALOG_WYNIKU,
    KORPUSY,
    PLIK_REJESTRU,
    PROG_ZASLEPKI_BAJTY,
    PROG_ZASLEPKI_ZNAKI,
    PROG_ZNAKOW_NA_STRONE,
    czy_zapora,
    naglowek_markdown,
    normalizuj_eli,
    ocen_tekst,
    tekst_z_html,
    tekst_z_markdown,
)

# Ile stron PDF poddajemy ekstrakcji. Teksty jednolite kodeksów mają po kilkaset
# stron, a do rozstrzygnięcia „czy jest warstwa tekstowa, czy to bełkot i czy
# diakrytyka jest poprawna" wystarcza początek dokumentu. Bez tego limitu skan
# kilkuset najgrubszych plików trwałby dłużej niż cały pozostały korpus.
STRON_DO_EKSTRAKCJI = 25
LIMIT_CZASU_PDFTOTEXT = 90

PLIK_WYNIKU = os.path.join(KATALOG_WYNIKU, "indeks-plikow.jsonl")
# Pamięć podręczna kroku 1b: treść plików biurowych przerobiona na tekst.
KATALOG_KONWERSJI = os.path.join(KATALOG_WYNIKU, "konwersja-biurowa")


def _tekst_z_konwersji(sciezka):
    """Tekst z pamięci podręcznej kroku 1b albo None, gdy konwersji nie było."""
    nazwa = hashlib.sha1(sciezka.encode("utf-8")).hexdigest() + ".txt"
    plik = os.path.join(KATALOG_KONWERSJI, nazwa)
    if not os.path.exists(plik):
        return None
    try:
        with open(plik, encoding="utf-8", errors="replace") as uchwyt:
            return uchwyt.read()
    except OSError:
        return None

_RE_SEJM_PDF = re.compile(r"^(DU|MP)_(\d{4})_(\d+)(\.tekst)?\.(pdf|json|txt)$")
_RE_PRZEPISANE = re.compile(r"^(DU|MP)_(\d{4})_(\d+)\.json$")
_RE_WERSJE = re.compile(r"^(DU|MP)_(\d{4})_(\d+)-([A-Z])\.txt\.zst$")

# Mapa (typ tekstu, publikator, rocznik, nazwa pliku) -> ELI, budowana z rejestru
# w procesie nadrzędnym przed rozwidleniem puli. Publikator i rocznik wchodzą do
# klucza, bo dwanaście nazw plików powtarza się między dwoma pozycjami rejestru
# i sama nazwa nie rozstrzyga, o który akt chodzi.
MAPA_NAZW = {}


def zbuduj_mape():
    with open(PLIK_REJESTRU, encoding="utf-8") as plik:
        rejestr = json.load(plik)
    for eli, pozycja in rejestr.items():
        publikator = pozycja.get("publisher")
        rocznik = str(pozycja.get("year"))
        for tekst in pozycja.get("texts") or []:
            nazwa = (tekst.get("fileName") or "").strip()
            if not nazwa:
                continue
            klucz = (tekst.get("type"), publikator, rocznik, nazwa)
            MAPA_NAZW.setdefault(klucz, []).append(eli)
    return len(rejestr)


def _pdf_na_tekst(sciezka):
    """Warstwa tekstowa PDF plus liczba stron. Zwraca (tekst, stron, blad)."""
    try:
        wynik = subprocess.run(
            ["pdftotext", "-q", "-l", str(STRON_DO_EKSTRAKCJI), "-enc", "UTF-8",
             sciezka, "-"],
            capture_output=True,
            timeout=LIMIT_CZASU_PDFTOTEXT,
        )
    except subprocess.TimeoutExpired:
        return "", 0, "pdftotext-przekroczony-czas"
    except OSError as blad:
        return "", 0, f"pdftotext-blad:{blad.errno}"
    tekst = wynik.stdout.decode("utf-8", errors="replace")
    # Podział strony w wyjściu pdftotext to znak wysuwu strony.
    stron = tekst.count("\f") or 1
    if wynik.returncode != 0 and not tekst:
        return "", stron, "pdftotext-kod-{}".format(wynik.returncode)
    return tekst, stron, None


def _docx_na_tekst(sciezka):
    """Tekst z .docx bez biblioteki zewnętrznej: document.xml odarty ze znaczników.
    Format jest zwykłym archiwum ZIP, więc zależność byłaby nieproporcjonalna
    do 566 plików."""
    try:
        with zipfile.ZipFile(sciezka) as archiwum:
            surowy = archiwum.read("word/document.xml").decode("utf-8", "replace")
    except (zipfile.BadZipFile, KeyError, OSError) as blad:
        return "", f"docx-nieczytelny:{type(blad).__name__}"
    surowy = surowy.replace("</w:p>", "\n")
    return tekst_z_html(surowy), None


def _zst_na_tekst(sciezka):
    try:
        wynik = subprocess.run(
            ["zstd", "-dc", sciezka], capture_output=True, timeout=120
        )
    except (subprocess.TimeoutExpired, OSError) as blad:
        return "", f"zstd-blad:{type(blad).__name__}"
    if wynik.returncode != 0:
        return "", "zstd-kod-{}".format(wynik.returncode)
    return wynik.stdout.decode("utf-8", errors="replace"), None


def _przepisany_na_tekst(sciezka):
    """Tekst aktu przepisanego ręcznie: preambuła, jednostki redakcyjne, załączniki
    sklejone w jeden ciąg. Liczy się objętość i jakość treści normatywnej, a nie
    układ pól, więc sklejenie jest tu wystarczające."""
    try:
        with open(sciezka, encoding="utf-8") as plik:
            dane = json.load(plik)
    except (OSError, ValueError) as blad:
        return "", None, f"json-nieczytelny:{type(blad).__name__}"
    if not isinstance(dane, dict):
        # W katalogu leżą też pliki robocze planu wymiany bazy — lista, nie akt.
        # Nie mają treści aktu, więc oznaczamy je, zamiast wywracać przebieg.
        return "", None, "plik-nie-jest-aktem"
    czesci = [str(dane.get("preambula") or "")]
    for jednostka in dane.get("jednostki") or []:
        if isinstance(jednostka, dict):
            czesci.append(str(jednostka.get("tekst") or ""))
    for zalacznik in dane.get("zalaczniki") or []:
        if isinstance(zalacznik, dict):
            czesci.append(str(zalacznik.get("tekst") or ""))
    return "\n".join(c for c in czesci if c), dane.get("skrot"), None


def _zadania_korpusu(korpus, katalog):
    for korzen, katalogi, pliki in os.walk(katalog):
        katalogi[:] = [k for k in katalogi if not k.startswith(".")]
        for nazwa in pliki:
            if nazwa.startswith("."):
                continue
            yield (korpus, os.path.join(korzen, nazwa), nazwa)


def _eli_dla_pliku(korpus, sciezka, nazwa):
    """Identyfikator aktu dla pliku plus sposób ustalenia. Zwraca (eli, postac, sposob).

    Postać mówi, czym ten plik jest wobec aktu: U to tekst ujednolicony utrzymywany
    przez Kancelarię Sejmu, T to ogłoszony tekst jednolity, H to tekst ogłoszony
    w HTML, O to tekst ogłoszony w PDF. Rozróżnienie jest tu, a nie w kroku 02, bo
    wynika z miejsca pliku na dysku i nazwy, a nie z rozstrzygnięcia o akcie.
    """
    czesci = sciezka.split(os.sep)
    if korpus in ("eli-U", "eli-T", "eli-W"):
        typ = korpus[-1]
        publikator = czesci[-3] if len(czesci) >= 3 else None
        rocznik = czesci[-2] if len(czesci) >= 2 else None
        kandydaci = MAPA_NAZW.get((typ, publikator, rocznik, nazwa)) or []
        if len(kandydaci) == 1:
            return kandydaci[0], typ, "rejestr-nazwa"
        if kandydaci:
            return kandydaci[0], typ, "rejestr-nazwa-niejednoznaczna"
        return None, typ, "brak-w-rejestrze"

    if korpus == "eli-sejm-html":
        if not nazwa.endswith(".html"):
            return None, "H", "nieznane-rozszerzenie"
        publikator = czesci[-3]
        rocznik = czesci[-2]
        pozycja = nazwa[:-5]
        if publikator in ("DU", "MP") and rocznik.isdigit() and pozycja.isdigit():
            return f"{publikator}/{int(rocznik)}/{int(pozycja)}", "H", "sciezka"
        return None, "H", "sciezka-nieczytelna"

    if korpus == "eli-sejm-pdf":
        dopasowanie = _RE_SEJM_PDF.match(nazwa)
        if not dopasowanie:
            return None, "O", "nazwa-nieczytelna"
        eli = f"{dopasowanie.group(1)}/{int(dopasowanie.group(2))}/{int(dopasowanie.group(3))}"
        if dopasowanie.group(5) == "json":
            return eli, "metryka", "nazwa"
        if dopasowanie.group(4):
            return eli, "O-tekst", "nazwa"
        return eli, "O", "nazwa"

    if korpus == "przepisane":
        dopasowanie = _RE_PRZEPISANE.match(nazwa)
        if not dopasowanie:
            return None, "przepisany", "nazwa-nieczytelna"
        return (
            f"{dopasowanie.group(1)}/{int(dopasowanie.group(2))}/{int(dopasowanie.group(3))}",
            "przepisany",
            "nazwa",
        )

    if korpus == "wersje-tekstow":
        dopasowanie = _RE_WERSJE.match(nazwa)
        if not dopasowanie:
            return None, "wersja", "nazwa-nieczytelna"
        return (
            f"{dopasowanie.group(1)}/{int(dopasowanie.group(2))}/{int(dopasowanie.group(3))}",
            "wersja-" + dopasowanie.group(4),
            "nazwa",
        )

    if korpus == "nalegalu":
        return None, "markdown", "naglowek"

    return None, None, "korpus-nieobslugiwany"


def przetworz(zadanie):
    """Osłona przebiegu: pojedynczy plik o nieoczekiwanej budowie ma zostać
    oznaczony jako wadliwy, a nie wywrócić skan stu osiemdziesięciu tysięcy
    plików w połowie."""
    try:
        return _przetworz(zadanie)
    except Exception as wyjatek:  # noqa: BLE001 - awaria pliku nie kończy przebiegu
        return {
            "korpus": zadanie[0],
            "sciezka": zadanie[1],
            "nazwa": zadanie[2],
            "eli": None,
            "wady": ["skan-pliku-wywrocil-sie"],
            "blad": f"{type(wyjatek).__name__}: {wyjatek}",
            "znakow": 0,
        }


def _przetworz(zadanie):
    korpus, sciezka, nazwa = zadanie
    try:
        bajty = os.path.getsize(sciezka)
    except OSError:
        return None

    eli, postac, sposob = _eli_dla_pliku(korpus, sciezka, nazwa)
    wiersz = {
        "korpus": korpus,
        "sciezka": sciezka,
        "nazwa": nazwa,
        "bajty": bajty,
        "eli": eli,
        "postac": postac,
        "sposob_dopasowania": sposob,
        "wady": [],
    }

    if korpus == "nalegalu":
        if nazwa != "index.md":
            return None
    if korpus == "eli-sejm-pdf" and postac == "metryka":
        # Sama metryka pozycji — zapisujemy fakt jej istnienia, treści nie niesie.
        wiersz["znakow"] = 0
        wiersz["ocena_pominieta"] = "plik-metryki"
        return wiersz
    if korpus == "przepisane" and not nazwa.endswith(".json"):
        return None

    if bajty == 0:
        wiersz["wady"].append("plik-zerowej-dlugosci")
        wiersz["znakow"] = 0
        return wiersz

    tekst = ""
    blad = None
    stron = None

    if korpus == "eli-sejm-html":
        try:
            with open(sciezka, encoding="utf-8", errors="replace") as plik:
                surowy = plik.read()
        except OSError as wyjatek:
            blad = f"odczyt:{type(wyjatek).__name__}"
            surowy = ""
        if surowy and czy_zapora(surowy):
            wiersz["wady"].append("strona-zapory")
        tekst = tekst_z_html(surowy)
        if "patrz oryginał" in surowy:
            if len(tekst) < 2000:
                wiersz["wady"].append("zaslepka-patrz-oryginal")
            else:
                # Korpus aktu jest, ale załączniki (tabele, wzory formularzy,
                # mapy) zostały w HTML zastąpione odsyłaczem do obrazu ogłoszenia.
                # To nie dyskwalifikuje pliku — dyskwalifikacja odrzuciłaby dobry
                # tekst ustawy budżetowej z powodu braku tabel w załącznikach —
                # ale musi być widoczne, bo treść aktu jest niepełna.
                wiersz["wady"].append("zalaczniki-tylko-w-oryginale")
                wiersz["zalacznikow_poza_html"] = surowy.count("patrz oryginał")
        if bajty < PROG_ZASLEPKI_BAJTY or len(tekst) < PROG_ZASLEPKI_ZNAKI:
            if "zaslepka-patrz-oryginal" not in wiersz["wady"]:
                wiersz["wady"].append("zaslepka-html")

    elif korpus in ("eli-U", "eli-T") or (korpus == "eli-sejm-pdf" and postac == "O"):
        # Jeżeli obok PDF leży gotowy wyciąg tekstu, bierzemy go zamiast ponownej
        # ekstrakcji — ten sam tekst kosztowałby kilkanaście minut procesora na korpus.
        obok = sciezka[:-4] + ".tekst.txt" if sciezka.endswith(".pdf") else None
        if obok and os.path.exists(obok):
            return None  # plik .tekst.txt zostanie zindeksowany osobno jako O-tekst
        # Rozszerzenie .pdf nie jest dowodem na format. W korpusie eli-T leżą
        # dokumenty Worda zapisane pod nazwą .pdf; pdftotext odrzuca je z kodem 1,
        # więc sprawdzamy sygnaturę i sięgamy po konwersję z kroku 1b.
        try:
            with open(sciezka, "rb") as uchwyt:
                sygnatura = uchwyt.read(4)
        except OSError:
            sygnatura = b""
        if sciezka.lower().endswith(".pdf") and sygnatura != b"%PDF":
            wiersz["wady"].append("plik-nie-jest-pdf-mimo-rozszerzenia")
        if not sciezka.lower().endswith(".pdf") and sygnatura == b"%PDF":
            wiersz["wady"].append("plik-jest-pdf-mimo-rozszerzenia")
        if sygnatura != b"%PDF":
            tekst = _tekst_z_konwersji(sciezka)
            if tekst is None:
                tekst = ""
                blad = "brak-konwersji-formatu-biurowego"
            else:
                wiersz["zrodlo_tekstu"] = "konwersja-libreoffice"
        else:
            tekst, stron, blad = _pdf_na_tekst(sciezka)
            if not blad:
                na_strone = len(tekst) / max(stron, 1)
                if na_strone < PROG_ZNAKOW_NA_STRONE:
                    wiersz["wady"].append("pdf-bez-warstwy-tekstowej")
            wiersz["stron_zbadanych"] = stron

    elif korpus == "eli-sejm-pdf" and postac == "O-tekst":
        try:
            with open(sciezka, encoding="utf-8", errors="replace") as plik:
                tekst = plik.read()
        except OSError as wyjatek:
            blad = f"odczyt:{type(wyjatek).__name__}"
        if czy_zapora(tekst):
            wiersz["wady"].append("strona-zapory")
        # Skan rozpoznajemy po rozjeździe między objętością PDF a objętością tekstu:
        # ogłoszenie złożone z obrazów waży setki kilobajtów i oddaje kilkaset znaków
        # nagłówka, podczas gdy ten sam akt z warstwą tekstową oddaje ich tysiące.
        # Sam próg na liczbie znaków pomyliłby skan z krótkim rozporządzeniem.
        sciezka_pdf = sciezka[: -len(".tekst.txt")] + ".pdf"
        try:
            bajty_pdf = os.path.getsize(sciezka_pdf)
        except OSError:
            bajty_pdf = 0
        wiersz["bajty_pdf"] = bajty_pdf
        # Próg na samej liczbie znaków pomyliłby skan z krótkim rozporządzeniem
        # zmieniającym: takie akty z 2026 r. mają po tysiąc znaków przy PDF ważącym
        # 150 kB, bo ISAP osadza w nich pełne kroje pisma. Brak warstwy tekstowej
        # poznajemy po tym, że z pliku nie wychodzi nawet nagłówek aktu.
        if bajty_pdf >= 20000 and len(tekst) < 300:
            wiersz["wady"].append("pdf-bez-warstwy-tekstowej")

    elif korpus == "eli-W":
        try:
            with open(sciezka, "rb") as uchwyt:
                sygnatura = uchwyt.read(4)
        except OSError:
            sygnatura = b""
        if sygnatura == b"%PDF":
            # Zdarza się plik PDF pod nazwą .doc — o formacie rozstrzyga sygnatura.
            wiersz["wady"].append("plik-jest-pdf-mimo-rozszerzenia")
            tekst, stron, blad = _pdf_na_tekst(sciezka)
            wiersz["stron_zbadanych"] = stron
        elif nazwa.lower().endswith(".docx"):
            tekst, blad = _docx_na_tekst(sciezka)
        else:
            # .doc i .rtf idą przez konwersję LibreOffice z kroku 1b; bez niej
            # zostałyby oznaczone jako format bez ekstraktora, a nie jako brak treści.
            tekst = _tekst_z_konwersji(sciezka)
            if tekst is None:
                wiersz["znakow"] = 0
                wiersz["ocena_pominieta"] = "format-bez-ekstraktora"
                return wiersz
            wiersz["zrodlo_tekstu"] = "konwersja-libreoffice"

    elif korpus == "nalegalu":
        try:
            with open(sciezka, encoding="utf-8", errors="replace") as plik:
                surowy = plik.read()
        except OSError as wyjatek:
            blad = f"odczyt:{type(wyjatek).__name__}"
            surowy = ""
        naglowek = naglowek_markdown(surowy)
        wiersz["eli"] = normalizuj_eli(naglowek.get("eli") or naglowek.get("address"))
        wiersz["adres"] = naglowek.get("address")
        wiersz["status_zrodlowy"] = naglowek.get("status")
        wiersz["tytul_zrodlowy"] = naglowek.get("title")
        wiersz["zrodlo_nalegalu"] = naglowek.get("source")
        tekst = tekst_z_markdown(surowy)

    elif korpus == "przepisane":
        tekst, skrot, blad = _przepisany_na_tekst(sciezka)
        if skrot:
            wiersz["eli"] = wiersz["eli"] or normalizuj_eli(skrot)

    elif korpus == "wersje-tekstow":
        tekst, blad = _zst_na_tekst(sciezka)

    if blad:
        wiersz["wady"].append("ekstrakcja-nieudana")
        wiersz["blad"] = blad

    ocena = ocen_tekst(tekst)
    wiersz["wady"] = sorted(set(wiersz["wady"]) | set(ocena.pop("wady")))
    wiersz.update(ocena)
    return wiersz


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    start = time.time()
    pozycji = zbuduj_mape()
    print(f"rejestr: {pozycji} pozycji, {len(MAPA_NAZW)} kluczy nazw", flush=True)

    zadania = []
    for korpus, katalog in KORPUSY.items():
        if not os.path.isdir(katalog):
            print(f"UWAGA: brak katalogu korpusu {korpus}: {katalog}", flush=True)
            continue
        ile = 0
        for zadanie in _zadania_korpusu(korpus, katalog):
            zadania.append(zadanie)
            ile += 1
        print(f"{korpus}: {ile} plikow", flush=True)
    print(f"razem do zbadania: {len(zadania)}", flush=True)

    zapisanych = 0
    with open(PLIK_WYNIKU, "w", encoding="utf-8") as wyjscie:
        with Pool(processes=6) as pula:
            for wiersz in pula.imap_unordered(przetworz, zadania, chunksize=64):
                if wiersz is None:
                    continue
                wyjscie.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
                zapisanych += 1
                if zapisanych % 5000 == 0:
                    print(
                        f"  {zapisanych} plikow, {time.time() - start:.0f} s",
                        flush=True,
                    )
    print(f"gotowe: {zapisanych} wierszy w {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
