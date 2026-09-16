#!/usr/bin/env python3
"""Etap 6 — bilans po usunięciu: przed = po + usunięte, per organ i per rocznik.

Użycie: etap6_bilans.py <robocze> <wynik>

Liczymy trzema niezależnymi drogami, żeby błąd jednej nie ukrył się w drugiej:
- pliki treści: liczba rekordów per plik rocznika z etapu 1 przed i z etapu 1 po
  (kontrolny przebieg na plikach podmienionych) oraz liczba usuniętych z mapy przepięć;
- wykaz: wycinek WSA/NSA przed i po, per organ i per rocznik pliku (`plik`) oraz per rok
  `data_wyroku` (tu bilans uwzględnia daty przejęte przy scaleniu);
- kosz: liczba rekordów treści i wierszy wykazu w pliku kosza.
Dodatkowo: żaden usunięty danaco_id nie występuje po, każdy ocalały występuje po.
"""

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_dup import wiersze_zst  # noqa: E402

ROBOCZE = sys.argv[1]
WYNIK = sys.argv[2]
KOSZ = "/danaco/kosz/danaco-lex/duplikaty-WSA-NSA-20260914.jsonl.zst"


def main():
    wynik = {"zgodnosc": {}}
    przed = json.load(open(f"{ROBOCZE}/przed/etap1-podsumowanie.json"))["per_plik"]
    po = json.load(open(f"{ROBOCZE}/po/etap1-podsumowanie.json"))["per_plik"]
    mapa = [json.loads(w) for w in open(f"{WYNIK}/mapa-przepiec.jsonl", "rb")]
    usuniete = {m["danaco_id_usuniety"] for m in mapa}
    ocalale = {m["danaco_id_ocalaly"] for m in mapa}
    us_plik = Counter(m["plik_usuniety"].replace("/", "-").replace(".jsonl.zst", "") for m in mapa)

    tabela = {}
    zle = []
    for rdzen in sorted(set(przed) | set(po)):
        a = przed.get(rdzen, {}).get("rekordow", 0)
        b = po.get(rdzen, {}).get("rekordow", 0)
        u = us_plik.get(rdzen, 0)
        tabela[rdzen] = {"przed": a, "po": b, "usuniete": u, "domyka": a == b + u}
        if a != b + u:
            zle.append(rdzen)
    wynik["tresc_per_plik"] = tabela
    for organ in ("WSA", "NSA"):
        a = sum(v["przed"] for k, v in tabela.items() if k.startswith(organ))
        b = sum(v["po"] for k, v in tabela.items() if k.startswith(organ))
        u = sum(v["usuniete"] for k, v in tabela.items() if k.startswith(organ))
        wynik[f"tresc_{organ}"] = {"przed": a, "po": b, "usuniete": u, "domyka": a == b + u}
    wynik["zgodnosc"]["tresc_pliki_niedomkniete"] = zle

    def spis(sciezka):
        organy, pliki, lata, idy = Counter(), Counter(), Counter(), set()
        for w in open(sciezka, "rb"):
            r = json.loads(w)
            organy[r["organ"]] += 1
            pliki[f"{r['organ']}|{r['plik']}"] += 1
            lata[f"{r['organ']}|{(r.get('data_wyroku') or 'brak')[:4]}"] += 1
            idy.add(r["danaco_id"])
        return organy, pliki, lata, idy

    o1, p1, l1, id1 = spis(f"{ROBOCZE}/wykaz-WSA-NSA.jsonl")
    o2, p2, l2, id2 = spis(f"{ROBOCZE}/wykaz-WSA-NSA-po.jsonl")
    wiersze_przed = {m["danaco_id_usuniety"]: None for m in mapa}
    us_wykaz_organ, us_wykaz_plik, us_wykaz_lata = Counter(), Counter(), Counter()
    for w in open(f"{ROBOCZE}/wykaz-WSA-NSA.jsonl", "rb"):
        r = json.loads(w)
        if r["danaco_id"] in wiersze_przed:
            us_wykaz_organ[r["organ"]] += 1
            us_wykaz_plik[f"{r['organ']}|{r['plik']}"] += 1
            us_wykaz_lata[f"{r['organ']}|{(r.get('data_wyroku') or 'brak')[:4]}"] += 1
    wynik["wykaz_per_organ"] = {k: {"przed": o1[k], "po": o2[k], "usuniete": us_wykaz_organ[k],
                                    "domyka": o1[k] == o2[k] + us_wykaz_organ[k]} for k in sorted(o1)}
    wynik["wykaz_per_plik"] = {k: {"przed": p1[k], "po": p2[k], "usuniete": us_wykaz_plik[k],
                                   "domyka": p1[k] == p2[k] + us_wykaz_plik[k]} for k in sorted(p1)}
    # Rok daty: ocalały mógł przejąć datę z innego roku, więc bilans ma czwarty składnik.
    zmiany_roku = Counter()
    for w in open(f"{ROBOCZE}/przed/plan-scalenia.jsonl", "rb"):
        p = json.loads(w)
        pz = (p["wykaz"].get("przejete_z_duplikatow") or {}).get("data_wyroku")
        if pz:
            organ = p["plik"].split("/")[0]
            zmiany_roku[f"{organ}|{(pz['bylo'] or 'brak')[:4]}"] -= 1
            zmiany_roku[f"{organ}|{(pz['jest'] or 'brak')[:4]}"] += 1
    wynik["wykaz_per_rok_daty"] = {
        k: {"przed": l1[k], "po": l2[k], "usuniete": us_wykaz_lata[k], "zmiana_daty_przy_scaleniu": zmiany_roku[k],
            "domyka": l1[k] + zmiany_roku[k] == l2[k] + us_wykaz_lata[k]}
        for k in sorted(set(l1) | set(l2))}
    wynik["zgodnosc"]["wykaz_organy_domkniete"] = all(v["domyka"] for v in wynik["wykaz_per_organ"].values())
    wynik["zgodnosc"]["wykaz_pliki_domkniete"] = all(v["domyka"] for v in wynik["wykaz_per_plik"].values())
    wynik["zgodnosc"]["wykaz_lata_domkniete"] = all(v["domyka"] for v in wynik["wykaz_per_rok_daty"].values())
    wynik["zgodnosc"]["usuniete_nieobecne_po"] = not (usuniete & id2)
    wynik["zgodnosc"]["ocalale_obecne_po"] = ocalale <= id2
    wynik["zgodnosc"]["wykaz_przed_minus_usuniete_rowne_po"] = (id1 - usuniete) == id2

    pc = json.load(open(f"{ROBOCZE}/przed/../po/etap1-podsumowanie.json"))
    typy = Counter()
    idy_kosza = set()
    for w in wiersze_zst(KOSZ):
        if w.strip():
            r = json.loads(w)
            typy[r["typ"]] += 1
            idy_kosza.add(r["danaco_id"])
    wynik["kosz"] = {"sciezka": KOSZ, "typy": dict(typy), "rozmiar_bajtow": os.path.getsize(KOSZ)}
    wynik["zgodnosc"]["kosz_zawiera_wszystkie_usuniete"] = idy_kosza == usuniete and \
        typy["rekord_tresci"] == len(usuniete) and typy["wiersz_wykazu"] == len(usuniete)
    wynik["zgodnosc"]["rekordow_po_tresc_rowne_wykaz"] = pc["razem"]["rekordow"] == len(id2)
    with open(f"{WYNIK}/bilans-przed-po.json", "w", encoding="utf-8") as f:
        json.dump(wynik, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in wynik.items() if k in ("zgodnosc", "tresc_WSA", "tresc_NSA",
                                                              "wykaz_per_organ", "kosz")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
