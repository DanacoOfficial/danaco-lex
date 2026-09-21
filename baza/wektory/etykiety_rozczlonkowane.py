#!/usr/bin/env python3
"""Etykiety wektorów rozczłonkowane — wymaganie Operatora z 15.09.2026.

Operator: „art. 10 · ustawa o skardze na naruszenie prawa strony do rozpoznania sprawy
w postępowaniu przygotowawczym — to powinien być wektor, nie więcej", a potem: „to powinno
być rozczłonkowane, artykuł 10 swoim wektorem, a reszta drugim wektorem".

Z etykiet v2 („Art. N · nazwa aktu · tytuł jednostki") powstają osobne zbiory:

  numer        „art. 10" / „§ 1" — tylko wartości unikalne (wektor jest wspólny)
  tresc150     „nazwa aktu · tytuł" ucięte do 150 znaków na granicy słowa
  tresc110     to samo do 110 znaków — długość przykładu Operatora (106 znaków)

Numer nie wchodzi do wektora treści: w zapytaniu opisowym nic nie znaczy, a w etykiecie
łączonej wiązał semantykę z przypadkowym numerem. Zapytanie adresowe obsługuje tor dosłowny.

Pliki: zrodla/wyciag/wektory/etykiety-przepisy-{numer,tresc150,tresc110}-v2.jsonl
(te nazwy czyta baza/wektory/licz_wektory_onnx.py). Produkcji nie rusza.
"""
from __future__ import annotations

import json
from pathlib import Path

W = Path(__file__).resolve().parents[1] / "zrodla_biblioteka" / "wyciag" / "wektory"
ZRODLA = ("etykiety-przepisy-v2.jsonl", "etykiety-przepisy-v2-uzupelnienie.jsonl")


def utnij(tekst: str, limit: int) -> str:
    tekst = " ".join(tekst.replace("\xad", "").split())
    if len(tekst) <= limit:
        return tekst
    ciete = tekst[:limit + 1]
    spacja = ciete.rfind(" ")
    ciete = ciete[:spacja] if spacja > limit // 2 else tekst[:limit]
    return ciete.rstrip(" ·,;:–-")


def main() -> None:
    rekordy = [json.loads(l) for f in ZRODLA for l in (W / f).open(encoding="utf-8") if l.strip()]
    numery: dict[str, int] = {}
    pliki = {n: (W / f"etykiety-przepisy-{n}-v2.jsonl").open("w", encoding="utf-8")
             for n in ("tresc150", "tresc110")}
    for r in rekordy:
        czlony = [c.strip() for c in r["etykieta"].split(" · ")]
        numer = czlony[0]
        tytul = czlony[-1] if len(czlony) >= 3 else ""
        nazwa = r.get("nazwa_aktu") or (czlony[1] if len(czlony) >= 2 else "")
        # zapisy „§ 1 · DU/1993/400 · nazwa · tytuł" niosą adres jako człon 2 — adres to nie treść
        reszta = " · ".join(c for c in (nazwa, tytul) if c)
        numery.setdefault(numer.lower(), len(numery))
        for nazwa_zb, limit in (("tresc150", 150), ("tresc110", 110)):
            pliki[nazwa_zb].write(json.dumps({"id": r["id"], "eli": r["eli"], "akt": r["akt"],
                                              "oznaczenie": r["oznaczenie"], "numer": numer,
                                              "etykieta": utnij(reszta, limit)},
                                             ensure_ascii=False) + "\n")
    for f in pliki.values():
        f.close()
    with (W / "etykiety-przepisy-numer-v2.jsonl").open("w", encoding="utf-8") as f:
        for numer in numery:
            f.write(json.dumps({"etykieta": numer}, ensure_ascii=False) + "\n")
    print(json.dumps({"przepisow": len(rekordy), "numerow_unikalnych": len(numery)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
