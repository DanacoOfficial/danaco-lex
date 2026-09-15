#!/usr/bin/env python3
"""Sprawdzian rozbioru sygnatur i toru dosłownego — przed restartem usługi :8713.

Dwie części, obie bez usługi (moduły ładowane wprost z drzewa roboczego):

  pokrycie   5 000 losowych orzeczeń (bez duplikatów, ziarno inne niż próbka A3
             wskaźnika). Zapytanie = sygnatura tak, jak stoi w bazie. Trafienie,
             gdy `rozbior.rozbierz(...)` daje rodzaj „sygnatura" ORAZ gałąź
             PostgreSQL toru dosłownego (`TorDoslowny._szukaj_pg`, limit 10)
             oddaje orzeczenie o tej sygnaturze. Wynik ogółem i według organu;
             osobno liczone jest trafienie w to samo orzeczenie (`nr`) — tę samą
             sygnaturę nosi czasem kilkadziesiąt spraw różnych sądów.

  regresje   zapytania opisowe z zestawu D (`bliskie`, `opisowe`) i tytuły
             jednostek z zestawu C mają zostać „opisowe", adresy przepisów z A1
             i A2 — „przepis". Próbki odtwarzane z `kontrola/wskaznik_trafien.py`
             (to samo ziarno). Porównanie z rozbiorem z HEAD: każda zmiana
             rodzaju jest wypisana.

    /danaco/programy/srodowiska/wiedza/bin/python kontrola/sprawdzian_sygnatur.py
    ... kontrola/sprawdzian_sygnatur.py --n 5000 --ziarno sprawdzian-sygnatur-2026-09-15

Kod wyjścia 0 tylko wtedy, gdy pokrycie ≥ 99 % i nie ma żadnej zmiany rodzaju
w zestawach regresji.
"""
from __future__ import annotations

import argparse
import collections
import json
import subprocess
import sys
import time
import types
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KORZEN))
sys.path.insert(0, str(KORZEN / "kontrola"))

import psycopg  # noqa: E402

import wskaznik_trafien as wt  # noqa: E402
from uslugi import wspolne  # noqa: E402
from uslugi.zapytania import rozbior as rz  # noqa: E402
from uslugi.zapytania import tory  # noqa: E402

KAT = KORZEN / "kontrola" / "wskaznik"


def rozbior_z_head():
    """Moduł `rozbior` z ostatniej rewizji — punkt odniesienia dla zmian rodzaju."""
    zrodlo = subprocess.run(["git", "-C", str(KORZEN), "show", "HEAD:uslugi/zapytania/rozbior.py"],
                            capture_output=True, text=True, check=True).stdout
    modul = types.ModuleType("rozbior_head")
    sys.modules[modul.__name__] = modul  # dataclass szuka modułu klasy w sys.modules
    exec(compile(zrodlo, "HEAD:uslugi/zapytania/rozbior.py", "exec"), modul.__dict__)
    return modul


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
    wg_organu: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    chybienia: list[dict] = []
    czasy: list[float] = []
    for nr, organ, sygnatura in probka:
        licz = wg_organu[organ]
        licz["zapytan"] += 1
        r = rz.rozbierz(sygnatura)
        if r.rodzaj != "sygnatura":
            chybienia.append({"nr": nr, "organ": organ, "sygnatura": sygnatura,
                              "przyczyna": f"rozbiór: {r.rodzaj}"})
            continue
        licz["rozpoznane"] += 1
        start = time.perf_counter()
        wyniki = tor._szukaj_pg(r, 10)
        czasy.append((time.perf_counter() - start) * 1000)
        cel = " ".join(sygnatura.split()).upper()
        if any(w.etykieta.upper().startswith(cel) for w in wyniki):
            licz["trafiona_sygnatura"] += 1
        else:
            chybienia.append({"nr": nr, "organ": organ, "sygnatura": sygnatura,
                              "przyczyna": "tor dosłowny bez tej sygnatury",
                              "klucze": rz.klucze_sygnatury(r.sygnatura or ""),
                              "wyniki": [w.etykieta for w in wyniki[:3]]})
        if any(w.nr == nr for w in wyniki):
            licz["trafione_orzeczenie"] += 1

    def udzialy(licz: collections.Counter) -> dict:
        z = licz["zapytan"] or 1
        return {"zapytan": licz["zapytan"],
                "rozpoznane": round(licz["rozpoznane"] / z, 4),
                "trafiona_sygnatura": round(licz["trafiona_sygnatura"] / z, 4),
                "trafione_orzeczenie_nr": round(licz["trafione_orzeczenie"] / z, 4)}

    ogolem = sum(wg_organu.values(), collections.Counter())
    czasy.sort()
    return {
        "ziarno": ziarno,
        "ogolem": udzialy(ogolem),
        "wg_organu": {o: udzialy(l) for o, l in sorted(wg_organu.items(), key=lambda x: -x[1]["zapytan"])},
        "tor_ms": {"mediana": round(czasy[len(czasy) // 2], 2) if czasy else None,
                   "p99": round(czasy[int(len(czasy) * 0.99)], 2) if czasy else None,
                   "max": round(czasy[-1], 2) if czasy else None},
        "chybienia": chybienia,
    }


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
    for wariant in ("bliskie", "opisowe"):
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=5000)
    ap.add_argument("--ziarno", default="sprawdzian-sygnatur-2026-09-15")
    arg = ap.parse_args()
    if arg.ziarno == wt.ZIARNO + "A3":
        raise SystemExit("ziarno musi być inne niż próbka A3 wskaźnika")

    start = time.time()
    p = pokrycie(arg.n, arg.ziarno)
    print(json.dumps({"pokrycie_ogolem": p["ogolem"], "tor_ms": p["tor_ms"]}, ensure_ascii=False))
    for organ, u in p["wg_organu"].items():
        print(f"  {organ:11s} {u['zapytan']:5d}  rozpoznane {u['rozpoznane']:.2%}  "
              f"sygnatura {u['trafiona_sygnatura']:.2%}  orzeczenie {u['trafione_orzeczenie_nr']:.2%}")
    print(f"chybień: {len(p['chybienia'])}")
    for ch in p["chybienia"][:40]:
        print("  ", json.dumps(ch, ensure_ascii=False))

    r = regresje()
    zmian = 0
    for nazwa, w in r.items():
        zmian += len(w["zmiany_rodzaju"])
        print(f"regresje {nazwa:15s} {w['zapytan']:4d} zapytań, oczekiwany „{w['oczekiwany']}”: "
              f"zmian rodzaju {len(w['zmiany_rodzaju'])}, inny rodzaj już przed zmianą "
              f"{w['inny_rodzaj_juz_przed_zmiana']}")
        for zm in w["zmiany_rodzaju"]:
            print(f"    ZMIANA {zm['przed']} → {zm['po']}: {zm['zapytanie']!r}")

    stempel = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    sciezka = KAT / f"SPRAWDZIAN-SYGNATUR-{stempel}.json"
    sciezka.write_text(json.dumps({"stempel": stempel, "pokrycie": p, "regresje": r,
                                   "sekund": round(time.time() - start, 1)},
                                  ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"zapisano {sciezka}")
    return 0 if p["ogolem"]["trafiona_sygnatura"] >= 0.99 and zmian == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
