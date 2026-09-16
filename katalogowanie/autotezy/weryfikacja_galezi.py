#!/usr/bin/env python3
"""Weryfikacja gałęzi autotez: pomyłka kodeksu karnego z cywilnym i odwrotnie.

Wejście: komplet-do-odbioru/komplet-autotez.jsonl (zdeduplikowany, jedna teza/orzeczenie).
Sprawdzamy WYŁĄCZNIE błąd gałęzi — nic więcej (nie limity, nie cytaty, nie forma).
Sprawa karna z aktem cywilnym albo cywilna/pracy/gospodarcza z aktem karnym → do
ponownej ekstrakcji (NIE odrzucamy). Sygnatury niejednoznaczne → osobno, nie liczone
jako błąd.
"""
import json
import re
import sys

# gałąź sprawy z pierwszego członu sygnatury (po ewentualnej rzymskiej/arabskiej liczbie)
KARNE = {"K", "Ka", "Ka", "Kz", "Ko", "Kp", "Kk", "KK", "AKa", "AKz", "AKzw", "Kzw",
         "Kow", "Kop", "Ks", "KKS", "KZS", "Wa", "WK", "Wo", "Wz", "Wp", "Kmp"}
CYWILNE = {"C", "Ca", "Cz", "Co", "Nc", "Ns", "Nsm", "No", "ACa", "ACz", "CSK", "CZP",
           "CNP", "CSKP", "CO", "CK", "CKN", "Ca", "Cgg", "Cps", "Cupr"}
PRACY = {"P", "Pa", "Po", "U", "Ua", "Uz", "UK", "AUa", "AUz", "PK", "PP", "UKP", "PKP",
         "PZP", "BP"}
GOSP = {"GC", "AGa", "GNc", "GCo", "GW", "GK", "GSK", "AGz"}

AKT_KARNY = re.compile(
    r"\bk\.?\s?k\.?(?:\s?[sw]\.?)?\b|kodeks(?:u|owi|em)?\s+karn|"
    r"\bk\.?\s?p\.?\s?k\.?\b|post[eę]powania\s+karneg|kodeks\s+wykrocze|"
    r"karny\s+skarbow|karny\s+wykonawcz", re.I)
AKT_CYWILNY = re.compile(
    r"\bk\.?\s?c\.?\b|kodeks(?:u|owi|em)?\s+cywiln|\bk\.?\s?p\.?\s?c\.?\b|"
    r"post[eę]powania\s+cywilneg|rodzinny\s+i\s+opieku|sp[óo]?łek\s+handlow|"
    r"kodeks(?:u|owi|em)?\s+pracy|kodeks\s+morski", re.I)


def galaz_sprawy(sygn):
    if not sygn:
        return None
    m = re.match(r"\s*(?:[IVXLC]+\s+)?([A-Za-z]+)", sygn.strip())
    if not m:
        return None
    czlon = m.group(1)
    if czlon in KARNE:
        return "karna"
    if czlon in CYWILNE:
        return "cywilna"
    if czlon in PRACY:
        return "pracy"
    if czlon in GOSP:
        return "gospodarcza"
    return None


def galaz_aktu(akt, jedn):
    tekst = f"{akt or ''} {jedn or ''}"
    kar = bool(AKT_KARNY.search(tekst))
    cyw = bool(AKT_CYWILNY.search(tekst))
    if kar and not cyw:
        return "karny"
    if cyw and not kar:
        return "cywilny"
    return None  # brak sygnału albo oba (mieszane) → nie rozstrzygamy


def main():
    zrodlo = sys.argv[1] if len(sys.argv) > 1 else "komplet-do-odbioru/komplet-autotez.jsonl"
    wynik = sys.argv[2] if len(sys.argv) > 2 else "weryfikacja-paczki/blad-galezi-do-ekstrakcji.jsonl"
    stat = {"sprawdzonych": 0, "blad_galezi": 0, "karna_z_cywilnym": 0,
            "cywilna_z_karnym": 0, "sygn_niejednoznaczna": 0, "akt_nierozstrzygniety": 0}
    with open(wynik, "w", encoding="utf-8") as w:
        for linia in open(zrodlo, encoding="utf-8"):
            if not linia.strip():
                continue
            r = json.loads(linia)
            stat["sprawdzonych"] += 1
            gs = galaz_sprawy(r.get("sygnatura"))
            ga = galaz_aktu(r.get("akt_prawny"), r.get("jednostka_redakcyjna"))
            if gs is None:
                stat["sygn_niejednoznaczna"] += 1
                continue
            if ga is None:
                stat["akt_nierozstrzygniety"] += 1
                continue
            blad = None
            if gs == "karna" and ga == "cywilny":
                blad = "karna_z_cywilnym"
            elif gs in ("cywilna", "pracy", "gospodarcza") and ga == "karny":
                blad = "cywilna_z_karnym"
            if blad:
                stat["blad_galezi"] += 1
                stat[blad] += 1
                w.write(json.dumps({
                    "danaco_id": r.get("danaco_id"), "sygnatura": r.get("sygnatura"),
                    "organ": r.get("organ"), "galaz_sprawy": gs, "galaz_aktu": ga,
                    "akt_prawny": r.get("akt_prawny"),
                    "jednostka_redakcyjna": r.get("jednostka_redakcyjna"),
                    "powod": blad, "do_ponownej_ekstrakcji": True,
                }, ensure_ascii=False) + "\n")
    print(json.dumps(stat, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
