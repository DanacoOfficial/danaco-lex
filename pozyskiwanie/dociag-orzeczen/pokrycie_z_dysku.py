#!/usr/bin/env python3
"""Pokrycie wykazow brakow trescia lezaca juz na dysku.

Zadne zapytanie do sieci: przechodzi po zbiorach pod zrodla/03-orzecznictwo
i szuka tresci dla pozycji z wykazow. Wiazanie po numerze pozycji
(danaco_id == nr) albo po parze sygnatura znormalizowana + data.
Zapis atomowy, gotowy plik pomijany, bieg wznawialny.
"""
import json
import os
import re
import sys

BAZA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
ROBOCZE = os.path.join(BAZA, "dociag-bez-tresci")
CEL = os.path.join(ROBOCZE, "tresc")


def norm(s):
    return re.sub(r"[^A-Z0-9]+", " ", (s or "").upper()).strip()


def zapisz(sciezka, tekst):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tmp = sciezka + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekst)
    os.replace(tmp, sciezka)


def wykaz(nazwa):
    poz = []
    with open(os.path.join(ROBOCZE, nazwa), encoding="utf-8") as f:
        for w in f:
            p = w.rstrip("\n").split("\t")
            if len(p) >= 5:
                poz.append({"nr": p[0], "sygnatura": p[1], "sygn_norm": p[2],
                            "data": p[3], "organ": p[4]})
    return poz


def czytaj_jsonl(sciezka):
    with open(sciezka, encoding="utf-8") as f:
        for w in f:
            w = w.strip()
            if w:
                try:
                    yield json.loads(w)
                except ValueError:
                    continue


def indeks_sn():
    """SN z www.sn.pl: biezacy zaciag i uzupelnienia sn-p2."""
    po_nr, po_kluczu = {}, {}
    kat = os.path.join(BAZA, "sn")
    if os.path.isdir(kat):
        for nazwa in sorted(os.listdir(kat)):
            if not nazwa.endswith(".jsonl"):
                continue
            for r in czytaj_jsonl(os.path.join(kat, nazwa)):
                t = r.get("tresc")
                m = r.get("metryka") or {}
                if not t or not m:
                    continue
                k = (norm(m.get("sygnatura_sprawy")), m.get("data_wydania"))
                po_kluczu.setdefault(k, t)
    kat = os.path.join(BAZA, "sn-p2-uzupelnienia")
    if os.path.isdir(kat):
        for maszyna in sorted(os.listdir(kat)):
            plik = os.path.join(kat, maszyna, "wyniki.jsonl")
            if not os.path.exists(plik):
                continue
            for r in czytaj_jsonl(plik):
                poz = r.get("pozycja") or {}
                for o in r.get("orzeczenia_sn") or []:
                    t = o.get("tresc")
                    if not t:
                        continue
                    if poz.get("danaco_id"):
                        po_nr.setdefault(str(poz["danaco_id"]), t)
                    m = o.get("metryka") or {}
                    k = (norm(m.get("sygnatura_sprawy")), m.get("data_wydania"))
                    po_kluczu.setdefault(k, t)
    return po_nr, po_kluczu


def indeks_etpcz():
    """HUDOC: numer skargi + data -> pobrany tekst sprawy."""
    kat = os.path.join(BAZA, "etpcz-hudoc")
    tekst_kat = os.path.join(kat, "tekst")
    meta = os.path.join(kat, "metadane.jsonl")
    po_kluczu = {}
    if not (os.path.isdir(tekst_kat) and os.path.exists(meta)):
        return po_kluczu
    dostepne = {n[:-4] for n in os.listdir(tekst_kat) if n.endswith(".txt")}
    for r in czytaj_jsonl(meta):
        itemid = r.get("itemid")
        if itemid not in dostepne:
            continue
        numery = set()
        for pole in ("appno", "extractedappno"):
            for cz in (r.get(pole) or "").split(";"):
                cz = cz.strip()
                if cz:
                    numery.add(cz)
        daty = set()
        for pole in ("judgementdate", "decisiondate"):
            w = (r.get(pole) or "").strip()
            if len(w) >= 10 and "/" in w:
                d, m, y = w[:10].split("/")
                daty.add(f"{y}-{m}-{d}")
        jezyk = r.get("languageisocode") or ""
        for n in numery:
            for d in daty:
                po_kluczu.setdefault((norm(n), d), (itemid, jezyk))
            po_kluczu.setdefault((norm(n), None), (itemid, jezyk))
    return po_kluczu


def main():
    os.makedirs(CEL, exist_ok=True)
    sn_nr, sn_klucz = indeks_sn()
    etpcz = indeks_etpcz()
    print(f"indeks SN: {len(sn_nr)} po nr, {len(sn_klucz)} po sygnaturze", flush=True)
    print(f"indeks ETPCz: {len(etpcz)} kluczy", flush=True)

    podsumowanie = {}
    for nazwa in sorted(os.listdir(ROBOCZE)):
        if not (nazwa.startswith("wykaz-") and nazwa.endswith(".tsv")):
            continue
        grupa = nazwa[len("wykaz-"):-len(".tsv")]
        pokryte, brak = 0, []
        raport = []
        for p in wykaz(nazwa):
            plik = os.path.join(CEL, grupa, f"{p['nr']}.txt")
            if os.path.exists(plik):
                pokryte += 1
                continue
            tekst, skad, jezyk = None, None, "pol"
            if p["organ"] == "ETPCz":
                traf = etpcz.get((norm(p["sygnatura"]), p["data"])) \
                    or etpcz.get((norm(p["sygnatura"]), None))
                if traf:
                    itemid, jezyk = traf
                    sc = os.path.join(BAZA, "etpcz-hudoc", "tekst", itemid + ".txt")
                    if os.path.exists(sc):
                        with open(sc, encoding="utf-8", errors="replace") as fz:
                            tekst = fz.read()
                        skad = "etpcz-hudoc/tekst/" + itemid
            else:
                tekst = sn_nr.get(p["nr"])
                skad = "sn-p2-uzupelnienia" if tekst else None
                if not tekst:
                    tekst = sn_klucz.get((p["sygn_norm"], p["data"])) \
                        or sn_klucz.get((norm(p["sygnatura"]), p["data"]))
                    skad = "sn/www.sn.pl" if tekst else None
            if tekst and tekst.strip():
                zapisz(plik, tekst)
                raport.append({"nr": p["nr"], "sygnatura": p["sygnatura"],
                               "data": p["data"], "zrodlo": skad, "jezyk": jezyk,
                               "znakow": len(tekst)})
                pokryte += 1
            else:
                brak.append(p)
        with open(os.path.join(ROBOCZE, f"pokrycie-{grupa}.jsonl"), "w",
                  encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in raport)
        with open(os.path.join(ROBOCZE, f"do-sieci-{grupa}.tsv"), "w",
                  encoding="utf-8") as f:
            f.writelines("\t".join([p["nr"], p["sygnatura"], p["sygn_norm"],
                                    p["data"], p["organ"]]) + "\n" for p in brak)
        podsumowanie[grupa] = {"pokryte": pokryte, "do_sieci": len(brak)}
        print(f"{grupa}: z dysku {pokryte}, do sieci {len(brak)}", flush=True)
    with open(os.path.join(ROBOCZE, "PODSUMOWANIE-pokrycie.json"), "w",
              encoding="utf-8") as f:
        json.dump(podsumowanie, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
