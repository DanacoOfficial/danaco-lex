#!/usr/bin/env python3
"""Zestawienie tez dwóch modeli na tej samej paczce — do oceny przez prawnika.

Czyta `wyniki/qwen35/` i `wyniki/pan-paragraf/`, łączy po `danaco_id` z metryką
paczki i pisze `POROWNANIE-paczka-0001.md`: najpierw liczby dla obu modeli,
potem każde orzeczenie z dwiema tezami obok siebie. Nic nie ocenia za prawnika —
flagi kontroli są informacyjne (decyzja Operatora 32).

    python3 katalogowanie/autotezy/proba-qwen35/porownaj_modele.py
"""
from __future__ import annotations

import collections
import json
import pathlib
import statistics
import subprocess

TU = pathlib.Path(__file__).resolve().parent
MODELE = {"qwen35": "Qwen3.5-35B-A3B", "pan-paragraf": "Pan Paragraf"}
WYJSCIE = TU / "POROWNANIE-paczka-0001.md"
SZCZEBLE = {"rejonowy": "sąd rejonowy", "okregowy": "sąd okręgowy",
            "apelacyjny": "sąd apelacyjny", "najwyzszy": "Sąd Najwyższy"}


def wczytaj(katalog: str) -> dict[int, dict]:
    wynik = {}
    for plik in sorted((TU / "wyniki" / katalog).glob("tezy-0001-0*.jsonl")):
        for linia in plik.read_text(encoding="utf-8").splitlines():
            if linia.strip():
                rekord = json.loads(linia)
                wynik[rekord["danaco_id"]] = rekord
    return wynik


def podsumowanie(nazwa: str, rekordy: dict[int, dict]) -> list[str]:
    statusy = collections.Counter(r["status"] for r in rekordy.values())
    gotowe = [r for r in rekordy.values() if r["status"] == "gotowa"]
    dlugosci = [r["liczba_znakow_tezy"] for r in gotowe]
    flagi = collections.Counter(f for r in gotowe for f in r.get("flagi", []))
    szablon = collections.Counter(r.get("jednostka_redakcyjna") for r in gotowe).most_common(1)
    return [
        f"### {nazwa}",
        "",
        (f"- Tez napisanych: {statusy['gotowa']}, odmów „brak podstawy”: {statusy['BRAK_PODSTAWY']}, "
        f"odpowiedzi nieczytelnych: {statusy['blad-formatu']}."),
        (f"- Długość tezy: mediana {statistics.median(dlugosci) if dlugosci else 0:.0f} znaków, "
        f"poza przedziałem 500–1100: {flagi['poza-limitem']}."),
        (f"- Przepisany ciąg 8 wyrazów z orzeczenia: {flagi['cytat-8-wyrazow']}; przepis niewystępujący "
        f"w treści orzeczenia: {flagi['jednostka-niezakotwiczona']}; oznaczenie strony w tezie: "
        f"{flagi['depersonalizacja:oznaczenie-strony']}."),
        f"- Najczęstszy przepis: {szablon[0][0]} ({szablon[0][1]} razy)." if szablon else "- Brak tez.",
        "",
    ]


def opis(rekord: dict | None) -> list[str]:
    if rekord is None:
        return ["_brak wyniku_"]
    if rekord["status"] == "BRAK_PODSTAWY":
        return [f"**Brak podstawy.** {rekord.get('powod') or ''}"]
    if rekord["status"] != "gotowa":
        return ["_odpowiedź nieczytelna_"]
    flagi = [f for f in rekord.get("flagi", []) if f not in ("liczba-znakow-nadpisana", "do-przegladu-recznego")]
    return [(f"**{rekord.get('jednostka_redakcyjna')} — {rekord.get('akt_prawny')}** "
            f"({rekord['liczba_znakow_tezy']} zn.{'; ' + ', '.join(flagi) if flagi else ''})"),
            "", rekord.get("teza") or ""]


def main() -> int:
    metryka = {}
    tekst = subprocess.run(["zstd", "-dc", str(TU / "paczki" / "paczka-0001.jsonl.zst")],
                           capture_output=True, check=True).stdout.decode("utf-8")
    for linia in tekst.splitlines():
        r = json.loads(linia)
        metryka[r["danaco_id"]] = {k: r[k] for k in ("pozycja", "szczebel", "sad", "sygnatura",
                                                      "data_wyroku", "rodzaj")}
    wyniki = {klucz: wczytaj(klucz) for klucz in MODELE}

    linie = ["# Próba tez: Qwen3.5 i Pan Paragraf na tej samej paczce", "",
             ("Paczka v2-0001: 100 orzeczeń bez tezy, po 25 z sądów rejonowych, okręgowych, "
             "apelacyjnych i Sądu Najwyższego. Oba modele dostały ten sam prompt (wersja 3)."),
             "Flagi przy tezach to kontrola automatyczna — informują, nie przesądzają o jakości.", "",
             "## Liczby", ""]
    for klucz, nazwa in MODELE.items():
        linie += podsumowanie(nazwa, wyniki[klucz])
    linie += ["## Orzeczenia", ""]
    for danaco_id, m in sorted(metryka.items(), key=lambda x: x[1]["pozycja"]):
        linie += [(f"### {m['pozycja']}. {m['sygnatura']} — {m['sad']}, {m['data_wyroku']}, "
                  f"{m['rodzaj']} ({SZCZEBLE.get(m['szczebel'], m['szczebel'])})"), ""]
        for klucz, nazwa in MODELE.items():
            linie += [f"**{nazwa}:**", ""] + opis(wyniki[klucz].get(danaco_id)) + [""]
    WYJSCIE.write_text("\n".join(linie) + "\n", encoding="utf-8")
    print(WYJSCIE, {k: len(v) for k, v in wyniki.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
