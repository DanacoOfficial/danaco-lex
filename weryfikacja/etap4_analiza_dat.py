"""Etap 4 — rozstrzygnięcie sprawy dat i sygnatur.

Zarzut z dokumentacji starego systemu brzmi: `data_wyroku` jest błędna w 66,6 % próby
archiwum sądów administracyjnych. Żeby go rozstrzygnąć, a nie tylko zważyć całość,
rozbijamy wynik nie tylko po organach i rocznikach, ale też po polu `zrodlo` — bo jeśli
zarzut jest prawdziwy, to nie dla całego materiału, tylko dla jednej partii wsadowej,
i wtedy widać to właśnie w tym przekroju.

Liczymy osobno trzy rzeczy, których mieszanie jest źródłem sporu:
- ile dat da się w ogóle sprawdzić treścią (reszta to brak dowodu, nie błąd),
- ile z nich metryka podaje zgodnie z treścią,
- ile metryka podaje wbrew dwóm niezależnym odczytom z treści (dowód błędu, nie poszlaka).
"""

import json
import os
import sys
from collections import Counter, defaultdict

KATALOG_ETAP1 = sys.argv[1]
SCIEZKA_WYNIKU = sys.argv[2]


def pusty():
    return Counter()


def main():
    po_zrodle = defaultdict(pusty)
    po_organie_roczniku = defaultdict(pusty)
    po_organie_sposobie = defaultdict(pusty)
    syg_po_organie = defaultdict(pusty)
    przyklady = defaultdict(list)

    pliki = sorted(os.path.join(KATALOG_ETAP1, n) for n in os.listdir(KATALOG_ETAP1)
                   if n.endswith(".jsonl") and not n.startswith("_"))
    for sciezka in pliki:
        with open(sciezka, "rb") as f:
            for w in f.read().split(b"\n"):
                if not w.strip():
                    continue
                r = json.loads(w)
                organ = r.get("organ")
                zrodlo = r.get("zrodlo") or "brak"
                rocznik = str(r.get("data_wyroku") or "")[:4] or "brak"
                odczyty = r.get("odczyty_daty") or {}
                powod = r.get("powod_oceny_daty")
                pewna = bool(r.get("data_pewna"))
                dwa = "data-podwazona-dwoma-odczytami" in (r.get("wady_tresci") or [])

                for kubel, klucz in ((po_zrodle, (organ, zrodlo)),
                                     (po_organie_roczniku, (organ, rocznik))):
                    k = kubel[klucz]
                    k["razem"] += 1
                    if odczyty:
                        k["sprawdzalnych"] += 1
                        if pewna:
                            k["zgodnych"] += 1
                        elif powod == "sprzeczna-z-trescia":
                            k["sprzecznych"] += 1
                            if dwa:
                                k["sprzecznych_dwa_odczyty"] += 1
                    else:
                        k["bez_dowodu"] += 1

                k = po_organie_sposobie[(organ, r.get("sposob_odczytu_daty"))]
                k["razem"] += 1
                if pewna:
                    k["zgodnych"] += 1

                s = syg_po_organie[organ]
                s["razem"] += 1
                if r.get("sygnatura_z_naglowka_norm"):
                    s["sprawdzalnych"] += 1
                    if "sygnatura-rozna-od-naglowka" in (r.get("wady_tresci") or []):
                        s["sprzecznych"] += 1
                        if len(przyklady[organ]) < 5:
                            przyklady[organ].append({
                                "danaco_id": r.get("danaco_id"),
                                "sygnatura_metryki": r.get("sygnatura"),
                                "sygnatura_z_tresci": r.get("sygnatura_z_naglowka"),
                                "data_metryki": r.get("data_wyroku"),
                                "odczyty_daty": odczyty,
                                "plik": r.get("plik"),
                            })

    def rozpisz(kubel):
        wynik = {}
        for (a, b), c in kubel.items():
            spr = c["sprawdzalnych"]
            wynik[f"{a}|{b}"] = {
                "razem": c["razem"], "sprawdzalnych": spr, "zgodnych": c["zgodnych"],
                "sprzecznych": c["sprzecznych"],
                "sprzecznych_dwa_odczyty": c["sprzecznych_dwa_odczyty"],
                "bez_dowodu": c["bez_dowodu"],
                "udzial_sprzecznych_procent": round(100.0 * c["sprzecznych"] / spr, 2) if spr else None,
            }
        return dict(sorted(wynik.items(), key=lambda x: -x[1]["razem"]))

    wynik = {
        "opis": "Rozstrzygnięcie zarzutu o błędne daty i sygnatury w wyciągu starej bazy.",
        "daty_wedlug_organu_i_zrodla": rozpisz(po_zrodle),
        "daty_wedlug_organu_i_rocznika": rozpisz(po_organie_roczniku),
        "daty_wedlug_organu_i_sposobu_odczytu": {
            f"{a}|{b}": dict(c) for (a, b), c in
            sorted(po_organie_sposobie.items(), key=lambda x: -x[1]["razem"])},
        "sygnatury_wedlug_organu": {
            a: {**dict(c), "udzial_sprzecznych_procent": round(
                100.0 * c["sprzecznych"] / c["sprawdzalnych"], 2) if c["sprawdzalnych"] else None}
            for a, c in sorted(syg_po_organie.items(), key=lambda x: -x[1]["razem"])},
        "przyklady_spornych_sygnatur": {k: v for k, v in przyklady.items()},
    }
    with open(SCIEZKA_WYNIKU, "w", encoding="utf-8") as f:
        json.dump(wynik, f, ensure_ascii=False, indent=1)
    print("gotowe:", SCIEZKA_WYNIKU, flush=True)


if __name__ == "__main__":
    main()
