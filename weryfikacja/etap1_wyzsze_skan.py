"""Etap 1 gałęzi wyższej — strumieniowy skan SN, NSA, WSA, TK, TSUE, KIO, interpretacji
i worka „inny".

Jeden przebieg po plikach `<organ>/<rocznik>.jsonl.zst`. Z każdego rekordu zdejmujemy
metrykę, odczytujemy datę i sygnaturę z nagłówka własnej treści, ustalamy organ trzema
torami (kod repertorium, pole `sad`, komparycja w treści) i rozstrzygamy, czy pozycja
jest orzeczeniem sądowym, interpretacją podatkową, czy czymś jeszcze innym.

Pełna treść nie opuszcza tej funkcji — do pliku wyniku idzie wyłącznie pomiar, więc
7 GB skompresowanego materiału zamienia się w kilkaset MB metryki, którą etap składania
może już trzymać w pamięci. Wiersze dzielimy po bajcie `\\n`, nigdy przez splitlines(),
bo w treści orzeczeń występują U+0085 i U+2028, które rozrywają wiersz JSON w połowie.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import (  # noqa: E402
    PROG_KADLUBKA,
    RE_MOJIBAKE,
    normalizuj_sygnature,
    normalizuj_tresc_do_sumy,
    odczytaj_date_z_naglowka,
    odczytaj_kod_repertorium,
    odczytaj_sygnature_z_naglowka,
)
from organy_wyzsze import (  # noqa: E402
    czy_interpretacja,
    czy_nieorzeczenie,
    czy_sygnatura_tsue,
    organ_z_kodu,
    organ_z_tresci,
    uszczegolow,
    w_tej_samej_rodzinie,
)

KATALOG_ZRODLA = "/danaco/projekty/danaco-lex/zrodla/wyciag/orzeczenia"
ORGANY = ("SN", "NSA", "WSA", "TK", "TSUE", "KIO", "interpretacja", "inny")
KATALOG_WYNIKU = sys.argv[1] if len(sys.argv) > 1 else "/tmp/etap1-wyzsze"

POLA_PRZEPISANE = (
    "danaco_id", "id", "sygnatura", "sygnatura_norm", "data_wyroku", "sad", "sad_norm",
    "sad_typ", "rodzaj", "zrodlo", "duplikat_danaco_id", "lex_nr", "teza_pochodna",
)

# Pole `sad` bywa wypełnione listą sędziów zamiast nazwą sądu — to ślad po imporcie,
# w którym kolumny się przesunęły. Taka wartość nie jest nazwą organu i nie może
# uczestniczyć w rozpoznaniu, ale sama w sobie jest wadą metryki wartą policzenia.
RE_SAD_TO_SEDZIOWIE = re.compile(r"^\s*S[ęe]dzi(owie|a)\s*:", re.I)

RE_ORGAN_Z_POLA = [
    ("KIO", re.compile(r"Krajowa\s+Izba\s+Odwoławcza", re.I)),
    ("TSUE", re.compile(r"Trybuna[łl]\s+Sprawiedliwo", re.I)),
    ("TK", re.compile(r"Trybuna[łl]\s+Konstytucyjn", re.I)),
    ("NSA", re.compile(r"Naczeln\w*\s+S[ąa]d\w*\s+Administracyjn", re.I)),
    ("WSA", re.compile(r"Wojew[óo]dzki\w*\s+S[ąa]d\w*\s+Administracyjn", re.I)),
    ("SN", re.compile(r"S[ąa]d\w*\s+Najwy[żz]sz", re.I)),
    ("SA", re.compile(r"S[ąa]d\w*\s+Apelacyjn", re.I)),
    ("SO", re.compile(r"S[ąa]d\w*\s+Okr[ęe]gow", re.I)),
    ("SR", re.compile(r"S[ąa]d\w*\s+Rejonow", re.I)),
    ("interpretacja", re.compile(r"Dyrektor\s+(Krajowej\s+Informacji|Izby)\s+Skarbowej"
                                r"|Minister\s+Finans", re.I)),
]

# Organy należące do tej gałęzi. Reszta to materiał obcy, który tu tylko przechodzi
# i musi zostać wskazany właścicielowi, a nie po cichu dopisany do wykazu.
ORGANY_GALEZI = {"SN", "NSA", "WSA", "TK", "TSUE", "KIO"}


def _rozpakuj_odczyt(wynik):
    """Reguły odczytu daty i sygnatury mieszkają we wspólnym module, który jest w tej
    chwili rozwijany także przez gałąź sądów powszechnych. Przyjmujemy zarówno postać
    dwuelementową, jak i trzyelementową z oznaczeniem niezależności dowodu, żeby zmiana
    w module nie przerwała wielogodzinnego przebiegu w połowie.
    """
    if len(wynik) == 3:
        return wynik
    wartosc, sposob = wynik
    return wartosc, sposob, bool(wartosc)


def organ_z_pola(sad):
    if not sad or RE_SAD_TO_SEDZIOWIE.match(sad):
        return None
    for organ, wzorzec in RE_ORGAN_Z_POLA:
        if wzorzec.search(sad):
            return organ
    return None


def rozstrzygnij_organ(z_kodu, z_pola, z_tresci):
    """Zwraca (organ, podstawa, czy_zgodne).

    Tory nie są równorzędne w dokładności: kod repertorium sądu powszechnego mówi tylko
    „jakiś sąd powszechny", a treść mówi wprost „Sąd Okręgowy w Piotrkowie". Zgodą jest
    więc nie tylko identyczność, ale i zawieranie się w rodzinie, a wynikiem najwęższe
    z rozpoznań. Sporem jest dopiero rozpoznanie wzajemnie wykluczające się, na przykład
    kod wyłączny Sądu Najwyższego przy treści wojewódzkiego sądu administracyjnego —
    i taka pozycja nie zostaje po cichu przypisana, tylko oznaczona.
    """
    glosy = [g for g in (z_kodu, z_pola, z_tresci) if g]
    if not glosy:
        return None, "brak-przeslanek", False
    for i, a in enumerate(glosy):
        for b in glosy[i + 1:]:
            if not w_tej_samej_rodzinie(a, b):
                # Treść pochodzi z dokumentu, metryka z indeksu dostawcy — przy
                # sprzeczności wierzymy dokumentowi, ale spór odnotowujemy.
                if z_tresci:
                    return z_tresci, "tresc-wbrew-metryce", False
                if z_kodu:
                    return z_kodu, "kod-wbrew-polu", False
                return z_pola, "pole-sad", False
    wynik = glosy[0]
    for g in glosy[1:]:
        wynik = uszczegolow(wynik, g)
    podstawa = {1: "jeden-tor", 2: "dwa-tory", 3: "trzy-tory"}[len(glosy)]
    return wynik, podstawa, True


def przetworz_plik(sciezka):
    organ_katalogu = os.path.basename(os.path.dirname(sciezka))
    rocznik = os.path.basename(sciezka).split(".")[0]
    wyjscie = os.path.join(KATALOG_WYNIKU, f"{organ_katalogu}__{rocznik}.jsonl")

    licznik = {
        "rekordow": 0, "uszkodzonych_json": 0, "pustych_tresci": 0, "kadlubkow": 0,
        "mojibake": 0, "data_naglowek_jest": 0, "data_zgodna": 0, "data_rozna": 0,
        "data_brak_w_metryce": 0, "syg_naglowek_jest": 0, "syg_zgodna": 0,
        "syg_rozna": 0, "syg_meta_w_naglowku": 0, "brak_sygnatury": 0, "interpretacje": 0, "nieorzeczenia": 0,
        "organ_potwierdzony": 0, "organ_domniemany": 0, "organ_sporny": 0,
        "organ_nieustalony": 0, "sad_to_sedziowie": 0,
    }

    proces = subprocess.Popen(
        ["zstd", "-dcq", sciezka], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        bufsize=1024 * 1024,
    )
    reszta = b""
    with open(wyjscie, "w", encoding="utf-8") as wy:
        while True:
            porcja = proces.stdout.read(8 * 1024 * 1024)
            if not porcja:
                break
            bufor = reszta + porcja
            wiersze = bufor.split(b"\n")
            reszta = wiersze.pop()
            for surowy in wiersze:
                obsluz_wiersz(surowy, organ_katalogu, wy, licznik)
        if reszta.strip():
            obsluz_wiersz(reszta, organ_katalogu, wy, licznik)
    proces.wait()
    return f"{organ_katalogu}/{rocznik}", licznik


def obsluz_wiersz(surowy, organ_katalogu, wy, licznik):
    if not surowy.strip():
        return
    licznik["rekordow"] += 1
    try:
        rek = json.loads(surowy)
    except Exception:
        licznik["uszkodzonych_json"] += 1
        wy.write(json.dumps({"organ_katalogu": organ_katalogu,
                             "wady": ["wiersz-json-uszkodzony"]}, ensure_ascii=False) + "\n")
        return

    tekst = rek.get("tekst") or ""
    znakow = len(tekst)
    wady = []

    if znakow == 0:
        licznik["pustych_tresci"] += 1
        wady.append("brak-tresci")
    elif znakow < PROG_KADLUBKA:
        licznik["kadlubkow"] += 1
        wady.append("tresc-kadlubkowa")
    if tekst and RE_MOJIBAKE.search(tekst[:5000]):
        licznik["mojibake"] += 1
        wady.append("tresc-uszkodzona-kodowaniem")

    suma = hashlib.blake2b(normalizuj_tresc_do_sumy(tekst).encode("utf-8"),
                           digest_size=16).hexdigest() if tekst else None

    # --- data ---
    data_meta = rek.get("data_wyroku")
    data_nag, sposob_daty, data_niezalezna = _rozpakuj_odczyt(odczytaj_date_z_naglowka(tekst))
    if data_nag:
        licznik["data_naglowek_jest"] += 1
        if not data_meta:
            licznik["data_brak_w_metryce"] += 1
            wady.append("brak-daty-w-metryce")
        elif str(data_meta)[:10] == data_nag:
            licznik["data_zgodna"] += 1
        else:
            licznik["data_rozna"] += 1
            wady.append("data-rozna-od-naglowka")

    # --- sygnatura ---
    # Pole `sygnatura_norm` z bazy zastanej bywa tylko przepisaną sygnaturą, bez
    # ujednolicenia wielkości liter („I Gz 86/15"), a treść zapisuje ją wersalikami
    # („I GZ 86/15"). Bez przepuszczenia obu stron przez tę samą normalizację
    # porównanie mierzyłoby różnicę zapisu, nie różnicę danych.
    syg_meta_norm = normalizuj_sygnature(rek.get("sygnatura_norm") or rek.get("sygnatura"))
    syg_nag, sposob_syg, syg_niezalezna = _rozpakuj_odczyt(odczytaj_sygnature_z_naglowka(tekst))
    syg_nag_norm = normalizuj_sygnature(syg_nag) if syg_nag else None
    # Orzeczenie drugiej instancji przepisuje w komparycji sygnaturę sprawy zaskarżonej,
    # i bywa, że stoi ona przed sygnaturą własną. Sam odczyt pierwszej sygnatury z
    # nagłówka dawałby wtedy fałszywą rozbieżność — w roczniku NSA 2015 dotyczyło to
    # 23 431 z 33 568 pozycji. Dlatego obok porównania sprawdzamy słabszy, ale odporny
    # warunek: czy sygnatura z metryki w ogóle występuje w nagłówku dokumentu.
    # Okno jest dwustopniowe, bo normalizacja jest droga, a dosłowne porównanie tanie.
    # Najpierw szukamy sygnatury dosłownie w 20 000 znaków — w orzeczeniach TSUE numer
    # sprawy stoi dopiero za blokiem haseł, a w orzeczeniach NSA za tezą. Dopiero gdy
    # to zawiedzie, normalizujemy pierwsze 4 000 znaków i szukamy postaci ujednoliconej.
    syg_surowa = (rek.get("sygnatura") or "").strip()
    syg_meta_w_naglowku = bool(syg_surowa) and syg_surowa in tekst[:20000]
    if not syg_meta_w_naglowku and syg_meta_norm and tekst:
        syg_meta_w_naglowku = syg_meta_norm in normalizuj_sygnature(tekst[:4000])
    if syg_meta_w_naglowku:
        licznik["syg_meta_w_naglowku"] += 1
    if syg_nag_norm:
        licznik["syg_naglowek_jest"] += 1
        if syg_meta_norm and syg_nag_norm == syg_meta_norm:
            licznik["syg_zgodna"] += 1
        elif syg_meta_w_naglowku:
            licznik["syg_zgodna"] += 1
        else:
            licznik["syg_rozna"] += 1
            wady.append("sygnatura-rozna-od-naglowka")
    if not (rek.get("sygnatura") or "").strip():
        licznik["brak_sygnatury"] += 1
        wady.append("brak-sygnatury")

    kod = odczytaj_kod_repertorium(syg_meta_norm)
    # Sygnatura trybunalska „C-430/13" daje kod „C", identyczny z repertorium cywilnym
    # sądu rejonowego. Rozpoznanie kształtu całej sygnatury musi więc poprzedzić
    # odczyt z tablicy kodów.
    syg_tsue = czy_sygnatura_tsue(rek.get("sygnatura")) or czy_sygnatura_tsue(syg_meta_norm)

    # --- organ ---
    # Organ ustalamy przed rozstrzygnięciem charakteru pozycji, bo rozpoznanie sądu
    # w komparycji jest zarazem dowodem, że dokument nie jest interpretacją podatkową.
    pole_sad = rek.get("sad") or ""
    if RE_SAD_TO_SEDZIOWIE.match(pole_sad):
        licznik["sad_to_sedziowie"] += 1
        wady.append("pole-sad-zawiera-sklad-orzekajacy")
    z_kodu = "TSUE" if syg_tsue else organ_z_kodu(kod)
    z_pola = organ_z_pola(pole_sad) or organ_z_pola(rek.get("sad_norm") or "")
    z_tresci, dowod_tresci = organ_z_tresci(tekst)
    if organ_katalogu in ORGANY_GALEZI:
        # Katalog źródłowy sam jest przesłanką — pozycja leży w zbiorze danego organu.
        # Traktujemy go jak pole metryki, nie jak prawdę, bo właśnie jego wiarygodność
        # sprawdzamy; gdy treść mówi co innego, rozbieżność musi wyjść na jaw.
        z_pola = z_pola or organ_katalogu

    organ_sadowy = z_tresci if z_tresci != "interpretacja" else None

    # --- charakter pozycji ---
    jest_interp, powod_interp = czy_interpretacja(rek, tekst, kod, organ_sadowy)
    jest_nieorz, rodzaj_nieorz = (False, "")
    if not jest_interp:
        jest_nieorz, rodzaj_nieorz = czy_nieorzeczenie(tekst)

    if jest_interp:
        organ_ust, podstawa, zgodne = "interpretacja", powod_interp, True
        licznik["interpretacje"] += 1
    else:
        organ_ust, podstawa, zgodne = rozstrzygnij_organ(z_kodu, z_pola, z_tresci)
        if jest_nieorz:
            licznik["nieorzeczenia"] += 1
        if organ_ust is None:
            licznik["organ_nieustalony"] += 1
            wady.append("organ-nieustalony")
        elif not zgodne:
            licznik["organ_sporny"] += 1
            wady.append("organ-sporny")
        elif podstawa == "jeden-tor":
            licznik["organ_domniemany"] += 1
        else:
            licznik["organ_potwierdzony"] += 1

    wynik = {k: rek.get(k) for k in POLA_PRZEPISANE}
    wynik["organ_katalogu"] = organ_katalogu
    wynik["kod"] = kod
    wynik["znakow_tresci"] = znakow
    wynik["suma_tresci"] = suma
    wynik["ma_teze"] = bool((rek.get("teza") or "").strip())
    wynik["data_z_naglowka"] = data_nag
    wynik["sposob_odczytu_daty"] = sposob_daty
    wynik["dowod_daty_niezalezny"] = data_niezalezna
    wynik["sygnatura_z_naglowka_norm"] = syg_nag_norm
    wynik["sposob_odczytu_sygnatury"] = sposob_syg
    wynik["dowod_sygnatury_niezalezny"] = syg_niezalezna
    wynik["sygnatura_meta_w_naglowku"] = syg_meta_w_naglowku
    wynik["organ_z_kodu"] = z_kodu
    wynik["organ_z_pola"] = z_pola
    wynik["organ_z_tresci"] = z_tresci
    wynik["dowod_tresci"] = dowod_tresci
    wynik["organ_ustalony"] = organ_ust
    wynik["podstawa_organu"] = podstawa
    wynik["jest_interpretacja"] = jest_interp
    wynik["nieorzeczenie"] = rodzaj_nieorz or None
    wynik["wady"] = wady
    wy.write(json.dumps(wynik, ensure_ascii=False) + "\n")


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    pliki = []
    for organ in ORGANY:
        kat = os.path.join(KATALOG_ZRODLA, organ)
        if not os.path.isdir(kat):
            continue
        for nazwa in sorted(os.listdir(kat)):
            if nazwa.endswith(".jsonl.zst"):
                pliki.append(os.path.join(kat, nazwa))
    # Największe pliki pierwsze — inaczej ostatnie minuty przebiegu to jeden wątek
    # dopychający rocznik WSA, gdy reszta rdzeni stoi bezczynnie.
    pliki.sort(key=lambda p: -os.path.getsize(p))
    print(f"plikow do przetworzenia: {len(pliki)}", flush=True)

    sumy = {}
    zrobione = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("RDZENI", "16"))) as pula:
        zadania = {pula.submit(przetworz_plik, p): p for p in pliki}
        for fut in as_completed(zadania):
            nazwa, licznik = fut.result()
            zrobione += 1
            for k, v in licznik.items():
                sumy[k] = sumy.get(k, 0) + v
            print(f"[{zrobione}/{len(pliki)}] {nazwa} rekordow={licznik['rekordow']}", flush=True)

    with open(os.path.join(KATALOG_WYNIKU, "_podsumowanie-etap1.json"), "w",
              encoding="utf-8") as f:
        json.dump(sumy, f, ensure_ascii=False, indent=1)
    print("PODSUMOWANIE " + json.dumps(sumy, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
