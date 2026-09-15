#!/usr/bin/env python3
"""Poprawki po biegu agent_dopelnij_sn.py (15.09.2026, zakres: wylacznie SN).

1. Naprawa szkody: faza B przepisywala caly rekord lokalny, wiec rekordy
   juz obecne w sn/2026-08.jsonl i sn/2026-09.jsonl stracily pole
   `szczegoly`. Tu pole jest dogrywane z detailsOrzeczenie wylacznie tam,
   gdzie jest puste; nic innego w rekordzie sie nie zmienia.
2. Dogrywka 33 wierszy z rokiem >= 2018: przeszukanie rocznikowe w
   pierwszym biegu bylo niepelne, bo okno roczne dla lat 2019+ tnie sie po
   cichu na 10 000 wynikach. Tu okna sa miesieczne.

Rownoleglosc <= 8. Log: dzienniki/AGENT-orzeczenia-pozyskanie-sn.log.
Stan wznowienia: _staging/sn-POSTEP-poprawki.json.
"""
import calendar
import json
import os
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("SN_ROWNOLEGLE", "8")
KORZEN = "/danaco/projekty/danaco-lex"
sys.path.insert(0, os.path.join(KORZEN, "pozyskiwanie/sn"))
import pobierz_sn as P  # noqa: E402
from agent_dopelnij_sn import norm_sygnatura, log  # noqa: E402

SN_DIR = os.path.join(KORZEN, "zrodla/03-orzecznictwo/sn")
STAGING = os.path.join(KORZEN, "zrodla/03-orzecznictwo/wykaz/_staging")
STAN = os.path.join(STAGING, "sn-POSTEP-poprawki.json")
DZIS = time.strftime("%Y-%m")


def wczytaj_stan():
    if os.path.exists(STAN):
        with open(STAN, encoding="utf-8") as f:
            return json.load(f)
    return {"szczegoly_zrobione": [], "dogrywka_nr_zrobione": []}


def zapisz_stan(stan):
    tymcz = STAN + ".w-toku"
    with open(tymcz, "w", encoding="utf-8") as f:
        json.dump(stan, f, ensure_ascii=False, indent=1)
    os.replace(tymcz, STAN)


def szczegoly(oid):
    d = P.rozpakuj(P.zapytaj({"task": "detailsOrzeczenie", "id": oid}))
    return d if isinstance(d, dict) and d.get("id") else None


def napraw_szczegoly(stan):
    for miesiac in ("2026-08", "2026-09"):
        if miesiac in stan["szczegoly_zrobione"]:
            continue
        plik = os.path.join(SN_DIR, miesiac + ".jsonl")
        with open(plik, encoding="utf-8") as f:
            rekordy = [json.loads(w) for w in f if w.strip()]
        puste = [r for r in rekordy if not r.get("szczegoly")]
        with ThreadPoolExecutor(max_workers=P.ROWNOLEGLE) as pula:
            wyniki = list(pula.map(lambda r: szczegoly(r["metryka"]["id"]), puste))
        uzupelnione = 0
        for r, s in zip(puste, wyniki):
            if s:
                r["szczegoly"] = s
                uzupelnione += 1
        tymcz = plik + ".nowy"
        with open(tymcz, "w", encoding="utf-8") as f:
            for r in rekordy:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(tymcz, plik)
        log("poprawki: %s — rekordow %d, bez szczegolow %d, uzupelnione %d"
            % (miesiac, len(rekordy), len(puste), uzupelnione))
        stan["szczegoly_zrobione"].append(miesiac)
        zapisz_stan(stan)


CACHE = {}


def wykaz_miesiaca(rrrr_mm):
    if rrrr_mm not in CACHE:
        rok, m = int(rrrr_mm[:4]), int(rrrr_mm[5:])
        od = "%s-01" % rrrr_mm
        do = "%s-%02d" % (rrrr_mm, calendar.monthrange(rok, m)[1])
        indeks = {}
        for poz in P.wykaz_miesiaca(od, do):
            indeks.setdefault(norm_sygnatura(poz.get("sygnatura_sprawy")), poz)
        CACHE[rrrr_mm] = indeks
    return CACHE[rrrr_mm]


def szukaj(syg, rok):
    for r in (rok, rok - 1, rok + 1):
        for m in range(1, 13):
            rrrr_mm = "%04d-%02d" % (r, m)
            if rrrr_mm > DZIS:
                break
            poz = wykaz_miesiaca(rrrr_mm).get(syg)
            if poz:
                return poz
    return None


def dogrywka(stan):
    wejscie = os.path.join(STAGING, "_wejscie_faza_a_residual.jsonl")
    with open(wejscie, encoding="utf-8") as f:
        wiersze = [json.loads(w) for w in f if w.strip()]
    wiersze = [w for w in wiersze if w.get("data_orzeczenia")
               and int(w["data_orzeczenia"][:4]) >= 2018
               and w["nr"] not in set(stan["dogrywka_nr_zrobione"])]
    log("poprawki: dogrywka miesieczna dla %d wierszy z rokiem >= 2018" % len(wiersze))
    wynik = os.path.join(STAGING, "_sn-TRESC-dogrywka-miesieczna.jsonl")
    for w in wiersze:
        try:
            poz = szukaj(norm_sygnatura(w["sygnatura_norm"]), int(w["data_orzeczenia"][:4]))
        except P.Zadlawienie as z:
            log("poprawki: LIMIT przy nr %d (%s) — zostaje do wznowienia" % (w["nr"], z))
            time.sleep(P.KARENCJA * 3)
            continue
        if poz:
            tresc = P.tresc(poz["id"])
            if tresc:
                with open(wynik, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"nr": w["nr"], "tresc": tresc, "znakow_tresci": len(tresc),
                                        "zrodlo": "agent-sn-dogrywka-miesieczna",
                                        "id_sn": poz["id"],
                                        "data_wydania_sn": poz.get("data_wydania")},
                                       ensure_ascii=False) + "\n")
            log("poprawki: nr %d %s — ZNALEZIONE %s (%s), tresc %s"
                % (w["nr"], w["sygnatura_norm"], poz["id"], poz.get("data_wydania"),
                   len(tresc) if tresc else "PUSTA"))
        else:
            log("poprawki: nr %d %s — brak w oknach miesiecznych %d+-1"
                % (w["nr"], w["sygnatura_norm"], int(w["data_orzeczenia"][:4])))
        stan["dogrywka_nr_zrobione"].append(w["nr"])
        zapisz_stan(stan)


def main():
    log("=== poprawki SN: start (naprawa szczegolow + dogrywka miesieczna) ===")
    stan = wczytaj_stan()
    try:
        napraw_szczegoly(stan)
    except Exception:
        log("poprawki: naprawa szczegolow PRZERWANA:\n%s" % traceback.format_exc())
    try:
        dogrywka(stan)
    except Exception:
        log("poprawki: dogrywka PRZERWANA:\n%s" % traceback.format_exc())
    log("=== poprawki SN: koniec, okien miesiecznych w cache: %d ===" % len(CACHE))


if __name__ == "__main__":
    main()
