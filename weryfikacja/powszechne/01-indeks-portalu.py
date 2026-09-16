#!/usr/bin/env python3
"""Etap 1 — przebieg po swiezym indeksie Portalu Orzeczen.

Indeks Portalu nie niesie nazwy sadu ani nazwy wydzialu, tylko osmiocyfrowy kod
sadu i numer wydzialu. Nazwa stoi natomiast w wyciagu tresci (`excerpt`), bo
kazda sentencja zaczyna sie od oznaczenia sadu i wydzialu. Dlatego nazwe
odczytujemy z wyciagow i ustalamy ja dla kodu sadu wiekszoscia glosow: pojedynczy
wyciag bywa uszkodzony konwersja ("S a d Okr e gowy"), ale kilka tysiecy wyciagow
tego samego sadu daje nazwe pewna.

Wynik: wynik/portal-indeks.jsonl (po jednym wierszu na pozycje, bez wyciagu tresci),
wynik/sady-portalu.json, wynik/wydzialy-portalu.json.
"""

import os
import sys
import json
import glob
import time
import collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly

KATALOG_INDEKSU = reguly.KATALOG_ZRODEL + "/orzeczenia/portal-ms-indeks"
WYNIK = reguly.KATALOG_WYNIKU


def data_iso(surowa):
    """Data z Portalu ma postac '2015-06-01 02:00:00.0 CEST'. Bierzemy sam dzien."""
    if not surowa:
        return None
    s = surowa.strip()[:10]
    return s if len(s) == 10 and s[4] == "-" and s[7] == "-" else None


def main():
    os.makedirs(WYNIK, exist_ok=True)
    pliki = sorted(glob.glob(os.path.join(KATALOG_INDEKSU, "*.jsonl")))
    print(f"okien miesiecznych na dysku: {len(pliki)}", flush=True)

    nazwy_sadu = collections.defaultdict(collections.Counter)
    nazwy_wydzialu = collections.defaultdict(collections.Counter)
    numery_wydzialu = collections.defaultdict(collections.Counter)
    licznik = collections.Counter()
    t0 = time.time()

    with open(os.path.join(WYNIK, "portal-indeks.jsonl"), "w", encoding="utf-8") as wy:
        for i, sciezka in enumerate(pliki, 1):
            with open(sciezka, "r", encoding="utf-8") as f:
                # split("\n"), nie splitlines(): tresc niesie U+0085 i U+2028.
                for wiersz in f.read().split("\n"):
                    if not wiersz.strip():
                        continue
                    try:
                        o = json.loads(wiersz)
                    except json.JSONDecodeError:
                        licznik["wiersz_nieczytelny"] += 1
                        continue
                    licznik["pozycji"] += 1

                    syg = reguly.normalizuj_sygnature(o.get("signature"))
                    data = data_iso(o.get("date"))
                    kod_sadu = (o.get("courtId") or "").strip()
                    kod_wydzialu = (o.get("departmentId") or "").strip()
                    wyciag = o.get("excerpt") or ""

                    if not syg:
                        licznik["bez_sygnatury"] += 1
                    if not data:
                        licznik["bez_daty"] += 1
                    if o.get("thesis"):
                        licznik["z_teza"] += 1

                    sad_z_tresci = None
                    m = reguly.RE_SAD_W_TRESCI.search(wyciag[:600])
                    if m:
                        szczebel = reguly.bez_ogonkow(m.group("szczebel")).lower()
                        gdzie = reguly.oczysc_miejsce_sadu(m.group("gdzie"))
                        rdzen = ("apelacyjny" if szczebel.startswith("apelacyjn")
                                 else "okregowy" if szczebel.startswith("okr")
                                 else "rejonowy" if szczebel.startswith("rejonow")
                                 else "wojewodzki")
                        sad_z_tresci = f"Sąd {rdzen} {gdzie}"
                        nazwy_sadu[kod_sadu][reguly.klucz_sadu(sad_z_tresci)] += 1
                        licznik["sad_z_wyciagu"] += 1

                    numer_w, nazwa_w = None, None
                    mw = reguly.RE_WYDZIAL_W_TRESCI.search(wyciag[:700])
                    if mw:
                        numer_w = mw.group("numer")
                        nazwa_w = reguly._WIELOSPACJA.sub(" ", mw.group("nazwa")).strip()
                    else:
                        mw = reguly.RE_WYDZIAL_ODWROCONY.search(wyciag[:700])
                        if mw:
                            numer_w, nazwa_w = mw.group("numer"), mw.group("nazwa")
                    if nazwa_w:
                        klucz = (kod_sadu, kod_wydzialu)
                        nazwy_wydzialu[klucz][reguly.bez_ogonkow(nazwa_w).lower()] += 1
                        if numer_w:
                            numery_wydzialu[klucz][numer_w] += 1
                        licznik["wydzial_z_wyciagu"] += 1

                    wy.write(json.dumps({
                        "pid": o.get("id"),
                        "syg": syg,
                        "syg_sur": o.get("signature"),
                        "data": data,
                        "kod_sadu": kod_sadu,
                        "kod_wydzialu": kod_wydzialu,
                        "typ": o.get("type"),
                        "teza": 1 if o.get("thesis") else 0,
                        "sad_wyciag": sad_z_tresci,
                        "wydz_nr": numer_w,
                        "wydz_nazwa": nazwa_w,
                        "znakow_wyciagu": len(wyciag),
                    }, ensure_ascii=False) + "\n")
            if i % 40 == 0:
                print(f"  {i}/{len(pliki)} okien, {licznik['pozycji']} pozycji, "
                      f"{time.time()-t0:.0f}s", flush=True)

    # Nazwa sadu dla kodu: wieksze glosow po wszystkich wyciagach tego kodu.
    sady = {}
    for kod, licz in nazwy_sadu.items():
        nazwa, ile = licz.most_common(1)[0]
        szczebel, apelacja, okreg = reguly.szczebel_z_kodu_portalu(kod)
        # Zapisujemy nie sama nazwe wiekszosciowa, ale osiem najczestszych wariantow.
        # Wariant najczestszy bywa uciety (anonimizacja skraca "w Warszawie" do "w W."),
        # a wariant rzadszy niesie nazwe pelna, ktora laczy sie z taksonomia. Wybor
        # miedzy wariantami nalezy do etapu 3, ktory zna taksonomie.
        sady[kod] = {
            "nazwa_z_wyciagow": nazwa,
            "warianty": licz.most_common(8),
            "glosow": ile,
            "glosow_razem": sum(licz.values()),
            "wariantow": len(licz),
            "szczebel_z_kodu": szczebel,
            "apelacja": apelacja,
            "okreg": okreg,
        }
    # Kody sadow, dla ktorych zaden wyciag nie dal nazwy — zostawiamy je z jawnym
    # powodem, nie z cicha pustka.
    for kod in {k for k in nazwy_sadu} | {k for k, _ in nazwy_wydzialu}:
        if kod not in sady:
            szczebel, apelacja, okreg = reguly.szczebel_z_kodu_portalu(kod)
            sady[kod] = {"nazwa_z_wyciagow": None, "glosow": 0, "glosow_razem": 0,
                         "wariantow": 0, "szczebel_z_kodu": szczebel,
                         "apelacja": apelacja, "okreg": okreg,
                         "powod": "zaden wyciag tresci nie zawieral nazwy sadu"}

    wydzialy = {}
    for (kod_sadu, kod_wydzialu), licz in nazwy_wydzialu.items():
        nazwa, ile = licz.most_common(1)[0]
        numery = numery_wydzialu.get((kod_sadu, kod_wydzialu))
        wydzialy[f"{kod_sadu}|{kod_wydzialu}"] = {
            "nazwa_z_wyciagow": nazwa,
            "glosow": ile,
            "glosow_razem": sum(licz.values()),
            "numer": numery.most_common(1)[0][0] if numery else None,
        }

    with open(os.path.join(WYNIK, "sady-portalu.json"), "w", encoding="utf-8") as f:
        json.dump(sady, f, ensure_ascii=False, indent=1, sort_keys=True)
    with open(os.path.join(WYNIK, "wydzialy-portalu.json"), "w", encoding="utf-8") as f:
        json.dump(wydzialy, f, ensure_ascii=False, indent=1, sort_keys=True)

    print(json.dumps({"licznik": dict(licznik), "kodow_sadu": len(sady),
                      "kodow_wydzialu": len(wydzialy),
                      "sekund": round(time.time() - t0, 1)},
                     ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
