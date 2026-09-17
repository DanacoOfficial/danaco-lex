#!/usr/bin/env python3
"""N14: właściwy rocznik dla rekordów leżących w pliku innego rocznika oraz uzgodnienie
starszych znaczników duplikatu WSA/NSA z mapą przepięć z deduplikacji 14.09.2026.

Wejście tylko do odczytu: wykaz orzeczeń v2 i mapa przepięć. Wynik obok, w naprawa/N14-v1/.
Rocznik właściwy bierzemy z daty wyroku po korekcie; gdy data niepewna, a nagłówek zrzutu
niesie własną datę — rozstrzyga nagłówek, co jest odnotowane w polu `podstawa`.
"""
import collections
import json
import os
import re

WYKAZ = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus-wykaz-v2.jsonl"
MAPA = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/mapa-przepiec-duplikaty-WSA-NSA.jsonl"
WYNIK = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/N14-v1"
ROK_PLIKU = re.compile(r"/(\d{4})\.jsonl")


def wczytaj_mape():
    danaco, lexdb, ocalali = {}, {}, set()
    for w in open(MAPA, encoding="utf-8"):
        if not w.strip():
            continue
        k = json.loads(w)
        danaco[k["danaco_id_usuniety"]] = k["danaco_id_ocalaly"]
        if k.get("id_usuniety") is not None:
            lexdb[k["id_usuniety"]] = k["id_ocalaly"]
        ocalali.add(k["danaco_id_ocalaly"])
    return danaco, lexdb, ocalali


def main():
    os.makedirs(WYNIK, exist_ok=True)
    usuniete, _, ocalali = wczytaj_mape()
    licz = collections.Counter()
    rozklad_rocznik = collections.Counter()
    rozklad_znaczniki = collections.Counter()
    istnieje = set()
    znaczniki = []                                # (danaco_id, duplikat_do, rodzaj, organ, plik)
    f_rocznik = open(os.path.join(WYNIK, "rocznik-korekty.jsonl"), "w", encoding="utf-8")
    for w in open(WYKAZ, encoding="utf-8"):
        if not w.strip():
            continue
        r = json.loads(w)
        licz["wierszy"] += 1
        did = r["danaco_id"]
        istnieje.add(did)
        plik = r.get("plik") or ""
        m = ROK_PLIKU.search("/" + plik)
        data = r.get("data_wyroku") or ""
        naglowek = r.get("data_z_naglowka") or ""
        if m and len(data) >= 4 and data[:4].isdigit():
            rok_pliku, rok_daty = m.group(1), data[:4]
            if rok_pliku != rok_daty:
                licz["plik-innego-rocznika"] += 1
                if did in ocalali:
                    licz["plik-innego-rocznika:ocalaly-po-przejeciu-daty"] += 1
                podstawa = "data-wyroku-po-korekcie"
                rok_wlasciwy = rok_daty
                if not r.get("data_pewna") and len(naglowek) >= 4 and naglowek[:4] != rok_daty:
                    podstawa, rok_wlasciwy = "data-z-naglowka-zrzutu", naglowek[:4]
                rozklad_rocznik[(r.get("organ") or "?") + "|" + podstawa] += 1
                f_rocznik.write(json.dumps({
                    "danaco_id": did,
                    "plik_obecny": plik,
                    "rocznik_pliku": rok_pliku,
                    "rocznik_wlasciwy": rok_wlasciwy,
                    "plik_wlasciwy": plik.replace(rok_pliku + ".jsonl", rok_wlasciwy + ".jsonl"),
                    "data_wyroku": data,
                    "data_z_naglowka": r.get("data_z_naglowka"),
                    "data_pewna": r.get("data_pewna"),
                    "organ": r.get("organ"),
                    "sygnatura": r.get("sygnatura"),
                    "ocalaly_po_deduplikacji": did in ocalali,
                    "podstawa": podstawa,
                    "oznaczenie": "plik-innego-rocznika",
                }, ensure_ascii=False) + "\n")
        elif not m:
            licz["plik-bez-rocznika-w-nazwie"] += 1
        elif not data:
            licz["brak-daty-wyroku"] += 1
        if r.get("duplikat_do") is not None:
            znaczniki.append((did, r["duplikat_do"], r.get("rodzaj_duplikatu"), r.get("organ"), plik))
    f_rocznik.close()

    f_zn = open(os.path.join(WYNIK, "znaczniki-duplikatu-uzgodnienie.jsonl"), "w", encoding="utf-8")
    for did, cel, rodzaj, organ, plik in znaczniki:
        licz["znacznik-duplikatu"] += 1
        licz["znacznik-duplikatu:" + (organ or "?")] += 1
        if cel == did:
            ocena, nowy = "samowskazanie", None
        elif cel in usuniete:
            ocena, nowy = "cel-usuniety-deduplikacja", usuniete[cel]
        elif cel in ocalali:
            ocena, nowy = "cel-ocalaly-zgodny-z-mapa", cel
        elif cel in istnieje:
            ocena, nowy = "cel-poza-mapa-istnieje", cel
        else:
            ocena, nowy = "cel-nieistniejacy", None
        if did in usuniete:
            ocena += "|rekord-usuniety-deduplikacja"
        rozklad_znaczniki[(organ or "?") + "|" + ocena] += 1
        f_zn.write(json.dumps({
            "danaco_id": did, "duplikat_do_stary": cel, "rodzaj_duplikatu": rodzaj,
            "organ": organ, "plik": plik, "ocena": ocena, "duplikat_do_uzgodniony": nowy,
        }, ensure_ascii=False) + "\n")
    f_zn.close()

    json.dump({
        "opis": "N14 — rocznik pliku i starsze znaczniki duplikatu wobec mapy przepięć",
        "wejscie": {"wykaz": WYKAZ, "mapa": MAPA, "par_w_mapie": len(usuniete)},
        "liczniki": dict(licz),
        "rocznik_wg_organu_i_podstawy": dict(rozklad_rocznik),
        "znaczniki_wg_organu_i_oceny": dict(rozklad_znaczniki),
    }, open(os.path.join(WYNIK, "METRYKA-N14-rocznik-znaczniki.json"), "w", encoding="utf-8"),
        ensure_ascii=False, indent=1)
    print(json.dumps(dict(licz), ensure_ascii=False))


if __name__ == "__main__":
    main()
