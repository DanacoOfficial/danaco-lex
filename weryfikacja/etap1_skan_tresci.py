"""Etap 1 — strumieniowy skan treści wszystkich orzeczeń bazy zastanej.

Jeden przebieg po 409 plikach `<organ>/<rocznik>.jsonl.zst`. Z każdego rekordu
zdejmujemy metrykę, odczytujemy datę i sygnaturę z nagłówka własnej treści orzeczenia
i liczymy sumę kontrolną treści. Pełny tekst nie opuszcza tej funkcji — zapisujemy
wyłącznie wynik pomiaru, dzięki czemu 40 GB treści zamienia się w około 1 GB metryki,
którą kolejny etap może już trzymać w pamięci.

Zarzut o 66,6 % błędnych dat sprawdzamy na całości, nie na próbie, bo treść i tak
trzeba rozpakować do sumy kontrolnej — próba nie oszczędziłaby tu ani minuty, a wynik
na całości nie wymaga obrony doboru próby.
"""

import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import (  # noqa: E402
    PROG_KADLUBKA,
    RE_MOJIBAKE,
    normalizuj_sygnature,
    rdzen_sygnatury,
    normalizuj_tresc_do_sumy,
    KOLEJNOSC_ODCZYTOW_DATY,
    odczytaj_odczyty_daty,
    odczytaj_sygnature_z_naglowka,
)

KATALOG_ZRODLA = "/danaco/projekty/danaco-lex/zrodla/wyciag/orzeczenia"
KATALOG_WYNIKU = sys.argv[1] if len(sys.argv) > 1 else "/tmp/etap1"

def _odleglosc_dni(a, b):
    """Odległość dwóch dat ISO w dniach albo None, gdy którejś nie da się odczytać."""
    from datetime import date
    try:
        ra, ma, da = int(str(a)[0:4]), int(str(a)[5:7]), int(str(a)[8:10])
        rb, mb, db = int(b[0:4]), int(b[5:7]), int(b[8:10])
        return abs((date(ra, ma, da) - date(rb, mb, db)).days)
    except Exception:
        return None


POLA_PRZEPISANE = (
    "danaco_id", "id", "sygnatura", "sygnatura_norm", "data_wyroku", "sad", "sad_typ",
    "rodzaj", "zrodlo", "duplikat_danaco_id", "lex_nr", "teza_pochodna",
)


def przetworz_plik(sciezka):
    organ = os.path.basename(os.path.dirname(sciezka))
    rocznik = os.path.basename(sciezka).split(".")[0]
    plik_wzgledny = f"{organ}/{os.path.basename(sciezka)}"
    wyjscie = os.path.join(KATALOG_WYNIKU, f"{organ}__{rocznik}.jsonl")

    licznik = {
        "rekordow": 0, "uszkodzonych_json": 0, "pustych_tresci": 0, "kadlubkow": 0,
        "mojibake": 0, "data_naglowek_jest": 0, "data_zgodna": 0, "data_rozna": 0,
        "syg_naglowek_jest": 0, "syg_zgodna": 0, "syg_rozna": 0, "znakow": 0,
        "data_dwa_odczyty_przeciw_metryce": 0,
        "data_rozna_o_dni_1_7": 0, "data_rozna_o_dni_ponad_365": 0, "data_rok_zgodny": 0,
        "syg_rdzen_zgodny": 0,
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
            # Dzielimy po bajcie 0x0A, nigdy przez splitlines(): U+0085 i U+2028
            # występują w treści orzeczeń i rozerwałyby wiersz JSON w połowie.
            czesci = (reszta + porcja).split(b"\n")
            reszta = czesci.pop()
            for wiersz in czesci:
                _przetworz_wiersz(wiersz, wy, licznik, organ, plik_wzgledny)
        if reszta.strip():
            _przetworz_wiersz(reszta, wy, licznik, organ, plik_wzgledny)
    proces.stdout.close()
    proces.wait()
    return plik_wzgledny, licznik


def _przetworz_wiersz(wiersz, wy, licznik, organ, plik_wzgledny):
    if not wiersz.strip():
        return
    try:
        rek = json.loads(wiersz.decode("utf-8", "replace"))
    except Exception:
        licznik["uszkodzonych_json"] += 1
        return
    licznik["rekordow"] += 1

    tekst = rek.get("tekst") or ""
    znakow = len(tekst)
    licznik["znakow"] += znakow

    wady = []
    if znakow == 0:
        licznik["pustych_tresci"] += 1
        wady.append("brak-tresci")
    elif znakow < PROG_KADLUBKA:
        licznik["kadlubkow"] += 1
        wady.append("kadlubek")
    if znakow and RE_MOJIBAKE.search(tekst[:4000]):
        licznik["mojibake"] += 1
        wady.append("uszkodzone-kodowanie")

    suma = None
    if znakow >= PROG_KADLUBKA:
        norm = normalizuj_tresc_do_sumy(tekst)
        suma = hashlib.blake2b(norm.encode("utf-8"), digest_size=16).hexdigest()

    data_meta = str(rek.get("data_wyroku"))[:10] if rek.get("data_wyroku") else None
    odczyty = odczytaj_odczyty_daty(tekst)
    for sposob in odczyty:
        licznik["odczyt_" + sposob] = licznik.get("odczyt_" + sposob, 0) + 1
        if data_meta and odczyty[sposob] == data_meta:
            klucz = "odczyt_" + sposob + "_zgodny"
            licznik[klucz] = licznik.get(klucz, 0) + 1

    data_nag, sposob_daty = None, "nie-znaleziono" if tekst else "brak-tresci"
    for sposob in KOLEJNOSC_ODCZYTOW_DATY:
        if sposob in odczyty:
            data_nag, sposob_daty = odczyty[sposob], sposob
            break

    # Rozstrzygnięcie o pewności daty. Zgodność choćby jednego odczytu z metryką
    # wystarcza, żeby uznać datę za potwierdzoną — odczyty pochodzą z różnych miejsc
    # dokumentu i nie wzmacniają się nawzajem. Brak jakiegokolwiek odczytu to nie jest
    # dowód błędu, tylko brak dowodu, i tak właśnie zostaje zapisany.
    rozne = set(odczyty.values())
    if not odczyty:
        data_pewna, powod_daty = False, ("brak-tresci" if not tekst else "brak-odczytu-z-tresci")
    elif data_meta and data_meta in rozne:
        data_pewna, powod_daty = True, "potwierdzona-trescia"
        licznik["data_zgodna"] += 1
    elif not data_meta:
        data_pewna, powod_daty = False, "brak-daty-w-metryce"
    else:
        data_pewna, powod_daty = False, "sprzeczna-z-trescia"
        licznik["data_rozna"] += 1
        wady.append("data-rozna-od-tresci")
        # Dwa niezależne odczyty zgodne ze sobą, a niezgodne z metryką, to już nie
        # poszlaka, tylko dowód, że kolumna `data_wyroku` niesie datę innego pisma.
        if len(rozne) == 1 and len(odczyty) >= 2:
            licznik["data_dwa_odczyty_przeciw_metryce"] += 1
            wady.append("data-podwazona-dwoma-odczytami")
        odleglosc = min(
            (d for d in (_odleglosc_dni(data_meta, x) for x in rozne) if d is not None),
            default=None)
        if odleglosc is not None:
            if odleglosc <= 7:
                licznik["data_rozna_o_dni_1_7"] += 1
            elif odleglosc > 365:
                licznik["data_rozna_o_dni_ponad_365"] += 1
        if any(x[:4] == data_meta[:4] for x in rozne):
            licznik["data_rok_zgodny"] += 1
    if odczyty:
        licznik["data_naglowek_jest"] += 1

    if not data_meta:
        wady.append("brak-daty-w-metryce")

    syg_nag, sposob_syg, syg_niezalezna = odczytaj_sygnature_z_naglowka(tekst)
    syg_nag_norm = normalizuj_sygnature(syg_nag) if syg_nag else None
    syg_meta_norm = rek.get("sygnatura_norm") or normalizuj_sygnature(rek.get("sygnatura"))
    if syg_nag_norm:
        licznik["syg_naglowek_jest"] += 1
        if syg_meta_norm and syg_nag_norm == normalizuj_sygnature(syg_meta_norm):
            licznik["syg_zgodna"] += 1
        else:
            licznik["syg_rozna"] += 1
            wady.append("sygnatura-rozna-od-naglowka")
            # Zgodny rdzeń przy różnej całości znaczy tylko inny numer wydziału,
            # a to nie jest inna sprawa — oddzielamy to od sygnatury naprawdę obcej.
            if syg_meta_norm and rdzen_sygnatury(syg_nag_norm) == rdzen_sygnatury(
                    normalizuj_sygnature(syg_meta_norm)):
                licznik["syg_rdzen_zgodny"] += 1
    if not rek.get("sygnatura"):
        wady.append("brak-sygnatury")

    teza = rek.get("teza")
    wynik = {k: rek.get(k) for k in POLA_PRZEPISANE}
    wynik["organ"] = organ
    wynik["plik"] = plik_wzgledny
    wynik["znakow_tresci"] = znakow
    wynik["suma_tresci"] = suma
    wynik["ma_teze"] = bool(teza and str(teza).strip())
    wynik["data_z_naglowka"] = data_nag
    wynik["sposob_odczytu_daty"] = sposob_daty
    wynik["odczyty_daty"] = odczyty
    wynik["data_pewna"] = data_pewna
    wynik["powod_oceny_daty"] = powod_daty
    wynik["sygnatura_z_naglowka"] = syg_nag
    wynik["sygnatura_z_naglowka_norm"] = syg_nag_norm
    wynik["sposob_odczytu_sygnatury"] = sposob_syg
    wynik["sygnatura_naglowka_niezalezna"] = syg_niezalezna
    wynik["wady_tresci"] = wady
    wy.write(json.dumps(wynik, ensure_ascii=False) + "\n")


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    pliki = []
    for organ in sorted(os.listdir(KATALOG_ZRODLA)):
        kat = os.path.join(KATALOG_ZRODLA, organ)
        if not os.path.isdir(kat):
            continue
        for nazwa in sorted(os.listdir(kat)):
            if nazwa.endswith(".jsonl.zst"):
                pliki.append(os.path.join(kat, nazwa))
    # Największe pliki pierwsze — inaczej ostatnie minuty przebiegu to jeden wątek
    # dopychający rocznik WSA, gdy 23 rdzenie stoją bezczynnie.
    pliki.sort(key=lambda p: -os.path.getsize(p))
    print(f"plikow do przetworzenia: {len(pliki)}", flush=True)

    sumy = {}
    zrobione = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("RDZENI", "20"))) as pula:
        zadania = {pula.submit(przetworz_plik, p): p for p in pliki}
        for fut in as_completed(zadania):
            nazwa, licznik = fut.result()
            zrobione += 1
            for k, v in licznik.items():
                sumy[k] = sumy.get(k, 0) + v
            print(f"[{zrobione}/{len(pliki)}] {nazwa} rekordow={licznik['rekordow']}", flush=True)

    with open(os.path.join(KATALOG_WYNIKU, "_podsumowanie-etap1.json"), "w", encoding="utf-8") as f:
        json.dump(sumy, f, ensure_ascii=False, indent=1)
    print("PODSUMOWANIE", json.dumps(sumy, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
