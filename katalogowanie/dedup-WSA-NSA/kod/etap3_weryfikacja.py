#!/usr/bin/env python3
"""Etap 3 — dokładne porównanie par kandydatów i rozstrzygnięcie według definicji.

Użycie: etap3_weryfikacja.py <katalog_przebiegu>

Wejście: `rekordy.jsonl` i `pary-kandydaci.npy` z etapu 2, klucze z etapu 1.
Wyjście: `pary.jsonl` — każda para z pomiarami i rozstrzygnięciem.

Definicja duplikatu (Operator, 14.09.2026) w postaci wykonawczej:

1. Ten sam sąd. Oceniamy po nazwie sądu odczytanej z WŁASNEJ treści (tytuł zrzutu,
   tabela portalu, początek sentencji), nie po katalogu ani polu `organ` — część
   orzeczeń NSA sprzed 2004 r. leży w katalogu WSA, a metryka bywa rodzajowa.
   Sprzeczność zachodzi, gdy oba rekordy mają sąd z treści i są to sądy różne
   („WSA:?" — nazwa rodzajowa — nie przeczy konkretnemu WSA). Gdy któryś rekord nie
   ma sądu w treści, porównujemy z metryką i rozbieżność zapisujemy jako znacznik
   (do próby kontrolnej), ale nie jako sprzeczność — metryka sądu jest tu właśnie
   tym, co bywa błędne.
2. Ta sama treść: identyczny skrót korpusu znormalizowanego ALBO dokładne podobieństwo
   Jaccarda zbiorów szyngli ≥ 0,95 ALBO — tylko dla kadłubka (< 500 znaków treści)
   w tej samej sprawie — korpus kadłubka w całości zawarty w korpusie pełnym.
3. Brak sprzeczności istotnej:
   - data wydania odczytana z własnej treści (kotwica / wiersz zrzutu / tabela portalu)
     różna w obu rekordach, albo data rozpoznania z treści różna w obu — to NIE
     duplikat. Nie używamy `data_wyroku` z metryki (w archiwum-danaco błędna w ok.
     106 tys. rekordów). Datę wydania porównujemy z datą wydania, rozpoznania
     z rozpoznaniem: data rozprawy nie przeczy późniejszemu ogłoszeniu wyroku.
   - różny rodzaj rozstrzygnięcia (wyrok / postanowienie / zarządzenie / uchwała).
   - różna sygnatura własna: sygnatura z nagłówka treści, a gdy jej brak — z metryki
     kanału, który sygnaturę niesie poprawnie (nie archiwum-danaco). Zaostrzenie
     względem brzmienia definicji, w duchu jej punktu 3: seryjne postanowienia
     w różnych sprawach bywają podobne w 95 %, a różnią się właśnie sygnaturą.
"""

import json
import multiprocessing as mp
import os
import re
import sys
import threading
import time
import zlib
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalizacja as N  # noqa: E402
from definicja import rozstrzygnij  # noqa: E402
from wspolne_dup import MAX_PROCESOW  # noqa: E402

import numpy as np  # noqa: E402

PRZEBIEG = sys.argv[1]
PROG_J = 0.95
PROG_KADLUBKA = 500
RE_CYFRY = re.compile(r"\d+")

_uchwyty = {}


def klucz(rek):
    f = _uchwyty.get(rek["rdzen"])
    if f is None:
        f = open(f"{PRZEBIEG}/klucze/{rek['rdzen']}.bin", "rb")
        _uchwyty[rek["rdzen"]] = f
    return zlib.decompress(os.pread(f.fileno(), rek["dl"], rek["off"])).decode("utf-8")


def sady_zgodne(a, b):
    if a == b:
        return True
    if a and b and a.startswith("WSA:") and b.startswith("WSA:") and "WSA:?" in (a, b):
        return True
    return False


def data_wydania(od):
    for s in ("kotwica", "zrzut", "portal"):
        if od.get(s):
            return od[s]
    return None


def data_z_naglowka(od):
    """Ta sama kolejność, co `wspolne.odczytaj_date_z_naglowka` (pole wykazu)."""
    for s in ("kotwica", "zrzut", "rozpoznanie"):
        if od.get(s):
            return od[s]
    return None


def sygnatura_wlasna(r):
    if r["syg_nagl"]:
        return r["syg_nagl"]
    if r["zrodlo"] != "archiwum-danaco" and r["syg"]:
        return r["syg"]
    return None


def ocen(A, B, cache):
    wynik = {"a": A["id"], "b": B["id"], "za": A["zrodlo"], "zb": B["zrodlo"],
             "oa": A["organ"], "ob": B["organ"], "na": A["n"], "nb": B["n"],
             "zna": A["zn"], "znb": B["zn"]}
    sprz = []
    znaczniki = []

    # 1. sąd
    sa = A["sad_nagl"] or A["sad_tresc"]
    sb = B["sad_nagl"] or B["sad_tresc"]
    if sa and sb:
        if not sady_zgodne(sa, sb):
            sprz.append("sad-z-tresci-rozny")
    else:
        ma = sa or N.sad_kanoniczny(A["sad"])
        mb = sb or N.sad_kanoniczny(B["sad"])
        if ma and mb and not sady_zgodne(ma, mb):
            znaczniki.append("sad-rozny-tylko-w-metryce")
        else:
            znaczniki.append("sad-potwierdzony-czesciowo-metryka")
    # oba sądy z nagłówka i z sentencji tego samego rekordu powinny się zgadzać
    for r, nazwa in ((A, "a"), (B, "b")):
        if r["sad_nagl"] and r["sad_tresc"] and not sady_zgodne(r["sad_nagl"], r["sad_tresc"]):
            znaczniki.append(f"sad-naglowek-inny-niz-sentencja-{nazwa}")

    # 3a. rodzaj
    if A["rodzaj"] and B["rodzaj"] and A["rodzaj"] != B["rodzaj"]:
        sprz.append("rodzaj-rozny")
    # 3b. daty z treści
    wa, wb = data_wydania(A["od"]), data_wydania(B["od"])
    if wa and wb and wa != wb:
        sprz.append("data-wydania-z-tresci-rozna")
    ra, rb = A["od"].get("rozpoznanie"), B["od"].get("rozpoznanie")
    if ra and rb and ra != rb:
        sprz.append("data-rozpoznania-z-tresci-rozna")
    ha, hb = data_z_naglowka(A["od"]), data_z_naglowka(B["od"])
    if ha and hb and ha != hb:
        znaczniki.append("data-z-naglowka-rozna")  # wariant ścisły, do porównania
    # 3c. sygnatura własna
    ga, gb = sygnatura_wlasna(A), sygnatura_wlasna(B)
    if ga and gb and ga != gb:
        sprz.append("sygnatura-wlasna-rozna")
    ta_sama_sprawa = bool({k for k in (A["syg_nagl"], A["syg"]) if k} & {k for k in (B["syg_nagl"], B["syg"]) if k})
    wynik["sprawa"] = ta_sama_sprawa

    # 2. treść
    tresc = None
    if A["n"] == 0 or B["n"] == 0:
        tresc = None
        znaczniki.append("pusty-korpus")
        wynik["j"] = 0.0
    elif A["h"] == B["h"]:
        tresc = "identyczny-skrot"
        wynik["j"] = 1.0
        wynik["c"] = 1.0
        wynik["cyfry_roznica"] = 0
    else:
        # Pamięć podręczna po skrócie, nie po rekordzie: rekordy o identycznym korpusie
        # (klasy skrótu) mają identyczny klucz, więc podobieństwo pary skrótów liczymy raz.
        para_h = (A["h"], B["h"]) if A["h"] < B["h"] else (B["h"], A["h"])
        pomiar = cache.get(para_h)
        ka = cache.get(A["h"])
        kb = cache.get(B["h"])
        if pomiar is None or min(A["zn"], B["zn"]) < PROG_KADLUBKA:
            if ka is None:
                ka = cache[A["h"]] = klucz(A)
            if kb is None:
                kb = cache[B["h"]] = klucz(B)
        if pomiar is None:
            j, c = N.jaccard_dokladny(ka, kb)
            ca, cb = Counter(RE_CYFRY.findall(ka)), Counter(RE_CYFRY.findall(kb))
            pomiar = cache[para_h] = (j, c, sum(((ca - cb) + (cb - ca)).values()))
        j, c, roznica_cyfr = pomiar
        wynik["j"] = round(j, 5)
        wynik["c"] = round(c, 5)
        wynik["cyfry_roznica"] = roznica_cyfr
        if j >= PROG_J:
            tresc = "podobienstwo-0.95"
        elif min(A["zn"], B["zn"]) < PROG_KADLUBKA and ta_sama_sprawa:
            maly, duzy = (ka, kb) if A["zn"] < B["zn"] else (kb, ka)
            if maly and maly in duzy:
                tresc = "kadlubek-zawarty"
        if tresc is None and c >= 0.999 and min(A["zn"], B["zn"]) >= PROG_KADLUBKA:
            znaczniki.append("zawarty-niekadlubek")  # np. zrzut obcięty — poza definicją
    wynik["tresc"] = tresc
    wynik["sprz"] = sprz
    wynik["znaczniki"] = znaczniki
    return rozstrzygnij(wynik)


def przetworz(zadanie):
    pary, rekordy = zadanie
    cache = {}
    wyniki = []
    for i, j, tor in pary:
        w = ocen(rekordy[i], rekordy[j], cache)
        w["tor"] = tor
        wyniki.append(w)
    return wyniki


def main():
    t0 = time.time()
    pula = mp.Pool(MAX_PROCESOW)  # przed wczytaniem danych: procesy robocze nie dziedziczą pamięci
    kand = np.load(f"{PRZEBIEG}/pary-kandydaci.npy")
    POLA = ("i", "id", "zrodlo", "organ", "n", "zn", "sad_nagl", "sad_tresc", "sad", "rodzaj", "od",
            "syg_nagl", "syg", "h", "rdzen", "dl", "off")
    rekordy = {}
    for w in open(f"{PRZEBIEG}/rekordy.jsonl", "rb"):
        r = json.loads(w)
        rekordy[r["i"]] = {k: r[k] for k in POLA}
    print(f"par: {len(kand)}, rekordów: {len(rekordy)} ({time.time() - t0:.0f} s)", flush=True)
    # Kolejność po parze skrótów: pary o tym samym korpusie trafiają do jednego zadania
    # i dzielą jeden pomiar podobieństwa.
    h60 = np.zeros(len(rekordy), dtype=np.int64)
    for i, r in rekordy.items():
        h60[i] = int(r["h"][:15], 16)
    ha = h60[kand[:, 0]]
    hb = h60[kand[:, 1]]
    kol = np.lexsort((np.maximum(ha, hb), np.minimum(ha, hb)))
    del ha, hb, h60
    kand = kand[kol]
    print(f"posortowano ({time.time() - t0:.0f} s)", flush=True)
    ROZMIAR = 4000
    OKNO = 3 * MAX_PROCESOW  # najwyżej tyle zadań naraz w kolejce — bez tego pula wczytałaby wszystkie

    licz = Counter()
    zrobione = 0
    semafor = threading.BoundedSemaphore(OKNO)
    wyniki_kolejka = []
    blokada = threading.Lock()

    def gotowe(wyniki):
        with blokada:
            wyniki_kolejka.append(wyniki)
        semafor.release()

    def blad(e):
        print(f"BŁĄD w procesie roboczym: {e!r}", flush=True)
        os._exit(2)

    with open(f"{PRZEBIEG}/pary.jsonl", "w", encoding="utf-8") as wy:
        def zapisz():
            nonlocal zrobione
            with blokada:
                porcje = wyniki_kolejka[:]
                wyniki_kolejka.clear()
            for wyniki in porcje:
                for w in wyniki:
                    wy.write(json.dumps(w, ensure_ascii=False) + "\n")
                    licz[f"tor{w['tor']}|duplikat={w['duplikat']}|{w['tresc']}"] += 1
                    for x in w["sprz"]:
                        licz[f"sprzecznosc|{x}|tresc={w['tresc']}|tor{w['tor']}"] += 1
                    for x in w["znaczniki"]:
                        licz[f"znacznik|{x}|dup={w['duplikat']}|tor{w['tor']}"] += 1
                prev = zrobione
                zrobione += len(wyniki)
                if zrobione // 500000 != prev // 500000:
                    print(f"  {zrobione}/{len(kand)} ({time.time() - t0:.0f} s)", flush=True)

        for p in range(0, len(kand), ROZMIAR):
            blok = kand[p:p + ROZMIAR].tolist()
            ids = {x for a, b, _ in blok for x in (a, b)}
            semafor.acquire()
            pula.apply_async(przetworz, ((blok, {x: rekordy[x] for x in ids}),), callback=gotowe, error_callback=blad)
            zapisz()
        pula.close()
        pula.join()
        zapisz()
    if zrobione != len(kand):
        raise SystemExit(f"zapisano {zrobione} par z {len(kand)}")
    with open(f"{PRZEBIEG}/etap3-podsumowanie.json", "w", encoding="utf-8") as f:
        json.dump(dict(sorted(licz.items())), f, ensure_ascii=False, indent=1)
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False, indent=1))
    print(f"czas {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
