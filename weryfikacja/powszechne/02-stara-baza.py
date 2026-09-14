#!/usr/bin/env python3
"""Etap 2 — przebieg po wyciagu ze starej bazy: SA, SO, SR i "powszechny".

Z kazdej pozycji bierzemy metryke i JEDNO odczytanie daty z naglowka wlasnej tresci
orzeczenia. Tresc odrzucamy od razu — cztery galezie to okolo 2,4 GB po kompresji
i kilkanascie GB po rozpakowaniu, wiec nic nie wolno trzymac w pamieci poza biezacym
rekordem. Kazdy plik rocznika idzie w osobnym procesie i zapisuje wlasny odlamek;
odlamki skleja etap 3.

Dwa glosy o dacie sa tu rozdzielone celowo:
  - `data_tresc`  — data z sentencji orzeczenia, glos NIEZALEZNY od kolumny;
  - `data_zrzutu` — data z pierwszego wiersza zrzutu katalogowego, glos ZALEZNY,
    bo pochodzi z tego samego katalogu, z ktorego wzieto kolumne `data_wyroku`.
Mieszanie ich dalo by zawyzona zgodnosc.
"""

import os
import sys
import json
import glob
import time
import subprocess
import collections
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly

KATALOG_STAREJ = reguly.KATALOG_ZRODEL + "/wyciag/orzeczenia"
WYNIK = reguly.KATALOG_WYNIKU
ODLAMKI = os.path.join(WYNIK, "odlamki-stara")

POLA_WYJSCIA = (
    "danaco_id", "galaz_pliku", "rok_pliku", "sygnatura", "syg", "syg_rdzen",
    "kod_rep", "rocznik_syg", "data_wyroku", "sad", "sad_norm", "sad_typ",
    "dziedzina", "rodzaj", "zrodlo", "tekst_znakow", "hash", "lex_nr",
    "lexlege_id", "ma_teze", "teza_pochodna", "data_tresc", "sposob_daty",
    "data_zrzutu", "duplikat_danaco_id",
)


def przetworz_plik(zadanie):
    galaz, sciezka = zadanie
    rok = os.path.basename(sciezka).split(".")[0]
    cel = os.path.join(ODLAMKI, f"{galaz}-{rok}.jsonl")
    licznik = collections.Counter()

    proces = subprocess.Popen(["zstd", "-dc", sciezka], stdout=subprocess.PIPE)
    reszta = b""
    with open(cel, "w", encoding="utf-8") as wy:
        while True:
            porcja = proces.stdout.read(4 << 20)
            if not porcja:
                break
            bufor = reszta + porcja
            # Dzielimy po bajcie 0x0A. Podzial po stronie tekstu (splitlines)
            # rozerwalby wiersz na U+0085 i U+2028 obecnych w tresci orzeczen.
            czesci = bufor.split(b"\n")
            reszta = czesci.pop()
            for surowy in czesci:
                if not surowy.strip():
                    continue
                licznik["wierszy"] += 1
                try:
                    o = json.loads(surowy.decode("utf-8", "replace"))
                except json.JSONDecodeError:
                    licznik["wiersz_nieczytelny"] += 1
                    continue
                wy.write(json.dumps(wyciagnij(o, galaz, rok, licznik),
                                    ensure_ascii=False) + "\n")
        if reszta.strip():
            licznik["wierszy"] += 1
            try:
                o = json.loads(reszta.decode("utf-8", "replace"))
                wy.write(json.dumps(wyciagnij(o, galaz, rok, licznik),
                                    ensure_ascii=False) + "\n")
            except json.JSONDecodeError:
                licznik["wiersz_nieczytelny"] += 1
    proces.stdout.close()
    proces.wait()
    return galaz, rok, dict(licznik)


def wyciagnij(o, galaz, rok, licznik):
    tekst = o.get("tekst") or ""
    syg = reguly.normalizuj_sygnature(o.get("sygnatura") or o.get("sygnatura_norm"))
    data_tresc, sposob = reguly.data_z_tresci(tekst)
    if data_tresc:
        licznik["data_z_tresci"] += 1
    licznik["sposob_" + sposob] += 1

    sad_norm = o.get("sad_norm") or o.get("sad") or ""
    if reguly.klucz_sadu(sad_norm) in reguly.NAZWY_RODZAJOWE:
        licznik["sad_rodzajowy"] += 1
    if len(tekst) < reguly.PROG_KADLUBKA:
        licznik["tresc_kadlubkowa"] += 1

    return {
        "danaco_id": o.get("danaco_id"),
        "galaz_pliku": galaz,
        "rok_pliku": rok,
        "sygnatura": o.get("sygnatura"),
        "syg": syg,
        "syg_rdzen": reguly.rdzen_sygnatury(syg),
        "kod_rep": reguly.kod_repertorium(syg),
        "rocznik_syg": reguly.rocznik_sygnatury(syg),
        "data_wyroku": o.get("data_wyroku"),
        "sad": o.get("sad"),
        "sad_norm": o.get("sad_norm"),
        "sad_typ": o.get("sad_typ"),
        "dziedzina": o.get("dziedzina"),
        "rodzaj": o.get("rodzaj"),
        "zrodlo": o.get("zrodlo"),
        "tekst_znakow": o.get("tekst_znakow") if o.get("tekst_znakow") is not None else len(tekst),
        "hash": o.get("hash"),
        "lex_nr": o.get("lex_nr"),
        "lexlege_id": o.get("lexlege_id"),
        "ma_teze": 1 if (o.get("teza") or "").strip() else 0,
        "teza_pochodna": o.get("teza_pochodna"),
        "data_tresc": data_tresc,
        "sposob_daty": sposob,
        "data_zrzutu": reguly.data_z_wiersza_zrzutu(tekst),
        "duplikat_danaco_id": o.get("duplikat_danaco_id"),
    }


def main():
    os.makedirs(ODLAMKI, exist_ok=True)
    zadania = []
    for galaz in reguly.GALEZIE_STARE:
        for sciezka in sorted(glob.glob(os.path.join(KATALOG_STAREJ, galaz, "*.jsonl.zst"))):
            zadania.append((galaz, sciezka))
    print(f"plikow rocznikowych: {len(zadania)}", flush=True)

    t0 = time.time()
    razem = collections.Counter()
    po_galeziach = collections.Counter()
    with ProcessPoolExecutor(max_workers=10) as pula:
        for i, (galaz, rok, licznik) in enumerate(pula.map(przetworz_plik, zadania), 1):
            razem.update(licznik)
            po_galeziach[galaz] += licznik.get("wierszy", 0)
            if i % 20 == 0:
                print(f"  {i}/{len(zadania)} plikow, {razem['wierszy']} pozycji, "
                      f"{time.time()-t0:.0f}s", flush=True)

    print(json.dumps({"po_galeziach": dict(po_galeziach), "licznik": dict(razem),
                      "sekund": round(time.time() - t0, 1)},
                     ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
