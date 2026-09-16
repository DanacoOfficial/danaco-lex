#!/usr/bin/env python3
"""Krok 3 naprawy N16: wybor kontekstow cytowan dla krawedzi nadal niejednoznacznych.

Konteksty v2 laczy sie z krawedziami po parze (zrodlo_id_lexdb, sygnatura_cel). Plik ma 857 MB
po kompresji, wiec linie odsiewa najpierw tani test na identyfikatorze zrodla wycietym z bajtow,
a dopiero dopasowane linie trafiaja do parsera JSON.
"""
import json
import os
import subprocess

GRAF = "/danaco/projekty/danaco-lex/zrodla/wyciag/graf-cytowan-v2"
ROBOCZY = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/n16"
PRZEDROSTEK = b'{"zrodlo_id_lexdb": '


def wczytaj_pary():
    pary, zrodla = set(), set()
    for w in open(os.path.join(ROBOCZY, "niejednoznaczne.jsonl"), encoding="utf-8"):
        e = json.loads(w)
        if e.get("zrodlo_id_lexdb") is not None:
            pary.add((e["zrodlo_id_lexdb"], e["sygnatura_cel"]))
            zrodla.add(e["zrodlo_id_lexdb"])
    return pary, zrodla


def main():
    pary, zrodla = wczytaj_pary()
    wyj = open(os.path.join(ROBOCZY, "konteksty-niejednoznaczne.jsonl"), "w", encoding="utf-8")
    ogolem = po_zrodle = dopasowanych = bez_przedrostka = 0
    proc = subprocess.Popen(["zstd", "-dc", os.path.join(GRAF, "konteksty-v2.jsonl.zst")], stdout=subprocess.PIPE)
    for w in proc.stdout:
        ogolem += 1
        if not w.startswith(PRZEDROSTEK):
            bez_przedrostka += 1
            continue
        koniec = w.find(b",", len(PRZEDROSTEK))
        try:
            zid = int(w[len(PRZEDROSTEK):koniec])
        except ValueError:
            bez_przedrostka += 1
            continue
        if zid not in zrodla:
            continue
        po_zrodle += 1
        r = json.loads(w)
        if (zid, r.get("sygnatura_cel")) not in pary:
            continue
        dopasowanych += 1
        wyst = [{"kontekst": u.get("kontekst"), "data_przy": u.get("data_przy"), "sad_przy": u.get("sad_przy"),
                 "czesc": u.get("czesc"), "pozycja_wzgledna": u.get("pozycja_wzgledna")}
                for u in (r.get("wystapienia") or [])]
        wyj.write(json.dumps({"zrodlo_id_lexdb": zid, "sygnatura_cel": r.get("sygnatura_cel"),
                              "zrodlo_organ": r.get("zrodlo_organ"), "zrodlo_data": r.get("zrodlo_data"),
                              "zrodlo_sygnatura": r.get("zrodlo_sygnatura"), "charakter": r.get("charakter"),
                              "sygnaly": r.get("sygnaly"), "wystapienia": wyst}, ensure_ascii=False) + "\n")
    proc.wait()
    wyj.close()
    print(json.dumps({"par_szukanych": len(pary), "linii_kontekstow": ogolem, "po_filtrze_zrodla": po_zrodle,
                      "dopasowanych_par": dopasowanych, "linii_bez_przedrostka": bez_przedrostka}, ensure_ascii=False))


if __name__ == "__main__":
    main()
