"""Część wspólna zbioru Sądu Najwyższego z bazy zastanej i świeżego kanału.

Kanał `zrodla/orzeczenia/sn/` jest w trakcie pobierania i jego katalog zmienia się
w czasie przebiegu — pliki miesięczne przybywają i bywają nadpisywane. Dlatego robimy
zdjęcie stanu na jeden moment, zapisujemy w metryce znacznik czasu i liczbę plików,
i wszystkie liczby pokrycia odnosimy do tego zdjęcia. Bez znacznika kolejny przebieg
dałby inną liczbę i nie dałoby się powiedzieć, czy zbiór się zmienił, czy pomiar.

Kluczem dopasowania jest sygnatura znormalizowana. Sam numer bez oznaczenia izby nie
wystarcza, bo Sąd Najwyższy prowadzi osobne ciągi numerów w każdym repertorium.
"""

import glob
import json
import os
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import normalizuj_sygnature  # noqa: E402

KATALOG_KANALU = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/sn"
KATALOG_SN = "/danaco/projekty/danaco-lex/zrodla/wyciag/orzeczenia/SN"


def klucze_bazy_zastanej():
    klucze = {}
    for nazwa in sorted(os.listdir(KATALOG_SN)):
        if not nazwa.endswith(".jsonl.zst"):
            continue
        proces = subprocess.Popen(["zstd", "-dcq", os.path.join(KATALOG_SN, nazwa)],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  bufsize=1 << 20)
        reszta = b""
        while True:
            porcja = proces.stdout.read(8 << 20)
            if not porcja:
                break
            bufor = reszta + porcja
            wiersze = bufor.split(b"\n")
            reszta = wiersze.pop()
            for surowy in wiersze:
                if not surowy.strip():
                    continue
                try:
                    rek = json.loads(surowy)
                except Exception:
                    continue
                klucz = normalizuj_sygnature(rek.get("sygnatura_norm") or rek.get("sygnatura"))
                if klucz:
                    klucze.setdefault(klucz, (rek.get("danaco_id"), rek.get("data_wyroku")))
        proces.wait()
    return klucze


def klucze_kanalu():
    """Zdjęcie stanu kanału. Czytamy wyłącznie, niczego w tym katalogu nie zapisujemy
    ani nie zmieniamy, bo pobieranie trwa."""
    klucze = {}
    uszkodzonych = 0
    pliki = sorted(glob.glob(os.path.join(KATALOG_KANALU, "*.jsonl")))
    for sciezka in pliki:
        with open(sciezka, "rb") as f:
            dane = f.read()
        for surowy in dane.split(b"\n"):
            if not surowy.strip():
                continue
            try:
                rek = json.loads(surowy)
            except Exception:
                uszkodzonych += 1
                continue
            metryka = rek.get("metryka") or {}
            klucz = normalizuj_sygnature(metryka.get("sygnatura_sprawy"))
            if klucz:
                klucze.setdefault(klucz, {
                    "data": metryka.get("data_wydania"),
                    "forma": metryka.get("forma_orzeczenia"),
                    "plik": os.path.basename(sciezka),
                })
    return klucze, [os.path.basename(p) for p in pliki], uszkodzonych


def main():
    wyjscie = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sn-czesc-wspolna.json"
    znacznik = datetime.now(timezone.utc).isoformat(timespec="seconds")
    kanal, pliki, uszkodzonych = klucze_kanalu()
    zastane = klucze_bazy_zastanej()

    wspolne = set(kanal) & set(zastane)
    tylko_kanal = sorted(set(kanal) - set(zastane))
    tylko_baza = set(zastane) - set(kanal)

    lata_kanalu = Counter((kanal[k]["data"] or "")[:4] for k in kanal)
    lata_nowych = Counter((kanal[k]["data"] or "")[:4] for k in tylko_kanal)

    stan = {
        "znacznik_odczytu": znacznik,
        "plikow_kanalu_w_chwili_odczytu": len(pliki),
        "pliki_kanalu": pliki,
        "wierszy_uszkodzonych_w_kanale": uszkodzonych,
        "sygnatur_w_kanale": len(kanal),
        "sygnatur_w_bazie_zastanej": len(zastane),
        "czesc_wspolna": len(wspolne),
        "w_kanale_brak_w_bazie": len(tylko_kanal),
        "w_bazie_brak_w_kanale": len(tylko_baza),
        "kanal_wg_lat": dict(sorted(lata_kanalu.items())),
        "nowe_wg_lat": dict(sorted(lata_nowych.items())),
        "probka_nowych": tylko_kanal[:50],
        "uwaga": "Kanał jest w trakcie pobierania; liczby odnoszą się wyłącznie do "
                 "stanu katalogu z chwili znacznika odczytu.",
    }
    with open(wyjscie, "w", encoding="utf-8") as f:
        json.dump(stan, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in stan.items()
                      if k not in ("probka_nowych", "pliki_kanalu")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
