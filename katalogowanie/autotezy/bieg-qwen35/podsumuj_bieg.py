#!/usr/bin/env python3
"""Podsumowanie biegu tez Qwen3.5 — liczby dla Operatora z plików wyników i stanów podów.

Czyta `wyniki/tezy-*.jsonl`, metrykę paczek v2 (szczebel, rodzaj) i pliki `stan*.json`,
pisze `PODSUMOWANIE-BIEGU.md`: ile paczek i orzeczeń, tezy i odmowy wg szczebla,
flagi kontroli, długość, najczęstsze przepisy, próbka powodów odmowy, czas pracy podów.
Nic nie wysyła i niczego nie zmienia poza plikiem podsumowania.

    python3 katalogowanie/autotezy/bieg-qwen35/podsumuj_bieg.py
"""
from __future__ import annotations

import collections
import json
import pathlib
import statistics
import subprocess

TU = pathlib.Path(__file__).resolve().parent
PACZKI = TU.parents[2] / "zrodla" / "wyciag" / "tezy-paczki-v2"
WYJSCIE = TU / "PODSUMOWANIE-BIEGU.md"
SZCZEBLE = {"rejonowy": "sądy rejonowe", "okregowy": "sądy okręgowe",
            "apelacyjny": "sądy apelacyjne", "najwyzszy": "Sąd Najwyższy"}


def metryka_paczek(numery: set[int]) -> dict[int, dict]:
    wynik = {}
    for nr in sorted(numery):
        plik = PACZKI / f"paczka-{nr:04d}.jsonl.zst"
        tekst = subprocess.run(["zstd", "-dc", str(plik)], capture_output=True, check=True).stdout
        for linia in tekst.decode("utf-8").splitlines():
            r = json.loads(linia)
            wynik[r["danaco_id"]] = {"szczebel": r["szczebel"], "rodzaj": r["rodzaj"]}
    return wynik


def main() -> int:
    rekordy = [json.loads(linia) for plik in sorted((TU / "wyniki").glob("tezy-*.jsonl"))
               for linia in plik.read_text(encoding="utf-8").splitlines() if linia.strip()]
    paczki = {r["paczka"] for r in rekordy}
    meta = metryka_paczek(paczki)
    wg_szczebla = collections.defaultdict(collections.Counter)
    for r in rekordy:
        wg_szczebla[meta.get(r["danaco_id"], {}).get("szczebel", "?")][r["status"]] += 1
    gotowe = [r for r in rekordy if r["status"] == "gotowa"]
    flagi = collections.Counter(f for r in gotowe for f in r.get("flagi", []))
    dlugosci = [r["liczba_znakow_tezy"] for r in gotowe]
    przepisy = collections.Counter(f"{r.get('jednostka_redakcyjna')} — {r.get('akt_prawny')}" for r in gotowe)
    odmowy = [r.get("powod") or "" for r in rekordy if r["status"] == "BRAK_PODSTAWY"]

    pody = []
    for plik in sorted(TU.glob("stan*.json")):
        pody += [p for p in json.loads(plik.read_text()) if p.get("id")]
    minuty = sum(p.get("minut") or 0 for p in pody)
    koszt = sum((p.get("minut") or 0) / 60 * float(p.get("koszt_h") or 0) for p in pody)

    linie = ["# Bieg tez Qwen3.5 — podsumowanie", "",
             f"Paczek z kompletem wyników: {len(paczki)}, orzeczeń: {len(rekordy)}.", "",
             "## Wynik według szczebla", ""]
    for klucz, nazwa in SZCZEBLE.items():
        c = wg_szczebla.get(klucz, collections.Counter())
        linie.append(f"- {nazwa}: tez {c['gotowa']}, odmów „brak podstawy” {c['BRAK_PODSTAWY']}, "
                     f"odpowiedzi nieczytelnych {c['blad-formatu']}.")
    linie += ["", "## Kontrola automatyczna (informuje, nie przesądza)", "",
              (f"- Tez razem: {len(gotowe)}; mediana długości {statistics.median(dlugosci) if dlugosci else 0:.0f} znaków; "
              f"poza przedziałem 500–1100: {flagi['poza-limitem']}."),
              f"- Przepisany ciąg 8 wyrazów z orzeczenia: {flagi['cytat-8-wyrazow']}.",
              f"- Przepis, którego nie ma w treści orzeczenia: {flagi['jednostka-niezakotwiczona']}.",
              (f"- Oznaczenie strony w tezie: {flagi['depersonalizacja:oznaczenie-strony']}; data w tezie: "
              f"{flagi['depersonalizacja:data']}."), "",
              "## Najczęstsze przepisy", ""]
    linie += [f"- {przepis}: {ile}" for przepis, ile in przepisy.most_common(12)]
    linie += ["", "## Przykładowe powody odmowy", ""]
    linie += [f"- {p[:300]}" for p in odmowy[:10]]
    linie += ["", "## Pody zakończone", "",
              (f"- Podów z zapisanym czasem pracy: {sum(1 for p in pody if p.get('minut'))}, "
              f"razem {minuty:.0f} minut, szacunkowo {koszt:.2f} USD (pody wciąż włączone nie są wliczone).")]
    WYJSCIE.write_text("\n".join(linie) + "\n", encoding="utf-8")
    print(WYJSCIE, len(paczki), len(rekordy))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
