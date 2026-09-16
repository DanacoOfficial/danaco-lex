#!/usr/bin/env python3
"""Danaco LEX — metryka warstwy pismiennictwa, tez i slownika galezi.

Metryka jest liczona z gotowych produktow, a nie przepisywana z dziennikow
przebiegu. Powod jest prosty: dziennik moze pochodzic ze starszego uruchomienia,
a plik lezy na dysku taki, jaki jest. Gdy liczba w metryce nie zgadza sie
z plikiem, to blad metryki, nie pliku.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

NAPRAWA = Path("/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa")
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")


def czytaj(plik: Path):
    with open(plik, encoding="utf-8") as r:
        for linia in r:
            if linia.strip():
                yield json.loads(linia)


def main() -> None:
    kom_status, kom_pewnosc, kom_akt = Counter(), Counter(), Counter()
    lin_status, lin_dziedzina = Counter(), Counter()
    pow_status, pow_pewnosc = Counter(), Counter()
    lin_przepisy = Counter()
    przepisow_razem = orzeczen_razem = 0
    linii = komentarzy = 0
    skroty_poza = Counter()

    for d in czytaj(NAPRAWA / "pismiennictwo.jsonl"):
        if d["rodzaj"] == "komentarz":
            komentarzy += 1
            kom_status[d["status"]] += 1
            kom_pewnosc[d.get("pewnosc") or "brak"] += 1
            kom_akt[d["akt_skrot"]] += 1
        else:
            linii += 1
            lin_status[d["status"]] += 1
            lin_dziedzina[d.get("dziedzina_zrodlo") or "brak"] += 1
            lin_przepisy["z przepisem" if d["przepisy"] else "bez przepisu"] += 1
            przepisow_razem += len(d["przepisy"])
            orzeczen_razem += d["orzeczen_powiazanych"]
            for o in d["orzeczenia"]:
                pow_status[o["status"]] += 1
                if o["status"] == "przypiete":
                    pow_pewnosc[f'{o["droga"]}/{o["pewnosc"]}'] += 1
            for s, ile in (d.get("skroty_nierozpoznane") or {}).items():
                skroty_poza[s] += ile

    tez_pochodzenie, tez_pewnosc, tez_bramka = Counter(), Counter(), Counter()
    tez_postac, tez_dowiazanie = Counter(), Counter()
    tez = 0
    for d in czytaj(NAPRAWA / "tezy-zebrane.jsonl"):
        tez += 1
        tez_pochodzenie[d["pochodzenie"]] += 1
        tez_pewnosc[f'{d["pochodzenie"]}/{d["pewnosc"]}'] += 1
        tez_bramka[d["bramka"]] += 1
        if d.get("postac"):
            tez_postac[d["postac"]] += 1
        if d.get("dowiazanie"):
            tez_dowiazanie[d["dowiazanie"]] += 1

    odrzut_pochodzenie, odrzut_powod = Counter(), Counter()
    odrzut_klasa = Counter()
    odrzuconych = 0
    prog = Counter()
    for d in czytaj(NAPRAWA / "tezy-odrzucone.jsonl"):
        odrzuconych += 1
        odrzut_pochodzenie[d.get("pochodzenie")] += 1
        powod = (d.get("powod") or "")[:48]
        odrzut_powod[powod] += 1
        odrzut_klasa[d.get("klasa_odrzutu") or "nieoznaczona"] += 1
        p = d.get("pokrycie")
        if p is not None:
            prog["0,00-0,05" if p < 0.05 else
                 "0,05-0,10" if p < 0.10 else
                 "0,10-0,15" if p < 0.15 else
                 "0,15-0,20" if p < 0.20 else "0,20-0,22"] += 1

    taks = json.loads((NAPRAWA / "taksonomia-galezi-v2.json").read_text(encoding="utf-8"))
    dziedzin = sum(len(g["dziedziny"]) for g in taks["galezie"])

    metryka = {
        "data": "2026-09-14",
        "produkty": {
            "pismiennictwo.jsonl": komentarzy + linii,
            "tezy-zebrane.jsonl": tez,
            "tezy-odrzucone.jsonl": odrzuconych,
            "taksonomia-galezi-v2.json": 1,
        },
        "komentarze": {
            "razem": komentarzy,
            "wedlug_statusu": dict(kom_status),
            "wedlug_pewnosci": dict(kom_pewnosc),
            "aktow_rozroznionych": len(kom_akt),
            "wedlug_aktu": dict(kom_akt.most_common()),
            "przypietych_procent": round(
                100 * kom_status.get("przypiety", 0) / max(komentarzy, 1), 2),
        },
        "linie_orzecznicze": {
            "razem": linii,
            "wedlug_statusu": dict(lin_status),
            "z_przepisem": dict(lin_przepisy),
            "przepisow_przypietych": przepisow_razem,
            "zrodlo_dziedziny": dict(lin_dziedzina),
            "skroty_aktow_poza_wykazem": dict(skroty_poza.most_common(20)),
        },
        "powiazania_linia_orzeczenie": {
            "razem": orzeczen_razem,
            "wedlug_statusu": dict(pow_status),
            "wedlug_drogi_i_pewnosci": dict(pow_pewnosc),
            "trafialnosc_procent": round(
                100 * pow_status.get("przypiete", 0) / max(orzeczen_razem, 1), 2),
        },
        "tezy": {
            "razem": tez,
            "wedlug_pochodzenia": dict(tez_pochodzenie),
            "wedlug_pochodzenia_i_pewnosci": dict(tez_pewnosc),
            "bramka_cytatu": dict(tez_bramka),
            "postac_tez_z_bazy": dict(tez_postac),
            "dowiazanie_tez_z_portalu": dict(tez_dowiazanie),
        },
        "tezy_odrzucone": {
            "razem": odrzuconych,
            "wedlug_pochodzenia": dict(odrzut_pochodzenie),
            "wedlug_powodu": dict(odrzut_powod),
            "wedlug_klasy": dict(odrzut_klasa),
            "bramka_niewykonalna_uwaga":
                "teza o mniej niz pieciu rdzeniach wyrazowych nie moglaby "
                "przejsc bramki przy zadnej tresci orzeczenia; to wada progu "
                "przejetego z kontroli 06.09.2026, nie ocena tezy",
            "rozklad_najlepszego_pokrycia": dict(sorted(prog.items())),
            "prog": 0.22,
            "uwaga": "pozycje odrzucone nie sa usuniete — leza w osobnym pliku "
                     "z wyliczonym pokryciem, decyzje o losie podejmuje Operator",
        },
        "taksonomia": {
            "galezi": len(taks["galezie"]),
            "dziedzin": dziedzin,
            "kody_repertorium": taks["kody_repertorium"],
            "wlasciwosc_rzeczowa": {
                k: v for k, v in taks["wlasciwosc_rzeczowa"].items()
                if k != "pozycje"},
            "naklada_administracyjne_podatkowe":
                taks["pomiar_nakladania_administracyjne_podatkowe"],
        },
    }
    (NAPRAWA / "METRYKA-pismiennictwo.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
