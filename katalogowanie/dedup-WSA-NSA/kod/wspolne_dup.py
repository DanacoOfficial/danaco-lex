"""Wspólne stałe i narzędzia biegu usuwania duplikatów WSA/NSA.

Dlaczego osobny moduł: wykrywanie przed usunięciem i kontrola końcowa po usunięciu
muszą liczyć dokładnie tak samo — normalizacja treści, skróty, sygnatury MinHash
i reguły sprzeczności. Gdyby każdy etap miał własną kopię reguł, „zero duplikatów
po usunięciu" mierzyłoby różnicę kodu, a nie stan danych.
"""

import json
import os
import re
import sys
import unicodedata

import pyarrow as pa

# Najwyżej 6 wątków na cały bieg (na serwerze pracują inne biegi). Każdy proces
# roboczy jest jednowątkowy: pyarrow dekompresuje w wątku wywołującym, pule
# wewnętrzne ograniczamy do jednego wątku, numpy bez wątków BLAS.
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
for _zm in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_zm, "1")

PROJEKT = "/danaco/projekty/danaco-lex"
WYCIAG = f"{PROJEKT}/zrodla/wyciag"
KATALOG_ORZ = f"{WYCIAG}/orzeczenia"
WYKAZ = f"{WYCIAG}/orzeczenia-wykaz.jsonl"
ORGANY = ("WSA", "NSA")

PRACA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROBOCZE = f"{PRACA}/robocze"
WYNIK = f"{PRACA}/wynik"
DZIENNIK = f"{PRACA}/dziennik"

sys.path.insert(0, f"{PROJEKT}/weryfikacja")
import wspolne  # noqa: E402  (reguły odczytu daty i sygnatury całego projektu)

MAX_PROCESOW = 6


def wiersze_zst(sciezka, porcja=8 << 20):
    """Strumień surowych wierszy (bajty, bez końcowego \\n) z pliku .jsonl.zst.

    Dzielimy po b"\\n", nigdy przez str.splitlines(): treść orzeczeń zawiera U+0085
    i U+2028, na których splitlines() rozrywa wiersz JSON w połowie. Puste wiersze
    też zwracamy (jako b""), bo przepisanie pliku ma zachować liczbę wierszy
    co do sztuki, a pomijanie ich po cichu zafałszowałoby rachunek."""
    f = pa.OSFile(sciezka, "rb")
    s = pa.CompressedInputStream(f, "zstd")
    reszta = b""
    try:
        while True:
            kawal = s.read(porcja)
            if not kawal:
                break
            czesci = (reszta + kawal).split(b"\n")
            reszta = czesci.pop()
            yield from czesci
        if reszta:
            yield reszta
    finally:
        s.close()
        f.close()


def wiersze_pliku(sciezka, porcja=16 << 20):
    """Strumień surowych wierszy pliku niespakowanego (wykaz ma 2,5 GB — bez
    wczytywania całości)."""
    with open(sciezka, "rb") as f:
        reszta = b""
        while True:
            kawal = f.read(porcja)
            if not kawal:
                break
            czesci = (reszta + kawal).split(b"\n")
            reszta = czesci.pop()
            yield from czesci
        if reszta:
            yield reszta


def pliki_organu(organ):
    kat = f"{KATALOG_ORZ}/{organ}"
    return sorted(f"{kat}/{n}" for n in os.listdir(kat) if n.endswith(".jsonl.zst"))


def klucz_sadu(nazwa):
    """Ta sama normalizacja nazwy sądu co w etapie składania wykazu (etap3):
    bez ogonków, małe litery, tylko litery i cyfry rozdzielone spacją."""
    if not nazwa:
        return ""
    s = unicodedata.normalize("NFKD", str(nazwa))
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ł", "l").replace("Ł", "L")
    s = s.lower()
    s = "".join(c if c.isalnum() else " " for c in s)
    return " ".join(s.split())


# Nazwy rodzajowe: mówią o szczeblu, nie o jednostce. Rekord z taką nazwą nie przeczy
# rekordowi z nazwą konkretnego sądu tego samego organu — jest tylko mniej dokładny.
SADY_RODZAJOWE = {
    "wojewodzki sad administracyjny", "sad administracyjny", "sad",
    "naczelny sad administracyjny", "",
}


def json_dumps(obj):
    """Serializacja zgodna z plikami wyciągu (separatory domyślne, znaki polskie
    wprost). Sprawdzone: rekord niezmieniony serializuje się bajt w bajt tak samo."""
    return json.dumps(obj, ensure_ascii=False)
