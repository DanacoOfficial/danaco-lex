"""Bieg wydobycia dat na poziomie przepisu z tekstów ujednoliconych eli-U.

Tryb „proba N" liczy skuteczność na losowej próbie N plików i nic nie zapisuje do
repozytorium; tryb „calosc" przechodzi wszystkie pliki i składa
zrodla/wyciag/naprawa/przepisy-daty.jsonl.

Losowanie próby jest ustalone ziarnem, żeby dwa biegi na tym samym materiale dawały tę
samą próbę — inaczej porównanie skuteczności przed poprawką i po poprawce mierzyłoby
różnicę losowania, a nie różnicę reguł.
"""

import json
import os
import random
import re
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import przypisy_ujednoliconych as prz
import reguly_osi_czasu as reg

KATALOG_ELI_U = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-U"
KATALOG_WYNIKU = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
PLIK_PRZEPISY = os.path.join(KATALOG_WYNIKU, "przepisy-daty.czesc-odnosniki.jsonl")
PLIK_METRYKA = os.path.join(KATALOG_WYNIKU, "METRYKA-przepisy-daty-odnosniki.json")
ZIARNO = 20260914

# Nazwa pliku ELI: D19970553Lj.pdf -> DU/1997/553, M20020741Lj.pdf -> MP/2002/741.
RE_NAZWA = re.compile(r"^([DM])(\d{4})(\d{4})Lj\.pdf$")


def eli_z_nazwy(nazwa):
    m = RE_NAZWA.match(nazwa)
    if not m:
        return None
    wydawca = "DU" if m.group(1) == "D" else "MP"
    return "%s/%s/%d" % (wydawca, m.group(2), int(m.group(3)))


def wykaz_plikow():
    wynik = []
    for katalog, _, pliki in os.walk(KATALOG_ELI_U):
        for nazwa in pliki:
            if nazwa.endswith(".pdf"):
                eli = eli_z_nazwy(nazwa)
                if eli:
                    wynik.append((os.path.join(katalog, nazwa), eli))
    wynik.sort()
    return wynik


def zadanie(arg):
    sciezka, eli = arg
    try:
        rekordy, staty = prz.przetworz_plik(sciezka, eli)
    except Exception as blad:
        return eli, [], {"blad": "%s: %s" % (type(blad).__name__, blad)}
    return eli, rekordy, staty


def main():
    tryb = sys.argv[1] if len(sys.argv) > 1 else "proba"
    pliki = wykaz_plikow()
    if tryb == "proba":
        ile = int(sys.argv[2]) if len(sys.argv) > 2 else 50
        los = random.Random(ZIARNO)
        pliki = los.sample(pliki, min(ile, len(pliki)))
    rejestr = reg.wczytaj_rejestr()

    licznik = {
        "tryb": tryb,
        "plikow_eli_u": len(pliki),
        "plikow_z_odnosnikiem_nowelizacyjnym": 0,
        "plikow_bez_zadnego_odnosnika": 0,
        "plikow_tylko_objasniajace": 0,
        "plikow_z_bledem": 0,
        "odnosnikow_nowelizacyjnych": 0,
        "odnosnikow_bez_kotwicy_w_tresci": 0,
        "przepisow_z_data": 0,
        "przepisow_bez_daty": 0,
        "przepisow_z_aktem_zmieniajacym": 0,
        "przepisow_z_aktem_potwierdzonym_w_rejestrze": 0,
        "przepisow_z_aktem_nieznanym_rejestrowi": 0,
        "przepisow_bez_jednostki": 0,
        "rekordow": 0,
        "aktow_z_rekordami": 0,
    }
    powody = {}
    rodzaje = {}
    bledy = []

    wy = None
    if tryb != "proba":
        os.makedirs(KATALOG_WYNIKU, exist_ok=True)
        wy = open(PLIK_PRZEPISY, "w", encoding="utf-8")

    with ProcessPoolExecutor(max_workers=20) as pula:
        for eli, rekordy, staty in pula.map(zadanie, pliki, chunksize=8):
            if "blad" in staty:
                licznik["plikow_z_bledem"] += 1
                bledy.append({"eli": eli, "blad": staty["blad"]})
                continue
            licznik["odnosnikow_nowelizacyjnych"] += staty["odnosnikow_nowelizacyjnych"]
            licznik["odnosnikow_bez_kotwicy_w_tresci"] += staty["odnosnikow_bez_kotwicy"]
            if staty["odnosnikow_nowelizacyjnych"]:
                licznik["plikow_z_odnosnikiem_nowelizacyjnym"] += 1
            elif staty["odnosnikow_objasniajacych"]:
                licznik["plikow_tylko_objasniajace"] += 1
            else:
                licznik["plikow_bez_zadnego_odnosnika"] += 1
            if rekordy:
                licznik["aktow_z_rekordami"] += 1
            for r in rekordy:
                licznik["rekordow"] += 1
                rodzaje[r["rodzaj_zmiany"]] = rodzaje.get(r["rodzaj_zmiany"], 0) + 1
                if r["data_zmiany"]:
                    licznik["przepisow_z_data"] += 1
                else:
                    licznik["przepisow_bez_daty"] += 1
                    powod = "odnośnik bez frazy o wejściu w życie"
                    powody[powod] = powody.get(powod, 0) + 1
                    r["powod"] = powod
                if r["akt_zmieniajacy"]:
                    licznik["przepisow_z_aktem_zmieniajacym"] += 1
                    if r["akt_zmieniajacy"] in rejestr:
                        licznik["przepisow_z_aktem_potwierdzonym_w_rejestrze"] += 1
                        r["akt_w_rejestrze"] = True
                    else:
                        licznik["przepisow_z_aktem_nieznanym_rejestrowi"] += 1
                        r["akt_w_rejestrze"] = False
                else:
                    powod = "odnośnik bez publikatora aktu zmieniającego"
                    powody[powod] = powody.get(powod, 0) + 1
                    r.setdefault("powod", powod)
                if not r["jednostka"]:
                    licznik["przepisow_bez_jednostki"] += 1
                if wy is not None:
                    wy.write(json.dumps(r, ensure_ascii=False) + "\n")

    if wy is not None:
        wy.close()
    licznik["rodzaje_zmiany"] = rodzaje
    licznik["powody_niepelnych_rekordow"] = powody
    licznik["bledy"] = bledy[:50]
    if licznik["rekordow"]:
        licznik["udzial_rekordow_z_data"] = round(licznik["przepisow_z_data"] / licznik["rekordow"], 4)
        licznik["udzial_rekordow_z_jednostka"] = round(
            (licznik["rekordow"] - licznik["przepisow_bez_jednostki"]) / licznik["rekordow"], 4)
    if tryb != "proba":
        with open(PLIK_METRYKA, "w", encoding="utf-8") as f:
            json.dump(licznik, f, ensure_ascii=False, indent=1)
    print(json.dumps(licznik, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
