#!/usr/bin/env python3
"""N14: przepięcie tez (danaco_id) i powiązań orzeczenie–przepis (id z lex.db) z rekordów
usuniętych przez deduplikację WSA/NSA na rekordy ocalałe, wg mapy przepięć z 14.09.2026.

Powiązania przepisywane są w całości do nowych plików w naprawa/N14-v1/powiazania-v2/;
wiersze, które po przepięciu stają się powtórzeniem innego wiersza tej samej tabeli, są
pomijane i policzone. Tezy nie są przepisywane — zbiory tez mają po ponad gigabajcie, więc
wynikiem jest lista przepięć (stary danaco_id -> nowy) do nałożenia przy składaniu tez.
"""
import collections
import hashlib
import json
import multiprocessing
import os
import subprocess
import sys

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/wyciag"
MAPA = os.path.join(WYCIAG, "naprawa", "mapa-przepiec-duplikaty-WSA-NSA.jsonl")
WYNIK = os.path.join(WYCIAG, "naprawa", "N14-v1")
POWIAZANIA = os.path.join(WYCIAG, "powiazania")
TABELE = {                                        # tabela -> pola z identyfikatorem lex.db
    "orzeczenia_ranga": ["id"],
    "orzeczenia_sad_norm": ["orz_id"],
    "orzeczenia_publikacje": ["orzeczenie_id"],
    "orzeczenie_przepisy": ["orzeczenie_id"],
    "orzeczenie_cytuje": ["zrodlo_id", "cel_id"],
}
TEZY = ["tezy-zebrane.jsonl", "kolejka-tez-do-przegladu.jsonl", "tezy-odrzucone.jsonl",
        "tezy-smieci.jsonl", "tezy-przywrocone-po-zdjeciu-bramki.jsonl"]


def wczytaj_mape():
    danaco, lexdb = {}, {}
    for w in open(MAPA, encoding="utf-8"):
        if not w.strip():
            continue
        k = json.loads(w)
        danaco[k["danaco_id_usuniety"]] = k["danaco_id_ocalaly"]
        if k.get("id_usuniety") is not None and k.get("id_ocalaly") is not None:
            lexdb[k["id_usuniety"]] = k["id_ocalaly"]
    return rozwin(danaco), rozwin(lexdb)


def rozwin(m):
    """Domknięcie przepięć: gdy ocalały sam bywa celem innego przepięcia, idziemy do końca."""
    out = {}
    for k in m:
        v, widziane = m[k], {k}
        while v in m and v not in widziane:
            widziane.add(v)
            v = m[v]
        out[k] = v
    return out


def przepnij_tabele(zadanie):
    tabela, pola, lexdb = zadanie
    licz = collections.Counter()
    widziane = set()
    kat = os.path.join(WYNIK, "powiazania-v2")
    for nazwa in sorted(os.listdir(POWIAZANIA)):
        if not nazwa.startswith(tabela + "."):
            continue
        we = subprocess.Popen(["zstd", "-dcq", os.path.join(POWIAZANIA, nazwa)], stdout=subprocess.PIPE)
        wy = subprocess.Popen(["zstd", "-q", "-3", "-o", os.path.join(kat, nazwa), "-f"],
                              stdin=subprocess.PIPE)
        for w in we.stdout:
            r = json.loads(w)
            licz["wierszy"] += 1
            ruszony = False
            for pole in pola:
                stary = r.get(pole)
                if stary in lexdb:
                    r[pole] = lexdb[stary]
                    r.setdefault("przepiete_z", {})[pole] = stary
                    ruszony = True
            if ruszony:
                licz["przepietych"] += 1
                if tabela == "orzeczenie_cytuje" and r.get("zrodlo_id") == r.get("cel_id"):
                    licz["petla-po-przepieciu"] += 1
            klucz = hashlib.blake2b(json.dumps(
                {k: v for k, v in r.items() if k != "przepiete_z"},
                sort_keys=True, ensure_ascii=False).encode(), digest_size=8).digest()
            if klucz in widziane:
                licz["powtorzenie-po-przepieciu-pominiete"] += 1
                continue
            widziane.add(klucz)
            wy.stdin.write((json.dumps(r, ensure_ascii=False) + "\n").encode())
            licz["wierszy-wyjscia"] += 1
        we.stdout.close()
        wy.stdin.close()
        wy.wait()
    return tabela, dict(licz)


def przepnij_tezy(danaco):
    licz = collections.Counter()
    f = open(os.path.join(WYNIK, "przepiecia-tezy.jsonl"), "w", encoding="utf-8")
    for nazwa in TEZY:
        sciezka = os.path.join(WYCIAG, "naprawa", nazwa)
        if not os.path.exists(sciezka):
            licz["brak-pliku:" + nazwa] += 1
            continue
        for numer, w in enumerate(open(sciezka, encoding="utf-8")):
            if not w.strip():
                continue
            r = json.loads(w)
            licz["tez:" + nazwa] += 1
            stary = r.get("danaco_id")
            if stary in danaco:
                licz["przepietych:" + nazwa] += 1
                f.write(json.dumps({
                    "plik": nazwa, "wiersz": numer, "teza_id": r.get("teza_id"),
                    "pozycja": r.get("pozycja"), "danaco_id_stary": stary,
                    "danaco_id_nowy": danaco[stary], "sygnatura": r.get("sygnatura"),
                    "pochodzenie": r.get("pochodzenie"),
                }, ensure_ascii=False) + "\n")
    f.close()
    return dict(licz)


def main():
    os.makedirs(os.path.join(WYNIK, "powiazania-v2"), exist_ok=True)
    danaco, lexdb = wczytaj_mape()
    metryka = {"opis": "N14 — przepięcie tez i powiązań wg mapy deduplikacji WSA/NSA",
               "przepiec_danaco": len(danaco), "przepiec_lexdb": len(lexdb)}
    with multiprocessing.Pool(5) as pula:
        for tabela, licz in pula.imap_unordered(
                przepnij_tabele, [(t, p, lexdb) for t, p in TABELE.items()]):
            metryka[tabela] = licz
            print(tabela, json.dumps(licz, ensure_ascii=False), flush=True)
    metryka["tezy"] = przepnij_tezy(danaco)
    json.dump(metryka, open(os.path.join(WYNIK, "METRYKA-N14-przepiecie.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(metryka["tezy"], ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
