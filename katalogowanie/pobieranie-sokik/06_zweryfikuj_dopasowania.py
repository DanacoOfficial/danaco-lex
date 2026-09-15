#!/usr/bin/env python3
"""Etap 5c: weryfikacja nowych dopasowan z 05 przed wpuszczeniem ich do v2.

Regula przyjecia (maszynowa, nie recznie wybierana):
  - tryb `scisle` (zgodny wydzial+repertorium+numer+rok) ORAZ zgodna data wyroku
      -> PRZYJETE. Sygnatura ACa/AGa z wydzialem jest jednoznaczna.
  - tryb `luzne-bez-wydzialu` -> PRZYJETE tylko gdy data wyroku zgadza sie co do dnia
      I wiersz korpusu pochodzi z Sadu Apelacyjnego w Warszawie (sad wlasciwy dla
      apelacji od SOKiK). Numeracja ACa biegnie od nowa w kazdym sadzie apelacyjnym,
      wiec bez wydzialu i bez tych dwoch warunkow dopasowanie jest bezwartosciowe.
  - reszta -> ODRZUCONE.

Z przyjetych wierszy zostawiamy wylacznie te wiersze korpusu, ktorych data zgadza
sie z data wyroku klauzuli (odsiewa szum z innych sadow).

Wyjscie: dopasowania-v3-zweryfikowane.jsonl  (konsumuje je 03_zbuduj_v2.py)
         dopasowania-v3-odrzucone.jsonl
"""
import json
from collections import Counter

WYJ = "/danaco/projekty/danaco-lex/katalogowanie/pobieranie-sokik"
SAD_APELACJI_SOKIK = "Sąd Apelacyjny w Warszawie"
APELACYJNE = {"ACA", "ACZ", "AGA", "AGZ"}


def main():
    przyjete, odrzucone = [], []
    stat = Counter()
    for l in open(f"{WYJ}/dopasowania-v3.jsonl", encoding="utf-8"):
        r = json.loads(l)
        daty_kl = {(d or "")[:10] for d in (r.get("data_wyroku_klauzula") or []) if d}
        zgodne = [d for d in r["korpus"]
                  if (d.get("data_wyroku") or "")[:10] in daty_kl]
        rep = (r.get("kanon") or {}).get("repertorium", "")

        if r["tryb_dopasowania"] == "scisle" and zgodne:
            r["zrodlo_dopasowania"] = ("korpus-apelacja" if rep in APELACYJNE
                                       else "korpus-normalizacja")
            r["podstawa_przyjecia"] = "wydzial+repertorium+numer+rok+data"
        elif (r["tryb_dopasowania"] == "luzne-bez-wydzialu" and zgodne
              and any(d.get("sad") == SAD_APELACJI_SOKIK for d in zgodne)):
            zgodne = [d for d in zgodne if d.get("sad") == SAD_APELACJI_SOKIK]
            r["zrodlo_dopasowania"] = "korpus-apelacja-luzne"
            r["podstawa_przyjecia"] = ("repertorium+numer+rok+data+SA Warszawa; "
                                       "czlon wydzialu w zrodle bledny lub go brak")
        else:
            r["powod_odrzucenia"] = ("brak zgodnosci daty" if not zgodne
                                     else "luzne dopasowanie spoza SA w Warszawie")
            stat["odrzucone"] += 1
            odrzucone.append(r)
            continue

        r["korpus"] = zgodne
        stat[r["zrodlo_dopasowania"]] += 1
        stat["przyjete_klauzule"] += r["n_klauzul"]
        przyjete.append(r)

    for nazwa, dane in (("dopasowania-v3-zweryfikowane.jsonl", przyjete),
                        ("dopasowania-v3-odrzucone.jsonl", odrzucone)):
        with open(f"{WYJ}/{nazwa}", "w", encoding="utf-8") as f:
            for r in dane:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(json.dumps({
        "przyjetych_sygnatur": len(przyjete),
        "odrzuconych_sygnatur": len(odrzucone),
        "rozklad": dict(stat),
        "odrzucone_sygnatury": [r["sygn_sokik_norm"] for r in odrzucone],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
