#!/usr/bin/env python3
"""Sprawdzian rozbioru sygnatur i toru dosłownego — przed restartem usługi :8713.

Trzy części, wszystkie bez usługi (moduły ładowane wprost z drzewa roboczego):

  pokrycie   5 000 losowych orzeczeń (bez duplikatów, ziarno inne niż próbka A3
             wskaźnika). Zapytanie = sygnatura tak, jak stoi w bazie, oraz jej
             zapisy, którymi prawnik ją wpisuje: małymi literami, ze spacjami
             wokół ukośnika, „sygn. akt X", „sygn. X", organ przed sygnaturą,
             data po niej, cytat z rodzajem, datą i zbiorem, w cudzysłowie.
             Trafienie, gdy `rozbior.rozbierz(...)` daje rodzaj „sygnatura" ORAZ
             gałąź PostgreSQL toru dosłownego (`TorDoslowny._szukaj_pg`, limit 10)
             oddaje orzeczenie o tej sygnaturze (porównanie po postaci
             `sygnatura_norm`). Osobno liczone jest to samo orzeczenie (`nr`) na
             pozycji 1 i w pierwszej dziesiątce — tę samą sygnaturę nosi czasem
             kilkadziesiąt spraw różnych sądów.

  regresje   zapytania opisowe z zestawu D (`bliskie`, `opisowe`) i tytuły
             jednostek z zestawu C mają nie zmienić rodzaju, adresy przepisów
             z A1 i A2 — zostać „przepis". Próbki odtwarzane z
             `produkcja/bramka/wskaznik_trafien.py` (to samo ziarno). Porównanie z rozbiorem
             z HEAD: każda zmiana rodzaju jest wypisana.

  nie-sygnatury  zapisy podobne do sygnatury, które sygnaturą nie są (numery aktów
             unijnych, zbiory urzędowe, skróty urzędów, daty, ułamki, liczebniki
             rzymskie) — rozbiór nie może ich uznać za sygnaturę.

    /danaco/programy/srodowiska/wiedza/bin/python kontrola/sprawdzian_sygnatur.py
    ... kontrola/sprawdzian_sygnatur.py --n 5000 --ziarno sprawdzian-sygnatur-2026-09-15

Kod wyjścia 0 tylko wtedy, gdy pokrycie postaci surowej ≥ 99 %, każdy zapis
prawnika ≥ 98 %, nie ma zmiany rodzaju w zestawach regresji i żadna
nie-sygnatura nie jest sygnaturą.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import re
import subprocess
import sys
import time
import types
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KORZEN))
# Wskaźnik trafień to bramka wejścia na produkcję — stoi w `produkcja/bramka/`
# (przeniesiony tam 21.09.2026), nie w `kontrola/`.
sys.path.insert(0, str(KORZEN / "produkcja" / "bramka"))

import psycopg
import wskaznik_trafien as wt

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz
from uslugi.zapytania import tory

# Zbiór zapytań bramki wejścia przeniesiony 21.09.2026 do `produkcja/bramka/`;
# wynik sprawdzianu idzie poza projekt (baza/miejsca.py).
KAT = KORZEN / "produkcja" / "bramka"
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)
WYNIKI = _miejsca.katalog_roboczy("bramka")

# Zapisy sygnatury X, którymi prawnik ją wpisuje albo wkleja.
WARIANTY = {
    "surowa": lambda s: s,
    "male_litery": lambda s: s.lower(),
    "spacje_ukosnik": lambda s: re.sub(r"\s*/\s*", " / ", s),
    "sygn_akt": lambda s: "sygn. akt " + s,
    "sygn": lambda s: "sygn. " + s,
    "organ_przed": lambda s: "postanowienie Sądu " + s,
    "data_po": lambda s: s + " z dnia 12 maja 2020 r.",
    "cytat": lambda s: "wyrok z dnia 12 maja 2020 r., sygn. akt " + s + ", LEX nr 123456",
    "cudzyslow": lambda s: "„" + s + "”",
}

# Zapisy podobne do sygnatury, które nią nie są (zgłoszenia weryfikatorów 15.09).
NIE_SYGNATURY = [
    "WE 44/2001", "WE Nr 44/2001", "UE 1215/2012", "EWG 1408/71", "WE 883/2004",
    "Rzym I 593/2008", "EWG 1408/71 i WE 883/2004", "OSNC 2004/12/196", "OSNKW 2005/10/89",
    "OSP 2005/12/1", "PiP 2020/12", "OSNCP 1985/12/190", "DU 2020/1740", "Dz U 2020/1740",
    "DzU 2020/1740", "MP 2019/55", "DU 1964/93", "ZUS 12/2020", "KNF 12/2020", "UOKiK 12/2020",
    "UOKiK DKK 12/2020", "RPO 12/20", "PIT 11/2020", "VAT 23/2020", "ZP 12/2020", "SWZ 12/2020",
    "Nr 12/2020", "Poz 123/2020", "Rep A 1234/2020", "Km 123/20", "Ds 123/20", "ISO 9001/2015",
    "ZUS RMUA 12/2020", "TK 12/20", "SN 12/20", "Lex 12/2020", "COVID 19/20", "XII 12/2020",
    "L 119/2016", "93/13", "(93/13)", "„93/13”", "2008/48", "2014/24", "1999/70", "2003/88",
    "95/46", "2011/83", "2015/2302", "93/13 i 2008/48", "1215/2012", "1215/2012 (Bruksela I bis)",
    "593/2008", "650/2012", "883/2004", "2019/1937", "12/2019", "(12/2019)", "03/2021", "01/2020",
    "2019/20", "2020/2021", "20/30", "50/50", "12/20 i 13/20", "i etap 12/20", "i ustawa 12/20",
    "ii filar 12/20", "iii rp 12/20", "vii rp 12/20", "vi vat 12/20", "ii kc 12/20",
    "i kpa 12/2020", "l4 zus 12/20", "xv lo 12/20", "i rok 12/20", "iv etap 1/20", "l ex 12/20",
    "I 12/20", "i 12/20", "renta 3/4", "kara 2/3 wymiaru", "zasiedzenie 20/30 lat",
    "podatek 23/8 procent", "Uchwała nr 123/20", "Uchwała Nr XII/123/2020", "Sprawa 123/20",
    "Sygn. akt 12/20", "ca 12/20", "art. 12/20 kc",
    ("W niniejszej sprawie postanowieniem z dnia 29 czerwca 2004 r. (sygn. akt II SA/Wr 2831/03) "
    "Wojewódzki Sąd Administracyjny oddalił"),
    ("Wyrok Sądu Apelacyjnego w Warszawie z dnia 19 września 2018 r., sygn. akt I ACa 470/17, "
    "orzeka, że strona, która przegrała"),
]


def rozbior_z_head():
    """Moduł `rozbior` z ostatniej rewizji — punkt odniesienia dla zmian rodzaju."""
    zrodlo = subprocess.run(["git", "-C", str(KORZEN), "show", "HEAD:uslugi/zapytania/rozbior.py"],
                            capture_output=True, text=True, check=True).stdout
    modul = types.ModuleType("rozbior_head")
    modul.__file__ = str(KORZEN / "uslugi" / "zapytania" / "rozbior.py")
    sys.modules[modul.__name__] = modul  # dataclass szuka modułu klasy w sys.modules
    exec(compile(zrodlo, "HEAD:uslugi/zapytania/rozbior.py", "exec"), modul.__dict__)
    return modul


def sygnatura_w_etykiecie(etykieta: str, sygnatura: str) -> bool:
    """Etykieta zaczyna się od tej sygnatury — kryterium `wskaznik_trafien.pozycja_orzeczenia`."""
    return wt.pozycja_orzeczenia({"wyniki": [{"etykieta": etykieta}]}, sygnatura) == 1


def pokrycie(n: int, ziarno: str) -> dict:
    with psycopg.connect(wt.DSN) as c, c.cursor() as k:
        k.execute("SET statement_timeout = '300s'")
        k.execute("""SELECT nr, organ, sygnatura FROM orzecznictwo.orzeczenie
                      WHERE sygnatura IS NOT NULL AND duplikat_do IS NULL
                      ORDER BY md5(nr::text || %(z)s) LIMIT %(n)s""", {"z": ziarno, "n": n})
        probka = k.fetchall()
    if wspolne.tryb() != "postgresql":
        raise SystemExit("usługa nie jest w trybie PostgreSQL — sprawdzian gałęzi PG niemożliwy")
    tor = tory.TorDoslowny()
    wyniki: dict[str, dict] = {}
    for wariant, zapis in WARIANTY.items():
        wg_organu: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
        chybienia: list[dict] = []
        czasy: list[float] = []
        for nr, organ, sygnatura in probka:
            licz = wg_organu[organ]
            licz["zapytan"] += 1
            zapytanie = zapis(sygnatura)
            r = rz.rozbierz(zapytanie)
            if r.rodzaj != "sygnatura":
                chybienia.append({"nr": nr, "organ": organ, "zapytanie": zapytanie,
                                  "przyczyna": f"rozbiór: {r.rodzaj}"})
                continue
            licz["rozpoznane"] += 1
            start = time.perf_counter()
            trafienia = tor._szukaj_pg(r, 10)
            czasy.append((time.perf_counter() - start) * 1000)
            if any(sygnatura_w_etykiecie(t.etykieta, sygnatura) for t in trafienia):
                licz["trafiona_sygnatura"] += 1
            else:
                chybienia.append({"nr": nr, "organ": organ, "zapytanie": zapytanie,
                                  "przyczyna": "tor dosłowny bez tej sygnatury",
                                  "klucze": rz.klucze_sygnatury(zapytanie),
                                  "wyniki": [t.etykieta for t in trafienia[:3]]})
            numery = [t.nr for t in trafienia]
            if nr in numery:
                licz["trafione_orzeczenie"] += 1
                if numery[0] == nr:
                    licz["orzeczenie_na_1"] += 1

        def udzialy(licz: collections.Counter) -> dict:
            z = licz["zapytan"] or 1
            return {"zapytan": licz["zapytan"],
                    "rozpoznane": round(licz["rozpoznane"] / z, 4),
                    "trafiona_sygnatura": round(licz["trafiona_sygnatura"] / z, 4),
                    "trafione_orzeczenie_nr": round(licz["trafione_orzeczenie"] / z, 4),
                    "orzeczenie_nr_na_1": round(licz["orzeczenie_na_1"] / z, 4)}

        ogolem = sum(wg_organu.values(), collections.Counter())
        czasy.sort()
        wyniki[wariant] = {
            "ogolem": udzialy(ogolem),
            "wg_organu": {o: udzialy(l) for o, l in
                          sorted(wg_organu.items(), key=lambda x: -x[1]["zapytan"])},
            "tor_ms": {"mediana": round(czasy[len(czasy) // 2], 2) if czasy else None,
                       "p99": round(czasy[int(len(czasy) * 0.99)], 2) if czasy else None,
                       "max": round(czasy[-1], 2) if czasy else None},
            "chybienia": chybienia,
        }
    return {"ziarno": ziarno, "warianty": wyniki}


def regresje() -> dict:
    stary = rozbior_z_head()
    zestawy: dict[str, tuple[str, list[str]]] = {}
    with psycopg.connect(wt.DSN) as c, c.cursor() as k:
        k.execute("SET statement_timeout = '300s'")
        zestawy["A1"] = ("przepis", [p["zapytanie"] for p in wt.probka_A(k, True, wt.N["A1"])])
        zestawy["A2"] = ("przepis", [p["zapytanie"] for p in wt.probka_A(k, False, wt.N["A2"])])
        # Zestaw C tym samym zapytaniem co `wskaznik_trafien.zbierz_probki`.
        k.execute(f"""SELECT j.tytul FROM akty.jednostka j
                        JOIN akty.akt a ON a.id = j.akt_id
                       WHERE j.tytul IS NOT NULL AND length(j.tytul) > 8
                         AND a.skrot IS NOT NULL AND a.skrot !~ '^DU' AND {wt.WARUNEK_JEDNOSTKI}
                       ORDER BY md5(j.id::text || %(z)s) LIMIT %(n)s""",
                  {"z": wt.ZIARNO + "C", "n": 3 * wt.N["C"]})
        zestawy["C"] = ("opisowe", [t for (t,) in k.fetchall()
                                    if not wt.NIE_DO_ZAPYTAN.search(t)][:wt.N["C"]])
    rekordy = [json.loads(l) for l in (KAT / "zapytania-D.jsonl").open(encoding="utf-8") if l.strip()]
    for wariant in ("bliskie", "opisowe", "tytul"):
        zestawy[f"D-{wariant}"] = ("opisowe", [r[wariant] for r in rekordy if r.get(wariant)])
    # Adresy spoza próbek, z zadania i z pomiaru rozdz. 13.
    zestawy["reczne-przepis"] = ("przepis", ["art. 415 kc", "art. 12 UGN", "art. 58 § 2 k.c.",
                                             "DU/1964/93 art. 415", "art. 178a § 4 kk", "§ 12 RPSW"])

    wynik: dict = {}
    for nazwa, (oczekiwany, zapytania) in zestawy.items():
        zmiany, niezgodne = [], []
        for z in zapytania:
            przed, po = stary.rozbierz(z).rodzaj, rz.rozbierz(z).rodzaj
            if przed != po:
                zmiany.append({"zapytanie": z, "przed": przed, "po": po})
            elif po != oczekiwany:
                niezgodne.append({"zapytanie": z, "rodzaj": po})
        wynik[nazwa] = {"zapytan": len(zapytania), "oczekiwany": oczekiwany,
                        "zmiany_rodzaju": zmiany,
                        "inny_rodzaj_juz_przed_zmiana": len(niezgodne),
                        "przyklady_inny_rodzaj": niezgodne[:5]}
    return wynik


def nie_sygnatury() -> list[dict]:
    return [{"zapytanie": z, "rodzaj": r.rodzaj, "klucze": rz.klucze_sygnatury(z)}
            for z in NIE_SYGNATURY if (r := rz.rozbierz(z)).rodzaj == "sygnatura"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=5000)
    ap.add_argument("--ziarno", default="sprawdzian-sygnatur-2026-09-15")
    arg = ap.parse_args()
    if arg.ziarno == wt.ZIARNO + "A3":
        raise SystemExit("ziarno musi być inne niż próbka A3 wskaźnika")

    start = time.time()
    p = pokrycie(arg.n, arg.ziarno)
    dobre = True
    for wariant, w in p["warianty"].items():
        og = w["ogolem"]
        prog = 0.99 if wariant == "surowa" else 0.98
        dobre &= og["trafiona_sygnatura"] >= prog
        print(f"{wariant:15s} rozpoznane {og['rozpoznane']:.2%}  sygnatura {og['trafiona_sygnatura']:.2%}  "
              f"orzeczenie w 10 {og['trafione_orzeczenie_nr']:.2%}  na 1 {og['orzeczenie_nr_na_1']:.2%}  "
              f"tor ms {w['tor_ms']}  chybień {len(w['chybienia'])}")
    for organ, u in p["warianty"]["surowa"]["wg_organu"].items():
        print(f"  {organ:11s} {u['zapytan']:5d}  rozpoznane {u['rozpoznane']:.2%}  "
              f"sygnatura {u['trafiona_sygnatura']:.2%}  orzeczenie {u['trafione_orzeczenie_nr']:.2%}  "
              f"na 1 {u['orzeczenie_nr_na_1']:.2%}")
    for wariant, w in p["warianty"].items():
        for ch in w["chybienia"][:8]:
            print(f"  [{wariant}]", json.dumps(ch, ensure_ascii=False))

    r = regresje()
    zmian = 0
    for nazwa, w in r.items():
        zmian += len(w["zmiany_rodzaju"])
        print(f"regresje {nazwa:15s} {w['zapytan']:4d} zapytań, oczekiwany „{w['oczekiwany']}”: "
              f"zmian rodzaju {len(w['zmiany_rodzaju'])}, inny rodzaj już przed zmianą "
              f"{w['inny_rodzaj_juz_przed_zmiana']}")
        for zm in w["zmiany_rodzaju"]:
            print(f"    ZMIANA {zm['przed']} → {zm['po']}: {zm['zapytanie']!r}")

    falszywe = nie_sygnatury()
    print(f"nie-sygnatury: {len(NIE_SYGNATURY)} zapytań, uznanych za sygnaturę {len(falszywe)}")
    for f in falszywe:
        print("   ", json.dumps(f, ensure_ascii=False))

    stempel = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    sciezka = WYNIKI / f"SPRAWDZIAN-SYGNATUR-{stempel}.json"
    sciezka.write_text(json.dumps({"stempel": stempel, "pokrycie": p, "regresje": r,
                                   "nie_sygnatury": {"zapytan": len(NIE_SYGNATURY),
                                                     "uznane_za_sygnature": falszywe},
                                   "sekund": round(time.time() - start, 1)},
                                  ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"zapisano {sciezka}")
    return 0 if dobre and zmian == 0 and not falszywe else 1


if __name__ == "__main__":
    sys.exit(main())
